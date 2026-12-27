"""Compatibility exports for the synthetic report fixture tests.

The append DTOs and repository ports are implemented in the application package;
fixture payload records remain deliberately defined in this test-only module.
"""
from global_economic_news_intelligence.application.synthetic_report_ports import (
    ANALYSIS_APPEND_SCHEMA,
    EVIDENCE_APPEND_SCHEMA,
    REPORT_APPEND_SCHEMA,
    AnalysisAppendDTO,
    AnalysisFixtureRecord,
    AnalysisFixtureRepository,
    EvidenceAppendDTO,
    EvidenceFixtureRecord,
    EvidenceFixtureRepository,
    ReportAppendDTO,
    ReportFixtureRecord,
    ReportFixtureRepository,
)

__all__ = [
    "ANALYSIS_APPEND_SCHEMA",
    "EVIDENCE_APPEND_SCHEMA",
    "REPORT_APPEND_SCHEMA",
    "AnalysisAppendDTO",
    "AnalysisFixtureRecord",
    "AnalysisFixtureRepository",
    "EvidenceAppendDTO",
    "EvidenceFixtureRecord",
    "EvidenceFixtureRepository",
    "ReportAppendDTO",
    "ReportFixtureRecord",
    "ReportFixtureRepository",
]
