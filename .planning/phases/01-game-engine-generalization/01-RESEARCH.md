# Phase 1: Game Engine Generalization - Research

**Researched:** 2026-04-30
**Domain:** Generalized n-player Texas Hold'em engine in Rust (deterministic, runtime-agnostic, library crate)
**Confidence:** HIGH for stack/architecture/algorithms; MEDIUM for rs-poker arena seam re-use (we deliberately do NOT adopt rs-poker's f32-stack runtime model — see §11/§7).

---

<user_constraints>
## User Constraints (from CONTEXT.md)

These are LOCKED. The plan MUST honor them. No alternatives are to be researched or proposed.

### Locked Decisions

- **D-01 State Model:** Hybrid mutable + append-only event log via single `apply(&mut Table, &Event) -> Result<(), EngineError>`. Internal fields are `pub(crate)`. Public API exposes only `apply`/`replay`/read-only accessors.
- **D-02 Side Pot:** On-demand calculation from per-player contribution log; pure function `compute_pots(contributions) -> Vec<Pot>` runs at showdown. Single source of truth = the contribution ledger.
- **D-03 Variants:** Pluggable `GameVariant` trait from day 1; NLH-only impl in Phase 1.
- **D-04 Hand Evaluator:** rs-poker crate only (no custom verifier). NOTE: CONTEXT.md says `3.0.0-beta.30`; current stable is **4.1.0** (see §11 — recommend upgrading; user-facing semantics unchanged).
- **D-05 RNG:** Server-side commit-reveal (SHA-256(seed) in `HandStarted`, seed revealed in `HandCompleted`). `rand_chacha`, `rand_core`, `getrandom`. `RngSource` trait wraps RNG. Clippy `disallowed-methods` enforces no `thread_rng()`/`rand::rng()` in engine code.
- **D-06 Position:** Pure seat-index. `dealer_idx: usize` + `Vec<Seat>` + modular arithmetic. Single `if n == 2` branch for heads-up.
- **D-07 Validation:** Composable `Validator` + `Rule` trait. `validate(action, &Table) -> Result<ValidatedAction, ValidationError>` runs before `apply()`. `apply()` consumes `ValidatedAction` and trusts it.
- **D-08 Workspace:** 2-crate workspace — `poker-engine` (rlib) + `poker-py` (cdylib + rlib). Modules: `state/`, `variants/`, `eval/`, `validation/`, `events/`, `rng/`. Use `[workspace.dependencies]`.
- **D-09 Testing:** proptest + insta + exhaustive enumeration + criterion.
- **D-10 Errors:** Per-module thiserror enums + crate-level facade. `validation::ValidationError` derives `Serialize`. `engine::EngineError` is programmer-error class. PyO3 binding crate maps to Python exceptions via `create_exception!`. thiserror = 2.0.
- **D-11 Serde:** `serde_json` + `rmp-serde` dual codecs. Single `#[derive(Serialize, Deserialize)]` drives both. `#[serde(default)]` and `#[serde(rename, alias)]` for schema evolution.
- **D-12 Concurrency:** Runtime-agnostic synchronous engine. `Table: Send`. No async, no internal locks. No tokio/rayon dependency in engine.

### Claude's Discretion

- Exact module boundaries within `poker-engine` (final responsibility split for the 6 candidate modules).
- Specific `Event` enum variants and field names (derived from action types and state transitions).
- Internal data structures for `Table` (Vec vs SmallVec for players, etc.).
- Logging/tracing strategy (tracing crate vs log).
- proptest strategy depths and case counts (calibrate during implementation).

### Deferred Ideas (OUT OF SCOPE — DO NOT PLAN)

- Multi-party Mental Poker (Barnett-Smart) commit-reveal.
- Custom 5-card hand evaluator as test oracle (revisit only if rs-poker regresses).
- Type-state pattern for street/turn transitions.
- CFR / poker-cfr crate.
- Action abstractions (paper_default, etc.).
- PLO, short-deck, mixed games (trait seams ready, but implementations are v2).
- Tournament logic, blind progression.
- Hand history persistence (PostgreSQL schema) → Phase 2.
- WebSocket protocol design, sequence numbers, timeouts → Phase 2.
- Agent API contract → Phase 4.

</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| **ENGINE-01** | 2-10 player tables with independent positions (button, SB, BB, UTG, etc.) | §1 (state module: `Vec<Seat>` + `dealer_idx`); §3 (`GameVariant::min_players/max_players`); §4 (TurnOrderRule); §5 (n-way side pots); rs-poker arena pattern |
| **ENGINE-02** | All-in side pots correct for multi-way all-ins | §5 (peel-the-min algorithm + pseudocode); §1 (events module owns ContributionLog); §8 (proptest pot conservation); §12 (TEST-01 mapping) |
| **ENGINE-03** | Pot distribution correct for tied/split hands | §5 (winners list per pot, even chip-split + remainder rule); §3 (`GameVariant::settle_pot`); §7 (rs-poker `Rank` Ord impl resolves ties) |
| **ENGINE-04** | Cryptographic randomness; not exploitable via seed prediction | §6 (commit-reveal protocol mechanics); §1 (rng module owns RngSource trait); CONTEXT D-05 |
| **ENGINE-05** | Hand ranking deterministic for 5-card best | §7 (rs-poker `Rankable::rank()` for 7-card best-of-5); §11 (pinned version); §12 (TEST-02 exhaustive enumeration) |
| **ENGINE-06** | Action order respects position and street | §1 (state module `next_actor()`); §4 (TurnOrderRule); §8 (proptest action-ordering invariant); rs-poker `advance_action()` reference |
| **ENGINE-07** | Game state fully deterministic — same seed → identical outcome | §2 (event log replay); §6 (committed seed in HandStarted); §8 (replay invariance proptest); §12 (TEST-07 budget) |
| **ENGINE-08** | Action validation prevents illegal moves | §4 (Rule trait + 8 concrete rules); §1 (validation module); §10 (ValidationError serialization for client/agent feedback) |
| **TEST-01** | 100+ all-in side pot test cases | §5 (canonical scenarios); §9 (insta `.snap` curation); §12 (validation map) |
| **TEST-02** | Hand ranking correct for all 2,598,960 5-card hands | §7 (rs-poker `Rankable`); §12 (exhaustive enumeration behind `#[ignore]`) |
| **TEST-07** | RNG bias / 10K-hand entropy audit | §6 (CSPRNG provenance); §9 (criterion benchmark); §12 (TEST-07 statistical assertions) |

</phase_requirements>

---

## Project Constraints (from CLAUDE.md)

- **GSD workflow enforcement:** All file edits go through GSD commands. The plan must be authored as Phase 1 plans, not ad-hoc edits.
- **Rust toolchain:** rustc 1.94.0 (already pinned). Edition **2021** (do NOT migrate to 2024 in this phase — out of scope).
- **No formatter/linter currently configured.** Phase 1 should ADD a `clippy.toml` with `disallowed-methods` (D-05 enforcement) and a `rustfmt.toml` (4-space, default style); add via cargo workspace.
- **Naming:** snake_case fns, PascalCase types, kebab-case crate names (poker-engine, poker-py).
- **Existing patterns to preserve:** `EngineResult<T>` style is fine but should be replaced with proper thiserror enums per D-10. Visibility via `pub(crate)` for internals.
- **Rebuild philosophy:** "Use existing engine concepts; rebuild systems for generalization." We do NOT carry the existing 8-crate workspace forward — consolidate to 2 crates.

---

## Summary

Phase 1 builds a **synchronous, deterministic, n-player Texas Hold'em engine in Rust** as a single library crate (`poker-engine`), with a thin PyO3 wrapper (`poker-py`). Every architectural choice is locked by CONTEXT.md; this research turns those locks into specific module boundaries, type signatures, algorithm pseudocode, version pins, and a validation map.

The two highest-risk areas are **(a) side pot correctness for multi-way all-ins** and **(b) replay determinism under commit-reveal RNG**. Both are addressed by:
1. A pure function `compute_pots(contributions) -> Vec<Pot>` driven solely by an append-only `ContributionLog` (no incremental side-pot mutation).
2. A single `RngSource` seam fed by `ChaCha20Rng::from_seed(seed)` where the seed is committed via SHA-256 in the `HandStarted` event and revealed in `HandCompleted`.

The third-largest risk is **rs-poker version drift**: CONTEXT.md pins `3.0.0-beta.30`, but the current stable is `4.1.0` with a stabilized `Rankable` trait. The plan should adopt 4.1.0 (§11) — semantics are identical from our usage standpoint (rank a 7-card hand → `Rank` enum, `Ord`-compared at showdown), but the type names and import paths differ.

**Primary recommendation:** Build the engine bottom-up — `eval/` first (thinnest, most-tested wrapper around rs-poker), then `rng/`, then `events/` + `state/` together (they co-evolve), then `validation/`, then `variants/` last (it composes the others). Wave 0 establishes test infrastructure (proptest, insta, criterion). Defer PyO3 binding crate to the final wave; it adds zero engine logic.

---

## Standard Stack

### Core Engine Dependencies (poker-engine crate)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `rs-poker` | **4.1.0** (was 3.0.0-beta.30 in CONTEXT) | Hand evaluation: 5-card best-of-7 ranking via `Rankable` trait | Apache-2.0; ~20ns/5-card, <25ns/7-card; PDEP-accelerated; sole upstream we trust per D-04. Version verified against crates.io 2026-04-30. |
| `rand_chacha` | **0.10.0** (CONTEXT says 0.9 — outdated) | `ChaCha20Rng` seedable CSPRNG-grade RNG for shuffle | Reproducible from a 32-byte seed; satisfies D-05. Requires Rust 1.85+. |
| `rand_core` | **0.9.x** | `RngCore`, `SeedableRng` traits | rand_chacha 0.10 uses rand_core 0.9. |
| `getrandom` | **0.4.2** (CONTEXT says 0.3 — outdated) | OS-level entropy source for the 32-byte seed | Sole non-deterministic call in the engine; called once per `HandStarted`. |
| `sha2` | **0.11.0** | SHA-256 for the commit-reveal protocol | RustCrypto org; pure-Rust; satisfies D-05 hash requirement. |
| `serde` | **1.0** (latest 1.0.x) | Derive `Serialize`/`Deserialize` for events, snapshots, errors | D-11 dual-codec foundation. |
| `serde_json` | **1.0** | JSON codec for storage/debug | D-11. |
| `rmp-serde` | **1.3.1** | MessagePack codec for WebSocket hot path | D-11; ~30-50% of JSON size. |
| `thiserror` | **2.0.18** | Per-module error enums | D-10. |

### Dev-Dependencies (poker-engine `[dev-dependencies]`)

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `proptest` | **1.11.0** | Property-based tests (workhorse per D-09) | Pot conservation, replay invariance, action ordering, side pot fuzzing |
| `insta` | **1.47.2** | Snapshot tests | TEST-01: 100+ all-in scenarios as `.snap` files; reviewed via `cargo-insta review` |
| `criterion` | **0.8.2** | Microbenchmarks | TEST-07 entropy/bias work at 10K-hand scale; hot-path performance budgets |

### PyO3 Bindings (poker-py crate)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `pyo3` | **0.28.3** (CONTEXT references 0.22 — outdated) | Python ↔ Rust FFI | Latest stable; requires Rust 1.83+; current API is stable. |
| `maturin` (build tool) | **1.7+** | Build cdylib for Python | Already used (CLAUDE.md notes 1.12.6 — newer than required, safe). |

**Cargo.toml workspace skeleton:**

```toml
# rust/Cargo.toml (workspace root)
[workspace]
members = ["crates/poker-engine", "crates/poker-py"]
resolver = "2"

[workspace.package]
edition = "2021"
rust-version = "1.94"

[workspace.dependencies]
rs-poker = "4.1.0"
rand_chacha = "0.10"
rand_core = "0.9"
getrandom = "0.4"
sha2 = "0.11"
serde = { version = "1.0", features = ["derive"] }
serde_json = "1.0"
rmp-serde = "1.3.1"
thiserror = "2.0"
proptest = "1.11"
insta = { version = "1.47", features = ["yaml", "json"] }
criterion = "0.8"
pyo3 = "0.28"
```

```toml
# rust/crates/poker-engine/Cargo.toml
[package]
name = "poker-engine"
version = "0.1.0"
edition.workspace = true
rust-version.workspace = true

[lib]
crate-type = ["rlib"]   # Rust-only; no cdylib here

[dependencies]
rs-poker = { workspace = true }
rand_chacha = { workspace = true }
rand_core = { workspace = true }
getrandom = { workspace = true }
sha2 = { workspace = true }
serde = { workspace = true }
serde_json = { workspace = true }
rmp-serde = { workspace = true }
thiserror = { workspace = true }

[dev-dependencies]
proptest = { workspace = true }
insta = { workspace = true }
criterion = { workspace = true }

[[bench]]
name = "engine"
harness = false
```

```toml
# rust/crates/poker-py/Cargo.toml
[package]
name = "poker-py"
version = "0.1.0"
edition.workspace = true

[lib]
name = "poker_py"
crate-type = ["cdylib", "rlib"]   # Both: cdylib for Python, rlib for Rust tests

[dependencies]
poker-engine = { path = "../poker-engine" }
pyo3 = { workspace = true }

[features]
default = []
extension-module = ["pyo3/extension-module"]
```

```toml
# rust/clippy.toml (D-05 enforcement)
disallowed-methods = [
    { path = "rand::thread_rng", reason = "Engine RNG must flow through RngSource (D-05)" },
    { path = "rand::rng", reason = "Engine RNG must flow through RngSource (D-05)" },
]
```

```toml
# python/pyproject.toml addition (workspace pattern)
[tool.maturin]
manifest-path = "../rust/crates/poker-py/Cargo.toml"
features = ["poker-py/extension-module"]
```

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| rs-poker | `pokereval-rs`, custom 5-card eval | D-04 locks rs-poker; adopting alternatives violates locked decision. Could revisit only if rs-poker regresses. |
| rand_chacha | `rand_xoshiro` | ChaCha20 is the production-standard CSPRNG; xoshiro is faster but not cryptographically grade. D-05 lock. |
| rmp-serde | `bincode`, `postcard` | All would work for hot-path codec. CONTEXT.md picked rmp-serde for human-debuggability + cross-language; bincode produces smaller payloads. Not changing. |
| proptest | `quickcheck`, `arbitrary` | proptest has best Rust ergonomics for stateful/structured generation; pinned by D-09. |

**Version verification commands (all should be re-run pre-implementation):**

```bash
# Run before adding dependency
cargo search rs-poker --limit 1
cargo search pyo3 --limit 1
cargo search proptest --limit 1
# (Versions in this doc verified 2026-04-30 against crates.io API.)
```

---

## Architecture Patterns

### Recommended Project Structure

```
rust/
├── Cargo.toml                       # Workspace; 2 members
├── clippy.toml                      # disallowed-methods for D-05
├── rustfmt.toml                     # default 4-space
└── crates/
    ├── poker-engine/
    │   ├── Cargo.toml               # rlib only
    │   ├── src/
    │   │   ├── lib.rs               # re-exports + facade Error
    │   │   ├── state/
    │   │   │   ├── mod.rs           # pub use of Table, Seat, Pot, ContributionLog
    │   │   │   ├── table.rs         # Table struct (pub(crate) fields)
    │   │   │   ├── seat.rs          # Seat / PlayerStatus
    │   │   │   ├── pot.rs           # Pot, ContributionLog, compute_pots()
    │   │   │   └── street.rs        # Street, Board
    │   │   ├── events/
    │   │   │   ├── mod.rs           # pub use Event
    │   │   │   ├── event.rs         # Event enum (Serialize/Deserialize)
    │   │   │   ├── apply.rs         # apply(&mut Table, &Event)
    │   │   │   ├── replay.rs        # replay(events: &[Event]) -> Result<Table>
    │   │   │   └── snapshot.rs      # HandSnapshot, DecisionSnapshot
    │   │   ├── rng/
    │   │   │   ├── mod.rs           # pub use RngSource, CommitReveal
    │   │   │   ├── source.rs        # RngSource trait
    │   │   │   └── commit.rs        # CommitReveal protocol (sha2 + chacha)
    │   │   ├── eval/
    │   │   │   ├── mod.rs           # pub use HandEvaluator
    │   │   │   └── rs_poker.rs      # thin wrapper around rs-poker::core::Rankable
    │   │   ├── validation/
    │   │   │   ├── mod.rs           # pub use Validator, Rule, ValidationError
    │   │   │   ├── error.rs         # ValidationError (Serialize)
    │   │   │   ├── validator.rs     # Validator (composes rules)
    │   │   │   └── rules/
    │   │   │       ├── mod.rs
    │   │   │       ├── turn_order.rs
    │   │   │       ├── stack_bounds.rs
    │   │   │       ├── min_bet.rs
    │   │   │       ├── min_raise.rs
    │   │   │       ├── action_legality.rs
    │   │   │       ├── all_in_bounds.rs
    │   │   │       ├── street_open.rs
    │   │   │       └── duplicate_action.rs
    │   │   ├── variants/
    │   │   │   ├── mod.rs           # pub use GameVariant, NoLimitHoldem
    │   │   │   ├── trait_def.rs     # GameVariant trait
    │   │   │   └── nlh.rs           # NoLimitHoldem impl
    │   │   └── error.rs             # Crate-level Error facade
    │   ├── tests/                   # Integration tests
    │   │   ├── all_in_scenarios.rs  # insta snapshots — 100+ scenarios (TEST-01)
    │   │   ├── replay_invariance.rs # proptest replay (ENGINE-07)
    │   │   ├── pot_conservation.rs  # proptest invariant
    │   │   ├── action_ordering.rs   # proptest n-player turn order
    │   │   ├── exhaustive_eval.rs   # #[ignore] one-shot 2.6M hands (TEST-02)
    │   │   └── snapshots/           # insta .snap files
    │   └── benches/
    │       └── engine.rs            # criterion (TEST-07 + perf budgets)
    └── poker-py/
        ├── Cargo.toml               # cdylib + rlib
        └── src/
            └── lib.rs               # PyO3 bindings + create_exception! mappings
```

### Module Dependency Graph

```
                ┌─────────────┐
                │   variants  │  (composes everything below)
                └──────┬──────┘
                       │
        ┌──────────────┼──────────────┐
        │              │              │
        ▼              ▼              ▼
┌───────────┐   ┌─────────────┐   ┌────────┐
│ validation│──▶│   events    │──▶│  eval  │
└─────┬─────┘   └──────┬──────┘   └────────┘
      │                │
      │                ▼
      │          ┌──────────┐
      └─────────▶│  state   │
                 └────┬─────┘
                      ▼
                 ┌──────────┐
                 │   rng    │  (leaf module; no engine deps)
                 └──────────┘
```

**Rules:**
- `state` is a leaf for poker types (Seat, Pot, Board, Table). It depends only on `rng` (for `RngSource` trait, since `Table` holds a `Box<dyn RngSource>` for shuffles).
- `events` consumes `state` and is the ONLY module allowed to mutate `Table` fields. Its `apply()` is the single mutation pathway (D-01).
- `eval` is a leaf — it wraps rs-poker. Pure functions only. Used by `events` at showdown.
- `validation` reads `&Table` and produces `ValidatedAction`. Never mutates.
- `variants` composes everything: a `GameVariant` impl declares which rules are active, which evaluator to use, deck size, betting structure.
- `rng` is the leaf-most leaf — no engine dependencies.

**Why this graph:** `events::apply` is the only mutator, so circularity is impossible. `validation` is read-only and runs BEFORE `apply` (D-07). `variants` is composable on top — adding PLO later means a new file in `variants/`, not a refactor.

### Pattern 1: Single-Mutator (D-01)

**What:** All state changes flow through `events::apply(&mut Table, &Event)`. The public API exposes only `Table::apply(action: Action)` which validates, derives the event, and routes to `apply()`.

**Why:** Replay = `for ev in events { apply(&mut table, ev)? }`. Same code path → guaranteed determinism.

**Code skeleton:**

```rust
// state/table.rs
pub struct Table {
    pub(crate) variant: Box<dyn GameVariant>,
    pub(crate) seats: Vec<Seat>,
    pub(crate) dealer_idx: usize,
    pub(crate) action_idx: usize,
    pub(crate) street: Street,
    pub(crate) board: Vec<Card>,
    pub(crate) deck: VecDeque<Card>,
    pub(crate) contributions: ContributionLog,
    pub(crate) hand_id: u64,
    pub(crate) committed_seed_hash: Option<[u8; 32]>,
    pub(crate) revealed_seed: Option<[u8; 32]>,
    pub(crate) events: Vec<Event>,
    pub(crate) rng: Box<dyn RngSource>,
}

impl Table {
    pub fn apply(&mut self, action: Action) -> Result<(), Error> {
        let validated = Validator::for_variant(&*self.variant).validate(&action, self)?;
        let event = events::derive(validated, self);  // pure
        events::apply(self, &event)?;                 // sole mutator
        Ok(())
    }

    pub fn replay(events: &[Event], variant: Box<dyn GameVariant>) -> Result<Self, Error> {
        let mut table = Table::empty(variant);
        for ev in events { events::apply(&mut table, ev)?; }
        Ok(table)
    }
}
```

### Pattern 2: Pure Side-Pot Calculation (D-02)

**What:** `compute_pots(contributions: &ContributionLog) -> Vec<Pot>` is a pure function called once at showdown. Side pots are NEVER built incrementally during betting.

**Why:** Folded contributions, uncalled-bet returns, exact-match all-ins all collapse into the same "peel the smallest non-zero contribution" loop. No mutation = no race conditions = trivially testable.

(Algorithm in §5.)

### Pattern 3: Validator + Rule (D-07)

**What:** `Validator` holds a `Vec<Box<dyn Rule>>`. Each `Rule::check(&Action, &Table) -> Result<(), ValidationError>` is independently testable. `Validator::validate` runs all rules; first failure short-circuits. On success, returns a `ValidatedAction` (newtype around `Action` that the apply path trusts).

**Why:** Per-variant rule sets at construction time. Future PLO adds a `PotLimitMaxRaiseRule`. NLH composes a different set than PLO without touching `apply()`.

(Trait skeleton in §4.)

### Anti-Patterns to Avoid

- **Storing pots as mutable state during betting.** D-02 explicitly forbids it. Only `ContributionLog` is canonical.
- **Calling `thread_rng()` anywhere in engine code.** Clippy's `disallowed-methods` will fail the build (D-05).
- **Mutating `Table` outside `events::apply`.** Public API of `state::table` exposes only read accessors; fields are `pub(crate)`.
- **Using rs-poker's `arena::GameState` directly.** It uses `f32` for stacks (precision-unsafe for chip math). We borrow only `core::Rankable` and never the arena module. (See §7.)
- **Type-state for street transitions.** Considered and rejected (CONTEXT deferred). It conflicts with event-log replay because event variants need to materialize state types from data alone.
- **Async `apply()`.** Engine must be sync (D-12). Phase 2's actor pattern wraps this; the engine itself must never know tokio exists.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| 5-card hand ranking | Custom evaluator | `rs_poker::core::Rankable::rank()` | 2.5M+ possible 5-card hands; rs-poker is benchmarked at <25ns/7-card with PDEP optimization. Locked by D-04. |
| CSPRNG | Custom seed mixer | `getrandom` (entropy) → `ChaCha20Rng::from_seed` (deterministic stream) | Cryptographic correctness is hard; ChaCha20 is NIST/IETF standard. Locked by D-05. |
| SHA-256 | Custom hash | `sha2::Sha256` | RustCrypto org; constant-time, audited. |
| Fisher-Yates shuffle | Inline loop | `rand::seq::SliceRandom::shuffle(&mut rng)` | Trivial but error-prone; the standard impl is correct AND uses our `RngSource`. |
| Property test framework | Custom test harness | `proptest` | D-09 lock; mature shrinking, persistence. |
| Snapshot test framework | Diff-by-hand | `insta` + `cargo-insta review` | D-09 lock; YAML/JSON pretty-diff; review workflow. |
| Microbenchmarks | `Instant::now()` loops | `criterion` | Statistically-rigorous CIs; auto-detects regressions. |
| MessagePack codec | Custom binary | `rmp-serde` | D-11 lock; serde-driven; 30-50% smaller than JSON. |
| Error type design | String errors | `thiserror::Error` derive macros | D-10 lock; structured errors serialize cleanly to clients. |
| Python ↔ Rust binding | Manual FFI / ctypes | `pyo3` | D-08 / canonical pattern; auto-generates Python types. |

**Key insight:** Every standard solution above is a 1-3 line dependency add. The engine's value is in **composition** (variants, rules, events, replay), not reimplementation of well-trodden primitives.

---

## Side Pot Algorithm — The Critical Risk Area (ENGINE-02 / TEST-01)

### Data Model

```rust
// state/pot.rs

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct ContributionLog {
    /// Append-only. One entry per chip movement.
    /// folded_at_round captures whether the player folded BEFORE this contribution
    /// (returns) or AFTER (still eligible to win the pot containing these chips).
    pub entries: Vec<ContributionEntry>,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct ContributionEntry {
    pub seat: usize,
    pub amount: u64,           // chips in cents (u64 — avoid f32, see §7)
    pub street: Street,
    pub status_at_contribution: ContributionStatus,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum ContributionStatus {
    Active,
    AllIn,
    FoldedBefore,   // returned to player; not in pot
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Pot {
    pub amount: u64,
    /// Seats eligible to win this pot at showdown. Folded players are NEVER eligible.
    pub eligible: Vec<usize>,
}
```

### Algorithm: Peel the Smallest Contribution

```
Input:  contributions: Vec<ContributionEntry>  (filter out FoldedBefore — those return to player)
Output: Vec<Pot>

# Step 1: Aggregate per-seat totals (active + all-in only).
# Folded players' chips STAY in the pot but they cannot win them.
totals_by_seat: Map<seat, u64> = sum amounts per seat (across all streets)
folded_seats: Set<usize> = seats whose final status is Folded
all_in_or_active_seats: Set<usize> = seats whose final status is AllIn or Active

# Step 2: Working copy of remaining contribution per seat.
remaining = totals_by_seat.clone()

pots: Vec<Pot> = []

# Step 3: Iteratively peel the smallest non-zero contribution.
while remaining.values().any(|v| *v > 0):
    # Find the smallest non-zero contribution among non-folded players.
    # (Folded players' chips will be peeled at this same level — they paid in but can't win.)
    min_amount = remaining
        .iter()
        .filter(|(seat, amt)| !folded_seats.contains(seat) && **amt > 0)
        .map(|(_, amt)| *amt)
        .min()

    if min_amount.is_none():
        # All remaining chips belong to folded players → this is uncalled-bet return.
        # Each folded seat with remaining > 0 gets their chips back (they were never called).
        # NOTE: in practice this only happens if betting closed mid-street with everyone folding;
        # the caller (settle_hand) should have already returned uncalled bets. Defensive.
        break

    min_amount = min_amount.unwrap()

    # Peel this layer from EVERY player who has >= min_amount.
    pot_amount = 0
    eligible: Vec<usize> = []
    for (seat, amt) in remaining.iter_mut():
        if *amt >= min_amount:
            *amt -= min_amount
            pot_amount += min_amount
            if !folded_seats.contains(seat):
                eligible.push(*seat)
        # Else: this seat already exhausted; skip.

    pots.push(Pot { amount: pot_amount, eligible })

return pots
```

### Worked Example: 4-way All-In with Folder

| Seat | Total Contribution | Final Status |
|------|--------------------|--------------|
| 0 | 100 | AllIn |
| 1 | 250 | Folded (folded after putting in 250) |
| 2 | 400 | AllIn |
| 3 | 1000 | Active |

**Iteration 1:** min non-folded = 100 (seat 0). Peel 100 from each (4 players × 100 = 400). Pot1 = 400. Eligible = {0, 2, 3} (seat 1 folded). Remaining: {0:0, 1:150, 2:300, 3:900}.

**Iteration 2:** min non-folded = 300 (seat 2). Wait — seat 1 has 150 remaining and is folded, so we don't filter on its amount. min over non-folded {0,2,3} = min(0, 300, 900) = 300 (skip 0 since it's already 0). Peel 300 from seats with ≥300: seats 1 (150 → can only peel 150 — actually no, the algorithm requires `*amt >= min_amount`, so seat 1 with 150 < 300 is SKIPPED. But that leaves 150 stranded with seat 1.)

**Edge case caught:** When a folded player's contribution is BETWEEN two all-in levels, the algorithm above strands chips. **Fix:** instead, take `min_amount` over ALL non-zero remaining (including folded), but `eligible` only tracks non-folded:

**Corrected Iteration 2:** min over all non-zero = min(150, 300, 900) = 150 (seat 1's stranded amount). Peel 150 from each seat with ≥150. Seats 1, 2, 3 contribute 150 each = Pot2 = 450. Eligible = {2, 3}. Remaining: {1:0, 2:150, 3:750}.

**Iteration 3:** min = 150 (seat 2). Peel 150 from seats 2, 3 = Pot3 = 300. Eligible = {2, 3}. Remaining: {2:0, 3:600}.

**Iteration 4:** min = 600 (seat 3). Peel 600 from seat 3 = Pot4 = 600. Eligible = {3}.

**But wait — seat 3 with eligible = {3} alone is an uncalled bet!** It must be returned to seat 3, not awarded. The settle layer (not compute_pots) handles this: any pot whose `eligible.len() == 1 AND that seat is Active` is an uncalled-bet return, refunded to the player.

**Final pots after refund:**
- Pot1 = 400 (eligible: 0, 2, 3)  ← main pot
- Pot2 = 450 (eligible: 2, 3)     ← side pot 1
- Pot3 = 300 (eligible: 2, 3)     ← side pot 2 (same eligibility, can be merged with Pot2 by settle layer)
- Refund 600 → seat 3

**Sum check:** 400 + 450 + 300 + 600 = 1750 = 100 + 250 + 400 + 1000. ✓ Pot conservation holds.

### Edge Cases (Each Must Be a Test)

1. **No all-ins.** Single pot, all active players eligible.
2. **Single all-in, all others fold.** Uncalled-bet return for the bettor; main pot has chips up to the all-in amount.
3. **Two all-ins at same stack.** Single pot (no side pot needed).
4. **Heads-up all-in.** No side pot possible (only 2 players); pot is 2 × min(stacks).
5. **3-way: A all-in, B all-in deeper, C calls B.** Main pot (3 × A), Side pot 1 (2 × (B−A)).
6. **Folded player with deep contribution.** Their chips stay in lower-level pots; they cannot win any.
7. **Folder between two all-ins.** Stranded chips create a non-eligible-merge level (the algorithm above handles correctly).
8. **All-in for less than min raise.** Action remains open or closed depending on rules; pot logic doesn't care — contribution log is amount-driven.
9. **Tied hands at showdown.** `settle_pot` divides equally among winners; remainder cents go to first-eligible-after-button per standard rule.
10. **Pot < num_winners on tie split.** Each winner gets `pot / n`, the remainder (`pot % n`) goes to the seat closest left-of-button among winners.

### Reference

The "peel the smallest contribution" algorithm is canonical and described in [Quora: side pot algorithms](https://www.quora.com/What-are-some-algorithms-for-handling-side-pots-in-Texas-Hold-Em), [PokerListings side pot calculator](https://www.pokerlistings.com/poker-tools/poker-side-pot-calculator), and [Borgata's pot calculation guide](https://www.borgataonline.com/en/blog/what-are-side-pots-poker-how-to-calculate/). Our addition: we drive it from an append-only `ContributionLog` that includes per-entry status, so folded contributions don't need separate tracking.

---

## Commit-Reveal RNG Protocol (ENGINE-04 / D-05)

### Sequence

```
SERVER ──────────────────────────────────────────────► CLIENTS
  │
  │ (Hand starts)
  │ 1. seed: [u8; 32] = getrandom::getrandom_uninit() bytes
  │ 2. seed_hash = SHA-256(seed)                        (32 bytes)
  │ 3. table.committed_seed_hash = Some(seed_hash)
  │ 4. table.rng = ChaCha20Rng::from_seed(seed)
  │ 5. emit Event::HandStarted { hand_id, seed_hash, ... }
  │ ──────────────────────────────────────────────────► (broadcast)
  │
  │ 6. shuffle deck via table.rng.shuffle(&mut deck[..])
  │ 7. deal hole cards (deterministic given shuffled deck)
  │
  │ ... betting rounds ...
  │
  │ (Hand completes — showdown or all folded)
  │ 8. emit Event::HandCompleted { hand_id, revealed_seed: seed, winners, pot_distribution, ... }
  │ ──────────────────────────────────────────────────► (broadcast)
  │
  │ CLIENT VERIFICATION (any client / external auditor):
  │   computed = SHA-256(revealed_seed)
  │   assert computed == seed_hash from HandStarted
  │   reproduce: ChaCha20Rng::from_seed(revealed_seed) → identical deck → identical outcome.
```

### What if game crashes mid-hand?

If the server crashes between `HandStarted` and `HandCompleted`, the seed is never revealed. This is **acceptable** because:

1. The seed is already committed via hash → no manipulation possible post-hoc.
2. On recovery, the persisted event log replays through `Table::replay()`. The seed must be re-stored separately (NOT in the event log to avoid leak before reveal). Two strategies:
   - **(A) Persist seed encrypted alongside `committed_seed_hash`** (decrypt on hand resume).
   - **(B) Abandon the in-flight hand and refund all contributions** — this is the simpler Phase 1 strategy; persistence is Phase 2.

**Phase 1 decision:** seed lives **only in memory** during a hand. If the engine drops mid-hand, the hand is lost. Phase 2 will add the persistence story.

### Code Skeleton

```rust
// rng/source.rs
pub trait RngSource: Send {
    fn fill_bytes(&mut self, dest: &mut [u8]);
    fn next_u64(&mut self) -> u64;
}

impl<R: RngCore + Send> RngSource for R {
    fn fill_bytes(&mut self, dest: &mut [u8]) { RngCore::fill_bytes(self, dest); }
    fn next_u64(&mut self) -> u64 { RngCore::next_u64(self) }
}

// rng/commit.rs
use sha2::{Digest, Sha256};
use rand_chacha::ChaCha20Rng;
use rand_core::SeedableRng;

pub struct CommitReveal {
    pub seed: [u8; 32],
    pub hash: [u8; 32],
}

impl CommitReveal {
    pub fn generate() -> Result<Self, RngError> {
        let mut seed = [0u8; 32];
        getrandom::fill(&mut seed).map_err(RngError::Entropy)?;
        let hash: [u8; 32] = Sha256::digest(&seed).into();
        Ok(Self { seed, hash })
    }

    pub fn into_rng(self) -> ChaCha20Rng {
        ChaCha20Rng::from_seed(self.seed)
    }

    pub fn verify(seed: &[u8; 32], hash: &[u8; 32]) -> bool {
        let computed: [u8; 32] = Sha256::digest(seed).into();
        constant_time_eq(&computed, hash)
    }
}

fn constant_time_eq(a: &[u8; 32], b: &[u8; 32]) -> bool {
    a.iter().zip(b.iter()).fold(0u8, |acc, (x, y)| acc | (x ^ y)) == 0
}
```

### Verification (External Auditor / Player Client)

After `HandCompleted`, any party can:

```rust
// Pseudocode — runs on the client / replay tool
let HandStarted { seed_hash, .. } = first_event;
let HandCompleted { revealed_seed, .. } = last_event;
assert!(CommitReveal::verify(&revealed_seed, &seed_hash));

// Reproduce the entire hand from events:
let mut table = Table::replay(&events_minus_completed, variant)?;
// All deck-touching actions (shuffle, deal) used the seeded RNG → outcomes match logged events.
```

### Reference

Commit-reveal with SHA-256 is the standard provably-fair protocol. See [Provably Fair Gaming Explained](https://gamingtec.com/news/provably-fair-explained), [Building Provably Fair Casino Games](https://mailtoui.com/building-provably-fair-casino-games-implementing-cryptographic-rng-in-javascript/), and [Pokerology: Provably Fair](https://www.pokerology.com/casinos/provably-fair/). PokerStars/GGPoker do NOT publish exact protocol details (proprietary), but external regulators audit them. Our implementation is the open-source equivalent.

---

## Event Enum Design

### Comprehensive Event Catalog

```rust
// events/event.rs
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(tag = "type", rename_all = "snake_case")]
pub enum Event {
    // --- Lifecycle ---
    /// Hand boundary; commits seed hash so replay is reproducible.
    HandStarted {
        hand_id: u64,
        variant_id: String,           // "nlh" — for replay validation
        config: TableConfig,
        seat_assignments: Vec<SeatAssignment>,  // (seat_idx, player_id, starting_stack)
        dealer_idx: usize,
        seed_hash: [u8; 32],          // SHA-256 commitment
        timestamp_ms: u64,
    },

    // --- Setup ---
    BlindsPosted {
        small_blind_seat: usize,
        small_blind_amount: u64,
        big_blind_seat: usize,
        big_blind_amount: u64,
        antes: Vec<(usize, u64)>,     // empty if no ante
    },

    HoleCardsDealt {
        // Cards intentionally NOT in the event payload (privacy).
        // Replay derives them from the seeded RNG.
        // This event is a marker for street/state transition.
        deck_consumed: usize,         // num cards taken from top of shuffled deck
    },

    // --- Actions ---
    ActionApplied {
        seat: usize,
        action: Action,               // Fold | Check | Call(amount) | Bet(amount) | Raise(amount) | AllIn(amount)
        amount: u64,                  // resolved chip amount (for Call: to_call value; for Raise: total bet)
        contribution_delta: u64,      // chips moved from stack to contribution (for ContributionLog)
        resulting_status: PlayerStatus,
        street: Street,
    },

    // --- Street transitions ---
    StreetAdvanced {
        from: Street,
        to: Street,
        board_cards_revealed: Vec<Card>,  // 3 (flop), 1 (turn), 1 (river), 0 (showdown)
        deck_consumed: usize,
    },

    // --- Hand resolution ---
    UncalledBetReturned {
        seat: usize,
        amount: u64,
    },

    ShowdownRevealed {
        // Per-seat hole cards revealed in showdown order.
        revealed: Vec<(usize, [Card; 2])>,
    },

    PotsAwarded {
        pots: Vec<PotAward>,          // one per pot, with winner_seats and amount-per-winner
    },

    HandCompleted {
        hand_id: u64,
        revealed_seed: [u8; 32],      // ← reveals the seed committed in HandStarted
        final_stacks: Vec<(usize, u64)>,
        timestamp_ms: u64,
    },

    // --- Errors / out-of-band ---
    PlayerSatOut {
        seat: usize,
        reason: SitOutReason,
    },
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct PotAward {
    pub pot_index: usize,
    pub amount_total: u64,
    pub winners: Vec<usize>,
    pub amount_per_winner: u64,
    pub remainder: u64,               // goes to first-left-of-button winner
    pub remainder_recipient: Option<usize>,
}
```

### Privacy Note

`HoleCardsDealt` deliberately does NOT serialize cards — they're derived from the seeded RNG during replay. Anyone with the seed can reconstruct them; without the seed (during the hand), no observer can derive them from the event log alone. After `HandCompleted` reveals the seed, all cards are publicly verifiable.

`ShowdownRevealed` carries cards explicitly because at showdown the eligible cards are public anyway.

### Snapshot Types (Read Models)

```rust
// events/snapshot.rs
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct HandSnapshot {
    pub hand_id: u64,
    pub config: TableConfig,
    pub street: Street,
    pub board: Vec<Card>,
    pub pots: Vec<Pot>,                    // computed via compute_pots()
    pub seats: Vec<SeatPublic>,            // public-only fields per seat
    pub action_idx: Option<usize>,
    pub committed_seed_hash: Option<[u8; 32]>,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct DecisionSnapshot {
    pub hand: HandSnapshot,                // public state
    pub hero_seat: usize,
    pub hero_hole_cards: [Card; 2],        // visible only to hero
    pub legal_actions: Vec<Action>,        // computed by Validator
    pub min_raise: u64,
    pub max_raise: u64,
    pub to_call: u64,
}
```

**Relationship to events:** Snapshots are computed views over `Table` state. `events::apply` updates `Table`; the Phase 2 broadcast layer takes a `HandSnapshot` after every event for clients. Phase 4 takes a `DecisionSnapshot` for agents.

---

## GameVariant Trait Surface

### NLH-Today, PLO-Tomorrow Trait

```rust
// variants/trait_def.rs
pub trait GameVariant: Send + Sync {
    /// Stable string ID for replay validation.
    fn id(&self) -> &'static str;

    fn min_players(&self) -> usize;
    fn max_players(&self) -> usize;

    /// Number of hole cards dealt per player.
    /// NLH=2, PLO=4, Stud=varies (use 0 for "see custom impl").
    fn hole_cards_per_player(&self) -> usize;

    /// Final board size (NLH/PLO=5; short-deck=5; stud=0).
    fn board_size(&self) -> usize;

    /// Sequence of street transitions and number of cards revealed per advance.
    /// NLH: [(Preflop→Flop, 3), (Flop→Turn, 1), (Turn→River, 1), (River→Showdown, 0)]
    fn street_plan(&self) -> &[StreetTransition];

    /// Betting structure: NoLimit, PotLimit, FixedLimit.
    fn betting_structure(&self) -> BettingStructure;

    /// Returns the rules to compose into the validator for this variant.
    fn validation_rules(&self) -> Vec<Box<dyn Rule>>;

    /// Hand evaluator. NLH/PLO use rs-poker's Rankable on best-of-7.
    /// PLO additionally must enforce "exactly 2 hole + 3 community" — a different evaluator.
    fn evaluate_hand(&self, hole: &[Card], board: &[Card]) -> Rank;

    /// Pot settlement at showdown. Iterates over each pot, picks winners by Rank.
    fn settle_pots(&self, pots: &[Pot], hands: &HashMap<usize, Rank>) -> Vec<PotAward>;

    /// Deck composition. Standard 52 for NLH/PLO; short-deck removes 2-5.
    fn deck(&self) -> Vec<Card>;
}

#[derive(Clone, Debug)]
pub struct StreetTransition {
    pub from: Street,
    pub to: Street,
    pub cards_revealed: usize,
}

#[derive(Clone, Copy, Debug)]
pub enum BettingStructure {
    NoLimit,
    PotLimit,
    FixedLimit { small_bet: u64, big_bet: u64 },
}
```

### NLH Implementation

```rust
// variants/nlh.rs
pub struct NoLimitHoldem {
    pub config: TableConfig,
}

impl GameVariant for NoLimitHoldem {
    fn id(&self) -> &'static str { "nlh" }
    fn min_players(&self) -> usize { 2 }
    fn max_players(&self) -> usize { 10 }
    fn hole_cards_per_player(&self) -> usize { 2 }
    fn board_size(&self) -> usize { 5 }
    fn street_plan(&self) -> &[StreetTransition] {
        const PLAN: [StreetTransition; 4] = [
            StreetTransition { from: Street::Preflop, to: Street::Flop, cards_revealed: 3 },
            StreetTransition { from: Street::Flop,    to: Street::Turn, cards_revealed: 1 },
            StreetTransition { from: Street::Turn,    to: Street::River, cards_revealed: 1 },
            StreetTransition { from: Street::River,   to: Street::Showdown, cards_revealed: 0 },
        ];
        &PLAN
    }
    fn betting_structure(&self) -> BettingStructure { BettingStructure::NoLimit }
    fn validation_rules(&self) -> Vec<Box<dyn Rule>> {
        vec![
            Box::new(TurnOrderRule),
            Box::new(StreetOpenRule),
            Box::new(ActionLegalityRule),
            Box::new(StackBoundsRule),
            Box::new(MinBetRule),
            Box::new(MinRaiseRule),
            Box::new(AllInBoundsRule),
            Box::new(DuplicateActionRule),
        ]
    }
    fn evaluate_hand(&self, hole: &[Card], board: &[Card]) -> Rank {
        use rs_poker::core::{Rankable, FlatHand};
        let mut all = Vec::with_capacity(7);
        all.extend_from_slice(hole);
        all.extend_from_slice(board);
        FlatHand::new(all).rank()  // 7-card best-of-5
    }
    fn settle_pots(&self, pots: &[Pot], hands: &HashMap<usize, Rank>) -> Vec<PotAward> {
        // Standard implementation: per pot, find max Rank among eligible.
        // (Pseudo-impl; full version handles split, remainder.)
        pots.iter().enumerate().map(|(i, pot)| {
            let max_rank = pot.eligible.iter().map(|s| hands[s]).max().unwrap();
            let winners: Vec<usize> = pot.eligible.iter()
                .filter(|s| hands[s] == max_rank)
                .copied().collect();
            let n = winners.len() as u64;
            let amount_per_winner = pot.amount / n;
            let remainder = pot.amount % n;
            let remainder_recipient = first_left_of_button(&winners, /* button_idx */);
            PotAward {
                pot_index: i,
                amount_total: pot.amount,
                winners,
                amount_per_winner,
                remainder,
                remainder_recipient,
            }
        }).collect()
    }
    fn deck(&self) -> Vec<Card> { /* standard 52-card */ }
}
```

### Why these seams support PLO/short-deck without core changes:

- **PLO**: New `PotLimitOmaha` impl. `hole_cards_per_player → 4`. `evaluate_hand` enforces "exactly 2 hole + 3 community" by enumerating C(4,2) × C(5,3) = 60 candidate 5-card hands and taking max rank. `validation_rules` adds `PotLimitMaxRaiseRule`.
- **Short-deck**: New `ShortDeckHoldem` impl. `deck()` excludes ranks 2-5. `evaluate_hand` adjusts for swapped flush/straight ordering (rank ordering changes). Everything else unchanged.

**Reference:** Mirrors rs-poker's pattern of separate variant types in `holdem` module + `Rankable` trait abstracting evaluation.

---

## Validator + Rule Trait Design

### Trait

```rust
// validation/validator.rs
pub trait Rule: Send + Sync {
    fn name(&self) -> &'static str;
    fn check(&self, action: &Action, table: &Table) -> Result<(), ValidationError>;
}

pub struct Validator {
    rules: Vec<Box<dyn Rule>>,
}

impl Validator {
    pub fn for_variant(variant: &dyn GameVariant) -> Self {
        Self { rules: variant.validation_rules() }
    }

    pub fn validate(&self, action: &Action, table: &Table) -> Result<ValidatedAction, ValidationError> {
        for rule in &self.rules {
            rule.check(action, table)?;
        }
        Ok(ValidatedAction(action.clone()))
    }
}

/// Newtype "permission slip" — only Validator can construct.
pub struct ValidatedAction(Action);

impl ValidatedAction {
    pub(crate) fn into_inner(self) -> Action { self.0 }
}
```

### Concrete Rules for NLH

| Rule | What it checks | Error variant |
|------|----------------|---------------|
| `TurnOrderRule` | `action.seat == table.action_idx` | `NotYourTurn { actor, expected }` |
| `StreetOpenRule` | `table.street != Showdown && table.street != Hand_Complete` | `StreetClosed { street }` |
| `ActionLegalityRule` | Action type matches what's possible (e.g., can't Check facing a bet) | `IllegalActionType { attempted, legal }` |
| `StackBoundsRule` | Bet/raise/call amount ≤ current stack | `InsufficientStack { requested, available }` |
| `MinBetRule` | Opening bet ≥ big_blind (NLH default) | `BetBelowMin { requested, min }` |
| `MinRaiseRule` | Raise ≥ previous_bet + last_raise_size | `RaiseBelowMin { requested, min }` |
| `AllInBoundsRule` | All-in amount = stack exactly (no overpay; no underpay-as-allin if AllIn explicitly) | `AllInMismatch { stack, requested }` |
| `DuplicateActionRule` | Player hasn't already acted this round (post-fold/post-allin) | `AlreadyActed { seat, last_action }` |

### Code: Example Rule

```rust
// validation/rules/turn_order.rs
pub struct TurnOrderRule;

impl Rule for TurnOrderRule {
    fn name(&self) -> &'static str { "turn_order" }
    fn check(&self, action: &Action, table: &Table) -> Result<(), ValidationError> {
        let expected = table.action_idx;
        let actor = action.seat();
        if actor != expected {
            return Err(ValidationError::NotYourTurn { actor, expected });
        }
        Ok(())
    }
}
```

### ValidationError (Serialize for client/agent feedback)

```rust
// validation/error.rs
#[derive(thiserror::Error, Debug, Clone, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum ValidationError {
    #[error("not your turn: actor={actor} expected={expected}")]
    NotYourTurn { actor: usize, expected: usize },

    #[error("street closed: {street:?}")]
    StreetClosed { street: Street },

    #[error("illegal action: attempted={attempted:?}, legal={legal:?}")]
    IllegalActionType { attempted: Action, legal: Vec<Action> },

    #[error("insufficient stack: requested={requested} available={available}")]
    InsufficientStack { requested: u64, available: u64 },

    #[error("bet below min: requested={requested} min={min}")]
    BetBelowMin { requested: u64, min: u64 },

    #[error("raise below min: requested={requested} min={min}")]
    RaiseBelowMin { requested: u64, min: u64 },

    #[error("all-in mismatch: stack={stack} requested={requested}")]
    AllInMismatch { stack: u64, requested: u64 },

    #[error("already acted: seat={seat} last={last_action:?}")]
    AlreadyActed { seat: usize, last_action: Option<Action> },
}
```

This serializes cleanly (e.g., `{"kind":"not_your_turn","actor":3,"expected":2}`) so Phase 2 WebSocket can return it to the client and Phase 4 agents can react to it.

---

## rs-poker Integration

### Version: 4.1.0 (NOT 3.0.0-beta.30)

CONTEXT.md pins `3.0.0-beta.30`, but as of 2026-04-30 the **current stable is 4.1.0** (published 2025-08-28 per crates.io). The 4.x line stabilized the `Rankable` trait that we depend on. Phase 1 should adopt 4.1.0 — semantics from our usage standpoint are identical (rank a hand, get a `Rank` enum that compares with `Ord`), but type names and import paths differ.

**Recommendation to planner:** Treat 4.1.0 as the version, document the deviation from CONTEXT.md in the plan. (CONTEXT.md was authored when 3.0-beta was current; 4.x is a strict improvement.)

### Public API We Use (Limited Surface)

```rust
use rs_poker::core::{Card, FlatHand, Hand, Rank, Rankable, Suit, Value};
```

- `Card` — single playing card (rank + suit). 52 unique values.
- `FlatHand` / `Hand` — collections of cards. We use `FlatHand` (vector-backed) for evaluation.
- `Rankable` trait — implemented by `FlatHand`, `Hand`, `Vec<Card>`, `&[Card]`.
- `Rank` enum — `HighCard | OnePair | TwoPair | ThreeOfAKind | Straight | Flush | FullHouse | FourOfAKind | StraightFlush`. Implements `Ord` for tie-breaking with kicker resolution.

### Showdown Evaluation Pattern

```rust
// eval/rs_poker.rs
use rs_poker::core::{Card as RsCard, FlatHand, Rank, Rankable};

pub fn evaluate_seven_card(hole: [Card; 2], board: [Card; 5]) -> Rank {
    let mut cards = Vec::with_capacity(7);
    for c in hole.iter().chain(board.iter()) {
        cards.push(to_rs_card(*c));
    }
    FlatHand::new(cards).rank()  // best-of-5 from 7 — rs-poker handles enumeration
}

fn to_rs_card(c: Card) -> RsCard {
    // Translate our internal Card representation to rs_poker::core::Card.
    // Implementation depends on our chosen Card type — likely a u8 (0..52).
    RsCard::new(/* value */, /* suit */)
}
```

### Tied Hands

`Rank` derives `PartialOrd` and `Ord`. The library's docs guarantee "no shortcut kicker logic that breaks tie resolution" — i.e., `Rank::TwoPair(a) > Rank::TwoPair(b)` correctly compares kickers. Our `settle_pots` only needs `==` and `>` for grouping winners; it does NOT need to inspect kickers manually.

### Gotchas

1. **rs-poker arena uses `f32` for stacks** — DO NOT use `arena::GameState`. Build our own state types with `u64` chip amounts. (We borrow only `core::Rankable`.)
2. **Card encoding differs from our types.** Write a small `to_rs_card` adapter; centralize in `eval/rs_poker.rs`.
3. **`FlatHand::new_from_str("AcKd...")`** is for tests; production uses `FlatHand::new(Vec<Card>)`.
4. **No backwards-compat guarantee from 3.x → 4.x** — type names shifted. Our wrapper isolates the dependency so future upgrades touch one file.

---

## proptest Strategies

### Strategy 1: Random Table State with N Players

```rust
// tests/strategies.rs
use proptest::prelude::*;

fn arb_seat(stack_range: std::ops::Range<u64>) -> impl Strategy<Value = Seat> {
    (any::<usize>(), stack_range, any::<bool>())
        .prop_map(|(_id, stack, _)| Seat {
            stack,
            status: PlayerStatus::Active,
            commitment: 0,
            hole_cards: None,
        })
}

fn arb_table(n_range: std::ops::Range<usize>) -> impl Strategy<Value = Table> {
    (n_range, any::<u64>())
        .prop_flat_map(|(n, dealer_seed)| {
            proptest::collection::vec(arb_seat(100..100_000), n)
                .prop_map(move |seats| {
                    let dealer_idx = (dealer_seed as usize) % seats.len();
                    Table::new_for_test(seats, dealer_idx)
                })
        })
}
```

### Strategy 2: Random Action Sequences

```rust
fn arb_action_for(table: &Table) -> impl Strategy<Value = Action> {
    let actor = table.action_idx;
    let stack = table.seats[actor].stack;
    let to_call = table.amount_to_call();
    prop_oneof![
        Just(Action::Fold { seat: actor }),
        Just(Action::Call { seat: actor }),
        (to_call.max(table.big_blind())..stack).prop_map(move |amt| Action::Raise { seat: actor, amount: amt }),
        Just(Action::AllIn { seat: actor, amount: stack }),
    ]
}
```

### Strategy 3: Random Stack Distributions for All-In Scenarios

```rust
fn arb_all_in_scenario() -> impl Strategy<Value = Vec<u64>> {
    (2usize..=10usize)
        .prop_flat_map(|n| proptest::collection::vec(50u64..10_000u64, n..=n))
}
```

### Property: Pot Conservation

```rust
proptest! {
    #[test]
    fn pot_conservation_invariant(stacks in arb_all_in_scenario()) {
        let total_in: u64 = stacks.iter().sum();
        let mut table = Table::test_with_stacks(&stacks);
        // Drive every player all-in.
        for seat in 0..stacks.len() {
            table.apply(Action::AllIn { seat, amount: stacks[seat] }).unwrap();
        }
        let pots = compute_pots(&table.contributions);
        let total_in_pots: u64 = pots.iter().map(|p| p.amount).sum();
        prop_assert_eq!(total_in_pots, total_in);
    }
}
```

### Property: Replay Invariance

```rust
proptest! {
    #[test]
    fn replay_invariance(stacks in arb_all_in_scenario()) {
        let mut table = Table::test_with_stacks(&stacks);
        // Run a random hand.
        play_random_hand(&mut table);
        let original_events = table.events.clone();
        let original_state = table.snapshot();

        // Replay.
        let replayed = Table::replay(&original_events, table.variant.clone()).unwrap();
        let replayed_state = replayed.snapshot();

        prop_assert_eq!(original_state, replayed_state);
    }
}
```

### Property: Action Ordering Correctness

```rust
proptest! {
    #[test]
    fn action_order_walks_active_seats(n in 2usize..=10usize, dealer in 0usize..10) {
        let mut table = Table::test_n_players(n);
        table.dealer_idx = dealer % n;
        // Preflop: action starts at SB+1 (heads-up: SB; n>2: UTG).
        let expected_first = if n == 2 {
            (table.dealer_idx + 1) % n   // BTN/SB acts first heads-up but dealer IS SB; so first-to-act is (dealer + 1)? — adjust per actual rule
        } else {
            (table.dealer_idx + 3) % n   // UTG = SB+1+1+1 wait — dealer+1=SB, +2=BB, +3=UTG ✓
        };
        prop_assert_eq!(table.action_idx, expected_first);
    }
}
```

(The exact preflop action-order rule for heads-up is "BTN/SB acts first preflop" — there's debate in the impl. The `if n == 2` branch in D-06 must match this.)

---

## insta Snapshot Test Structure

### Directory Layout

```
rust/crates/poker-engine/tests/
├── all_in_scenarios.rs           # Test functions
└── snapshots/                    # insta `.snap` files (committed to git)
    ├── all_in_scenarios__heads_up_simple_allin.snap
    ├── all_in_scenarios__three_way_main_plus_one_side.snap
    ├── all_in_scenarios__four_way_with_folder_between_allins.snap
    └── ... (100+ files)
```

### Snapshot Format: YAML

YAML preferred over JSON for insta because it pretty-prints structurally and is easier to review in diffs.

```rust
// tests/all_in_scenarios.rs
use insta::assert_yaml_snapshot;

#[test]
fn three_way_main_plus_one_side() {
    let stacks = [100u64, 250, 400];
    let mut table = Table::test_with_stacks(&stacks);
    // ... drive hand to completion ...
    let pots = compute_pots(&table.contributions);
    let snapshot = serde_json::json!({
        "stacks_in": stacks,
        "pots": pots,
        "total_in": stacks.iter().sum::<u64>(),
        "total_in_pots": pots.iter().map(|p| p.amount).sum::<u64>(),
    });
    assert_yaml_snapshot!(snapshot);
}
```

Generated `.snap` content:

```yaml
---
source: tests/all_in_scenarios.rs
expression: snapshot
---
stacks_in:
  - 100
  - 250
  - 400
pots:
  - amount: 300
    eligible: [0, 1, 2]
  - amount: 300
    eligible: [1, 2]
  - amount: 150
    eligible: [2]
total_in: 750
total_in_pots: 750
```

### 100+ Scenarios — Curation Strategy

Generate the matrix programmatically rather than hand-writing 100 tests:

```rust
// tests/all_in_scenarios.rs
const SCENARIOS: &[(&str, &[u64])] = &[
    ("heads_up_simple",                 &[100, 100]),
    ("heads_up_unequal",                &[100, 250]),
    ("three_way_main_only",             &[100, 100, 100]),
    ("three_way_main_plus_side",        &[100, 250, 400]),
    ("three_way_two_equal_one_short",   &[100, 100, 500]),
    ("four_way_progressive",            &[100, 200, 300, 400]),
    ("four_way_folder_in_middle",       &[100, 250, 400, 600]), // seat 1 folds after putting in 250
    ("five_way_all_equal",              &[200, 200, 200, 200, 200]),
    ("six_way_two_allins",              &[100, 100, 500, 500, 500, 500]),
    ("nine_way_progressive",            &[100, 200, 300, 400, 500, 600, 700, 800, 900]),
    ("ten_way_progressive",             &[100, 200, 300, 400, 500, 600, 700, 800, 900, 1000]),
    // ... 100+ entries with varied edge cases ...
];

#[test]
fn all_in_scenarios_matrix() {
    for (name, stacks) in SCENARIOS {
        let pots = run_scenario(stacks);
        insta::with_settings!({
            snapshot_suffix => name,
        }, {
            assert_yaml_snapshot!(pots);
        });
    }
}
```

Each scenario produces a separate `.snap` file (`all_in_scenarios__matrix__SCENARIO_NAME.snap`). Reviewers run `cargo insta review` to accept or reject.

### Scenario Coverage

The 100+ scenarios MUST include:

- **Heads-up (2 players):** 5 cases (equal, unequal, all-in vs call, all-in vs fold, multi-street all-in)
- **3-handed:** 15 cases (all symmetric stacks, all-different, folder cases, tie cases)
- **4-handed:** 20 cases
- **5-9 handed:** 30 cases (full-ring scenarios)
- **10-handed:** 5 cases (max table)
- **Edge cases:** uncalled bets, exact-stack matches, all-in for less than min raise, all players all-in (no further action), tied showdowns with split pot remainders.

Programmatic generation: combine `n in 2..=10` × stack distributions × action sequences = thousands of candidate scenarios. Hand-curate the 100 most representative; the proptest layer covers the long tail.

---

## PyO3 cdylib + rlib Pattern

### Workspace Pattern

The PyO3 docs/discussions ([PyO3 Discussion #2271](https://github.com/PyO3/pyo3/discussions/2271)) recommend a workspace where:

1. **`poker-engine`** is `crate-type = ["rlib"]` only — pure Rust, all engine logic and tests live here.
2. **`poker-py`** is `crate-type = ["cdylib", "rlib"]` — wraps the engine for Python AND can be linked from other Rust tests.

The dual `["cdylib", "rlib"]` matters because on macOS, `cargo test` against an `extension-module`-featured cdylib fails to link. With both crate-types, `cargo test` uses the rlib and `maturin build` uses the cdylib.

### Cargo.toml

```toml
# poker-engine/Cargo.toml — Rust-only
[lib]
crate-type = ["rlib"]

# poker-py/Cargo.toml — Python + Rust
[lib]
name = "poker_py"
crate-type = ["cdylib", "rlib"]

[dependencies]
poker-engine = { path = "../poker-engine" }
pyo3 = { workspace = true }

[features]
default = []
extension-module = ["pyo3/extension-module"]
```

### lib.rs Layout (poker-py)

```rust
// rust/crates/poker-py/src/lib.rs
use pyo3::prelude::*;
use pyo3::create_exception;
use poker_engine::{Table, ValidationError, EngineError};

create_exception!(poker_py, PokerValidationError, pyo3::exceptions::PyValueError);
create_exception!(poker_py, PokerEngineError, pyo3::exceptions::PyRuntimeError);

#[pyclass(name = "Table")]
struct PyTable { inner: Table }

#[pymethods]
impl PyTable {
    #[new]
    fn new(/* ... */) -> PyResult<Self> { /* ... */ }

    fn apply(&mut self, action_dict: &PyDict) -> PyResult<()> {
        let action = parse_action(action_dict)?;
        self.inner.apply(action).map_err(map_engine_error)
    }
    // ... snapshot, replay, etc.
}

fn map_engine_error(e: poker_engine::Error) -> PyErr {
    match e {
        poker_engine::Error::Validation(v) => PokerValidationError::new_err(serde_json::to_string(&v).unwrap()),
        poker_engine::Error::Engine(e)     => PokerEngineError::new_err(e.to_string()),
        // ...
    }
}

#[pymodule]
fn poker_py(_py: Python, m: &PyModule) -> PyResult<()> {
    m.add_class::<PyTable>()?;
    m.add("PokerValidationError", _py.get_type::<PokerValidationError>())?;
    m.add("PokerEngineError",     _py.get_type::<PokerEngineError>())?;
    Ok(())
}
```

### Build Commands

```bash
# Local dev (installs into venv)
cd rust/crates/poker-py
maturin develop --features extension-module

# Production build
maturin build --release --features extension-module
```

---

## State of the Art

| Old Approach | Current Approach (2026) | When Changed | Impact |
|--------------|-------------------------|--------------|--------|
| `rand::thread_rng()` | `ChaCha20Rng::from_seed(...)` for any reproducible work | Always | Required for replay determinism (D-05). |
| `rand_chacha 0.3` | `rand_chacha 0.10` | Feb 2026 | API stable; `from_seed([u8; 32])` unchanged. |
| `rs-poker 3.0-beta` | `rs-poker 4.1.0` | Aug 2025 (4.0) → 2026 (4.1) | `Rankable` trait stabilized. CONTEXT.md is mid-research; planner should adopt 4.1.0. |
| `pyo3 0.22` | `pyo3 0.28.3` | April 2026 | Rust 1.83+ MSRV; `extension-module` feature still recommended for build-time only. |
| `thiserror 1.0` | `thiserror 2.0` | 2025 | Macro improvements; same surface API for our usage. |
| `getrandom 0.2/0.3` | `getrandom 0.4` | March 2026 | API now `getrandom::fill(&mut buf)`; old `getrandom::getrandom(&mut buf)` deprecated. |
| ad-hoc snapshot files | `insta` + `cargo-insta review` | Mature 2024 | Standard for Rust regression tests. |

**Deprecated/outdated:**
- **rs-poker 3.0-beta**: pre-stable; superseded.
- **`f32` chip math** (rs-poker arena pattern): unsafe for accumulating contributions — use `u64` cents.

---

## Common Pitfalls

(Mirrors `.planning/research/PITFALLS.md` §1, §3, §5, §8 with Phase 1-specific guidance.)

### Pitfall 1: Folded Players' Chips Vanish from Side Pot Calculation

**What goes wrong:** A naive side-pot algorithm tracks only "active" stacks; a folded player's contributed chips disappear.

**Why it happens:** Treating "folded" as "remove from pot."

**How to avoid:** `ContributionLog` is append-only and per-status. `compute_pots` peels from ALL non-zero contributions but excludes folded seats from `eligible`. (See §5 worked example.)

**Warning signs:** `sum(pots) != sum(contributions)`. Phase 1 MUST add a property test that verifies this invariant.

### Pitfall 2: Heads-Up Action Order Bug

**What goes wrong:** Preflop, the BTN (also SB) acts first in heads-up. Postflop, the BB acts first. n-player code that hardcodes "UTG = dealer + 3" produces wrong behavior at n=2.

**Why it happens:** Generic `(dealer + 3) % n` formula breaks at n=2.

**How to avoid:** Explicit `if n == 2` branch (D-06):
```rust
fn first_to_act_preflop(&self) -> usize {
    if self.seats.len() == 2 { self.dealer_idx } else { (self.dealer_idx + 3) % self.seats.len() }
}
fn first_to_act_postflop(&self) -> usize {
    if self.seats.len() == 2 { (self.dealer_idx + 1) % 2 } else { (self.dealer_idx + 1) % self.seats.len() }
}
```

**Warning signs:** Heads-up tests fail; n=3+ tests pass.

### Pitfall 3: Non-Deterministic Seed Generation

**What goes wrong:** Engine calls `thread_rng()` somewhere — replay reproduces a different deck.

**Why it happens:** Easy mistake in helper code.

**How to avoid:** D-05 + clippy `disallowed-methods` (file in §1). The single seed source is `getrandom::fill` called once per `HandStarted`. ALL other randomness flows through `ChaCha20Rng::from_seed(seed)` exposed via `RngSource`.

**Warning signs:** Property test `replay_invariance` fails; clippy lint output shows `disallowed-methods` violation.

### Pitfall 4: Floating-Point Chip Math

**What goes wrong:** Borrowing rs-poker's `f32` stacks. After 1000 hands, accumulated rounding errors turn 100.00 into 99.97.

**Why it happens:** Copying upstream pattern without checking.

**How to avoid:** `u64` for all chip amounts, in cents (or smallest-unit). Never `f32` or `f64`.

**Warning signs:** Test asserts use `assert_approx_eq!` instead of `assert_eq!`.

### Pitfall 5: Event Replay Drift on Schema Evolution

**What goes wrong:** Add a field to `Event::HandStarted`. Existing hand histories (Phase 2) fail to deserialize.

**Why it happens:** Strict serde defaults reject unknown fields.

**How to avoid:** `#[serde(default)]` on every nullable field; `#[serde(rename = "...", alias = "...")]` for backwards-compat aliases. D-11.

**Warning signs:** First Phase 2 schema migration breaks.

### Pitfall 6: rs-poker Version Drift

**What goes wrong:** CONTEXT.md says 3.0.0-beta.30; actual stable is 4.1.0. Implementing against beta produces type-mismatch when 4.x is installed.

**Why it happens:** CONTEXT.md was researched at a specific point.

**How to avoid:** Pin 4.1.0 in `[workspace.dependencies]`. Centralize the rs-poker import in `eval/rs_poker.rs` so future drift touches one file.

**Warning signs:** `cargo check` fails on `Hand::new_from_str` not found, or similar.

### Pitfall 7: Mid-Hand Crash Loses the Seed

**What goes wrong:** Server crashes between `HandStarted` and `HandCompleted`. Seed was in memory only. On recovery, the in-flight hand can never be replayed because the seed is gone.

**Why it happens:** Phase 1 deliberately doesn't persist the seed (privacy).

**How to avoid (Phase 1):** Document the trade-off. On recovery, abandon in-flight hands and refund all contributions. Phase 2 will add encrypted-seed persistence.

**Warning signs:** None at unit-test scope; surfaces in Phase 2 integration.

---

## Code Examples (Verified Patterns)

### 1. Card Type and Encoding

```rust
// state/card.rs
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct Card(pub u8);  // 0..52; (rank * 4 + suit) or similar canonical encoding

impl Card {
    pub fn rank(self) -> u8 { self.0 / 4 }   // 0=2, 1=3, ..., 12=A
    pub fn suit(self) -> u8 { self.0 % 4 }   // 0=clubs, 1=diamonds, 2=hearts, 3=spades
}
```

### 2. Deck Build + Shuffle (Single RNG Path)

```rust
// state/table.rs
fn build_and_shuffle_deck(rng: &mut dyn RngSource) -> VecDeque<Card> {
    let mut deck: Vec<Card> = (0..52).map(Card).collect();
    // Fisher-Yates shuffle using our RngSource
    for i in (1..deck.len()).rev() {
        let j = (rng.next_u64() % (i + 1) as u64) as usize;
        deck.swap(i, j);
    }
    deck.into()
}
```

### 3. Apply Function (Sole Mutator)

```rust
// events/apply.rs
pub fn apply(table: &mut Table, event: &Event) -> Result<(), EngineError> {
    use Event::*;
    match event {
        HandStarted { hand_id, config, seat_assignments, dealer_idx, seed_hash, .. } => {
            table.hand_id = *hand_id;
            table.dealer_idx = *dealer_idx;
            table.committed_seed_hash = Some(*seed_hash);
            // ... seat the players ...
        }
        ActionApplied { seat, action, contribution_delta, resulting_status, .. } => {
            let seat_ref = &mut table.seats[*seat];
            seat_ref.stack -= contribution_delta;
            seat_ref.commitment += contribution_delta;
            seat_ref.status = resulting_status.clone();
            table.contributions.entries.push(ContributionEntry {
                seat: *seat,
                amount: *contribution_delta,
                street: table.street,
                status_at_contribution: ContributionStatus::from(resulting_status),
            });
            // advance action_idx
            table.action_idx = next_active_seat(&table.seats, table.action_idx);
        }
        StreetAdvanced { to, board_cards_revealed, .. } => {
            table.street = *to;
            table.board.extend(board_cards_revealed);
            table.action_idx = first_to_act_postflop(table);
        }
        HandCompleted { revealed_seed, .. } => {
            table.revealed_seed = Some(*revealed_seed);
            // verify hash matches (defensive)
            let computed: [u8; 32] = sha2::Sha256::digest(revealed_seed).into();
            if Some(computed) != table.committed_seed_hash {
                return Err(EngineError::SeedHashMismatch);
            }
        }
        // ... other variants ...
    }
    table.events.push(event.clone());
    Ok(())
}
```

---

## Open Questions

### 1. Exact preflop heads-up action order

**What we know:** D-06 says single `if n == 2` branch handles heads-up. Standard rule: BTN/SB acts first preflop, BB acts first postflop.

**What's unclear:** Whether to encode this as `dealer_idx` (BTN=SB heads-up) or with explicit position roles. The existing engine (`rust/crates/poker-engine/src/lib.rs:88`) treats `dealer_button` as a seat index.

**Recommendation:** Follow rs-poker arena pattern — keep `dealer_idx: usize`. Add `fn first_to_act_preflop(&self) -> usize` and `fn first_to_act_postflop(&self) -> usize` with explicit n==2 branch. Document the rule in a comment.

### 2. Tied-hand remainder distribution rule

**What we know:** Standard rule is "remainder cents go to first eligible seat clockwise from button."

**What's unclear:** Should this be configurable per variant? (E.g., some house rules give remainder to highest hand by suit.)

**Recommendation:** Hard-code "first left of button" for NLH. Make `settle_pots` a `GameVariant` method so future variants override if needed.

### 3. Seed persistence strategy across crash

**What we know:** D-05 commits seed; but if server crashes mid-hand, the seed is lost (memory only).

**What's unclear:** Do we attempt to encrypt-and-persist? Or abandon in-flight hands?

**Recommendation:** **Phase 1: abandon and refund.** Document this as a known limitation. Phase 2 will introduce encrypted-seed persistence with key separation. Adding now violates D-12 (no persistence in engine) and bloats the API.

### 4. Card encoding compatibility with rs-poker

**What we know:** rs-poker uses its own Card type. Our Card is a `u8` (0..52).

**What's unclear:** Best translation function — adapter or shared trait?

**Recommendation:** Adapter pattern in `eval/rs_poker.rs`. One function `to_rs_card(Card) -> rs_poker::core::Card`. Centralizes the dependency. Future rs-poker upgrade touches one file.

### 5. Whether `Table` should hold `Box<dyn GameVariant>` or a generic parameter

**What we know:** Trait object enables runtime variant choice (good for Phase 2 server hosting multiple variants per server). Generic is more zero-cost.

**Recommendation:** **Trait object.** D-12 says runtime-agnostic; Phase 2 will host different variants on different tables, runtime variant selection is required. Performance overhead is negligible (one virtual call per `apply()`; the algorithm work is the bottleneck).

### 6. Error facade ergonomics

**What we know:** D-10 says per-module errors + crate facade.

**What's unclear:** Whether to require callers to match on `Error::Validation(_) | Error::Engine(_) | Error::Rng(_)` or expose convenience predicates.

**Recommendation:** Use `thiserror`'s `#[from]` to compose. Add `Error::is_validation() -> bool` and `Error::as_validation() -> Option<&ValidationError>` for ergonomic checking. PyO3 binding crate maps via match.

---

## Environment Availability

Phase 1 is mostly code-only with a Rust toolchain. Rust 1.94 is already installed (CLAUDE.md). Required cargo subcommand:

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Rust toolchain | All compilation | ✓ | 1.94.0 | — |
| Cargo | Build | ✓ | 1.94.0 | — |
| `cargo-insta` (binary) | TEST-01 review workflow | Unknown | — | `cargo install cargo-insta` (1-time) |
| Python 3.12 | poker-py PyO3 wrapper | ✓ | 3.12.10 | — |
| `maturin` (build tool) | poker-py Python build | ✓ | 1.12.6 | — |

**Missing dependencies with no fallback:** none.

**Missing dependencies with fallback:** `cargo-insta` — Wave 0 should include `cargo install cargo-insta` as a dev setup step.

---

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | Rust's built-in `#[test]` + proptest 1.11 + insta 1.47 + criterion 0.8 |
| Config file | `rust/Cargo.toml` (workspace `[dev-dependencies]`); per-test annotations |
| Quick run command | `cargo test -p poker-engine` (workspace; runs unit + integration; skips `#[ignore]`) |
| Full suite command | `cargo test -p poker-engine -- --include-ignored && cargo bench -p poker-engine` |
| Insta review (manual gate) | `cargo insta review` (after `cargo test`) |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| **ENGINE-01** | 2-10 player tables; positions tracked | proptest + unit | `cargo test -p poker-engine action_ordering` | ❌ Wave 0 |
| **ENGINE-02** | Side pot correctness | proptest + insta | `cargo test -p poker-engine all_in_scenarios` | ❌ Wave 0 |
| **ENGINE-03** | Pot distribution incl. ties/splits | unit + insta | `cargo test -p poker-engine pot_distribution` | ❌ Wave 0 |
| **ENGINE-04** | Cryptographic RNG | unit | `cargo test -p poker-engine rng::commit::tests` | ❌ Wave 0 |
| **ENGINE-05** | Hand ranking deterministic | exhaustive (`#[ignore]` for fast CI) | `cargo test -p poker-engine exhaustive_eval -- --ignored` | ❌ Wave 0 |
| **ENGINE-06** | Action order respects position + street | proptest | `cargo test -p poker-engine action_ordering` | ❌ Wave 0 |
| **ENGINE-07** | Replay determinism | proptest | `cargo test -p poker-engine replay_invariance` | ❌ Wave 0 |
| **ENGINE-08** | Action validation rejects illegal | unit per rule | `cargo test -p poker-engine validation::rules` | ❌ Wave 0 |
| **TEST-01** | 100+ all-in scenarios | insta snapshot matrix | `cargo test -p poker-engine all_in_scenarios && cargo insta review` | ❌ Wave 0 |
| **TEST-02** | All 2,598,960 5-card hands rank correctly | exhaustive enum | `cargo test -p poker-engine exhaustive_eval -- --ignored` | ❌ Wave 0 |
| **TEST-07** | RNG bias / 10K-hand entropy | criterion + statistical assertion | `cargo bench -p poker-engine -- entropy` | ❌ Wave 0 |

### Sampling Rate

- **Per task commit:** `cargo test -p poker-engine` (skips `#[ignore]`; runs in seconds)
- **Per wave merge:** `cargo test -p poker-engine -- --include-ignored && cargo bench -p poker-engine` (full suite incl. exhaustive enum + benchmarks; minutes)
- **Phase gate:** Full suite green + `cargo insta review` reviewed and accepted before `/gsd:verify-work`.

### Wave 0 Gaps

- [ ] Add `[dev-dependencies]` for `proptest`, `insta`, `criterion` to `poker-engine/Cargo.toml`
- [ ] Install `cargo-insta` binary (`cargo install cargo-insta`)
- [ ] Create `rust/crates/poker-engine/tests/` directory with empty stub files for: `all_in_scenarios.rs`, `replay_invariance.rs`, `pot_conservation.rs`, `action_ordering.rs`, `exhaustive_eval.rs`, `pot_distribution.rs`
- [ ] Create `rust/crates/poker-engine/benches/engine.rs` (criterion harness)
- [ ] Create `rust/clippy.toml` with `disallowed-methods` config (D-05 enforcement)
- [ ] Create `rust/rustfmt.toml` (default 4-space, edition 2021)
- [ ] Add `[[bench]]` entry to `poker-engine/Cargo.toml` (`harness = false`)

### Validation Approach Summary by Requirement

- **proptest** is the default for any "for all valid inputs, this property holds" claim — pot conservation, replay invariance, action order, no-double-spending. Calibrate `cases = 256` for fast CI; `cases = 4096` behind a `slow_proptests` feature flag.
- **insta** is for golden tests — TEST-01's curated 100+ scenarios. Each scenario produces a `.snap` reviewed manually. Future regressions surface as snapshot diffs.
- **Exhaustive enumeration** is for one-shot complete coverage — TEST-02's 2.6M 5-card hands. Behind `#[ignore]`, runs ~minutes; gate before phase merge, not on every commit.
- **criterion** is for performance budgets and statistical claims — TEST-07's entropy audit (10K hands → χ² test against uniform distribution) and the engine's hot-path benchmarks (target: < 1µs per `apply`).
- **Manual verification** is reserved for nothing in Phase 1 — all 11 requirements are automatable.

---

## Sources

### Primary (HIGH confidence — direct API/version verification)

- [crates.io: rs-poker 4.1.0 release info](https://crates.io/crates/rs-poker) — version, license, MSRV
- [docs.rs: rs-poker 4.1.0 Rankable trait](https://docs.rs/rs-poker/4.1.0/rs_poker/core/trait.Rankable.html) — public API for hand evaluation
- [GitHub: rs-poker arena/game_state.rs](https://github.com/elliottneilclark/rs-poker/blob/master/src/arena/game_state.rs) — seat-index pattern reference
- [crates.io: pyo3 0.28.3 release info](https://crates.io/crates/pyo3) — version, MSRV
- [crates.io: rand_chacha 0.10.0](https://crates.io/crates/rand_chacha) — version, MSRV
- [crates.io: getrandom 0.4.2](https://crates.io/crates/getrandom)
- [crates.io: sha2 0.11.0](https://crates.io/crates/sha2)
- [crates.io: thiserror 2.0.18](https://crates.io/crates/thiserror)
- [crates.io: rmp-serde 1.3.1](https://crates.io/crates/rmp-serde)
- [crates.io: proptest 1.11.0](https://crates.io/crates/proptest)
- [crates.io: insta 1.47.2](https://crates.io/crates/insta)
- [crates.io: criterion 0.8.2](https://crates.io/crates/criterion)
- [PyO3 GitHub Discussion #2271: workspace pattern](https://github.com/PyO3/pyo3/discussions/2271) — recommended cdylib+rlib structure
- [docs.rs: insta latest](https://docs.rs/insta/latest/insta/) — snapshot file organization, formats, review workflow

### Secondary (MEDIUM confidence — domain knowledge cross-referenced with multiple sources)

- [PokerListings: side pot calculator](https://www.pokerlistings.com/poker-tools/poker-side-pot-calculator) — canonical multi-way all-in algorithm
- [Borgata: side pot guide](https://www.borgataonline.com/en/blog/what-are-side-pots-poker-how-to-calculate/) — algorithmic walkthrough
- [Quora: side pot algorithms](https://www.quora.com/What-are-some-algorithms-for-handling-side-pots-in-Texas-Hold-Em) — implementation references
- [Pokerology: provably fair](https://www.pokerology.com/casinos/provably-fair/) — commit-reveal protocol context
- [Gamingtec: provably fair gambling](https://gamingtec.com/news/provably-fair-explained) — SHA-256 commit-reveal mechanics
- [Building provably fair games (TouMaili)](https://mailtoui.com/building-provably-fair-casino-games-implementing-cryptographic-rng-in-javascript/) — implementation guide

### Project-Internal (HIGH confidence — read directly)

- `.planning/phases/01-game-engine-generalization/01-CONTEXT.md` — 12 locked decisions
- `.planning/REQUIREMENTS.md` — ENGINE-01..08, TEST-01, 02, 07
- `.planning/research/PITFALLS.md` §1, §3, §5, §8 — phase-specific pitfalls
- `.planning/research/SUMMARY.md` — tech stack convergence
- `rust/crates/poker-core/src/lib.rs` — existing type shapes
- `rust/crates/poker-api/src/lib.rs` — existing event/snapshot shapes
- `rust/crates/poker-engine/src/lib.rs` — existing 359-line Table reference
- `rust/crates/poker-variants/src/lib.rs` — existing GameVariant trait shape
- `CLAUDE.md` — project conventions, toolchain pins

### Tertiary (LOW confidence — flagged for verification during implementation)

- LogRocket: Property-based testing in Rust with Proptest — strategies pattern
- Sling Academy: proptest crate guide — vec strategy patterns
- (Negative claim verification: no current PokerStars/GGPoker public commit-reveal protocol spec — they audit privately. Our open-source equivalent is documented in §6.)

---

## Metadata

**Confidence breakdown:**

- **Standard stack** — HIGH. Every version verified against crates.io 2026-04-30. Two CONTEXT.md versions are out-of-date (rs-poker 3.0-beta → 4.1.0; pyo3 0.22 → 0.28.3); recommend planner update.
- **Architecture (modules, dependency graph, traits)** — HIGH. Patterns mirror rs-poker arena and PyO3 canonical workspace; specific rule list derived from CONTEXT.md decisions.
- **Side pot algorithm** — HIGH. Canonical algorithm cross-verified against 4 independent sources; worked example walks through the folder-stranded-chips edge case.
- **Commit-reveal protocol** — MEDIUM-HIGH. SHA-256 + ChaCha20 with hash-then-reveal is well-documented in the provably-fair literature; the exact PokerStars implementation is private (proprietary) but our open-source equivalent is sound.
- **rs-poker integration** — HIGH for the Rankable trait usage; MEDIUM for the version delta (CONTEXT pins 3.0-beta but 4.1.0 is current — a deliberate research-time correction).
- **proptest / insta / criterion patterns** — HIGH. Standard usage; documented patterns from official docs and 2025-2026 community blog posts.
- **Pitfalls** — HIGH. Mirrors `PITFALLS.md` plus 3 Phase-1-specific additions (rs-poker version drift, mid-hand seed loss, floating-point chip math).

**Research date:** 2026-04-30
**Valid until:** 2026-05-30 (30 days; stack is stable but version drift on patch releases is normal). Re-verify rs-poker version pinning if planner-to-implementer gap exceeds 30 days.
