# Interpretable Poker LLD

## Core contracts

- `GameVariant`: name, seat limits, blind structure, street progression
- `TableConfig`: variant id, seat count, blinds/antes, stack size, abstraction id
- `PlayerState`: seat, stack, commitment, private cards, status, last action
- `ActionChoice`: fold, check, call, bet, raise with amount semantics
- `ActionRequest`: actor, legal choices, pot size, to-call, min-raise, street
- `HandSnapshot`: public state plus actor-relative private view for exports
- `ReplayEvent`: deterministic append-only event log for hand reconstruction
- `PolicyProvider`: named street-aware decision source

## HUNL research path

- Heads-up only for CFR traversal
- Four separate models: preflop, flop, turn, river
- Feature extraction split into card features and betting-history features
- Configurable action abstraction profile selected by variant config

## Solver boundary

The Python OCT layer exposes a solver adapter so commercial or open-source MIP
backends can be swapped without changing training orchestration.

