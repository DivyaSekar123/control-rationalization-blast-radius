"""Evidence-aware multi-framework control rationalization and blast-radius package."""

from control_blast_radius.config import PolicyConfig, load_policy
from control_blast_radius.engine import evaluate_corpus, plan_deduplication
from control_blast_radius.models import (
    AuditReport,
    ClauseEvaluation,
    ControlFamily,
    DeduplicationGroup,
    EvidenceArtifact,
    FrameworkClause,
    ValidationError,
)

__all__ = [
    "AuditReport",
    "ClauseEvaluation",
    "ControlFamily",
    "DeduplicationGroup",
    "EvidenceArtifact",
    "FrameworkClause",
    "PolicyConfig",
    "ValidationError",
    "evaluate_corpus",
    "load_policy",
    "plan_deduplication",
]
__version__ = "1.0.0"
