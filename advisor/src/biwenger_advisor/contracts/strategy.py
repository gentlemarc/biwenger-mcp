"""Perfil de estrategia explícito y versionado para el primer caso de V2."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import Field, StrictInt, field_validator

from .common import NonNegativeStrictInt, PositiveStrictInt, StrictContract


class StrategyObjective(StrEnum):
    MAXIMIZE_SQUAD_CAPITAL = "maximize_squad_capital"


class RiskProfile(StrEnum):
    CONSERVATIVE = "conservative"
    BALANCED = "balanced"
    AGGRESSIVE = "aggressive"


class MarketCapitalStrategy(StrictContract):
    schema_version: Literal["1"]
    name: str = Field(min_length=1, max_length=120)
    objective: StrategyObjective
    horizon_days: StrictInt = Field(ge=14, le=28)
    risk_profile: RiskProfile
    currency: Literal["EUR"] = "EUR"
    minimum_cash: NonNegativeStrictInt = Field(
        description="Caja mínima que debe conservarse, expresada en currency."
    )
    protected_player_ids: tuple[PositiveStrictInt, ...] = Field(default=(), max_length=100)
    max_recommendations: StrictInt = Field(ge=1, le=10)
    language: Literal["es"] = "es"

    @field_validator("protected_player_ids")
    @classmethod
    def protected_ids_are_unique(
        cls, value: tuple[PositiveStrictInt, ...]
    ) -> tuple[PositiveStrictInt, ...]:
        if len(value) != len(set(value)):
            raise ValueError("Los jugadores protegidos no pueden estar duplicados.")
        return value
