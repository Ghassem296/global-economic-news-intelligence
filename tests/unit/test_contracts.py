from __future__ import annotations

from datetime import UTC, datetime

import pytest

from global_economic_news_intelligence.domain.contracts import (
    CommandMetadata,
    CommitResult,
    CommitStatus,
    Page,
    PageRequest,
    UnitOfWork,
    UnitOfWorkFactory,
)


def valid_metadata(**overrides: object) -> CommandMetadata:
    values: dict[str, object] = {
        "command_id": "cmd-1",
        "schema_version": "1",
        "actor_reference": "actor-1",
        "authorization_reference": "auth-1",
        "correlation_id": "corr-1",
        "idempotency_scope": "article.revision.append",
        "idempotency_key": "key-1",
    }
    values.update(overrides)
    return CommandMetadata(**values)  # type: ignore[arg-type]


def test_command_metadata_accepts_complete_trusted_context() -> None:
    metadata = valid_metadata(
        causation_id="cause-1",
        expected_aggregate_version="v7",
        deadline=datetime(2026, 11, 26, 12, 0, tzinfo=UTC),
    )
    assert metadata.command_id == "cmd-1"
    assert metadata.expected_aggregate_version == "v7"


@pytest.mark.parametrize(
    "field_name",
    (
        "command_id",
        "schema_version",
        "actor_reference",
        "authorization_reference",
        "correlation_id",
        "idempotency_scope",
        "idempotency_key",
    ),
)
def test_command_metadata_rejects_missing_required_context(field_name: str) -> None:
    with pytest.raises(ValueError, match=field_name):
        valid_metadata(**{field_name: "  "})


def test_command_metadata_rejects_empty_optional_references() -> None:
    with pytest.raises(ValueError, match="causation_id"):
        valid_metadata(causation_id=" ")
    with pytest.raises(ValueError, match="expected_aggregate_version"):
        valid_metadata(expected_aggregate_version="")


def test_command_metadata_requires_timezone_aware_deadline() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        valid_metadata(deadline=datetime(2026, 11, 26, 12, 0))
    with pytest.raises(ValueError, match="timezone-aware"):
        valid_metadata(deadline="not-a-datetime")


def test_page_preserves_order_and_optional_cursor() -> None:
    page = Page(items=("first", "second"), next_cursor="cursor-2")
    assert page.items == ("first", "second")
    assert page.next_cursor == "cursor-2"


def test_page_rejects_mutable_items() -> None:
    with pytest.raises(TypeError, match="immutable tuple"):
        Page(items=["mutable"])  # type: ignore[arg-type]


def test_page_rejects_empty_or_non_string_cursor() -> None:
    with pytest.raises(ValueError, match="next_cursor"):
        Page(items=(), next_cursor=" ")
    with pytest.raises(ValueError, match="next_cursor"):
        Page(items=(), next_cursor=123)  # type: ignore[arg-type]


def test_commit_result_is_explicit() -> None:
    assert CommitResult().status is CommitStatus.COMMITTED


def test_unit_of_work_contract_is_structurally_implementable() -> None:
    class FakeUnitOfWork:
        def __init__(self) -> None:
            self.committed = False
            self.rolled_back = False

        def commit(self) -> CommitResult:
            self.committed = True
            return CommitResult()

        def rollback(self) -> None:
            self.rolled_back = True

    class FakeFactory:
        def begin(self) -> UnitOfWork:
            return FakeUnitOfWork()

    factory: UnitOfWorkFactory = FakeFactory()
    transaction = factory.begin()
    assert transaction.commit().status is CommitStatus.COMMITTED
    assert isinstance(transaction, FakeUnitOfWork)
    assert transaction.committed


def test_page_request_requires_positive_integer_limit() -> None:
    assert PageRequest(limit=25, cursor="opaque").limit == 25
    with pytest.raises(ValueError, match="positive integer"):
        PageRequest(limit=0)
    with pytest.raises(ValueError, match="positive integer"):
        PageRequest(limit=-1)
    with pytest.raises(ValueError, match="positive integer"):
        PageRequest(limit=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="positive integer"):
        PageRequest(limit=1.5)  # type: ignore[arg-type]


def test_page_request_rejects_empty_or_non_string_cursor() -> None:
    with pytest.raises(ValueError, match="cursor"):
        PageRequest(limit=10, cursor=" ")
    with pytest.raises(ValueError, match="cursor"):
        PageRequest(limit=10, cursor=123)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "field_name",
    (
        "command_id",
        "schema_version",
        "actor_reference",
        "authorization_reference",
        "correlation_id",
        "idempotency_scope",
        "idempotency_key",
    ),
)
@pytest.mark.parametrize("invalid_value", (None, 123, True))
def test_command_metadata_rejects_non_string_required_context(
    field_name: str, invalid_value: object
) -> None:
    with pytest.raises(ValueError, match=field_name):
        valid_metadata(**{field_name: invalid_value})


@pytest.mark.parametrize("field_name", ("causation_id", "expected_aggregate_version"))
@pytest.mark.parametrize("invalid_value", (123, True))
def test_command_metadata_rejects_non_string_optional_references(
    field_name: str, invalid_value: object
) -> None:
    with pytest.raises(ValueError, match=field_name):
        valid_metadata(**{field_name: invalid_value})


def test_command_metadata_accepts_absent_optional_references_and_deadline() -> None:
    metadata = valid_metadata()
    assert metadata.causation_id is None
    assert metadata.expected_aggregate_version is None
    assert metadata.deadline is None


def test_page_request_accepts_absent_cursor() -> None:
    request = PageRequest(limit=1)
    assert request.limit == 1
    assert request.cursor is None


def test_page_accepts_empty_immutable_result() -> None:
    page: Page[str] = Page(items=())
    assert page.items == ()
    assert page.next_cursor is None


def test_command_metadata_is_immutable() -> None:
    metadata = valid_metadata()
    with pytest.raises(AttributeError):
        metadata.command_id = "changed"  # type: ignore[misc]


def test_page_request_is_immutable() -> None:
    request = PageRequest(limit=10)
    with pytest.raises(AttributeError):
        request.limit = 20  # type: ignore[misc]


def test_unit_of_work_contract_exposes_rollback() -> None:
    class FakeUnitOfWork:
        def __init__(self) -> None:
            self.rolled_back = False

        def commit(self) -> CommitResult:
            return CommitResult()

        def rollback(self) -> None:
            self.rolled_back = True

    transaction: UnitOfWork = FakeUnitOfWork()
    transaction.rollback()
    assert isinstance(transaction, FakeUnitOfWork)
    assert transaction.rolled_back
