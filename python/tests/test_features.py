from interpretable_poker.features import FeatureVectorBuilder
from interpretable_poker.pipeline import TrainingPipeline
from interpretable_poker.rust_bridge import BoundTable, sample_hunl_snapshot
from interpretable_poker.snapshots import DecisionSnapshot, Street


def test_feature_builder_combines_card_and_betting_features() -> None:
    snapshot = DecisionSnapshot(
        street=Street.PREFLOP,
        pot_size=150,
        to_call=50,
        hero_stack=19_900,
        villain_stack=19_950,
        hero_cards=["As", "Kd"],
        board_cards=[],
        actions_this_street=["small_blind", "big_blind"],
        legal_actions=["fold", "call", "raise_half_pot"],
        label="call",
    )

    vector = FeatureVectorBuilder().build(snapshot)

    assert len(vector.values) == 35
    assert vector.label == "call"
    assert vector.street is Street.PREFLOP
    assert vector.values[-4:] == [150.0, 50.0, 19_900.0, 19_950.0]


def test_training_pipeline_emits_four_street_policies() -> None:
    snapshots = [
        DecisionSnapshot(
            street=street,
            pot_size=150 + index * 100,
            to_call=50,
            hero_stack=19_900 - index * 100,
            villain_stack=19_950 - index * 100,
            hero_cards=["As", "Kd"],
            board_cards=[] if street is Street.PREFLOP else ["2c", "7d", "Jh"][: max(0, index)],
            actions_this_street=["small_blind", "big_blind"],
            legal_actions=["fold", "call", "raise_half_pot"],
            label="call",
        )
        for index, street in enumerate(
            [Street.PREFLOP, Street.FLOP, Street.TURN, Street.RIVER]
        )
    ]

    run = TrainingPipeline.from_default_hunl().fit(snapshots)

    assert list(run.policies.keys()) == [
        Street.PREFLOP,
        Street.FLOP,
        Street.TURN,
        Street.RIVER,
    ]
    assert run.policies[Street.PREFLOP].metadata["rows"] == "1"


def test_rust_binding_produces_snapshot_compatible_with_pipeline() -> None:
    snapshot = sample_hunl_snapshot()

    assert isinstance(snapshot, DecisionSnapshot)
    assert snapshot.street is Street.PREFLOP
    assert snapshot.pot_size == 170
    assert len(snapshot.hero_cards) == 2
    assert snapshot.hero_cards[0] != snapshot.hero_cards[1]


def test_bound_table_exposes_public_state_and_decision_snapshot() -> None:
    table = BoundTable.hunl()
    table.join_seat(0)
    table.join_seat(1)
    table.start_hand()

    state = table.public_state()
    snapshot = table.export_decision_snapshot(0)

    assert state["hand_id"] == 1
    assert state["pot_size"] == 170
    assert state["street"] == "preflop"
    assert len(state["players"]) == 2
    assert isinstance(snapshot, DecisionSnapshot)
    assert snapshot.street is Street.PREFLOP
    assert len(state["players"][0]["hole_cards"]) == 2
    assert state["players"][0]["hole_cards"] != state["players"][1]["hole_cards"]
    assert snapshot.legal_actions == ["fold", "call", "raise_200", "raise_500"]
