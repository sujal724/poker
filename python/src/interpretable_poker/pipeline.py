from __future__ import annotations

from dataclasses import dataclass

from interpretable_poker.config import ExperimentConfig
from interpretable_poker.features import FeatureVectorBuilder
from interpretable_poker.learners import CartLearner, TrainedPolicy
from interpretable_poker.snapshots import DecisionSnapshot, Street


@dataclass(slots=True)
class TrainingRun:
    config: ExperimentConfig
    policies: dict[Street, TrainedPolicy]


class TrainingPipeline:
    def __init__(self, config: ExperimentConfig) -> None:
        self.config = config
        self.feature_builder = FeatureVectorBuilder()
        self.learner = CartLearner()

    @classmethod
    def from_default_hunl(cls) -> "TrainingPipeline":
        return cls(ExperimentConfig.default_hunl())

    def fit(self, snapshots: list[DecisionSnapshot]) -> TrainingRun:
        grouped: dict[Street, list[DecisionSnapshot]] = {
            street: [] for street in self.config.street_targets
        }
        for snapshot in snapshots:
            grouped.setdefault(snapshot.street, []).append(snapshot)

        policies: dict[Street, TrainedPolicy] = {}
        for street, rows in grouped.items():
            vectors = [self.feature_builder.build(row) for row in rows]
            policies[street] = self.learner.fit(street, vectors)
        return TrainingRun(config=self.config, policies=policies)
