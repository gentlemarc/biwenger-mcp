import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from biwenger_advisor import MarketCapitalStrategy, RiskProfile

EXAMPLE = Path(__file__).parents[1] / "examples" / "market-capital-balanced.json"


def valid_strategy(**updates):
    value = {
        "schema_version": "1",
        "name": "Capital a tres semanas",
        "objective": "maximize_squad_capital",
        "horizon_days": 21,
        "risk_profile": "balanced",
        "currency": "EUR",
        "minimum_cash": 1_000_000,
        "protected_player_ids": [101, 205],
        "max_recommendations": 5,
        "language": "es",
    }
    value.update(updates)
    return value


def test_versioned_example_round_trips_as_canonical_json():
    strategy = MarketCapitalStrategy.model_validate_json(EXAMPLE.read_text())

    assert strategy.risk_profile is RiskProfile.BALANCED
    assert strategy.horizon_days == 21
    assert strategy.protected_player_ids == (101, 205)
    assert MarketCapitalStrategy.model_validate_json(strategy.model_dump_json()) == strategy


@pytest.mark.parametrize(
    "updates",
    [
        {"horizon_days": 13},
        {"horizon_days": 29},
        {"horizon_days": True},
        {"horizon_days": "21"},
        {"minimum_cash": -1},
        {"minimum_cash": False},
        {"currency": "USD"},
        {"max_recommendations": 0},
        {"max_recommendations": 11},
        {"risk_profile": "reckless"},
        {"objective": "win_everything"},
        {"protected_player_ids": [101, 101]},
        {"protected_player_ids": [0]},
        {"protected_player_ids": ["101"]},
        {"schema_version": "2"},
        {"schema_version": None},
        {"language": "unknown"},
    ],
)
def test_invalid_strategy_values_fail_closed(updates):
    with pytest.raises(ValidationError):
        MarketCapitalStrategy.model_validate(valid_strategy(**updates))


@pytest.mark.parametrize("field", ["schema_version", "objective"])
def test_version_and_objective_must_be_explicit(field):
    payload = valid_strategy()
    payload.pop(field)

    with pytest.raises(ValidationError):
        MarketCapitalStrategy.model_validate(payload)


@pytest.mark.parametrize("field", ["token", "password", "email", "api_key", "provider", "model"])
def test_unknown_or_sensitive_fields_are_rejected(field):
    payload = valid_strategy(**{field: "must-not-enter-the-contract"})

    with pytest.raises(ValidationError) as error:
        MarketCapitalStrategy.model_validate(payload)

    assert "must-not-enter-the-contract" not in str(error.value)


def test_strategy_is_immutable():
    strategy = MarketCapitalStrategy.model_validate(valid_strategy())

    with pytest.raises(ValidationError):
        strategy.minimum_cash = 0


def test_serialized_strategy_contains_only_declared_fields():
    strategy = MarketCapitalStrategy.model_validate(valid_strategy())
    data = json.loads(strategy.model_dump_json())

    assert set(data) == set(valid_strategy())
    assert not ({"token", "password", "email", "api_key", "provider", "model"} & set(data))
