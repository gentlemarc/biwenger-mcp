import pytest
from pydantic import ValidationError

from biwenger_advisor import ProcedureBudgets


def test_default_budgets_are_provider_neutral_and_bounded():
    budgets = ProcedureBudgets()

    assert budgets.max_evidence_age_seconds == 300
    assert budgets.max_supplemental_tool_calls == 10
    assert budgets.max_player_detail_calls == 8
    assert budgets.market_page_size == 100
    assert budgets.max_market_entries == 300
    assert not ({"provider", "model", "api_key", "consent"} & set(budgets.model_dump()))


@pytest.mark.parametrize(
    "updates",
    [
        {"max_evidence_age_seconds": 29},
        {"max_supplemental_tool_calls": True},
        {"max_player_detail_calls": 11, "max_supplemental_tool_calls": 10},
        {"market_page_size": 100, "max_market_entries": 50},
        {"provider": "openai"},
        {"model": "some-model"},
        {"api_key": "must-not-enter-the-contract"},
    ],
)
def test_invalid_or_provider_specific_budgets_fail_closed(updates):
    with pytest.raises(ValidationError) as error:
        ProcedureBudgets.model_validate(updates)

    assert "must-not-enter-the-contract" not in str(error.value)


def test_budgets_are_immutable():
    budgets = ProcedureBudgets()

    with pytest.raises(ValidationError):
        budgets.max_evidence_age_seconds = 600
