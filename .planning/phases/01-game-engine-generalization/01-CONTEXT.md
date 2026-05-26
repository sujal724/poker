# Phase 1: Game Engine Generalization - Context

**Gathered:** 2026-05-01
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 1 delivers a **generalized 2-10 player Texas Hold'em game engine in Rust** as a library crate. The engine must be:

- Bulletproof for all-in side pot logic (highest-risk area per PITFALLS.md)
- Bit-for-bit deterministic (replays produce identical outcomes from same seed)
- Cryptographically fair (CSPRNG dealing with server-side commit-reveal)
- Pluggable for future variants (NLH only ships in Phase 1, but trait seams in place)
- Runtime-agnostic (works under tokio servers, rayon batch jobs, PyO3 sync bindings)

**Out of phase:** Multiplayer infrastructure (Phase 2), WebSocket layer (Phase 2), persistence (Phase 2), agent API (Phase 4), tournaments (v2), poker variants beyond NLH (v2).

</domain>

<decisions>
## Implementation Decisions

### State Model (D-01)
**Hybrid mutable + append-only event log** — Single `apply(&mut Table, &Event) -> Result<(), EngineError>` function is the only state mutation pathway. Events are the canonical wire format (WebSocket broadcasts in Phase 2, agent training trace in Phase 4) and replay format (`Table::replay(events: &[Event]) -> Table`). Internal struct fields are `pub(crate)`; public API exposes only `apply`/`replay`/read-only accessors. Existing `events: Vec<ReplayEvent>` field in poker-engine reference code already points this direction — formalize into architectural contract.

### Side Pot Algorithm (D-02)
**On-demand calculation from per-player contribution log** — Pure function `compute_pots(contributions: &[(PlayerId, u64, Status)]) -> Vec<Pot>` runs at showdown. Single source of truth (the contribution ledger). Folded contributions, uncalled-bet returns, exact-match all-ins fall out of the same "peel the minimum non-zero contribution" loop. Trivially property-testable against PokerEval canonical for TEST-01's 100+ scenarios. Future variants (PLO, short-deck) leave pot logic untouched.

### Variant Architecture (D-03)
**Pluggable variant trait from day 1; NLH-only implementation** — Define `GameVariant` trait with seams for hole-card count, board structure, hand evaluator binding, betting structure (no-limit/pot-limit/fixed), action space. Phase 1 ships only `NoLimitHoldem` impl. Future PLO/short-deck additions become additive (new impls), not invasive (refactoring core types). Reference codebase's existing `GameVariant` trait shape can be borrowed and pressure-tested.

### Hand Evaluator (D-04)
**rs-poker crate only** (3.0.0-beta.30, Apache-2.0) — ~20ns 5-card / <25ns 7-card; CardBitSet + PDEP optimization; satisfies TEST-02 since rs-poker is the verified library. No custom test verifier (departed from advisor's hybrid recommendation in favor of trusting the upstream crate). If beta API churn becomes an issue, revisit.

### RNG / Determinism (D-05)
**Server-side commit-reveal protocol** (production-standard for online poker; PokerStars / GGPoker pattern):
- Server generates 32-byte seed from `getrandom` (CSPRNG-grade) at hand start
- Server commits SHA-256(seed) and publishes hash via `HandStarted` event before dealing
- Server uses `ChaCha20Rng::from_seed(seed)` for all hand stochasticity (shuffle, tiebreaks)
- Server reveals seed at hand completion via `HandCompleted` event
- Clients can verify hash matches revealed seed → server cannot have manipulated outcome
- Use `rand_chacha = 0.9`, `rand_core = 0.9`, `getrandom = 0.3`
- Wrap RNG access in `RngSource` trait so future commit-reveal upgrades (multi-party, mental poker) are non-breaking
- Enforce single-RNG-source via clippy `disallowed-methods` (engine code must NEVER call `thread_rng()` or `rand::rng()`)

### Position Abstraction (D-06)
**Pure seat-index relative to button** (rs-poker pattern) — Canonical state is `dealer_idx: usize` plus `Vec<Seat>`. Action order computed via modular arithmetic: `(dealer_idx + offset) % n`. Heads-up handled with single `if n == 2` branch (BTN posts SB and acts first preflop). No first-class Position enum stored in state; if downstream consumers (UI, solver, range tables) need named positions, expose helper `position_of(seat: usize, button: usize, n: usize) -> Option<NamedPosition>` as a derived view.

### Action Validation (D-07)
**Separate Validator with composable Rule trait** — `Validator` runs before mutation: `validate(action: Action, state: &Table) -> Result<ValidatedAction, ValidationError>`. `apply()` consumes `ValidatedAction` and trusts it (pure mutator). Rules are trait objects: `trait Rule { fn check(action: &Action, state: &Table) -> Result<(), ValidationError>; }`. Variants compose different rule sets at table construction. Structured `ValidationError` per rule for client/agent feedback. Failed validation returns fast; never enters the apply path.

### Workspace Structure (D-08)
**2-crate workspace** — `poker-engine` (rlib, all engine logic in modules: `state/`, `variants/`, `eval/`, `validation/`, `events/`, `rng/`) + `poker-py` (cdylib + rlib for testing, PyO3 bindings consume engine via path dep). Matches PyO3 canonical pattern; avoids cdylib-in-workspace test/linker issues. Use `[workspace.dependencies]` to centralize versions (rs-poker, rand_chacha, serde, thiserror). Future extraction to 3-4 crates remains an option once boundaries are concrete (NOT speculative).

### Testing Strategy (D-09)
**Layered: proptest + insta + exhaustive + criterion**:
- **proptest** (workhorse): Algebraic invariants — pot conservation (sum of pots == sum of contributions), replay invariance (apply(events) == state for any prefix), action ordering correctness across n players, side pot correctness with random stack distributions
- **insta** (regression): Golden hand replays. TEST-01's 100+ all-in scenarios as `.snap` files, reviewed via cargo-insta. Event log serialized as snapshot payload.
- **exhaustive enumeration**: One-shot gate for TEST-02 — rank all 2,598,960 5-card hands using rs-poker; assert ranking determinism. Behind `cfg(slow_tests)` or `--ignored`.
- **criterion**: TEST-07 entropy/bias work — 10K dealt hands with confidence intervals; benchmarks for hot-path performance budgets.

### Error Model (D-10)
**Per-module thiserror enums + crate-level facade** — Each module owns its error type:
- `validation::ValidationError` (derive `Serialize`, surfaces structured to UI/agent)
- `engine::EngineError` (programmer-error class, non-serializable)
- `rng::RngError`, `events::EventError`, `eval::EvalError`, etc.
- Crate facade `poker_engine::Error` enum composes via `#[from]` from module errors
- PyO3 binding crate defines `PokerValidationError`, `PokerEngineError` Python exceptions via `create_exception!`
- `From<ValidationError> for PyErr` and `From<EngineError> for PyErr` impls in `poker-py`
- thiserror = "2.0" (current stable)

### Serialization (D-11)
**Dual: JSON for storage/debug + MessagePack for WebSocket hot path**:
- Single `#[derive(Serialize, Deserialize)]` on every Event/Snapshot type drives both codecs
- `serde_json = "1.0"` for Postgres JSONB hand history (queryable replay/debug)
- `rmp-serde = "1.3.1"` for WebSocket wire format (~30-50% of JSON size)
- Schema evolution via `#[serde(default)]` and `#[serde(rename = "...", alias = "...")]`
- Phase 1 implements both codecs; Phase 2 chooses per consumer

### Concurrency (D-12)
**Runtime-agnostic synchronous engine; `Table: Send`; no async, no internal locks** — Engine library has zero runtime dependencies. `apply(&mut self, action)` is fast, deterministic, CPU-bound — exactly the workload rayon serves. Phase 2 layers Alice Ryhl's tokio actor pattern on top (one task owns one Table, mailbox is `tokio::sync::mpsc`). Phase 4 calls `Table::apply` directly inside `rayon::par_iter().for_each()`. Engine never knows tokio exists. Avoids the worst Phase 2/Phase 4 conflict (server wants long-lived async tasks; trainer wants thousands of short parallel rollouts).

### Claude's Discretion
- Exact module organization within `poker-engine` (state/, variants/, eval/, validation/, events/, rng/) — planner finalizes
- Specific `Event` enum variants and field names — derive from action types and state transitions
- Internal data structures for `Table` (Vec vs SmallVec for players, etc.) — performance-driven
- Logging/tracing strategy (tracing crate vs log) — planner picks based on observability requirements
- proptest strategy depths and case counts — calibrate during implementation

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project & Phase Specs
- `.planning/PROJECT.md` — Project vision, core value, scope
- `.planning/REQUIREMENTS.md` §Game Engine, §Testing — REQ-IDs ENGINE-01 through ENGINE-08, TEST-01, TEST-02, TEST-07
- `.planning/ROADMAP.md` §"Phase 1: Game Engine Generalization" — Phase goal, success criteria, dependencies

### Research
- `.planning/research/SUMMARY.md` — Tech stack convergence, phase implications
- `.planning/research/STACK.md` — Specific Rust crate versions and rationale
- `.planning/research/ARCHITECTURE.md` — Component boundaries, engine API surface
- `.planning/research/PITFALLS.md` §1-5 (critical pitfalls) — Concurrency, side pots, RNG, action order, state divergence with prevention strategies

### Existing Code (Reference Material — Not to Carry Forward Wholesale)
- `.planning/codebase/STRUCTURE.md` — Existing 8-crate workspace (we keep 2-crate split instead)
- `.planning/codebase/ARCHITECTURE.md` — Existing engine patterns (state machine, action abstraction, decision snapshots)
- `rust/crates/poker-core/src/lib.rs` — Existing types (Street, PlayerStatus, ActionChoice, BettingLimit, PlayerState, TableConfig) — borrow type shapes; rebuild module organization
- `rust/crates/poker-api/src/lib.rs` — Existing `ReplayEvent`, `DecisionSnapshot`, `HandSnapshot` — borrow shape for event-log pattern
- `rust/crates/poker-engine/src/lib.rs` — Existing 359-line `Table` struct with parallel `events: Vec<ReplayEvent>` field — already partway toward hybrid model
- `rust/crates/poker-variants/src/lib.rs` — Existing `GameVariant` trait + `HeadsUpNoLimitTexasHoldem` impl — borrow trait shape

### External References (Production Patterns)
- rs-poker (3.0.0-beta.30): https://github.com/elliottneilclark/rs-poker — primary hand evaluation crate
- rs-poker arena game_state: https://github.com/elliottneilclark/rs-poker/blob/master/src/arena/game_state.rs — seat-index pattern reference
- Alice Ryhl, "Actors with Tokio": https://ryhl.io/blog/actors-with-tokio/ — Phase 2 will layer this on top of sync engine
- PyO3 single-library-crate pattern: https://github.com/PyO3/pyo3/discussions/2271 — guides 2-crate workspace structure
- proptest book: https://altsysrq.github.io/proptest-book/ — property-based testing reference
- thiserror: https://docs.rs/thiserror — error model reference

### No External ADRs Yet
Project has no formal ADRs at this stage; the decisions in this CONTEXT.md serve that role for Phase 1.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Type Shapes (Borrow, Don't Carry)
- `Street` enum (Preflop/Flop/Turn/River) — copy shape into new `state/` module
- `PlayerStatus` (Active/Folded/AllIn) — copy shape; expand if needed for SittingOut
- `ActionChoice` enum (Fold/Check/Call/Bet/Raise/AllIn) — copy shape with amount fields
- `BettingLimit` enum (NoLimit/PotLimit/FixedLimit) — copy; will be a Variant trait input
- `TableConfig` struct — copy stake parameters (small_blind, big_blind, max_buy_in)
- `DecisionSnapshot` and `HandSnapshot` (poker-api) — borrow as starting point for `Event` and snapshot types

### Established Patterns (To Formalize)
- Parallel mutable + event log already exists (`Table` + `events: Vec<ReplayEvent>`) — formalize via single `apply()` function
- `GameVariant` trait already exists — borrow shape; expand seams for hole-card count, board structure, hand evaluator binding
- `start_hand`, `apply_action`, `public_state`, `export_decision_snapshot` methods on Table — borrow API surface; route mutations through `apply(event)` instead

### Integration Points (For Phase 2 Onward)
- PyO3 binding crate `poker-py` will be the only async-aware boundary
- WebSocket layer (Phase 2) will own actor tasks; engine has no async knowledge
- PostgreSQL persistence (Phase 2) consumes Event log via JSON serialization
- Agent training (Phase 4) consumes Event log + DecisionSnapshot via Python bindings

### What NOT to Carry Forward
- 8-crate workspace structure → consolidate to 2 crates (poker-engine + poker-py)
- HUNL-specific assumptions in engine (n=2 hardcoded, BTN=SB heads-up only) → generalize to n-player
- `paper_default` action abstraction (HUNL-specific preflop ranges) → out of Phase 1 scope (CFR/abstractions are Phase 4 concerns)
- Existing CFR crate (poker-cfr) → Phase 4 concern; not Phase 1
- Embedded HTML frontend in `python/src/interpretable_poker/web/app.py` → reference only; rebuilt in React in Phase 2

</code_context>

<specifics>
## Specific Ideas

- **"Standard in production" RNG approach** — User confirmed they want the production-standard pattern (server-side commit-reveal with hash publication and reveal-on-completion). This is the PokerStars/GGPoker model, not academic Mental Poker.
- **"Whatever is best for production" workspace** — User confirmed deference to canonical PyO3 pattern (2-crate split).
- **Trust rs-poker upstream** — User chose to skip the custom test verifier (departed from advisor recommendation). Document this as a known trust assumption; if rs-poker ships a regression in handed evaluation, our test suite must catch it via differential property tests against pokereval-rs as a backup oracle.
- **Type-state was reconsidered** — User initially picked type-state pattern; after surfacing the conflict with hybrid event-log + pluggable variants, switched to composable Validator. Documented as a decision trail.

</specifics>

<deferred>
## Deferred Ideas

- **Multi-party Mental Poker (Barnett-Smart) commit-reveal** — Considered but deferred. Server-side commit-reveal is sufficient for production. Multi-party would be a future trustless-poker initiative; trait seam (`RngSource`) keeps the upgrade path open.
- **Custom 5-card hand evaluator as test oracle** — Considered but skipped per user choice. Reconsider if rs-poker shows correctness regressions.
- **Type-state pattern for street/turn transitions** — Considered. Conflicts with event-log replay and runtime variant pluggability. Reconsider only if compile-time safety becomes a recurring source of bugs.
- **CFR / poker-cfr crate** — Phase 4 concern.
- **Action abstractions (paper_default, etc.)** — Phase 4 concern (agent training).
- **PLO, short-deck, mixed games** — v2 (variants), but trait seams ready in Phase 1.
- **Tournament logic, blind progression** — v2.
- **Hand history persistence (PostgreSQL schema)** — Phase 2.
- **WebSocket protocol design, sequence numbers, timeouts** — Phase 2.
- **Agent API contract** — Phase 4 (some shape captured in DecisionSnapshot Event).

</deferred>

---

*Phase: 01-game-engine-generalization*
*Context gathered: 2026-05-01*
