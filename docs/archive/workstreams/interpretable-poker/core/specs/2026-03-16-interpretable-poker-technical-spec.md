# Interpretable Poker Technical Specification

## Milestones

1. Bootstrap docs, repository layout, and reproducible config surfaces
2. Implement multiplayer-capable engine contracts and a playable API/CLI slice
3. Implement HUNL action abstractions and snapshot export hooks
4. Implement Python feature extraction, learner interfaces, and experiment runner
5. Add local evaluation harnesses and interpretation outputs

## Acceptance criteria

- Engine APIs are variant- and seat-count-aware.
- HUNL training exports identify the street and action label per decision point.
- Feature vectors are deterministic and validated by tests.
- Learner configs create exactly four per-street training targets.
- Evaluation outputs report local match summaries and inspection artifacts.

