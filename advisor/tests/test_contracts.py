import math
from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from biwenger_advisor import (
    AdvisorReport,
    EvidenceRef,
    MarketCapitalStrategy,
    PlayerRecommendation,
    ProcedureBudgets,
    ProcedureManifest,
    RecommendationAction,
    ReportStatus,
    SourceObservation,
    SportsToolName,
)
from biwenger_advisor.contracts.common import (
    BASELINE_TOOLS,
    READ_ONLY_SPORTS_TOOLS,
    SESSION_AND_MUTATION_TOOL_NAMES,
)

NOW = datetime(2026, 9, 4, 10, 0, tzinfo=UTC)


def strategy(**updates):
    value = {
        "schema_version": "1",
        "name": "Capital equilibrado",
        "objective": "maximize_squad_capital",
        "horizon_days": 21,
        "risk_profile": "balanced",
        "minimum_cash": 1_000_000,
        "protected_player_ids": [99],
        "max_recommendations": 3,
    }
    value.update(updates)
    return MarketCapitalStrategy.model_validate(value)


def evidence(value=250_000, **updates):
    data = {
        "field": "market.asking_price",
        "value": value,
        "source_observation_id": "obs_market",
        "source_tool": "get_market",
        "fetched_at": NOW,
        "player_id": 7,
    }
    data.update(updates)
    return EvidenceRef.model_validate(data)


def recommendation(rank=1, action="buy", player_id=7, **updates):
    data = {
        "rank": rank,
        "action": action,
        "player_id": player_id,
        "player_name": f"Jugador {player_id}",
        "rationale": "Precio y tendencia compatibles con la estrategia.",
        "evidence": [evidence(player_id=player_id)],
        "recommended_max_price": 250_000 if action == "buy" else None,
    }
    data.update(updates)
    return PlayerRecommendation.model_validate(data)


def report(rows, **updates):
    data = {
        "schema_version": "1",
        "procedure_id": "market_capital",
        "procedure_version": "1.0.0",
        "generated_at": NOW,
        "status": "complete",
        "strategy": strategy(),
        "recommendations": rows,
        "sources": [source(tool) for tool in BASELINE_TOOLS],
    }
    data.update(updates)
    return AdvisorReport.model_validate(data)


def source(tool, *, fetched_at=NOW, observation_id=None):
    tool_name = SportsToolName(tool)
    return SourceObservation(
        observation_id=observation_id or f"obs_{tool_name.value.removeprefix('get_')}",
        tool=tool_name,
        fetched_at=fetched_at,
    )


def test_tool_contract_contains_only_sports_reads():
    assert len(READ_ONLY_SPORTS_TOOLS) == 9
    assert set(BASELINE_TOOLS).issubset(READ_ONLY_SPORTS_TOOLS)
    assert {tool.value for tool in READ_ONLY_SPORTS_TOOLS}.isdisjoint(
        SESSION_AND_MUTATION_TOOL_NAMES
    )


def test_procedure_manifest_requires_baseline_and_disjoint_tool_sets():
    manifest = ProcedureManifest(
        schema_version="1",
        procedure_id="market_capital",
        version="1.0.0",
        objective="maximize_squad_capital",
        instruction_resource="procedures/market_capital/v1/procedure.md",
        required_tools=BASELINE_TOOLS,
        optional_tools=(SportsToolName.GET_PLAYER, SportsToolName.GET_NEXT_ROUND),
    )
    assert manifest.read_only is True

    with pytest.raises(ValidationError):
        ProcedureManifest(
            schema_version="1",
            procedure_id="market_capital",
            version="1.0.0",
            objective="maximize_squad_capital",
            instruction_resource="procedure.md",
            required_tools=(SportsToolName.GET_CONTEXT,),
        )

    with pytest.raises(ValidationError):
        ProcedureManifest(
            schema_version="1",
            procedure_id="market_capital",
            version="1.0.0",
            objective="maximize_squad_capital",
            instruction_resource="procedure.md",
            required_tools=BASELINE_TOOLS,
            optional_tools=(SportsToolName.GET_MARKET,),
        )


@pytest.mark.parametrize(
    "resource",
    ["../../secret.md", "/tmp/procedure.md", "https://example.test/x.md", "a\\b.md", "x.md"],
)
def test_procedure_manifest_rejects_external_instruction_resources(resource):
    with pytest.raises(ValidationError):
        ProcedureManifest(
            schema_version="1",
            procedure_id="market_capital",
            version="1.0.0",
            objective="maximize_squad_capital",
            instruction_resource=resource,
            required_tools=BASELINE_TOOLS,
        )


def test_manifest_owns_one_coherent_procedure_budget():
    manifest = ProcedureManifest(
        schema_version="1",
        procedure_id="market_capital",
        version="1.0.0",
        objective="maximize_squad_capital",
        instruction_resource="procedures/market_capital/v1/procedure.md",
        required_tools=BASELINE_TOOLS,
        budgets=ProcedureBudgets(max_supplemental_tool_calls=5, max_player_detail_calls=4),
    )

    assert manifest.budgets.max_supplemental_tool_calls == 5


def test_unknown_evidence_is_explicit_and_timestamps_are_aware():
    unknown = evidence(value=None, unknown_reason="Biwenger no devolvió el importe.")
    assert unknown.value is None

    with pytest.raises(ValidationError):
        evidence(value=None)
    with pytest.raises(ValidationError):
        evidence(fetched_at=datetime(2026, 9, 4, 10, 0))


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf])
def test_non_finite_evidence_is_rejected(value):
    with pytest.raises(ValidationError):
        evidence(value=value)


def test_report_is_read_only_non_executable_and_versioned():
    value = report([recommendation()])

    assert value.read_only is True
    assert value.executable is False
    assert value.status is ReportStatus.COMPLETE
    assert value.recommendations[0].action is RecommendationAction.BUY


@pytest.mark.parametrize(
    "rows",
    [
        [recommendation(rank=2)],
        [recommendation(rank=1), recommendation(rank=2, player_id=7)],
        [recommendation(rank=1, action="sell", player_id=99)],
        [
            recommendation(rank=1),
            recommendation(rank=2, player_id=8),
            recommendation(rank=3, player_id=9),
            recommendation(rank=4, player_id=10),
        ],
    ],
)
def test_report_rejects_structurally_unsafe_recommendations(rows):
    with pytest.raises(ValidationError):
        report(rows)


def test_recommended_max_price_is_positive_and_only_allowed_for_buys():
    with pytest.raises(ValidationError):
        recommendation(action="buy", recommended_max_price=None)
    with pytest.raises(ValidationError):
        recommendation(action="watch", recommended_max_price=1)
    with pytest.raises(ValidationError):
        recommendation(action="buy", recommended_max_price=0)


def test_player_evidence_must_match_recommended_player():
    with pytest.raises(ValidationError):
        recommendation(player_id=7, evidence=[evidence(player_id=999)])


@pytest.mark.parametrize(
    "sources",
    [
        [source(tool) for tool in BASELINE_TOOLS if tool is not SportsToolName.GET_BUDGET],
        [
            *[source(tool) for tool in BASELINE_TOOLS],
            source("get_player", observation_id="obs_market"),
        ],
        [
            *[source(tool) for tool in BASELINE_TOOLS],
            source("get_player", fetched_at=NOW + timedelta(seconds=1)),
        ],
    ],
)
def test_complete_report_requires_unique_non_future_baseline_sources(sources):
    with pytest.raises(ValidationError):
        report([recommendation()], sources=sources)


def test_evidence_must_match_a_declared_source_exactly():
    with pytest.raises(ValidationError):
        report(
            [recommendation(evidence=[evidence(source_observation_id="missing_source")])]
        )

    with pytest.raises(ValidationError):
        report(
            [recommendation(evidence=[evidence(source_tool="get_player")])]
        )

    with pytest.raises(ValidationError):
        report(
            [recommendation(evidence=[evidence(fetched_at=NOW - timedelta(seconds=1))])]
        )


def test_report_statuses_have_explicit_semantics():
    insufficient = report(
        [],
        status="insufficient_evidence",
        sources=[],
        limitations=["Falta la herramienta de mercado."],
    )
    assert insufficient.recommendations == ()

    with pytest.raises(ValidationError):
        report(
            [recommendation()],
            status="insufficient_evidence",
            limitations=["Faltan datos."],
        )
    with pytest.raises(ValidationError):
        report([], status="insufficient_evidence", sources=[])
    with pytest.raises(ValidationError):
        report([], status="partial", sources=[])


def test_literal_flags_cannot_be_overridden():
    with pytest.raises(ValidationError):
        report([], read_only=False)
    with pytest.raises(ValidationError):
        report([], executable=True)


@pytest.mark.parametrize("model", [AdvisorReport, ProcedureManifest])
def test_external_contract_versions_must_be_explicit(model):
    if model is AdvisorReport:
        payload = report([]).model_dump()
    else:
        payload = ProcedureManifest(
            schema_version="1",
            procedure_id="market_capital",
            version="1.0.0",
            objective="maximize_squad_capital",
            instruction_resource="procedures/market_capital/v1/procedure.md",
            required_tools=BASELINE_TOOLS,
        ).model_dump()
    payload.pop("schema_version")

    with pytest.raises(ValidationError):
        model.model_validate(payload)
