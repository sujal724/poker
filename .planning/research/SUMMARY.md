# Research Summary: n-Player Poker Training Platform

**Research Date:** 2026-04-30

## Executive Summary

This is a **generalized n-player poker platform with AI agent support**, positioned as a training tool for researchers, engineers, and competitive players. The platform combines a high-performance Rust game engine with modern web infrastructure to enable real-time multiplayer play, agent training, and transparent decision analysis.

**Recommended approach:** Sequential phased development anchored by technical contracts. The game engine is the critical path—everything downstream depends on its correctness. Must complete Phase 1 with exhaustive testing before Phase 2 multiplayer work begins.

## Market Positioning

**Category:** Research + training platform, not entertainment poker room

**Similar platforms:**
- GTO Wizard (training tool for strategy analysis)
- PokerCopilot (hand analysis, HUD)
- PokerStars API (some institutional access)
- Custom platforms: PokerScript, EvenBet, others

**Differentiation:** 
- Live multiplayer with AI agents at same tables
- Transparent agent reasoning (show decision logic)
- Full hand reproducibility (agent training use case)
- Open architecture for academic research

## Table Stakes: What v1 Must Deliver

For the platform to feel complete and usable:

**Must ship:**
- n-player game engine (2-10 seats)
- Texas Hold'em with bulletproof all-in/side pot logic
- Real-time multiplayer synchronization (<500ms latency)
- Session persistence & player reconnection (30-second grace)
- Action validation (enforce poker rules)
- Structured hand history logging (replay-capable)
- Basic web UI (table view, action controls, timer)

**Cannot defer without breaking core value:**
- Deterministic game outcomes (agent training requires reproducibility)
- Correct pot distribution (all-in logic; fundamental to poker integrity)

## Tech Stack Convergence (2026)

**Three-tier production architecture:**

| Layer | Technology | Version | Rationale |
|-------|-----------|---------|-----------|
| **Web/API** | Python + FastAPI | 3.12 + 0.136.1 | Async, mature, WebSocket support, April 2026 release |
| **Game Engine** | Rust | 1.80+ | Performance, safety, existing poker-core reference |
| **Async Runtime** | Tokio | 1.51 LTS | Stable through March 2027, wide ecosystem |
| **Frontend** | React + TypeScript | 19 + 5.5 | Type safety prevents state sync bugs |
| **WebSocket** | websockets (Python) | 16.0 | RFC standard, well-tested, <50ms latency |
| **Persistence** | PostgreSQL + Redis | 16 + 7.2 | Durable logs + sub-millisecond session cache |
| **Validation** | Pydantic | v2.13.3 | Request/response contracts, April 2026 release |
| **ORM/Queries** | SQLAlchemy + asyncpg | 2.0 + 0.29 | Async DB access, type hints, connection pooling |
| **Observability** | OpenTelemetry + Prometheus | Latest | Logs, traces, metrics for debugging at scale |
| **Deployment** | Docker + Kubernetes | 1.30+ | Production standard, Agones for game server mgmt |

**Confidence:** HIGH. All components are mainstream, well-documented, production-proven at thousands of projects. No exotic dependencies.

**Cost:** ~$300-500/month single-server MVP (AWS ECS or DigitalOcean), scales to $2-5K/month at 100+ concurrent tables.

## Architecture Overview

**Topology:** Authoritative server (single source of truth) + stateless clients (display layers)

**Key components:**
1. **Game Engine (Rust)** — All game logic, validation, pot distribution. Single process, event-driven.
2. **Session Manager (FastAPI)** — Player join/leave, table creation, reconnection, token validation.
3. **WebSocket Layer** — Action serialization, message ordering, real-time broadcast.
4. **Agent Manager** — Game state → agent format, decision requests, timeout enforcement.
5. **Persistence** — PostgreSQL (durable hand logs), Redis (hot session cache).
6. **Tournament Backend** — Multi-table coordination, blind progression, table rebalancing.
7. **Frontend (React)** — Display-only (no game logic on client).

**Data flow:**
- Player action → WebSocket → Session Manager → Engine (validation) → state change → broadcast to all players
- Agent integration: Engine → DecisionSnapshot → Agent API → decision → Engine (as player action)
- Hand complete: Engine → async log → PostgreSQL (non-blocking)

**Deployment:**
- Single server (MVP): 100 concurrent tables, ~10K WebSocket connections
- 6-server cluster (scaled): 600 tables, sticky sessions via IP hash load balancing

## Feature Landscape

**v1 Table Stakes (non-negotiable):**
- Core game loop (seating, blinds, betting, showdown)
- All-in and side pot logic (complex but essential)
- n-player generalization (2-10 seats minimum)
- Real-time multiplayer synchronization
- Session persistence & reconnection
- Hand history logging

**v1-v2 Differentiators (sequence early):**
- AI agent integration API
- Transparent decision reasoning (show why agents act)
- Hand replay tool with odds calculation
- Training mode (show optimal actions alongside actual decisions)
- Tournament infrastructure (multi-table, blind progression)
- Leaderboards and statistics

**Anti-features (explicitly defer):**
- Real-money wagering (regulatory complexity; use virtual chips)
- Native mobile apps (v2+; web-responsive suffices)
- Spectator mode (v2+; enable replays instead)
- Real-time assistance during active play (cheating vector)

## Critical Pitfalls & Prevention

**14 documented pitfalls** discovered during research, mapped to prevention strategies:

### Critical (can cause rewrite or game corruption)

1. **Simultaneous all-in race conditions**
   - Prevention: Action FIFO queue + atomic side pot calculation (Phase 2)
   - Detection: Replay verification (every hand replayed must match)

2. **Out-of-order message delivery**
   - Prevention: Sequence numbers per player + TCP stream (Phase 2)
   - Detection: Sequence gap detection, message reordering

3. **Side pot calculation errors**
   - Prevention: Explicit pot-layer array + 100+ test cases covering stack combinations (Phase 1)
   - Detection: Exhaustive test matrix before release

4. **Client-server state divergence**
   - Prevention: Server as authoritative source + full state sync every 30s (Phase 2)
   - Detection: Periodic client-server comparison, divergence alerting

5. **Weak RNG (exploitable dealing)**
   - Prevention: `secrets` module + seed commitment protocol (Phase 1)
   - Detection: Entropy audit, bias testing (Phase 3)

### Moderate (can corrupt specific games or break fairness)

6. **Action order bugs** (position logic breaks with n-player)
7. **Variant-specific rule enforcement** (PLO vs NLH have different constraints)
8. **Agent latency cascade** (slow agent × 4 decisions × 9 players = game stall)
9. **Incomplete hand history** (missing amounts, board cards → replay impossible)
10. **Blind/button movement bugs** (especially with player removals)

### Minor (UX issues, rare occurrence)

11-14. Player disconnection timeout escalation, non-deterministic agent behavior, log data loss, UI state sync lag

**All 14 pitfalls have concrete prevention strategies tied to specific phases.**

## Phase-Specific Roadmap

### Phase 1: Game Engine Generalization (Weeks 1-4)

**Goal:** Generalized, bulletproof game engine supporting n-player (2-10)

**Work:**
- Extend Rust engine from HUNL to full n-player with position awareness
- Bulletproof all-in/side pot logic (explicit pot-layer model, not on-the-fly calculation)
- Cryptographic RNG using `secrets` module with optional commit-reveal
- Generalized action order (button, SB, BB, UTG positions independent of table size)
- Comprehensive test matrix: 100+ all-in scenarios (2-way, 3-way, multi-stack combinations)
- Code audit for determinism (reproducible hand outcomes)

**Gate:** Deterministic engine passing all pitfall tests (5 critical pitfalls)

### Phase 2: Multiplayer Infrastructure (Weeks 2-6, overlaps Phase 1)

**Goal:** Live multiplayer tables with reliable state synchronization

**Work:**
- WebSocket layer with action FIFO queue (prevents race conditions)
- Session manager (table creation, join, leave, reconnection, timeout escalation)
- Sequence numbers on all actions (detect out-of-order delivery)
- Timeout escalation: 5s (player notified) → 15-30s (force-fold) → permanent remove
- Hand logging schema (append-only JSON with integrity verification)
- Full state sync every 30s (detect client-server divergence)
- Replay verification algorithm (hand replay must match original)
- Basic browser UI (table layout, action controls, timer, pot display)

**Gate:** <100ms action latency, all race condition tests pass, 1000 hands replayed with 100% match

### Phase 3: Testing & Observability (Weeks 5-8, overlaps Phase 2)

**Goal:** Validate correctness under real-world conditions

**Work:**
- Chaos testing (packet loss, reordering, delay via Clumsy.io)
- Load testing (100+ concurrent tables, 5000+ hands, latency measurement)
- Hand replay fuzzing (random action sequences, verify determinism)
- RNG entropy audit (test for bias, weak randomness)
- Integration test suite (all 14 pitfalls with concrete test cases)
- Observability stack (Prometheus metrics, OpenTelemetry traces, structured logs)
- Performance profiling (identify bottlenecks before Phase 4)

**Gate:** No state divergence under chaos, determinism validated at scale, <500ms latency for 10 concurrent tables

### Phase 4: AI Agent Integration (Weeks 6-10, overlaps Phase 3)

**Goal:** Agents can train and play competitively in live multiplayer

**Work:**
- Decision snapshot export (game state in agent-consumable format)
- Agent API contract (HTTP endpoint for agent decisions)
- Hard timeout enforcement (3-5 seconds per decision, fold on timeout)
- Agent versioning (log version/commit with each decision for reproducibility)
- Deterministic RNG locking (seed per hand for agent training)
- Agent training pipeline (batch training on hand histories)
- Transparent reasoning export (decision context and alternative actions)
- Latency SLA definition and validation

**Gate:** Agents play deterministic hands, training converges on test agents, decisions logged

## Technical Contracts (Lock Before Next Phase)

These must stabilize before downstream work:

**Contract 1: Engine Output (Phase 1 → Phase 2)**
- Structures: `ActionRequest`, `GameState`, `DecisionSnapshot`, `HandSnapshot`
- Format: Immutable, serializable to JSON
- Impact: If these change, all downstream systems break

**Contract 2: WebSocket Protocol (Phase 2 → Phase 3)**
- Message types: `action_request`, `action`, `state_update`, `hand_complete`
- Sequence numbers on all actions
- Ordering semantics (exactly-once or at-least-once?)
- Impact: Browser UI depends on this; changes require rework

**Contract 3: Hand Logging Schema (Phase 2 → Phase 4)**
- JSON structure including actions, decisions, blinds, board progression
- Replay algorithm to verify final state
- Agent training fields (decision context, alternative actions)
- Impact: All prior hands incompatible if schema changes

**Contract 4: Agent API (Phase 4)**
- Request: `{hole_cards, board, pot, stacks, legal_actions, ...}`
- Response: `{action, amount, [confidence], [reasoning]}`
- Timeout behavior and fallback
- Impact: Agent implementations depend on this

## Deferred to v2

These are valuable but not table-stakes for v1:

- Real-money wagering (use virtual chips v1)
- Multi-region deployment (single region MVP)
- Poker variants beyond NLH (Omaha Phase 2+)
- Spectator mode (enable replays instead)
- Mobile native apps (web-responsive suffices)
- Advanced agent training (custom RL infrastructure)
- Tournament scheduling & brackets (simple single-elimination v1)

## Research Gaps & Empirical Work

**Must validate during phases (not known from research):**

| Phase | Topic | Method | Flag |
|-------|-------|--------|------|
| Phase 1 | All-in edge cases | Fuzz test with random stacks | YELLOW |
| Phase 2 | Timeout thresholds | Load test; iterate on feedback | YELLOW |
| Phase 2 | Latency SLA | Measure WebSocket overhead | YELLOW |
| Phase 2 | RNG commitment UX | Whiteboard design | YELLOW |
| Phase 3 | Replay determinism under chaos | Load test + packet loss injection | YELLOW |
| Phase 4 | Agent SLA | Define before Phase 4 kickoff | RED |
| Phase 4 | Hand schema for training | Collaborate with ML team | RED |

**RED = blocks critical decisions (research before phase). YELLOW = can validate during phase.**

## Confidence Assessment

| Area | Level | Evidence | Gaps |
|-------|-------|----------|------|
| **Tech Stack** | HIGH | All 2026 releases; production-proven | Real-money integration deferred |
| **Game Logic** | HIGH | Poker rules well-documented; n-player patterns known | Edge cases need Phase 1 testing |
| **Multiplayer Architecture** | HIGH | WebSocket + sticky sessions standard in industry | Latency targets empirical Phase 2 |
| **Pitfall Prevention** | MEDIUM-HIGH | Strategies documented; test approaches clear | Race conditions only visible at scale |
| **Agent Integration** | MEDIUM | Ray RLlib standard for RL; Gymnasium stable | Poker-specific RL is active research Phase 4 |
| **Deployment** | MEDIUM | Kubernetes proven for games; single-server MVP cost-effective | Multi-region, scalability Phase 2+ |

**Overall:** HIGH confidence in technical feasibility. Main unknowns are empirical (load testing, agent SLAs, RNG validation).

## Key Takeaways for Roadmapper

1. **Game engine is critical path.** Phases 2-4 cannot start until Phase 1 API is locked and tested.

2. **All-in/side pot logic is the hardest part.** Needs exhaustive testing and code review in Phase 1.

3. **Phase 2 parallelization is safe** once Phase 1 is locked. Frontend, database, and agent teams can work independently.

4. **Pitfalls are phase-specific.** Each phase has concrete testing goals tied to preventing documented pitfalls.

5. **Four technical contracts** must lock before moving downstream. Changes after Phase 1 are expensive.

6. **Stack is conventional.** No exotic dependencies; team should focus on correctness, not learning new frameworks.

---

**Research Files:** STACK.md, FEATURES.md, ARCHITECTURE.md, PITFALLS.md  
**Next Step:** Requirements definition → Roadmap → Phase 1 execution
