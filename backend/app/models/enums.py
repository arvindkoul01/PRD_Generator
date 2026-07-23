import enum


class ReconciliationStrategy(str, enum.Enum):
    ARBITRATION = "arbitration"
    CONSENSUS = "consensus"
    MANUAL = "manual"


class SourceType(str, enum.Enum):
    INTERNAL = "internal"
    EXTERNAL = "external"


class GenerationStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class VerificationAgentType(str, enum.Enum):
    GROUNDING = "grounding"
    CONSISTENCY = "consistency"
    COMPLETENESS = "completeness"
    FRESHNESS = "freshness"


class ClaimSupport(str, enum.Enum):
    GROUNDED = "grounded"
    PARTIALLY_GROUNDED = "partially_grounded"
    UNSUPPORTED = "unsupported"
