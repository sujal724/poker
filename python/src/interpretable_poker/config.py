from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from interpretable_poker.snapshots import Street


class LearnerKind(str, Enum):
    OCT = "oct"
    CART = "cart"
    XGBOOST = "xgboost"
    NEURAL_NET = "neural_net"


@dataclass(slots=True)
class LearnerConfig:
    kind: LearnerKind
    solver_backend: str | None = None
    max_depth: int = 15


@dataclass(slots=True)
class ExperimentConfig:
    variant: str
    seat_count: int
    abstraction: str
    learner: LearnerConfig
    street_targets: list[Street]

    @classmethod
    def default_hunl(cls) -> "ExperimentConfig":
        return cls(
            variant="hunl",
            seat_count=2,
            abstraction="paper_default",
            learner=LearnerConfig(kind=LearnerKind.CART, solver_backend="auto"),
            street_targets=[
                Street.PREFLOP,
                Street.FLOP,
                Street.TURN,
                Street.RIVER,
            ],
        )

