"""Tipos compartidos y lista cerrada de herramientas deportivas de consulta."""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated

from pydantic import AllowInfNan, BaseModel, ConfigDict, Field, Strict, StrictInt, StrictStr


class StrictContract(BaseModel):
    """Base inmutable que rechaza campos desconocidos sin mostrar su contenido."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        hide_input_in_errors=True,
        str_strip_whitespace=True,
    )


PositiveStrictInt = Annotated[StrictInt, Field(gt=0)]
NonNegativeStrictInt = Annotated[StrictInt, Field(ge=0)]
FiniteStrictFloat = Annotated[float, Strict(), AllowInfNan(False)]
EvidenceText = Annotated[StrictStr, Field(min_length=1, max_length=500)]
ShortText = Annotated[StrictStr, Field(min_length=1, max_length=240)]


class SportsToolName(StrEnum):
    GET_CONTEXT = "get_context"
    GET_MY_TEAM = "get_my_team"
    GET_BUDGET = "get_budget"
    GET_MARKET = "get_market"
    GET_RECEIVED_OFFERS = "get_received_offers"
    SEARCH_PLAYERS = "search_players"
    GET_PLAYER = "get_player"
    GET_NEXT_ROUND = "get_next_round"
    GET_MARKET_EVOLUTION = "get_market_evolution"


READ_ONLY_SPORTS_TOOLS = frozenset(SportsToolName)
BASELINE_TOOLS = (
    SportsToolName.GET_CONTEXT,
    SportsToolName.GET_MY_TEAM,
    SportsToolName.GET_BUDGET,
    SportsToolName.GET_MARKET,
)
SESSION_AND_MUTATION_TOOL_NAMES = frozenset(
    {
        "connect_biwenger",
        "disconnect_biwenger",
        "place_offer",
        "accept_offer",
        "sell_player",
        "set_lineup",
    }
)
