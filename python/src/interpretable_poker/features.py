from __future__ import annotations

from dataclasses import dataclass

from interpretable_poker.snapshots import DecisionSnapshot, Street


@dataclass(slots=True)
class FeatureVector:
    street: Street
    values: list[float]
    label: str


class FeatureVectorBuilder:
    """Build deterministic, paper-inspired per-street feature vectors."""

    def build(self, snapshot: DecisionSnapshot) -> FeatureVector:
        card_features = self._card_features(snapshot)
        betting_features = self._betting_features(snapshot)
        values = card_features + betting_features
        return FeatureVector(street=snapshot.street, values=values, label=snapshot.label)

    def _card_features(self, snapshot: DecisionSnapshot) -> list[float]:
        hero = snapshot.hero_cards + ["", ""]
        board = snapshot.board_cards + ["", "", "", "", ""]
        encoded_cards = [*hero[:2], *board[:5]]

        values: list[float] = []
        for card in encoded_cards:
            rank, suit = self._parse_card(card)
            values.extend([rank, suit])

        rank_gap = abs(values[0] - values[2])
        suited = 1.0 if values[1] == values[3] and values[1] != 0.0 else 0.0
        paired = 1.0 if values[0] == values[2] and values[0] != 0.0 else 0.0
        board_count = float(len(snapshot.board_cards))
        values.extend([rank_gap, suited, paired, board_count])

        while len(values) < 31:
            values.append(0.0)
        return values[:31]

    def _betting_features(self, snapshot: DecisionSnapshot) -> list[float]:
        return [
            float(snapshot.pot_size),
            float(snapshot.to_call),
            float(snapshot.hero_stack),
            float(snapshot.villain_stack),
        ]

    def _parse_card(self, card: str) -> tuple[float, float]:
        if not card:
            return 0.0, 0.0

        ranks = {
            "2": 2.0,
            "3": 3.0,
            "4": 4.0,
            "5": 5.0,
            "6": 6.0,
            "7": 7.0,
            "8": 8.0,
            "9": 9.0,
            "T": 10.0,
            "J": 11.0,
            "Q": 12.0,
            "K": 13.0,
            "A": 14.0,
        }
        suits = {"c": 1.0, "d": 2.0, "h": 3.0, "s": 4.0}
        return ranks[card[0]], suits[card[1].lower()]

