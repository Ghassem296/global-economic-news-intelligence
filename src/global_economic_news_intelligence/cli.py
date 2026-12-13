"""Command-line entry point for the GENI foundation and local metric tools."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from global_economic_news_intelligence import __version__
from global_economic_news_intelligence.application.economic_metrics_cli import (
    calculate_metrics_json,
)
from global_economic_news_intelligence.config import ConfigurationError, Settings
from global_economic_news_intelligence.observability.logging import configure_logging


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="geni",
        description="Global Economic News Intelligence",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("version", help="Show the application version.")
    subparsers.add_parser("readiness", help="Show the current capability boundary.")
    calculate = subparsers.add_parser(
        "calculate-metrics",
        help="Calculate descriptive metrics from a local, versioned JSON input file.",
    )
    calculate.add_argument(
        "--input",
        required=True,
        type=Path,
        help="Path to the input JSON file.",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.command == "calculate-metrics":
        try:
            raw_json = args.input.read_text(encoding="utf-8")
            print(calculate_metrics_json(raw_json))
        except (OSError, ValueError) as exc:
            print(f"Metric calculation error: {exc}", file=sys.stderr)
            return 2
        return 0

    try:
        settings = Settings.from_env()
    except ConfigurationError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2
    configure_logging(settings.log_level.value)

    if args.command == "version":
        print(__version__)
        return 0
    if args.command == "readiness":
        print("GENI foundation is installed.")
        print("Production acquisition, LLM egress, publication, and delivery are disabled.")
        print("See docs/16-implementation-readiness-and-release-gates.md.")
        return 0
    print("Unsupported command.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
