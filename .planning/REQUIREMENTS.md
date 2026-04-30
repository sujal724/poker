# Requirements: Generalized n-Player Poker Training Platform

**Defined:** 2026-04-30  
**Core Value:** Players (human and AI) can learn and compete in real-time multiplayer poker with transparent decision reasoning.

## v1 Requirements

### Game Engine

- [ ] **ENGINE-01**: Game supports 2-10 player tables with independent positions (button, small blind, big blind, UTG, etc.)
- [ ] **ENGINE-02**: All-in logic correctly calculates side pots for multi-way all-ins with varying stack sizes (test 100+ stack combinations)
- [ ] **ENGINE-03**: Pot distribution is correct after hand completion, accounting for tied hands and split pots
- [ ] **ENGINE-04**: Random card dealing uses cryptographic randomness (`secrets` module) and is not exploitable via seed prediction
- [ ] **ENGINE-05**: Hand ranking is deterministic for Texas Hold'em (5-card best hand evaluation)
- [ ] **ENGINE-06**: Action order respects table position and betting round (preflop, flop, turn, river)
- [ ] **ENGINE-07**: Game state is fully deterministic — same hand with same seed produces identical outcome every time
- [ ] **ENGINE-08**: Action validation prevents illegal moves (bet > stack, act out of turn, duplicate actions)

### Multiplayer Infrastructure

- [ ] **MULTI-01**: Multiple tables can run concurrently on one server without state interference (isolated table instances)
- [ ] **MULTI-02**: WebSocket connection delivers action requests and state updates with <500ms latency
- [ ] **MULTI-03**: All player actions arrive at server in order (no out-of-order processing via sequence numbers)
- [ ] **MULTI-04**: Player can join a table at an empty seat and receive current game state
- [ ] **MULTI-05**: Player can leave table mid-game; remaining players continue (seat marked empty)
- [ ] **MULTI-06**: Player disconnection is handled with grace period (5s notification → 15-30s auto-fold → permanent remove)
- [ ] **MULTI-07**: Reconnecting player with valid session token receives current game state and can rejoin hand-in-progress
- [ ] **MULTI-08**: Server state is authoritative; all game logic enforced server-side (no client-side game decisions)
- [ ] **MULTI-09**: Server broadcasts full game state every 30 seconds (detect client-server divergence)
- [ ] **MULTI-10**: All players at a table receive identical game state updates in same order (total message ordering)

### Session Management

- [ ] **SESSION-01**: User can log in with email/password and receive authenticated session token
- [ ] **SESSION-02**: Session token persists across browser refresh and remains valid for 24 hours
- [ ] **SESSION-03**: User can create a table with configurable name, stake level (virtual chips), and player count (2-10)
- [ ] **SESSION-04**: User can join a table by table ID and auto-assign next empty seat or choose specific seat
- [ ] **SESSION-05**: User can leave table at any time (between hands) and return to lobby
- [ ] **SESSION-06**: Table persists until last player leaves or host closes it
- [ ] **SESSION-07**: Player identity is tracked throughout session (username visible to all players)
- [ ] **SESSION-08**: Stack sizes are updated in real-time as chips win/lose pots

### Game Features & Rules

- [ ] **GAME-01**: Table automatically manages blind collection (small blind, big blind, before each hand)
- [ ] **GAME-02**: Button advances clockwise each hand; blinds follow button
- [ ] **GAME-03**: Cards are dealt (2 hole cards per player) and each player can see only their own hole cards
- [ ] **GAME-04**: Betting order respects action clock (current action player highlighted; others see timer)
- [ ] **GAME-05**: Player action options (fold, check, call, raise) are valid for current position and situation
- [ ] **GAME-06**: Action amounts (bet/raise) are within legal range (min bet, max raise, all-in option always available)
- [ ] **GAME-07**: Showdown reveals hole cards and determines winner by best poker hand
- [ ] **GAME-08**: Tied hands split pot equally (no side pots to losers)
- [ ] **GAME-09**: Muck (fold) hands are not revealed (privacy)
- [ ] **GAME-10**: Hand completes and new hand begins automatically (or lobby if players left)

### Hand Persistence & Replay

- [ ] **PERSIST-01**: Every completed hand is logged to database with full action history (action log is append-only)
- [ ] **PERSIST-02**: Hand log includes all state context: hole cards, board cards, stacks before/after, action amounts, decision player
- [ ] **PERSIST-03**: Hand log is retrievable by game ID and can be replayed step-by-step
- [ ] **PERSIST-04**: Hand replay produces identical game outcome (state at each decision point matches original)
- [ ] **PERSIST-05**: Hand history is queryable by player, table, date range
- [ ] **PERSIST-06**: In-progress hands are cached (Redis) for low-latency broadcasts; don't block on DB writes

### User Interface (Web)

- [ ] **UI-01**: Table view displays all players, their positions, stacks, and hole cards (own only for current player)
- [ ] **UI-02**: Board cards (community cards) are visible to all players
- [ ] **UI-03**: Pot size and bet amounts are displayed clearly
- [ ] **UI-04**: Current action player is highlighted and timer shows remaining seconds
- [ ] **UI-05**: Action controls (fold, check, call, raise) are clickable buttons; raise amount is adjustable
- [ ] **UI-06**: Player can confirm action before sending (prevent misclicks)
- [ ] **UI-07**: Lobby shows available tables and allows creating new table
- [ ] **UI-08**: Chat or action log displays recent decisions (e.g., "Player3 bet $50")
- [ ] **UI-09**: Game state refreshes in real-time via WebSocket (no polling)
- [ ] **UI-10**: Mobile-responsive layout works on tablet and desktop (no native mobile app)

### Agent Integration

- [ ] **AGENT-01**: Game engine exports decision snapshots (game state, legal actions, current player) after each action request
- [ ] **AGENT-02**: Agent API endpoint accepts decision snapshot and returns selected action + amount
- [ ] **AGENT-03**: Agent decisions are processed identically to human player decisions (same validation, same time)
- [ ] **AGENT-04**: Agent timeout is enforced (3-5 second max per decision; fold on timeout)
- [ ] **AGENT-05**: Agent version/commit is logged with each decision (reproducibility)
- [ ] **AGENT-06**: Agents can join tables at empty seats and play alongside human players
- [ ] **AGENT-07**: Hand history includes which decisions were agent vs human (logged metadata)
- [ ] **AGENT-08**: Deterministic RNG (seed per hand) allows agent training on hand histories

### Observability

- [ ] **OBS-01**: Server logs all game state transitions (who acted, what action, resulting state)
- [ ] **OBS-02**: WebSocket message latency is measured (p50, p95, p99 percentiles)
- [ ] **OBS-03**: Database write latency is measured (hand history inserts)
- [ ] **OBS-04**: Concurrent table count and player count are tracked
- [ ] **OBS-05**: Hand completion rate (hands/hour) is measured
- [ ] **OBS-06**: Agent decision latency is tracked separately from human actions
- [ ] **OBS-07**: Errors and disconnections are logged with full context (player, table, action)

### Testing

- [ ] **TEST-01**: All-in side pot calculation passes 100+ test cases (2-way, 3-way, multi-stack scenarios)
- [ ] **TEST-02**: Hand ranking is correct for all 2,598,960 possible 5-card hands (or use verified library)
- [ ] **TEST-03**: Determinism test: replaying 1000 hands produces identical outcomes
- [ ] **TEST-04**: Concurrency test: 100+ concurrent tables with overlapping actions show no state divergence
- [ ] **TEST-05**: Disconnection scenarios (5 types: mid-action, between hands, reconnect, timeout, permanent) are handled correctly
- [ ] **TEST-06**: Hand history replay test: 500 replayed hands match original outcomes
- [ ] **TEST-07**: RNG bias test: 10,000 dealt hands show no statistical bias (entropy audit)
- [ ] **TEST-08**: WebSocket latency under load: <100ms p95 at 100 concurrent tables, <500ms p99

---

## v2 Requirements

### Tournament Infrastructure

- **TOURN-01**: Admin can create tournament with buy-in, blind schedule, player count (single-elimination or round-robin)
- **TOURN-02**: Blind levels advance automatically or on button (configurable)
- **TOURN-03**: Tables rebalance when players are eliminated (chip leader avoids favorites)
- **TOURN-04**: Payouts are distributed to top 3 finishers (configurable by tournament type)
- **TOURN-05**: Leaderboard shows standings in real-time

### Poker Variants

- **VARIANT-01**: Omaha Hi (4 hole cards, exactly 2 + 3 community for hand)
- **VARIANT-02**: Short Deck (removed cards 2-5; hand rankings adjusted)
- **VARIANT-03**: Stud (up cards and hole cards visible to table)
- **VARIANT-04**: Mixed games (rotate variants per hand)

### Analytics & Learning

- **ANALYTICS-01**: Hand replay tool shows historical decisions with odds/EV at each decision point
- **ANALYTICS-02**: Training mode displays optimal action alongside actual decision (for learning)
- **ANALYTICS-03**: Player statistics (win rate, hand frequency, positional win %, opponent analysis)
- **ANALYTICS-04**: GTO solver integration shows how close decisions were to game theory optimal

### Advanced Features

- **ADV-01**: Agent training pipeline (batch training on hand histories, convergence validation)
- **ADV-02**: Agent versioning and rollback (test new agent vs old agent)
- **ADV-03**: Private table creation (invite-only, access control)
- **ADV-04**: Spectator mode (watch live tables, see all hole cards in real-time)
- **ADV-05**: Real-time HUD (opponent statistics, hand frequency charts during play)
- **ADV-06**: Mobile native apps (iOS, Android)

---

## Out of Scope

| Feature | Reason |
|---------|--------|
| Real-money wagering | Regulatory complexity; virtual chips sufficient for v1 |
| Payment processing / PCI compliance | Deferred to v2+ if monetary play becomes table-stakes |
| Real-time assistance during play (RTA tools) | Cheating vector; explicitly banned for fairness |
| Private messaging / social features | Outside core value; players can coordinate off-platform |
| Video/audio chat | Adds infrastructure complexity unrelated to game mechanics |
| Matchmaking / ranking system | v1 is open-play; competitive ranking in v2 |
| Anti-cheat monitoring (ML-based) | Simple server-side validation sufficient for v1 |
| Multi-region deployment | Single region MVP; horizontal scaling in Phase 2+ |
| Poker variants beyond NLH in v1 | Focus on core game; variants in v2 |
| Account recovery via SMS | Email recovery sufficient; SMS added in v2 |

---

## Traceability

Which phases cover which requirements. Created during roadmap phase mapping.

### Phase 1: Game Engine Generalization

**Requirements (11 total):**

| Requirement | Category | Status |
|-------------|----------|--------|
| ENGINE-01 | Game Engine | Pending |
| ENGINE-02 | Game Engine | Pending |
| ENGINE-03 | Game Engine | Pending |
| ENGINE-04 | Game Engine | Pending |
| ENGINE-05 | Game Engine | Pending |
| ENGINE-06 | Game Engine | Pending |
| ENGINE-07 | Game Engine | Pending |
| ENGINE-08 | Game Engine | Pending |
| TEST-01 | Testing | Pending |
| TEST-02 | Testing | Pending |
| TEST-07 | Testing | Pending |

### Phase 2: Multiplayer Infrastructure

**Requirements (44 total):**

| Requirement | Category | Status |
|-------------|----------|--------|
| MULTI-01 to MULTI-10 | Multiplayer | Pending |
| SESSION-01 to SESSION-08 | Sessions | Pending |
| GAME-01 to GAME-10 | Game Features | Pending |
| PERSIST-01 to PERSIST-06 | Persistence | Pending |
| UI-01 to UI-10 | UI | Pending |

### Phase 3: Testing & Observability

**Requirements (13 total):**

| Requirement | Category | Status |
|-------------|----------|--------|
| OBS-01 to OBS-07 | Observability | Pending |
| TEST-03 to TEST-08 | Testing | Pending |

### Phase 4: AI Agent Integration

**Requirements (8 total):**

| Requirement | Category | Status |
|-------------|----------|--------|
| AGENT-01 to AGENT-08 | Agent Integration | Pending |

---

## Coverage Summary

| Phase | Requirements | Count | Status |
|-------|--------------|-------|--------|
| Phase 1 | ENGINE-01 through ENGINE-08, TEST-01, TEST-02, TEST-07 | 11 | Pending |
| Phase 2 | MULTI-01 through MULTI-10, SESSION-01 through SESSION-08, GAME-01 through GAME-10, PERSIST-01 through PERSIST-06, UI-01 through UI-10 | 44 | Pending |
| Phase 3 | OBS-01 through OBS-07, TEST-03 through TEST-08 | 13 | Pending |
| Phase 4 | AGENT-01 through AGENT-08 | 8 | Pending |
| **Total v1** | — | **64** | — |
| **Mapped** | — | **64** | **✓** |
| **Unmapped** | — | **0** | **✓** |

---

**Requirements defined:** 2026-04-30  
**Traceability updated:** 2026-04-30 after roadmap creation  
**Model:** 4-phase sequential with overlapping execution
