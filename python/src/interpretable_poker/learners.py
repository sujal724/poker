from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from interpretable_poker.config import LearnerKind
from interpretable_poker.features import FeatureVector
from interpretable_poker.snapshots import Street


@dataclass(slots=True)
class TrainedPolicy:
    learner_kind: LearnerKind
    street: Street
    metadata: dict[str, str]


class LearnerBackend(Protocol):
    def fit(self, street: Street, rows: list[FeatureVector]) -> TrainedPolicy:
        ...


class CartLearner:
    """Placeholder learner contract until sklearn is added to the venv."""

    def fit(self, street: Street, rows: list[FeatureVector]) -> TrainedPolicy:
        return TrainedPolicy(
            learner_kind=LearnerKind.CART,
            street=street,
            metadata={"rows": str(len(rows)), "implementation": "placeholder"},
        )

