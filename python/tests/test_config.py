from interpretable_poker.config import ExperimentConfig, LearnerKind, Street


def test_default_experiment_config_builds_four_street_targets() -> None:
    config = ExperimentConfig.default_hunl()

    assert config.variant == "hunl"
    assert config.seat_count == 2
    assert config.learner.kind is LearnerKind.CART
    assert config.street_targets == [
        Street.PREFLOP,
        Street.FLOP,
        Street.TURN,
        Street.RIVER,
    ]


def test_default_experiment_config_uses_paper_default_abstraction() -> None:
    config = ExperimentConfig.default_hunl()

    assert config.abstraction == "paper_default"
    assert config.learner.solver_backend == "auto"
