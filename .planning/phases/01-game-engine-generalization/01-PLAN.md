---
phase: 01-game-engine-generalization
plan: 01
type: execute
wave: 0
depends_on: []
files_modified:
  - rust/Cargo.toml
  - rust/clippy.toml
  - rust/rustfmt.toml
  - rust/crates/poker-engine/Cargo.toml
  - rust/crates/poker-engine/src/lib.rs
  - rust/crates/poker-engine/tests/all_in_scenarios.rs
  - rust/crates/poker-engine/tests/replay_invariance.rs
  - rust/crates/poker-engine/tests/pot_conservation.rs
  - rust/crates/poker-engine/tests/action_ordering.rs
  - rust/crates/poker-engine/tests/exhaustive_eval.rs
  - rust/crates/poker-engine/tests/pot_distribution.rs
  - rust/crates/poker-engine/tests/rng_commit.rs
  - rust/crates/poker-engine/tests/validation_rules.rs
  - rust/crates/poker-engine/benches/engine.rs
  - rust/crates/poker-py/Cargo.toml
  - rust/crates/poker-py/src/lib.rs
  - python/pyproject.toml
autonomous: true
requirements: [TEST-01, TEST-02, TEST-07]
must_haves:
  truths:
    - "Workspace compiles cleanly with 2 members (poker-engine, poker-py)"
    - "cargo test -p poker-engine runs (zero tests pass) without errors"
    - "clippy.toml disallows thread_rng() and rand::rng() in engine code"
    - "rustfmt.toml is present and applied with default 4-space style"
    - "criterion bench harness compiles (cargo bench -p poker-engine --no-run)"
  artifacts:
    - path: "rust/Cargo.toml"
      provides: "Workspace manifest with 2 members and centralized [workspace.dependencies]"
      contains: "members = [\"crates/poker-engine\", \"crates/poker-py\"]"
    - path: "rust/clippy.toml"
      provides: "D-05 RNG enforcement"
      contains: "disallowed-methods"
    - path: "rust/crates/poker-engine/Cargo.toml"
      provides: "rlib crate with all engine dependencies + dev-deps"
      contains: "crate-type = [\"rlib\"]"
    - path: "rust/crates/poker-py/Cargo.toml"
      provides: "cdylib + rlib crate for PyO3 bindings"
      contains: "crate-type = [\"cdylib\", \"rlib\"]"
    - path: "rust/crates/poker-engine/benches/engine.rs"
      provides: "criterion harness stub"
      contains: "criterion_main"
  key_links:
    - from: "rust/crates/poker-engine/Cargo.toml"
      to: "rust/Cargo.toml"
      via: "workspace = true on every dependency"
      pattern: "\\{ workspace = true \\}"
    - from: "rust/crates/poker-py/Cargo.toml"
      to: "rust/crates/poker-engine"
      via: "path dependency"
      pattern: "path = \"\\.\\./poker-engine\""
---

<objective>
Establish the new 2-crate Rust workspace (poker-engine + poker-py) with all dependency pins, lints, formatter config, test/bench scaffolding, and stub source files. This is the foundation for every subsequent plan.

Purpose: Every other plan in this phase depends on having the workspace, dev-dependencies (proptest, insta, criterion), clippy enforcement of D-05 RNG rules, and empty test stub files in place. This Wave-0 plan removes infrastructure ambiguity from later waves.

Output: A buildable empty workspace where `cargo build -p poker-engine` succeeds with zero source code, `cargo test -p poker-engine` succeeds with zero tests, and `cargo bench -p poker-engine --no-run` compiles a criterion harness.
</objective>

<execution_context>
@$HOME/.claude/get-shit-done/workflows/execute-plan.md
@$HOME/.claude/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/phases/01-game-engine-generalization/01-CONTEXT.md
@.planning/phases/01-game-engine-generalization/01-RESEARCH.md
@.planning/phases/01-game-engine-generalization/01-VALIDATION.md
@.planning/research/PITFALLS.md

# Reference codebase (DO NOT modify these — only consult for type shapes):
@rust/crates/poker-core/src/lib.rs
@rust/crates/poker-engine/src/lib.rs

<interfaces>
<!-- The new poker-engine crate has NO existing types yet. -->
<!-- Reference type shapes from rust/crates/poker-core/src/lib.rs (for borrowing): -->

```rust
// Existing reference (DO NOT carry forward verbatim):
pub enum Street { Preflop, Flop, Turn, River, Showdown }
pub enum PlayerStatus { Waiting, Active, Folded, AllIn, Out }
pub enum ActionChoice { Fold, Check, Call, Bet(u32), Raise(u32) }
pub enum BettingLimit { NoLimit, PotLimit }
pub struct PlayerState { seat: usize, stack: u32, ... }
pub struct TableConfig { variant: String, seat_count: usize, small_blind: u32, ... }
```

The new crate at `rust/crates/poker-engine/src/lib.rs` MUST be created fresh (do not copy these). This Wave-0 task only stubs `pub fn placeholder() {}` — actual types come in Plan 02.
</interfaces>

**Important version notes (RESEARCH.md §11 verified 2026-04-30, with B-1/B-2 corrections from plan-checker):**
- rs-poker = "4.1.0" (NOT 3.0.0-beta.30 from CONTEXT.md — that was outdated)
- pyo3 = "0.28" (NOT 0.22)
- rand_chacha = "0.10" (NOT 0.9)
- **getrandom = "0.3"** (NOT 0.4 — `getrandom 0.4.x` removed the `fill()` function we use; pin to 0.3.x which has `getrandom::fill()`. CORRECTED FROM B-1.)
- **rand_core: NOT a direct workspace dep** (CORRECTED FROM B-2 — let `rand_chacha` pull it transitively to avoid duplicate-version conflicts; verified via `cargo tree -d`)
- sha2 = "0.11"
- thiserror = "2.0"
- rmp-serde = "1.3"
- proptest = "1.11"
- insta = "1.47"
- criterion = "0.8"

**Pitfall numbering glossary (used throughout these plans):** All "Pitfall N" references map to `.planning/research/PITFALLS.md` canonical numbering (§1=simultaneous all-in, §3=side-pot bugs, §5=RNG vulnerability, §8=action order, §13=rounding). Pitfall references in plans use the canonical numbers.
</context>

<tasks>

<task type="auto">
  <name>Task 1: Create workspace root files (Cargo.toml, clippy.toml, rustfmt.toml)</name>
  <files>rust/Cargo.toml, rust/clippy.toml, rust/rustfmt.toml</files>
  <read_first>
    - rust/Cargo.toml (current 8-crate workspace — REPLACE entirely with new 2-crate workspace)
    - .planning/phases/01-game-engine-generalization/01-RESEARCH.md (§ "Standard Stack" — exact version table)
    - CLAUDE.md (toolchain pins: rustc 1.94.0, edition 2021)
  </read_first>
  <action>
**Replace** `rust/Cargo.toml` with this exact content (the existing 8-crate workspace will be left to wither; new code lives in poker-engine and poker-py only):

```toml
[workspace]
members = ["crates/poker-engine", "crates/poker-py"]
resolver = "2"

[workspace.package]
edition = "2021"
rust-version = "1.94"

[workspace.dependencies]
rs-poker = "4.1.0"
rand_chacha = "0.10"
# rand_core: pulled transitively from rand_chacha. Do NOT add as direct dep (B-2: avoids duplicate-version conflicts).
getrandom = "0.3"
# NOTE: getrandom 0.3 has the `fill()` function we use. Do NOT upgrade to 0.4 without renaming all `getrandom::fill` calls (B-1).
sha2 = "0.11"
serde = { version = "1.0", features = ["derive"] }
serde_json = "1.0"
rmp-serde = "1.3"
thiserror = "2.0"
proptest = "1.11"
insta = { version = "1.47", features = ["yaml", "json"] }
criterion = "0.8"
pyo3 = "0.28"
```

**Create** `rust/clippy.toml` with EXACT content (D-05 enforcement per CONTEXT.md — engine code must NEVER call `thread_rng()` or `rand::rng()`):

```toml
disallowed-methods = [
    { path = "rand::thread_rng", reason = "Engine RNG must flow through RngSource (D-05)" },
    { path = "rand::rng", reason = "Engine RNG must flow through RngSource (D-05)" },
]
```

**Create** `rust/rustfmt.toml` with EXACT content (default style, 4-space, edition 2021):

```toml
edition = "2021"
tab_spaces = 4
max_width = 100
```

**Verify** by running `cd rust && cargo metadata --no-deps --format-version 1 | grep workspace_root` — must succeed (workspace parses).

**Verify dep dedup (B-2):** Run `cd rust && cargo tree -d 2>&1` — output must NOT contain duplicate `rand_core` versions. If it does, downgrade `rand_chacha` to a version compatible with the rest of the dep tree, or unify via `[patch]` section.

**NOTE on existing crates:** The other 6 crates (poker-core, poker-api, poker-cfr, poker-cli, poker-abstractions, poker-variants) are DROPPED from the workspace `members` list. They remain on disk for reference but are no longer compiled as workspace members.
  </action>
  <verify>
    <automated>cd rust && cargo metadata --no-deps --format-version 1 > /dev/null 2>&1 && grep -q "rs-poker = \"4.1.0\"" Cargo.toml && grep -q "thread_rng" clippy.toml && grep -q "edition = \"2021\"" rustfmt.toml && ! cargo tree -d 2>/dev/null | grep -q "rand_core"</automated>
  </verify>
  <done>
    - rust/Cargo.toml lists exactly 2 members (poker-engine, poker-py)
    - rust/Cargo.toml [workspace.dependencies] contains rs-poker = "4.1.0", pyo3 = "0.28", rand_chacha = "0.10", getrandom = "0.3", sha2 = "0.11", thiserror = "2.0", proptest = "1.11", insta = "1.47", criterion = "0.8"
    - rust/Cargo.toml does NOT contain `rand_core` as a direct workspace dependency (B-2)
    - rust/clippy.toml contains "rand::thread_rng" and "rand::rng" in disallowed-methods
    - rust/rustfmt.toml exists with edition = "2021"
    - `cargo metadata` succeeds (workspace parses)
    - `cargo tree -d` shows zero duplicates of `rand_core` (B-2)
  </done>
</task>

<task type="auto">
  <name>Task 2: Create poker-engine crate skeleton with all stub modules, test files, and bench harness</name>
  <files>
    rust/crates/poker-engine/Cargo.toml,
    rust/crates/poker-engine/src/lib.rs,
    rust/crates/poker-engine/tests/all_in_scenarios.rs,
    rust/crates/poker-engine/tests/replay_invariance.rs,
    rust/crates/poker-engine/tests/pot_conservation.rs,
    rust/crates/poker-engine/tests/action_ordering.rs,
    rust/crates/poker-engine/tests/exhaustive_eval.rs,
    rust/crates/poker-engine/tests/pot_distribution.rs,
    rust/crates/poker-engine/tests/rng_commit.rs,
    rust/crates/poker-engine/tests/validation_rules.rs,
    rust/crates/poker-engine/benches/engine.rs
  </files>
  <read_first>
    - .planning/phases/01-game-engine-generalization/01-RESEARCH.md (§ "Recommended Project Structure" — module layout)
    - .planning/phases/01-game-engine-generalization/01-VALIDATION.md (Wave 0 Requirements list)
    - rust/Cargo.toml (Task 1 — workspace dependencies must be set first)
  </read_first>
  <action>
**Create** `rust/crates/poker-engine/Cargo.toml` with EXACT content:

```toml
[package]
name = "poker-engine"
version = "0.1.0"
edition.workspace = true
rust-version.workspace = true

[lib]
crate-type = ["rlib"]

[features]
# test-helpers: M-2 fix — enables pub `Table::test_with_stacks` for cross-crate integration tests.
# Internal `cargo test` enables it automatically via [dev-dependencies] self-include below.
test-helpers = []

[dependencies]
rs-poker = { workspace = true }
rand_chacha = { workspace = true }
# rand_core: NOT a direct dep (B-2). Re-exported via rand_chacha::rand_core.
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
# Self-dep with test-helpers feature enabled — lets integration tests in tests/*.rs use Table::test_with_stacks (M-2).
poker-engine = { path = ".", features = ["test-helpers"] }

[[bench]]
name = "engine"
harness = false
```

**Create** `rust/crates/poker-engine/src/lib.rs` with placeholder content (modules added in later plans):

```rust
//! poker-engine — generalized n-player Texas Hold'em engine.
//!
//! See .planning/phases/01-game-engine-generalization/ for design.
//! Modules will be added per the phase plan: state, events, rng, eval, validation, variants.

#[doc(hidden)]
pub fn placeholder() {}
```

**Create** the following 8 stub integration-test files. Each file gets ONLY this content (the test bodies fill in over later plans; we just need files to exist now so test discovery works and execute-plan can wire automated verification):

- `rust/crates/poker-engine/tests/all_in_scenarios.rs`:
```rust
//! TEST-01: 100+ all-in scenarios — insta snapshot matrix.
//! Populated by Plan 06 (side pots).
```

- `rust/crates/poker-engine/tests/replay_invariance.rs`:
```rust
//! ENGINE-07: Replay determinism property test.
//! Populated by Plan 05 (engine state machine).
```

- `rust/crates/poker-engine/tests/pot_conservation.rs`:
```rust
//! ENGINE-02 / TEST-01: Pot conservation invariant.
//! Populated by Plan 06.
```

- `rust/crates/poker-engine/tests/action_ordering.rs`:
```rust
//! ENGINE-01 / ENGINE-06: Action order proptest.
//! Populated by Plan 05.
```

- `rust/crates/poker-engine/tests/exhaustive_eval.rs`:
```rust
//! TEST-02: Exhaustive 2,598,960 5-card hand enumeration.
//! Populated by Plan 04.
//! Run: cargo test -p poker-engine exhaustive_eval -- --ignored
```

- `rust/crates/poker-engine/tests/pot_distribution.rs`:
```rust
//! ENGINE-03: Pot distribution including ties/splits.
//! Populated by Plan 06.
```

- `rust/crates/poker-engine/tests/rng_commit.rs`:
```rust
//! ENGINE-04: RNG commit-reveal mechanics.
//! Populated by Plan 02.
```

- `rust/crates/poker-engine/tests/validation_rules.rs`:
```rust
//! ENGINE-08: Validator + Rule trait per-rule unit tests.
//! Populated by Plan 07.
```

**Create** `rust/crates/poker-engine/benches/engine.rs` (criterion harness stub for TEST-07 entropy + perf budgets):

```rust
//! Criterion benchmark harness for poker-engine.
//! Populated by Plan 02 (RNG entropy) and Plan 05 (apply hot-path).

use criterion::{criterion_group, criterion_main, Criterion};

fn placeholder_bench(c: &mut Criterion) {
    c.bench_function("placeholder", |b| b.iter(|| 1 + 1));
}

criterion_group!(benches, placeholder_bench);
criterion_main!(benches);
```

**Verify** by running:
```
cd rust && cargo build -p poker-engine && cargo test -p poker-engine && cargo bench -p poker-engine --no-run
```

All three must succeed. `cargo test` will report 0 tests passing.
  </action>
  <verify>
    <automated>cd rust && cargo build -p poker-engine 2>&1 && cargo test -p poker-engine --no-run 2>&1 && cargo bench -p poker-engine --no-run 2>&1 && test -f crates/poker-engine/tests/all_in_scenarios.rs && test -f crates/poker-engine/tests/replay_invariance.rs && test -f crates/poker-engine/tests/pot_conservation.rs && test -f crates/poker-engine/tests/action_ordering.rs && test -f crates/poker-engine/tests/exhaustive_eval.rs && test -f crates/poker-engine/tests/pot_distribution.rs && test -f crates/poker-engine/tests/rng_commit.rs && test -f crates/poker-engine/tests/validation_rules.rs && test -f crates/poker-engine/benches/engine.rs</automated>
  </verify>
  <done>
    - poker-engine builds cleanly (0 errors, 0 warnings)
    - All 8 test stub files exist under rust/crates/poker-engine/tests/
    - benches/engine.rs exists and `cargo bench --no-run` compiles
    - poker-engine/Cargo.toml contains [[bench]] section with name = "engine" and harness = false
    - poker-engine/Cargo.toml contains crate-type = ["rlib"]
  </done>
</task>

<task type="auto">
  <name>Task 3: Create poker-py crate skeleton + maturin pyproject pointer</name>
  <files>
    rust/crates/poker-py/Cargo.toml,
    rust/crates/poker-py/src/lib.rs,
    python/pyproject.toml
  </files>
  <read_first>
    - rust/crates/poker-py/Cargo.toml (existing — INSPECT current content; we are REPLACING)
    - .planning/phases/01-game-engine-generalization/01-RESEARCH.md (§ "PyO3 cdylib + rlib Pattern")
    - python/pyproject.toml (existing maturin config — we are UPDATING manifest-path)
  </read_first>
  <action>
**Replace** `rust/crates/poker-py/Cargo.toml` with EXACT content (cdylib + rlib pattern per RESEARCH §"PyO3 cdylib + rlib Pattern"):

```toml
[package]
name = "poker-py"
version = "0.1.0"
edition.workspace = true
rust-version.workspace = true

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

**Replace** `rust/crates/poker-py/src/lib.rs` with placeholder PyO3 module (real bindings come later — out of phase, deferred):

```rust
//! poker-py — PyO3 bindings for poker-engine.
//!
//! Phase 1 ships an empty module so the cdylib builds.
//! Functional bindings (Table, exceptions, snapshots) are out of phase
//! and arrive when Phase 2/4 needs them.

use pyo3::prelude::*;

#[pymodule]
fn poker_py(_py: Python<'_>, _m: &Bound<'_, PyModule>) -> PyResult<()> {
    Ok(())
}
```

**Update** `python/pyproject.toml` `[tool.maturin]` section so maturin builds the new poker-py crate. Read the file first, find the existing `[tool.maturin]` section (or add it if missing), and ensure these lines are present:

```toml
[tool.maturin]
manifest-path = "../rust/crates/poker-py/Cargo.toml"
features = ["poker-py/extension-module"]
```

Preserve all other lines in pyproject.toml exactly as they are.

**Verify** by running:
```
cd rust && cargo build -p poker-py && cargo build -p poker-py --features extension-module
```

Both must succeed (cdylib for Python; rlib for Rust tests).
  </action>
  <verify>
    <automated>cd rust && cargo build -p poker-py 2>&1 && grep -q 'crate-type = \["cdylib", "rlib"\]' crates/poker-py/Cargo.toml && grep -q 'path = "../poker-engine"' crates/poker-py/Cargo.toml && grep -q 'manifest-path = "../rust/crates/poker-py/Cargo.toml"' ../python/pyproject.toml</automated>
  </verify>
  <done>
    - poker-py crate builds with crate-type ["cdylib", "rlib"]
    - poker-py depends on poker-engine via path = "../poker-engine"
    - python/pyproject.toml `[tool.maturin]` points to ../rust/crates/poker-py/Cargo.toml
    - `cargo build -p poker-py` succeeds with both default and extension-module features
  </done>
</task>

</tasks>

<verification>
Run these commands at the workspace root (`/Users/sujal/Desktop/Workspaces/Poker/`):

1. `cd rust && cargo build --workspace` → must build both crates with zero warnings
2. `cd rust && cargo test --workspace --no-run` → must compile 8 empty integration test binaries
3. `cd rust && cargo bench -p poker-engine --no-run` → must compile criterion harness
4. `cd rust && cargo clippy --workspace -- -D warnings` → must pass (clippy.toml will start enforcing once Plan 02 introduces real code)
5. Confirm test infrastructure files exist:
   ```
   ls rust/crates/poker-engine/tests/{all_in_scenarios,replay_invariance,pot_conservation,action_ordering,exhaustive_eval,pot_distribution,rng_commit,validation_rules}.rs
   ls rust/crates/poker-engine/benches/engine.rs
   ls rust/clippy.toml rust/rustfmt.toml
   ```

`cargo install cargo-insta` is documented as a one-time dev setup in the SUMMARY but NOT enforced by automated verify (it's a developer-machine tool, not a build dependency).
</verification>

<success_criteria>
- 2-crate workspace compiles cleanly: poker-engine (rlib) + poker-py (cdylib + rlib)
- All workspace dependency versions match corrected list (rs-poker 4.1.0, pyo3 0.28, rand_chacha 0.10, **getrandom 0.3** [B-1 correction], sha2 0.11, thiserror 2.0, proptest 1.11, insta 1.47, criterion 0.8)
- `rand_core` is NOT a direct workspace dependency (B-2 correction)
- `poker-engine` Cargo.toml exposes a `test-helpers` feature (M-2)
- clippy.toml enforces D-05 RNG single-source rule (disallowed-methods on thread_rng / rand::rng)
- rustfmt.toml present with default style
- 8 empty test stub files exist (one per requirement category)
- criterion bench harness compiles
- python/pyproject.toml maturin manifest-path points to rust/crates/poker-py/Cargo.toml
- Subsequent plans (02-07) can begin without infrastructure work
</success_criteria>

<output>
After completion, create `.planning/phases/01-game-engine-generalization/01-01-SUMMARY.md` covering:
- Workspace files created (rust/Cargo.toml, clippy.toml, rustfmt.toml)
- Crates created (poker-engine rlib, poker-py cdylib+rlib)
- Test stub files created (list 8 files)
- Bench harness created (rust/crates/poker-engine/benches/engine.rs)
- Verification commands that pass (cargo build/test/bench)
- Note on cargo-insta one-time install (`cargo install cargo-insta`) for snapshot review workflow used in Plan 06
- Decisions implemented: D-08 (workspace structure), D-05 (clippy disallowed-methods), D-09 (test infrastructure)
</output>
