from __future__ import annotations

import json

from global_economic_news_intelligence.cli import main


def _input_document() -> dict[str, object]:
    observation = {
        "series_reference": "series:gdp",
        "observed_at": "2026-12-01T10:00:00Z",
        "unit": "index-points",
        "source_reference": "source:fixture",
        "status": "OBSERVED",
    }
    return {
        "schema_version": "geni-economic-metrics-input-v1",
        "current": {
            **observation,
            "period_reference": "2026-Q4",
            "value": "105",
            "evidence_reference": "evidence:current",
        },
        "previous": {
            **observation,
            "period_reference": "2026-Q3",
            "value": "100",
            "evidence_reference": "evidence:previous",
        },
        "consensus": None,
    }


def test_cli_version(capsys, monkeypatch) -> None:
    monkeypatch.setattr("sys.argv", ["geni", "version"])
    assert main() == 0
    assert capsys.readouterr().out.strip() == "0.1.0"


def test_cli_readiness_discloses_disabled_capabilities(capsys, monkeypatch) -> None:
    monkeypatch.setattr("sys.argv", ["geni", "readiness"])
    assert main() == 0
    output = capsys.readouterr().out
    assert "disabled" in output
    assert "docs/16-implementation-readiness-and-release-gates.md" in output


def test_cli_calculate_metrics_reads_local_json_file(
    tmp_path, capsys, monkeypatch
) -> None:
    input_path = tmp_path / "observations.json"
    input_path.write_text(json.dumps(_input_document()), encoding="utf-8")
    monkeypatch.setattr(
        "sys.argv",
        ["geni", "calculate-metrics", "--input", str(input_path)],
    )
    assert main() == 0
    output = capsys.readouterr().out
    assert '"scope": "descriptive_arithmetic_only"' in output
    assert '"ABSOLUTE_CHANGE"' in output
