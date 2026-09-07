"""Metadatos portables para procedimientos que ejecutará un host compatible con MCP."""

from __future__ import annotations

import re
from pathlib import PurePosixPath
from typing import Literal

from pydantic import Field, StrictInt, field_validator, model_validator

from .common import BASELINE_TOOLS, SportsToolName, StrictContract
from .strategy import StrategyObjective


class ProcedureBudgets(StrictContract):
    """Límites normativos que debe respetar una ejecución conforme."""

    max_evidence_age_seconds: StrictInt = Field(default=300, ge=30, le=3600)
    max_supplemental_tool_calls: StrictInt = Field(default=10, ge=0, le=30)
    max_player_detail_calls: StrictInt = Field(default=8, ge=0, le=20)
    market_page_size: StrictInt = Field(default=100, ge=1, le=100)
    max_market_entries: StrictInt = Field(default=300, ge=1, le=1000)

    @model_validator(mode="after")
    def limits_are_coherent(self) -> ProcedureBudgets:
        if self.max_player_detail_calls > self.max_supplemental_tool_calls:
            raise ValueError("El límite de fichas supera el presupuesto suplementario.")
        if self.market_page_size > self.max_market_entries:
            raise ValueError("Una página no puede superar el máximo de mercado.")
        return self


class ProcedureManifest(StrictContract):
    schema_version: Literal["1"]
    procedure_id: str = Field(pattern=r"^[a-z][a-z0-9_-]{2,63}$")
    version: str = Field(pattern=r"^[1-9][0-9]*\.[0-9]+\.[0-9]+$")
    objective: StrategyObjective
    strategy_schema: Literal["market-capital-strategy/v1"] = "market-capital-strategy/v1"
    report_schema: Literal["advisor-report/v1"] = "advisor-report/v1"
    instruction_resource: str = Field(min_length=1, max_length=240)
    read_only: Literal[True] = True
    required_tools: tuple[SportsToolName, ...] = Field(min_length=4, max_length=9)
    optional_tools: tuple[SportsToolName, ...] = Field(default=(), max_length=5)
    budgets: ProcedureBudgets = Field(default_factory=ProcedureBudgets)

    @field_validator("instruction_resource")
    @classmethod
    def instruction_resource_is_packaged_relative_path(cls, value: str) -> str:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]*", value):
            raise ValueError("El recurso debe ser una ruta relativa portable.")
        path = PurePosixPath(value)
        if (
            path.is_absolute()
            or str(path) != value
            or len(path.parts) < 2
            or path.parts[0] != "procedures"
            or any(part in {"", ".", ".."} or part.startswith(".") for part in path.parts)
            or path.suffix != ".md"
        ):
            raise ValueError("El recurso debe estar dentro de procedures y terminar en .md.")
        return value

    @model_validator(mode="after")
    def tool_sets_are_safe(self) -> ProcedureManifest:
        required = set(self.required_tools)
        optional = set(self.optional_tools)
        if len(required) != len(self.required_tools) or len(optional) != len(self.optional_tools):
            raise ValueError("Una herramienta no puede aparecer más de una vez.")
        if required & optional:
            raise ValueError("Las herramientas requeridas y opcionales deben ser disjuntas.")
        if not set(BASELINE_TOOLS).issubset(required):
            raise ValueError("El procedimiento necesita toda la evidencia base.")
        return self
