# Phase 1: Game Engine Generalization - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-05-01
**Phase:** 01-game-engine-generalization
**Areas discussed:** State Model, Side Pot Algorithm, Variant Extensibility, Hand Evaluator, RNG/Determinism, Position Abstraction, Action Validation, Workspace Structure, Testing Strategy, Error Model, Serialization, Concurrency

---

## State Model Architecture

| Option | Description | Selected |
|--------|-------------|----------|
| Pure mutable Table struct | In-place updates; matches existing 359-line code; no replay without external logging | |
| Pure event-sourced | State derived from event fold; replay by construction; recompute on every read | |
| Hybrid: mutable + event log | Single apply(&mut Table, &Event) function; events are canonical wire/training format | ✓ |
| Command pattern with reversible ops | Time-travel debugging via undo | |

**User's choice:** Hybrid: mutable + event log (Recommended)
**Notes:** Existing `events: Vec<ReplayEvent>` field already points this way; user agreed with formalizing as architectural contract.

---

## Side Pot Algorithm

| Option | Description | Selected |
|--------|-------------|----------|
| On-demand from contribution log | Pure function over per-player ledger; computed at showdown; matches PokerEval | ✓ |
| Pot-layer model with derived view | Layered pots + derived view from contribution log | |
| Pure pot-layer model | Mutable layered pots updated incrementally | |

**User's choice:** On-demand from contribution log (Recommended)
**Notes:** Identified as highest-risk logic; pure-function approach is most defect-resistant.

---

## Variant Extensibility

| Option | Description | Selected |
|--------|-------------|----------|
| Pluggable variant trait, NLH-only impl | Build trait seams from day 1; ship only NLH; v2 variants additive | ✓ |
| NLH-focused, refactor for v2 | Concrete, fastest; refactor when adding PLO/short-deck | |
| Multi-variant from start | Build NLH + PLO + short-deck simultaneously | |

**User's choice:** Pluggable variant trait, NLH-only impl (Recommended)
**Notes:** Variants are confirmed product commitment; YAGNI doesn't apply. Reference codebase has GameVariant trait shape to borrow.

---

## Hand Evaluator

| Option | Description | Selected |
|--------|-------------|----------|
| Hybrid: rs-poker prod + custom test verifier | Fast path + independent Cactus-Kev verifier in tests | |
| rs-poker only | Trust upstream; satisfies TEST-02 (verified library) | ✓ |
| Custom 5-card evaluator only | Build from scratch; zero deps | |
| aya_poker | Perfect-hash lookup crate | |

**User's choice:** rs-poker only
**Notes:** Departed from advisor's hybrid recommendation. Trust assumption noted in CONTEXT.md specifics.

---

## RNG / Determinism Strategy

| Option | Description | Selected |
|--------|-------------|----------|
| Hybrid: RngSource trait + single-seed default | ChaCha20Rng default; trait seam for v2 commit-reveal; clippy enforcement | |
| Single seed per hand only | Simplest; one seed in HandStarted event | |
| Per-operation seeds (substreams) | Stable across engine refactors; more API surface | |
| Commit-reveal from day 1 | Multi-party fairness; significant protocol overhead | ✓ |

**Follow-up question (commit-reveal flavor):**

| Option | Description | Selected |
|--------|-------------|----------|
| Simple hash commit (XOR all player entropies) | Each player commits hash(entropy); reveal; XOR-combine | |
| Full Mental Poker (Barnett-Smart shuffles) | Trustless cryptographic shuffle | |
| Server-side commit-reveal | Server commits SHA-256(seed); reveals after; clients verify | (interpreted as user's choice) |
| Other (free text) | | |

**User's free-text response:** "whatever is standard in production"
**Resolution:** Server-side commit-reveal is the production standard (PokerStars / GGPoker model). Mental Poker is academic/blockchain niche.

---

## Position Abstraction

| Option | Description | Selected |
|--------|-------------|----------|
| Hybrid: seat-index canonical + derived Position | dealer_idx + modular arithmetic; Position::of() helper | |
| Pure seat-index (rs-poker style) | Just seat numbers + button index; named positions only externally | ✓ |
| Named Position enum as primary | BTN/SB/BB/UTG enum first-class; seat as secondary | |

**User's choice:** Pure seat-index (rs-poker style)
**Notes:** Lighter than hybrid; matches rs-poker convention.

---

## Action Validation Pipeline

| Option | Description | Selected |
|--------|-------------|----------|
| Validator with composable Rule trait | Validate→Result<ValidatedAction>; apply consumes pre-validated | ✓ (after reconsideration) |
| Inline in apply() | Single source of truth; validation tangled with mutation | |
| Type-state pattern | Illegal states unrepresentable at compile time | (initial choice) |

**Initial choice:** Type-state pattern
**Follow-up question:** Surfaced conflicts with hybrid event-log replay (state types must be reconstructed) and pluggable variants (can't easily swap rules at runtime). User reconsidered.

| Follow-up Option | Selected |
|------------------|----------|
| Type-state for street transitions only + Validator for action rules | |
| Full type-state including action rules; accept variant constraints | |
| Reconsider — use composable Validator | ✓ |
| Type-state for game flow + dynamic dispatch for variant rules | |

**User's final choice:** Validator with composable Rule trait (Recommended)
**Notes:** Discussed reconsideration trail; preserved in specifics section of CONTEXT.md.

---

## Workspace / Crate Structure

| Option | Description | Selected |
|--------|-------------|----------|
| 2-crate: poker-engine (rlib) + poker-py (cdylib) | PyO3 canonical pattern; modules inside engine for future extraction | (interpreted as user's choice) |
| Single-crate monolith | One crate; defer PyO3 split until Phase 2 | |
| 3-4 crate split (core + engine + variants + py) | Enforce variant boundary upfront | |
| Keep existing 8-crate structure | Reuse current scaffolding | |

**User's free-text response:** "Keep whatever is best for production"
**Resolution:** 2-crate split is the canonical PyO3 production pattern; recorded as the choice.

---

## Testing Strategy

| Option | Description | Selected |
|--------|-------------|----------|
| Layered: proptest + insta + exhaustive + criterion | Each tool covers a different invariant | ✓ |
| Just proptest for invariants | Property tests as primary | |
| Just unit tests + insta snapshots | Conservative: handcrafted + snapshots | |
| Add pokereval-rs canonical comparison too | Layered + differential testing against C library | |

**User's choice:** Layered: proptest + insta + exhaustive + criterion (Recommended)
**Notes:** Aligned with bulletproof requirement.

---

## Error Model

| Option | Description | Selected |
|--------|-------------|----------|
| ValidationError + EngineError split | Structured (Serialize) validation + non-serializable engine | |
| Single global Error enum | One thiserror enum for everything | |
| Per-module thiserror enums + facade | Strong boundaries, more boilerplate | ✓ |
| anyhow everywhere | Untyped errors; not recommended for library | |

**User's choice:** Per-module thiserror enums + crate-level facade
**Notes:** Departed from advisor's split-error recommendation in favor of stronger module boundaries. CONTEXT.md captures both: per-module enums own their errors, but `validation::ValidationError` still derives Serialize for UI surfacing.

---

## Serialization Format

| Option | Description | Selected |
|--------|-------------|----------|
| Dual: JSON storage + MessagePack WS | JSONB queryable; rmp-serde for compact wire; single serde derive | ✓ |
| JSON only (serde_json) | Simplest; defer MessagePack to Phase 2 | |
| MessagePack only (rmp-serde) | Compact everywhere; less debuggable | |
| Protobuf (prost) | Cross-language schema; more friction | |

**User's choice:** Dual: JSON storage + MessagePack WS (Recommended)
**Notes:** Both codecs implemented in Phase 1; consumers choose per use case in Phase 2.

---

## Concurrency Model

| Option | Description | Selected |
|--------|-------------|----------|
| Runtime-agnostic sync (Send + no locks) | Engine has zero runtime deps; callers build actor/parallel layer | ✓ |
| Tokio actor per table baked into engine | Idiomatic for server; awkward for batch training | |
| Arc<Mutex<Table>> shared state | Simple but high risk under async | |

**User's choice:** Runtime-agnostic sync (Recommended)
**Notes:** Preserves Phase 2 (tokio actor) and Phase 4 (rayon batch) flexibility.

---

## Claude's Discretion

Areas where the planner has flexibility:
- Exact module organization within `poker-engine` (state/, variants/, eval/, validation/, events/, rng/)
- Specific `Event` enum variants and field names
- Internal data structures for `Table` (Vec vs SmallVec for players, etc.)
- Logging/tracing strategy (tracing crate vs log)
- proptest strategy depths and case counts

## Deferred Ideas

- Multi-party Mental Poker commit-reveal (trait seam preserves upgrade path)
- Custom 5-card hand evaluator as test oracle (reconsider if rs-poker regresses)
- Type-state pattern for street transitions (reconsider if compile-time safety becomes recurring bug source)
- CFR / poker-cfr crate (Phase 4)
- Action abstractions (Phase 4)
- PLO, short-deck, mixed games (v2)
- Tournament logic (v2)
- Hand history persistence schema (Phase 2)
- WebSocket protocol design (Phase 2)
- Agent API contract (Phase 4)
