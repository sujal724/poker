from __future__ import annotations

from interpretable_poker.snapshots import DecisionSnapshot, Street

try:
    import poker_py
except ImportError as exc:  # pragma: no cover - exercised in runtime setup
    poker_py = None
    _IMPORT_ERROR = exc
else:
    _IMPORT_ERROR = None


def _require_module():
    if poker_py is None:
        raise RuntimeError(
            "Rust bindings are not installed in the current .venv"
        ) from _IMPORT_ERROR
    return poker_py


def _to_snapshot(payload: dict) -> DecisionSnapshot:
    label = payload["label"] if payload["label"] is not None else "unlabeled"
    return DecisionSnapshot(
        street=Street(payload["street"]),
        pot_size=payload["pot_size"],
        to_call=payload["to_call"],
        hero_stack=payload["hero_stack"],
        villain_stack=payload["villain_stack"],
        hero_cards=list(payload["hero_cards"]),
        board_cards=list(payload["board_cards"]),
        actions_this_street=list(payload["actions_this_street"]),
        legal_actions=list(payload["legal_actions"]),
        label=label,
    )


class BoundTable:
    def __init__(self, inner) -> None:
        self._inner = inner

    @classmethod
    def hunl(cls) -> "BoundTable":
        module = _require_module()
        return cls(module.BoundTable.hunl())

    @classmethod
    def no_limit(cls, seat_count: int, ante: int = 10) -> "BoundTable":
        module = _require_module()
        return cls(module.BoundTable.no_limit(seat_count, ante))

    @classmethod
    def pot_limit(cls, seat_count: int, ante: int = 10) -> "BoundTable":
        module = _require_module()
        return cls(module.BoundTable.pot_limit(seat_count, ante))

    def join_seat(self, seat: int) -> None:
        self._inner.join_seat(seat)

    def start_hand(self) -> None:
        self._inner.start_hand()

    def public_state(self) -> dict:
        return dict(self._inner.public_state())

    def export_decision_snapshot(self, actor_seat: int) -> DecisionSnapshot:
        return _to_snapshot(dict(self._inner.export_decision_snapshot(actor_seat)))

    def current_request(self) -> dict:
        return dict(self._inner.current_request())

    def apply_action(self, action: str, amount: int | None = None) -> None:
        encoded = action if amount is None else f"{action}_{amount}"
        self._inner.apply_action(encoded)


def sample_hunl_snapshot() -> DecisionSnapshot:
    module = _require_module()
    return _to_snapshot(dict(module.sample_hunl_snapshot()))
