"""Manual, non-gating synthetic PostgreSQL workload benchmark.

Runs only against an explicitly supplied disposable PoC database. It does not
model an approved production workload or define performance gates.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import statistics
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import psycopg
from psycopg import sql

ROOT = Path(__file__).parent
RESULTS = ROOT / "results" / "benchmark-results.json"
DATABASE_URL = os.environ.get("GENI_POC_DATABASE_URL", "")
INSERT_SQL = """
    INSERT INTO synthetic_articles
        (source_id, canonical_source_identifier, normalization_version,
         canonical_url, title, body, observed_at, payload)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb)
"""


def percentile(values: list[float], percentile_value: float) -> float | None:
    """Return a nearest-rank percentile from latency values in milliseconds."""
    if not values:
        return None
    if not 0 < percentile_value <= 100:
        raise ValueError("percentile_value must be in (0, 100].")
    ordered = sorted(values)
    rank = max(1, int((percentile_value / 100) * len(ordered) + 0.999999))
    return round(ordered[min(rank - 1, len(ordered) - 1)], 3)


def partition_ranges(total: int, workers: int) -> tuple[tuple[int, int], ...]:
    """Partition row indexes into deterministic, balanced, contiguous ranges."""
    if isinstance(total, bool) or not isinstance(total, int) or total < 0:
        raise ValueError("total must be a non-negative integer.")
    if isinstance(workers, bool) or not isinstance(workers, int) or workers <= 0:
        raise ValueError("workers must be a positive integer.")
    base, remainder = divmod(total, workers)
    ranges: list[tuple[int, int]] = []
    start = 0
    for worker in range(workers):
        count = base + (1 if worker < remainder else 0)
        ranges.append((start, start + count))
        start += count
    return tuple(ranges)


def validate_parameters(*, rows: int, batch_size: int, concurrency: int, lookup_samples: int) -> None:
    for name, value in {
        "rows": rows,
        "batch_size": batch_size,
        "concurrency": concurrency,
        "lookup_samples": lookup_samples,
    }.items():
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(f"{name} must be a positive integer.")


def _synthetic_row(
    row_id: int, observed_at: datetime
) -> tuple[str, str, str, str, str, str, datetime, str]:
    source_id = f"synthetic-source-{row_id % 32:02d}"
    canonical_identifier = f"synthetic-article-{row_id:012d}"
    normalization_version = "source-id-v1"
    canonical_url = f"https://example.invalid/articles/{row_id:012d}"
    title = f"Synthetic economic headline {row_id:012d}"
    body = "Synthetic benchmark content only. " * 16
    payload = json.dumps(
        {"synthetic": True, "sequence": row_id, "topic": f"topic-{row_id % 16:02d}"},
        sort_keys=True,
        separators=(",", ":"),
    )
    return (
        source_id, canonical_identifier, normalization_version, canonical_url,
        title, body, observed_at, payload,
    )


def _write_partition(
    database_url: str,
    schema: str,
    start: int,
    end: int,
    batch_size: int,
    observed_at: datetime,
) -> tuple[list[float], int]:
    latencies_ms: list[float] = []
    written = 0
    with psycopg.connect(database_url) as connection:
        connection.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema)))
        connection.commit()
        for batch_start in range(start, end, batch_size):
            batch_end = min(batch_start + batch_size, end)
            batch = [_synthetic_row(row_id, observed_at) for row_id in range(batch_start, batch_end)]
            started = time.perf_counter_ns()
            with connection.transaction(), connection.cursor() as cursor:
                cursor.executemany(INSERT_SQL, batch)
            latencies_ms.append((time.perf_counter_ns() - started) / 1_000_000)
            written += len(batch)
    return latencies_ms, written


def _database_metrics(database_url: str, schema: str) -> dict[str, int | str]:
    with psycopg.connect(database_url) as connection:
        version, version_num, database_size = connection.execute(
            """
            SELECT version(), current_setting('server_version_num')::integer,
                   pg_database_size(current_database())
            """
        ).fetchone()
        table_size, index_size, schema_size = connection.execute(
            """
            SELECT pg_relation_size(to_regclass(%s)),
                   pg_indexes_size(to_regclass(%s)),
                   COALESCE((
                       SELECT sum(pg_total_relation_size(c.oid))
                       FROM pg_class c
                       JOIN pg_namespace n ON n.oid = c.relnamespace
                       WHERE n.nspname = %s AND c.relkind IN ('r', 'i', 'm', 't')
                   ), 0)
            """,
            (f"{schema}.synthetic_articles", f"{schema}.synthetic_articles", schema),
        ).fetchone()
        return {
            "server_version": version,
            "server_version_num": version_num,
            "database_size_bytes": database_size,
            "table_size_bytes": table_size,
            "index_size_bytes": index_size,
            "schema_size_bytes": schema_size,
        }


def run_benchmark(
    *,
    database_url: str,
    rows: int,
    batch_size: int,
    concurrency: int,
    lookup_samples: int,
) -> dict[str, Any]:
    validate_parameters(rows=rows, batch_size=batch_size, concurrency=concurrency, lookup_samples=lookup_samples)
    if not database_url.strip():
        raise ValueError("GENI_POC_DATABASE_URL must point to a disposable PoC database.")

    started_at = datetime.now(UTC)
    started_ns = time.perf_counter_ns()
    schema = f"bench_{uuid.uuid4().hex}"
    errors: list[dict[str, str]] = []
    result: dict[str, Any] = {
        "benchmark_classification": "exploratory_non_gating_synthetic",
        "run_at_utc": started_at.isoformat(),
        "commit_sha": os.environ.get("GITHUB_SHA", "local-uncommitted"),
        "python_version": platform.python_version(),
        "psycopg_version": psycopg.__version__,
        "postgres_image_digest": os.environ.get("GENI_POC_POSTGRES_IMAGE_DIGEST", "not-captured"),
        "parameters": {
            "rows": rows,
            "batch_size": batch_size,
            "concurrency": concurrency,
            "lookup_samples": lookup_samples,
            "warmup_batches": 0,
        },
        "status": "failed",
        "errors": errors,
        "cleanup_succeeded": False,
        "notes": [
            "All rows and content are synthetic; no production or third-party source data is used.",
            "No latency, throughput, growth, or capacity threshold is applied.",
            "This single-run experiment is not production workload qualification or an SLO.",
            "Database size includes database-wide objects; schema/table/index sizes isolate this run more closely.",
        ],
    }

    try:
        with psycopg.connect(database_url) as admin:
            admin.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
            admin.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema)))
            admin.execute(
                """
                CREATE TABLE synthetic_articles (
                    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                    source_id text NOT NULL,
                    canonical_source_identifier text NOT NULL,
                    normalization_version text NOT NULL,
                    canonical_url text NOT NULL,
                    title text NOT NULL,
                    body text NOT NULL,
                    observed_at timestamptz NOT NULL,
                    payload jsonb NOT NULL,
                    UNIQUE (source_id, canonical_source_identifier, normalization_version)
                )
                """
            )
            admin.commit()

        before = _database_metrics(database_url, schema)
        partitions = partition_ranges(rows, concurrency)
        write_started = time.perf_counter_ns()
        write_latencies: list[float] = []
        rows_written = 0
        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            futures = [
                executor.submit(_write_partition, database_url, schema, start, end, batch_size, started_at)
                for start, end in partitions
                if start < end
            ]
            for future in futures:
                try:
                    latencies, count = future.result()
                    write_latencies.extend(latencies)
                    rows_written += count
                except Exception as exc:
                    errors.append({"stage": "write", "error_type": type(exc).__name__})
        write_seconds = (time.perf_counter_ns() - write_started) / 1_000_000_000

        lookup_latencies: list[float] = []
        lookup_successes = 0
        if not errors:
            with psycopg.connect(database_url) as reader:
                reader.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema)))
                reader.commit()
                for sample in range(lookup_samples):
                    row_id = 0 if lookup_samples == 1 else (sample * (rows - 1)) // (lookup_samples - 1)
                    source_id = f"synthetic-source-{row_id % 32:02d}"
                    canonical_identifier = f"synthetic-article-{row_id:012d}"
                    query_started = time.perf_counter_ns()
                    found = reader.execute(
                        """
                        SELECT id FROM synthetic_articles
                        WHERE source_id = %s
                          AND canonical_source_identifier = %s
                          AND normalization_version = %s
                        """,
                        (source_id, canonical_identifier, "source-id-v1"),
                    ).fetchone()
                    lookup_latencies.append((time.perf_counter_ns() - query_started) / 1_000_000)
                    if found is None:
                        errors.append({"stage": "lookup", "error_type": "MissingSyntheticRow"})
                    else:
                        lookup_successes += 1

        after = _database_metrics(database_url, schema)
        duration_seconds = (time.perf_counter_ns() - started_ns) / 1_000_000_000
        result.update(
            {
                "database": {
                    "server_version": before["server_version"],
                    "server_version_num": before["server_version_num"],
                    "database_size_before_bytes": before["database_size_bytes"],
                    "database_size_after_bytes": after["database_size_bytes"],
                    "database_growth_bytes": after["database_size_bytes"] - before["database_size_bytes"],
                    "schema_size_bytes": after["schema_size_bytes"],
                    "table_size_bytes": after["table_size_bytes"],
                    "index_size_bytes": after["index_size_bytes"],
                },
                "write": {
                    "rows_written": rows_written,
                    "batch_count": len(write_latencies),
                    "wall_seconds": round(write_seconds, 6),
                    "rows_per_second": round(rows_written / write_seconds, 3) if write_seconds else None,
                    "latency_ms": {
                        "p50": percentile(write_latencies, 50),
                        "p95": percentile(write_latencies, 95),
                        "p99": percentile(write_latencies, 99),
                        "mean": round(statistics.mean(write_latencies), 3) if write_latencies else None,
                    },
                },
                "lookup": {
                    "samples": lookup_samples,
                    "successful": lookup_successes,
                    "latency_ms": {
                        "p50": percentile(lookup_latencies, 50),
                        "p95": percentile(lookup_latencies, 95),
                        "p99": percentile(lookup_latencies, 99),
                        "mean": round(statistics.mean(lookup_latencies), 3) if lookup_latencies else None,
                    },
                },
                "duration_seconds": round(duration_seconds, 6),
                "status": "success" if not errors and rows_written == rows else "failed",
            }
        )
    except Exception as exc:
        errors.append({"stage": "benchmark", "error_type": type(exc).__name__})
        print(f"Benchmark failed: {type(exc).__name__}", file=sys.stderr)
    finally:
        try:
            with psycopg.connect(database_url) as admin:
                admin.execute(sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(sql.Identifier(schema)))
                admin.commit()
            result["cleanup_succeeded"] = True
        except Exception as exc:
            errors.append({"stage": "cleanup", "error_type": type(exc).__name__})
            result["cleanup_succeeded"] = False
        result["errors"] = errors
        if errors:
            result["status"] = "failed"

    return result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, required=True)
    parser.add_argument("--batch-size", type=int, required=True)
    parser.add_argument("--concurrency", type=int, required=True)
    parser.add_argument("--lookup-samples", type=int, required=True)
    parser.add_argument("--output", type=Path, default=RESULTS)
    args = parser.parse_args()
    try:
        validate_parameters(rows=args.rows, batch_size=args.batch_size, concurrency=args.concurrency, lookup_samples=args.lookup_samples)
    except ValueError as exc:
        parser.error(str(exc))
    return args


def main() -> int:
    args = parse_args()
    result = run_benchmark(
        database_url=DATABASE_URL,
        rows=args.rows,
        batch_size=args.batch_size,
        concurrency=args.concurrency,
        lookup_samples=args.lookup_samples,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Synthetic benchmark evidence written to {args.output}")
    return 0 if result["status"] == "success" and result["cleanup_succeeded"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
