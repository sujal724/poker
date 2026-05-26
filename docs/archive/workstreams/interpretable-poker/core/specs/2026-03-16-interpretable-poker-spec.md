# Interpretable Poker Spec

## Goal

Build a pluggable poker platform that supports 2-9 players at the engine/API
level while implementing a paper-faithful HUNL training path first.

## Users

- Research users running CFR and learner experiments
- Developers building a future web app on top of the engine API
- Humans playing against local bots through CLI or API clients

## Non-goals

- Shipping a web frontend in v1
- Supporting multiplayer CFR in v1
- Claiming exact paper parity where the paper leaves implementation details
  under-specified

## Success Criteria

- A stable engine API can drive playable hands and bot actions.
- The HUNL path can export per-street training rows from self-play snapshots.
- The Python package can train four street-specific policies with pluggable
  learner backends.
- The architecture leaves multiplayer gameplay and future UI integration
  unblocked.

