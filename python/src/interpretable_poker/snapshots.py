from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Street(str, Enum):
    PREFLOP = "preflop"
    FLOP = "flop"
    TURN = "turn"
    RIVER = "river"


@dataclass(slots=True)
class DecisionSnapshot:
    street: Street
    pot_size: int
    to_call: int
    hero_stack: int
    villain_stack: int
    hero_cards: list[str]
    board_cards: list[str]
    actions_this_street: list[str]
    legal_actions: list[str]
    label: str

