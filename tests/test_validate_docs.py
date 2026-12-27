from __future__ import annotations

import ast
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_PATH = ROOT / "scripts" / "validate_docs.py"
SPEC = importlib.util.spec_from_file_location("validate_docs", VALIDATOR_PATH)
assert SPEC is not None and SPEC.loader is not None
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)


class DocumentationValidatorTests(unittest.TestCase):
    def test_validator_has_no_shadowed_top_level_functions(self) -> None:
        tree = ast.parse(VALIDATOR_PATH.read_text(encoding="utf-8"))
        names = [node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
        self.assertEqual(len(names), len(set(names)))

    def test_accepted_adr_requires_explicit_owner_approval(self) -> None:
        incomplete = "**Status:** Accepted\n**Approved By:** Not yet approved"
        with self.assertRaises(SystemExit):
            validator.validate_adr_approval_metadata("GENI-ADR-TEST", incomplete)

    def test_accepted_adr_with_owner_record_is_valid(self) -> None:
        accepted = (
            "**Status:** Accepted\n"
            "**Approved By:** Project Owner\n"
            "**Approval Date:** 2026-12-27\n"
            "**Approval Record — 2026-12-27**"
        )
        validator.validate_adr_approval_metadata("GENI-ADR-TEST", accepted)

    def test_registry_snapshot_requires_one_full_baseline_sha(self) -> None:
        valid = "**Baseline Commit Inspected:** `a4b54e6f397558d82e6b438f03d9dbfe9944f55e`"
        self.assertEqual(validator.registry_snapshot_baseline(valid), "a4b54e6f397558d82e6b438f03d9dbfe9944f55e")

    def test_registry_snapshot_rejects_missing_or_duplicate_baseline(self) -> None:
        with self.assertRaises(SystemExit):
            validator.registry_snapshot_baseline("No baseline recorded")
        duplicate = (
            "**Baseline Commit Inspected:** `a4b54e6f397558d82e6b438f03d9dbfe9944f55e`\n"
            "**Baseline Commit Inspected:** `a4b54e6f397558d82e6b438f03d9dbfe9944f55e`"
        )
        with self.assertRaises(SystemExit):
            validator.registry_snapshot_baseline(duplicate)

    def test_document_inventory_detects_missing_and_unexpected_files(self) -> None:
        expected = {"docs/a.md", "docs/nested/b.md"}
        listed = {"docs/a.md", "docs/extra.md"}
        missing, unexpected = validator.document_inventory_difference(expected, listed)
        self.assertEqual(missing, {"docs/nested/b.md"})
        self.assertEqual(unexpected, {"docs/extra.md"})

    def test_unicode_repository_tree_parser_preserves_nested_paths(self) -> None:
        tree = """```text
global-economic-news-intelligence/
├── README.md
└── docs/
    ├── README.md
    └── adr/
        └── decisions/
            └── GENI-ADR-020.md
```"""
        self.assertEqual(
            validator.parse_documentation_tree_paths(
                tree, "global-economic-news-intelligence"
            ),
            {"README.md", "docs/README.md", "docs/adr/decisions/GENI-ADR-020.md"},
        )

    def test_ascii_docs_tree_parser_preserves_nested_paths(self) -> None:
        tree = """```text
docs/
|-- README.md
+-- adr/
    |-- README.md
    +-- decisions/
        +-- GENI-ADR-020.md
```"""
        self.assertEqual(
            validator.parse_documentation_tree_paths(tree, "docs"),
            {"README.md", "adr/README.md", "adr/decisions/GENI-ADR-020.md"},
        )

    def test_published_readme_documentation_trees_match_repository(self) -> None:
        validator.validate_readme_documentation_trees()

    def test_root_readme_uses_adr_registry_as_single_inventory(self) -> None:
        validator.validate_root_readme_adr_authority()

    def test_privacy_specification_is_linked_and_complete(self) -> None:
        validator.validate_privacy_specification_contract()

    def test_privacy_architecture_is_aligned_across_documents(self) -> None:
        validator.validate_privacy_specification_contract()
        validator.validate_repository_inventory_alignment()

    def test_document_footer_metadata_matches_header(self) -> None:
        validator.validate_document_footer_metadata()

    def test_first_slice_review_activation_is_gated_consistently(self) -> None:
        validator.validate_review_activation_gates()

    def test_publication_decision_provenance_is_aligned_and_gated(self) -> None:
        validator.validate_publication_decision_provenance_contract()

    def test_first_slice_contract_document_is_registry_controlled(self) -> None:
        self.assertIn("docs/15-first-slice-implementation-contracts.md", validator.CONTROLLED_DOCUMENTS)
        validator.validate_document_versions()
        validator.validate_document_registry_metadata_alignment()

    def test_implementation_readiness_document_is_registry_controlled(self) -> None:
        self.assertIn(
            "docs/16-implementation-readiness-and-release-gates.md",
            validator.CONTROLLED_DOCUMENTS,
        )
        validator.validate_document_versions()
        validator.validate_document_registry_metadata_alignment()

    def test_readiness_referenced_contract_versions_match_headers(self) -> None:
        validator.validate_readiness_document_version_references()

    def test_first_slice_duplicate_contracts_are_aligned(self) -> None:
        validator.validate_first_slice_duplicate_contract_alignment()

    def test_first_slice_provenance_ownership_is_atomic(self) -> None:
        validator.validate_first_slice_provenance_ownership()

    def test_vertical_slice_roadmap_matches_readiness_scope(self) -> None:
        validator.validate_vertical_slice_roadmap_alignment()

    def test_persistence_poc_protocol_and_selection_gates_are_aligned(self) -> None:
        validator.validate_persistence_poc_alignment()

    def test_executable_foundation_document_is_registry_controlled(self) -> None:
        self.assertIn(
            "docs/17-executable-foundation-and-domain-lifecycle-contracts.md",
            validator.CONTROLLED_DOCUMENTS,
        )
        validator.validate_document_versions()
        validator.validate_document_registry_metadata_alignment()

    def test_first_slice_lifecycle_contract_is_executable(self) -> None:
        implementation = (ROOT / "docs/15-first-slice-implementation-contracts.md").read_text(
            encoding="utf-8"
        )
        foundation = (
            ROOT / "docs/17-executable-foundation-and-domain-lifecycle-contracts.md"
        ).read_text(encoding="utf-8")
        self.assertIn("GENI-FOUNDATION-017", implementation)
        self.assertIn("ProcessingRun lifecycle", foundation)
        self.assertIn("PublicationRecord and PublicationAttempt", foundation)

    def test_expected_adr_inventory_includes_adr_020(self) -> None:
        self.assertIn("GENI-ADR-020", validator.EXPECTED_ADR_IDS)
        self.assertEqual(len(validator.EXPECTED_ADR_IDS), 20)


if __name__ == "__main__":
    unittest.main()
