# Interpretable Poker HLD

## Runtime split

- Rust owns deterministic game logic, legal action generation, event logs, API
  contracts, and the initial CFR traversal core.
- Python owns experiment configuration, feature extraction, learner training,
  and analysis outputs.

## Major components

1. `poker-core`: cards, seats, stacks, streets, pots, showdown primitives
2. `poker-engine`: table state machine and replay/event capture
3. `poker-variants`: pluggable rule definitions with HUNL first
4. `poker-abstractions`: configurable action abstraction profiles
5. `poker-cfr`: heads-up discounted CFR and export hooks
6. `poker-api`: service-oriented contracts for UI and bots
7. `interpretable_poker`: Python orchestration and model training package

## Data flow

1. Rust self-play produces hand snapshots and replay events.
2. Exported snapshots are serialized to JSON for Python consumption.
3. Python feature extractors derive per-street vectors.
4. Learners produce street-specific policy artifacts.
5. Rust policy adapters can later load named policy bundles.

