from dataclasses import dataclass, field


@dataclass
class VerificationOutcome:
    score: float  # 0-100
    succeeded: bool = True
    details: dict = field(default_factory=dict)
