# Roadmap: Generalized n-Player Agentic Training Suite

## Overview

This roadmap charts the path from a specialized 2-player poker engine to a production-grade, n-player multiplayer platform supporting live human-agent competition and training. The journey spans four overlapping phases:

1. **Phase 1** generalizes the core Rust engine to support 2-10 player tables with bulletproof all-in/side pot logic, deterministic outcomes, and exhaustive testing—the critical foundation everything else depends on.
2. **Phase 2** layers on multiplayer infrastructure (WebSocket, session management, PostgreSQL persistence, and React UI) enabling real-time synchronized tables and reliable player reconnection.
3. **Phase 3** validates correctness under real-world conditions via chaos testing, load testing, entropy auditing, and comprehensive observability across 100+ concurrent tables.
4. **Phase 4** integrates AI agents into live tables, enabling agents to train deterministically, play alongside humans, and support external training pipelines.

All 64 v1 requirements map cleanly to these four phases with no orphans. Phases 2, 3, and 4 overlap with Phase 1 and each other, allowing parallelization once Phase 1's API contracts are locked.

## Phases

- [ ] **Phase 1: Game Engine Generalization** - Bulletproof n-player engine with determinism and comprehensive testing
- [ ] **Phase 2: Multiplayer Infrastructure** - Live tables with WebSocket sync, session persistence, and browser UI
- [ ] **Phase 3: Testing & Observability** - Chaos testing, load validation, and observability stack for production readiness
- [ ] **Phase 4: AI Agent Integration** - Agents play and train in live games with deterministic outcomes

## Phase Details

### Phase 1: Game Engine Generalization

**Goal**: Generalized, bulletproof game engine supporting 2-10 player tables with correct all-in logic, side pot distribution, deterministic card dealing, and reproducible outcomes

**Depends on**: Nothing (first phase)

**Requirements**: ENGINE-01, ENGINE-02, ENGINE-03, ENGINE-04, ENGINE-05, ENGINE-06, ENGINE-07, ENGINE-08, TEST-01, TEST-02, TEST-07

**Success Criteria** (what must be TRUE):
  1. All-in with 3+ players and varying stacks produces correct side pot distribution matching canonical reference (e.g., PokerEval)
  2. 100 different all-in scenarios (2-way, 3-way, multi-stack combinations) replayed produce bit-for-bit identical results
  3. Card dealing passes entropy audit with no statistical bias detected across 10,000 hands
  4. Hand ranking is deterministic and correct for 1000+ test hands against canonical reference
  5. Position logic (button, SB, BB, UTG) works correctly for 2-10 player tables with proper action order

**Plans:** 7 plans

Plans:
- [ ] 01-PLAN.md — Workspace + tooling setup (2-crate workspace, dev-deps, clippy.toml, rustfmt.toml, test/bench scaffolding)
- [ ] 02-PLAN.md — Core state primitives (Card/Street/Seat/Action/TableConfig) + RNG commit-reveal protocol
- [ ] 03-PLAN.md — Event enum + HandSnapshot/DecisionSnapshot read models + dual codec (JSON + MessagePack)
- [ ] 04-PLAN.md — rs-poker 4.1.0 hand evaluator wrapper + exhaustive 2.6M hand enumeration test
- [ ] 05-PLAN.md — Table struct + events::apply (sole mutator) + replay + n-player position helpers (with n==2 heads-up branch)
- [ ] 06-PLAN.md — Side pot algorithm (compute_pots) + tied-pot settlement + 100+ insta scenarios for TEST-01
- [ ] 07-PLAN.md — GameVariant trait + NoLimitHoldem impl + Validator + 8 NLH rules + Table::apply wiring

### Phase 2: Multiplayer Infrastructure

**Goal**: Live tables with reliable real-time state synchronization, player session management, persistent hand history, and browser-based UI for human-agent gameplay

**Depends on**: Phase 1 (locked game engine API)

**Requirements**: MULTI-01, MULTI-02, MULTI-03, MULTI-04, MULTI-05, MULTI-06, MULTI-07, MULTI-08, MULTI-09, MULTI-10, SESSION-01, SESSION-02, SESSION-03, SESSION-04, SESSION-05, SESSION-06, SESSION-07, SESSION-08, GAME-01, GAME-02, GAME-03, GAME-04, GAME-05, GAME-06, GAME-07, GAME-08, GAME-09, GAME-10, PERSIST-01, PERSIST-02, PERSIST-03, PERSIST-04, PERSIST-05, PERSIST-06, UI-01, UI-02, UI-03, UI-04, UI-05, UI-06, UI-07, UI-08, UI-09, UI-10

**Success Criteria** (what must be TRUE):
  1. 10 concurrent tables with overlapping player actions show zero state divergence across all players
  2. Player can join mid-hand, disconnect, and rejoin with valid session token, receiving correct game state and resuming play
  3. Action latency averages <500ms p95 at 10 concurrent tables; no timeouts or dropped messages
  4. Hand history replay: 500 hands replayed produce 100% match rate with original outcomes at every decision point
  5. Humans and agents sit at same table, play together, and outcomes are synchronized across all clients
  6. UI correctly displays all game state in real-time: pot, stacks, action player, board cards, hole cards (own only), timer

**Plans**: TBD

**UI hint**: yes

### Phase 3: Testing & Observability

**Goal**: Validate correctness and performance at scale via chaos testing, load testing, entropy auditing, observability instrumentation, and pitfall prevention test suite

**Depends on**: Phase 2 (live infrastructure and API layer)

**Requirements**: OBS-01, OBS-02, OBS-03, OBS-04, OBS-05, OBS-06, OBS-07, TEST-03, TEST-04, TEST-05, TEST-06, TEST-08

**Success Criteria** (what must be TRUE):
  1. 100 concurrent tables running 8-hour stress test complete with zero crashes or state corruption
  2. Chaos test (packet loss, reordering, delay) produces no state divergence between client and server across all game states
  3. Latency remains <500ms p99 under full load (100 tables, 1000+ hands replayed)
  4. All 14 documented pitfalls have concrete test cases with passing results (determinism, race conditions, all-in edge cases, etc.)
  5. Observability dashboards (Prometheus metrics, OpenTelemetry traces, structured logs) show game metrics in real-time with <5s data latency

**Plans**: TBD

### Phase 4: AI Agent Integration

**Goal**: Agents play and train in live games with deterministic outcomes, transparent decision logging, and support for external training pipelines

**Depends on**: Phase 3 (observability and validated infrastructure)

**Requirements**: AGENT-01, AGENT-02, AGENT-03, AGENT-04, AGENT-05, AGENT-06, AGENT-07, AGENT-08

**Success Criteria** (what must be TRUE):
  1. Agent decisions are deterministic: same game state with same RNG seed produces identical action every time
  2. Agent training on hand histories converges to reasonable strategy within acceptable iteration count (e.g., 1000 iterations on small test set)
  3. Agents play 1000-hand session with deterministic RNG and outcomes are fully reproducible across multiple runs
  4. Decision snapshots include sufficient context for external training (GTO solvers, RL frameworks): hole cards, board, stacks, pot, legal actions, position, blinds

**Plans**: TBD

## Progress

**Execution Order:**
Phases execute with dependencies: Phase 1 blocks 2-4; Phase 2 blocks 3-4; Phase 3 independent of 4 after Phase 2 completes.

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Game Engine Generalization | 0/TBD | Not started | - |
| 2. Multiplayer Infrastructure | 0/TBD | Not started | - |
| 3. Testing & Observability | 0/TBD | Not started | - |
| 4. AI Agent Integration | 0/TBD | Not started | - |

## Requirement Coverage

**Total v1 requirements**: 64  
**Mapped to phases**: 64  
**Unmapped**: 0 ✓

**Mapping by phase:**
- Phase 1: 11 requirements (ENGINE-01 through ENGINE-08, TEST-01, TEST-02, TEST-07)
- Phase 2: 44 requirements (MULTI-01 through MULTI-10, SESSION-01 through SESSION-08, GAME-01 through GAME-10, PERSIST-01 through PERSIST-06, UI-01 through UI-10)
- Phase 3: 13 requirements (OBS-01 through OBS-07, TEST-03 through TEST-08)
- Phase 4: 8 requirements (AGENT-01 through AGENT-08)

---

**Roadmap created:** 2026-04-30  
**Granularity:** Standard (5-8 phases; 4 phases is appropriate for this workload)  
**Model:** 4-phase sequential with overlapping execution
