"""Representación pública de errores que no conserva datos de entrada."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, StrictInt, StrictStr, ValidationError

from .common import StrictContract

ValidationIssueType = Annotated[
    StrictStr,
    Field(pattern=r"^[a-z][a-z0-9_.-]{0,79}$"),
]


class PublicValidationError(StrictContract):
    schema_version: Literal["1"] = "1"
    code: Literal["invalid_contract"] = "invalid_contract"
    message: Literal["Los datos no cumplen el contrato solicitado."] = (
        "Los datos no cumplen el contrato solicitado."
    )
    issue_count: StrictInt = Field(ge=1)
    issue_types: tuple[ValidationIssueType, ...] = Field(min_length=1, max_length=100)


def sanitize_validation_error(error: ValidationError) -> PublicValidationError:
    """Reduce un ValidationError a códigos seguros sin input, ctx, loc o URL."""

    raw_errors = error.errors(
        include_url=False,
        include_context=False,
        include_input=False,
    )
    issue_types = tuple(sorted({str(item["type"]) for item in raw_errors}))
    return PublicValidationError(
        issue_count=len(raw_errors),
        issue_types=issue_types,
    )
