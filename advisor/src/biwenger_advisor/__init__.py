"""Base de dominio independiente para Biwenger Advisor V2."""

from .contracts import (
    AdvisorReport,
    EvidenceRef,
    MarketCapitalStrategy,
    PlayerRecommendation,
    ProcedureBudgets,
    ProcedureManifest,
    PublicValidationError,
    RecommendationAction,
    ReportStatus,
    RiskProfile,
    SourceObservation,
    SportsToolName,
    StrategyObjective,
    sanitize_validation_error,
)

__all__ = [
    "AdvisorReport",
    "EvidenceRef",
    "MarketCapitalStrategy",
    "PlayerRecommendation",
    "ProcedureBudgets",
    "ProcedureManifest",
    "PublicValidationError",
    "RecommendationAction",
    "ReportStatus",
    "RiskProfile",
    "SourceObservation",
    "SportsToolName",
    "StrategyObjective",
    "sanitize_validation_error",
]

__version__ = "0.1.0"
