# Poker: Generalized n-Player Agentic Training Suite

## What This Is

A multi-user, multi-variant poker platform supporting real-time multiplayer games, AI agent training, and human learning. Combines a high-performance Rust poker engine with a modern web platform to enable live tables, tournaments, and agentic decision-making across various poker formats (Texas Hold'em, PLO, short-deck, etc).

## Core Value

**Players (human and AI) can learn and compete in real-time multiplayer poker with transparent decision reasoning.**

This means:
- Live games where humans and AI agents play together
- Clear visibility into decision logic for learning
- Support for training agents through competitive play
- Platform generalized enough for research and casual play

## Requirements

### Validated

- ✓ **Texas Hold'em game engine** — Working Rust implementation with state machine
- ✓ **Single-player game loop** — Table creation, seating, action validation, hand completion
- ✓ **Action abstractions** — Dimensionality reduction for decision space (fold/call/raise variants)
- ✓ **Python/Rust interop** — PyO3 FFI bridge for integration with ML/web layers
- ✓ **Decision snapshots** — Structured state export for policy training and analysis
- ✓ **Basic web interface** — FastAPI endpoint skeleton for table management

### Active

**Core Poker Engine:**
- [ ] **Generalize to n-player (2-10)** — Extend from heads-up to full tables (position, blind rotation, multi-way decisions)
- [ ] **Support poker variants** — PLO, short-deck, stud, mixed games (runtime configuration)
- [ ] **Robust validation** — All-in logic, side pots, split pots, button movement

**Multiplayer & Hosting:**
- [ ] **Live table server** — WebSocket-based real-time table simulation
- [ ] **Session management** — Player join/leave, reconnection, table persistence
- [ ] **Concurrent tables** — Host multiple simultaneous games
- [ ] **Player identity & authentication** — User accounts, login, API keys for agents

**AI Integration:**
- [ ] **Agent API** — Standardized interface for policy decision-making
- [ ] **Observation format** — Send game state, receive action decisions
- [ ] **Self-play infrastructure** — Bot-vs-bot games, agent training matches
- [ ] **CFR solver integration** — Leverage existing algorithm for agent training

**Tournament System:**
- [ ] **Tournament creation** — Define buy-in, blind structure, schedule
- [ ] **Multi-table tournaments** — Manage advancing players across tables
- [ ] **Standings & ranking** — Real-time leaderboards
- [ ] **Prize distribution** — Final table payouts

**Human Experience:**
- [ ] **Web UI** — Real-time table view, action controls, history
- [ ] **Learning mode** — Display optimal actions, decision reasoning
- [ ] **Hand replays** — Review decisions, see alternatives
- [ ] **Statistics dashboard** — Win rate, hand history, opponent analysis

**Operations:**
- [ ] **Game logs** — Persist all hands, decisions, outcomes for analysis
- [ ] **Monitoring & observability** — Table state metrics, concurrency telemetry
- [ ] **Admin tools** — Create tables, manage users, ban/suspend

### Out of Scope

- **Monetary wagering** — No real-money gambling; learning/competitive play only (can add later if jurisdiction permits)
- **Mobile apps** — Web-first MVP; native mobile deferred to v2
- **Poker variants beyond core set** — Focus on NLH, PLO, short-deck; other variants deferred
- **Blockchain/NFT elements** — Not in scope; game stands alone
- **Advanced ML features (immediate)** — Solvers, exploitability analysis in v2; agent training in v1
- **Spectator mode (MVP)** — Hidden hand viewing; allow public replays in v2

## Context

**Technical foundation:**
- Existing Rust poker engine (HUNL-focused, needs generalization)
- Python ML research layer with feature extraction
- PyO3 FFI bridge proven for performance
- Basic FastAPI web scaffold (minimal frontend)

**Domain gaps:**
- Currently single-player/academic focus; no multiplayer infrastructure
- Engine hardcoded for 2-player; needs to scale to full tables
- Web interface is proof-of-concept, not production-ready
- No authentication, session management, or concurrent game hosting

**Team context:**
- You're the primary builder
- Codebase is reference material; expect significant refactoring for v1

## Constraints

- **Rebuild philosophy** — Use existing Rust engine concepts, rebuild systems/architecture for generalization
- **Web-first** — Prioritize browser-based play over mobile
- **Open learning** — Game logic transparent (show decisions, reasoning where possible)
- **Single codebase** — Avoid splitting into separate API/frontend repos initially

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Rebuild from scratch | Current architecture too specialized for n-player/live; cleaner to restructure | — Pending |
| Keep Rust engine as reference | Don't throw away domain knowledge; rebuild with lessons learned | — Pending |
| Web-first, no mobile MVP | Reduces complexity; web can serve on mobile anyway | — Pending |
| No real-money gambling v1 | Regulatory clarity; easier to iterate as free learning platform | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd:transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd:complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-04-30 after initialization*
