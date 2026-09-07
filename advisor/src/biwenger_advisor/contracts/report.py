"""Salida canónica, no ejecutable y respaldada por evidencia."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import AwareDatetime, Field, model_validator

from .common import (
    BASELINE_TOOLS,
    PositiveStrictInt,
    ShortText,
    StrictContract,
)
from .evidence import EvidenceRef, SourceObservation
from .strategy import MarketCapitalStrategy


class RecommendationAction(StrEnum):
    BUY = "buy"
    SELL = "sell"
    WATCH = "watch"


class ReportStatus(StrEnum):
    COMPLETE = "complete"
    PARTIAL = "partial"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class PlayerRecommendation(StrictContract):
    rank: PositiveStrictInt
    action: RecommendationAction
    player_id: PositiveStrictInt
    player_name: str = Field(min_length=1, max_length=160)
    rationale: str = Field(min_length=1, max_length=1200)
    evidence: tuple[EvidenceRef, ...] = Field(min_length=1, max_length=20)
    risks: tuple[ShortText, ...] = Field(default=(), max_length=10)
    recommended_max_price: PositiveStrictInt | None = Field(
        default=None,
        description="Precio máximo recomendado para comprar, expresado en strategy.currency.",
    )

    @model_validator(mode="after")
    def purchase_cost_matches_action(self) -> PlayerRecommendation:
        if self.action is RecommendationAction.BUY and self.recommended_max_price is None:
            raise ValueError("Una compra necesita un precio máximo recomendado.")
        if self.action is not RecommendationAction.BUY and self.recommended_max_price is not None:
            raise ValueError("Solo una compra puede declarar recommended_max_price.")
        if any(
            item.player_id is not None and item.player_id != self.player_id
            for item in self.evidence
        ):
            raise ValueError("La evidencia individual debe pertenecer al jugador recomendado.")
        return self


class AdvisorReport(StrictContract):
    schema_version: Literal["1"]
    read_only: Literal[True] = True
    executable: Literal[False] = False
    procedure_id: str = Field(pattern=r"^[a-z][a-z0-9_-]{2,63}$")
    procedure_version: str = Field(pattern=r"^[1-9][0-9]*\.[0-9]+\.[0-9]+$")
    generated_at: AwareDatetime
    status: ReportStatus
    strategy: MarketCapitalStrategy
    recommendations: tuple[PlayerRecommendation, ...] = ()
    sources: tuple[SourceObservation, ...] = Field(default=(), max_length=40)
    warnings: tuple[ShortText, ...] = Field(default=(), max_length=30)
    limitations: tuple[ShortText, ...] = Field(default=(), max_length=30)

    @model_validator(mode="after")
    def recommendations_respect_structural_policies(self) -> AdvisorReport:
        rows = self.recommendations
        if len(rows) > self.strategy.max_recommendations:
            raise ValueError("El informe supera el máximo de recomendaciones.")
        if [row.rank for row in rows] != list(range(1, len(rows) + 1)):
            raise ValueError("Los rankings deben ser consecutivos y comenzar en uno.")
        if len({row.player_id for row in rows}) != len(rows):
            raise ValueError("Un jugador no puede aparecer más de una vez.")
        protected = set(self.strategy.protected_player_ids)
        if any(
            row.action is RecommendationAction.SELL and row.player_id in protected
            for row in rows
        ):
            raise ValueError("Un jugador protegido no puede recomendarse para venta.")

        sources = {source.observation_id: source for source in self.sources}
        if len(sources) != len(self.sources):
            raise ValueError("Cada observación debe tener un ID único.")
        if any(source.fetched_at > self.generated_at for source in self.sources):
            raise ValueError("Una observación no puede ser posterior al informe.")
        for row in rows:
            for item in row.evidence:
                source = sources.get(item.source_observation_id)
                if source is None:
                    raise ValueError("La evidencia debe referenciar una observación declarada.")
                if source.tool is not item.source_tool or source.fetched_at != item.fetched_at:
                    raise ValueError("La procedencia de la evidencia no coincide con su observación.")

        if self.status is ReportStatus.INSUFFICIENT_EVIDENCE:
            if rows or not self.limitations:
                raise ValueError(
                    "Un informe sin evidencia no puede recomendar y debe explicar la limitación."
                )
        elif self.status is ReportStatus.PARTIAL:
            if not (self.warnings or self.limitations):
                raise ValueError("Un informe parcial debe explicar su alcance.")
        elif not set(BASELINE_TOOLS).issubset(source.tool for source in self.sources):
            raise ValueError("Un informe completo necesita todas las fuentes base.")
        return self
