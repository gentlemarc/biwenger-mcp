"""Referencias mínimas para relacionar recomendaciones con observaciones MCP."""

from __future__ import annotations

from typing import Literal

from pydantic import AwareDatetime, Field, StrictBool, StrictInt, model_validator

from .common import (
    EvidenceText,
    FiniteStrictFloat,
    PositiveStrictInt,
    ShortText,
    SportsToolName,
    StrictContract,
)

EvidenceValue = EvidenceText | StrictBool | StrictInt | FiniteStrictFloat | None


class SourceObservation(StrictContract):
    observation_id: str = Field(pattern=r"^[a-z][a-z0-9_-]{2,79}$")
    tool: SportsToolName
    fetched_at: AwareDatetime


class EvidenceRef(StrictContract):
    field: str = Field(pattern=r"^[a-z][a-z0-9_.]{0,79}$")
    value: EvidenceValue
    source_observation_id: str = Field(pattern=r"^[a-z][a-z0-9_-]{2,79}$")
    source_tool: SportsToolName
    fetched_at: AwareDatetime
    player_id: PositiveStrictInt | None = None
    trust: Literal["structured", "untrusted_text"] = "structured"
    unknown_reason: ShortText | None = None

    @model_validator(mode="after")
    def unknown_values_are_explicit(self) -> EvidenceRef:
        if self.value is None and self.unknown_reason is None:
            raise ValueError("Un valor desconocido necesita una explicación.")
        if self.value is not None and self.unknown_reason is not None:
            raise ValueError("unknown_reason solo corresponde a valores desconocidos.")
        return self
