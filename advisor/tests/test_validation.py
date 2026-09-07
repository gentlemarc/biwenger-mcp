import json

import pytest
from pydantic import ValidationError

from biwenger_advisor import MarketCapitalStrategy, sanitize_validation_error


def test_public_validation_error_contains_no_input_location_context_or_url():
    secret_field = "credential-shaped-field"
    secret_value = "must-never-leave-the-validation-boundary"
    payload = {
        "schema_version": "1",
        "name": "Capital",
        "objective": "maximize_squad_capital",
        "horizon_days": 21,
        "risk_profile": "balanced",
        "currency": "EUR",
        "minimum_cash": 0,
        "max_recommendations": 5,
        secret_field: secret_value,
    }

    with pytest.raises(ValidationError) as captured:
        MarketCapitalStrategy.model_validate(payload)

    public_error = sanitize_validation_error(captured.value)
    serialized = public_error.model_dump_json()

    assert public_error.code == "invalid_contract"
    assert public_error.issue_count == 1
    assert public_error.issue_types == ("extra_forbidden",)
    assert secret_field not in serialized
    assert secret_value not in serialized
    assert not ({"input", "ctx", "loc", "url"} & set(json.loads(serialized)))


def test_public_validation_error_deduplicates_types_but_preserves_count():
    with pytest.raises(ValidationError) as captured:
        MarketCapitalStrategy.model_validate({})

    public_error = sanitize_validation_error(captured.value)

    assert public_error.issue_count > len(public_error.issue_types)
    assert public_error.issue_types == tuple(sorted(set(public_error.issue_types)))


def test_public_validation_error_handles_many_rejected_values():
    payload = {
        "schema_version": "1",
        "name": "Capital",
        "objective": "maximize_squad_capital",
        "horizon_days": 21,
        "risk_profile": "balanced",
        "currency": "EUR",
        "minimum_cash": 0,
        "protected_player_ids": ["sensitive-input-value"] * 2_000,
        "max_recommendations": 5,
    }

    with pytest.raises(ValidationError) as captured:
        MarketCapitalStrategy.model_validate(payload)

    public_error = sanitize_validation_error(captured.value)

    assert public_error.issue_count == 2_000
    assert "sensitive-input-value" not in public_error.model_dump_json()
