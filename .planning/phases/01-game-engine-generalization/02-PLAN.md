---
phase: 01-game-engine-generalization
plan: 02
type: execute
wave: 1
depends_on: [01]
files_modified:
  - rust/crates/poker-engine/src/lib.rs
  - rust/crates/poker-engine/src/state/mod.rs
  - rust/crates/poker-engine/src/state/card.rs
  - rust/crates/poker-engine/src/state/street.rs
  - rust/crates/poker-engine/src/state/seat.rs
  - rust/crates/poker-engine/src/state/action.rs
  - rust/crates/poker-engine/src/state/config.rs
  - rust/crates/poker-engine/src/rng/mod.rs
  - rust/crates/poker-engine/src/rng/source.rs
  - rust/crates/poker-engine/src/rng/commit.rs
  - rust/crates/poker-engine/src/rng/error.rs
  - rust/crates/poker-engine/tests/rng_commit.rs
  - rust/crates/poker-engine/benches/engine.rs
autonomous: true
requirements: [ENGINE-04, TEST-07]
must_haves:
  truths:
    - "Card type encodes 0..52 with rank() and suit() accessors; round-trip preserves value"
    - "Street, PlayerStatus, Action, TableConfig types exist with serde derives"
    - "RngSource trait abstracts over RngCore for engine RNG access"
    - "CommitReveal::generate() produces 32-byte seed plus SHA-256 hash"
    - "CommitReveal::verify(seed, hash) returns true iff SHA256(seed) equals hash"
    - "ChaCha20Rng::from_seed(seed) is reproducible (same seed yields same byte stream)"
    - "criterion bench runs an RNG entropy sample without panicking"
    - "clippy enforces no thread_rng() in poker-engine crate (build passes with -D warnings)"
    - "All chip math uses u64 — `grep -rn 'f32\\|f64' crates/poker-engine/src/state` produces zero hits (Pitfall 4 / N-4 fix)"
  artifacts:
    - path: "rust/crates/poker-engine/src/state/card.rs"
      provides: "Card type (u8 0..52, rank/suit accessors)"
      contains: "pub struct Card"
    - path: "rust/crates/poker-engine/src/state/street.rs"
      provides: "Street enum (Preflop/Flop/Turn/River/Showdown)"
      contains: "pub enum Street"
    - path: "rust/crates/poker-engine/src/state/seat.rs"
      provides: "Seat struct + PlayerStatus enum (u64 stacks)"
      contains: "pub enum PlayerStatus"
    - path: "rust/crates/poker-engine/src/state/action.rs"
      provides: "Action enum (Fold/Check/Call/Bet/Raise/AllIn) with seat() accessor"
      contains: "pub enum Action"
    - path: "rust/crates/poker-engine/src/state/config.rs"
      provides: "TableConfig struct (small_blind, big_blind, ante, buy-ins — all u64)"
      contains: "pub struct TableConfig"
    - path: "rust/crates/poker-engine/src/rng/source.rs"
      provides: "RngSource trait + blanket impl for RngCore + Send"
      contains: "pub trait RngSource"
    - path: "rust/crates/poker-engine/src/rng/commit.rs"
      provides: "CommitReveal protocol (generate/into_rng/verify)"
      contains: "pub struct CommitReveal"
    - path: "rust/crates/poker-engine/src/rng/error.rs"
      provides: "RngError thiserror enum"
      contains: "pub enum RngError"
  key_links:
    - from: "rust/crates/poker-engine/src/rng/commit.rs"
      to: "getrandom"
      via: "getrandom::fill(&mut seed) for entropy"
      pattern: "getrandom::fill"
    - from: "rust/crates/poker-engine/src/rng/commit.rs"
      to: "sha2::Sha256"
      via: "Sha256::digest(seed) for commitment hash"
      pattern: "Sha256::digest"
    - from: "rust/crates/poker-engine/src/rng/commit.rs"
      to: "rand_chacha::ChaCha20Rng"
      via: "ChaCha20Rng::from_seed(seed) for deterministic stream"
      pattern: "ChaCha20Rng::from_seed"
    - from: "rust/crates/poker-engine/src/lib.rs"
      to: "src/state/mod.rs and src/rng/mod.rs"
      via: "pub mod state; pub mod rng;"
      pattern: "pub mod (state|rng)"
---

<objective>
Add core state primitives (Card, Street, Seat, PlayerStatus, Action, TableConfig) and the RNG module (RngSource trait + commit-reveal protocol) to poker-engine. These are leaf modules with no internal dependencies — Plans 03/04/05/06/07 all consume them.

Purpose: D-05 RNG commit-reveal protocol is THE security foundation (ENGINE-04 — non-exploitable cryptographic randomness). It must land before any code that touches a deck or randomness. State primitives (Card/Street/Action/Seat/TableConfig) are required by every other plan and must use u64 chip math (not f32, per Pitfall 4).

Output: poker-engine crate exports state primitives and rng types. Unit tests demonstrate (a) commit-hash verification round-trip, (b) seed → ChaCha20Rng reproducibility, (c) RngError variants. A criterion bench harness samples shuffles for entropy sanity (TEST-07 foundation; full chi-squared analysis lands when shuffles run on a real deck in Plan 05).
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
@.planning/phases/01-game-engine-generalization/01-01-SUMMARY.md

# Reference codebase (consult for type shapes — DO NOT modify):
@rust/crates/poker-core/src/lib.rs

<interfaces>
This plan CREATES the leaf interfaces. Downstream plans (03-07) will consume these signatures.

Locked from RESEARCH.md "Code Examples" + "Commit-Reveal RNG Protocol" + "State Module" sections.

Card: pub struct Card(pub u8); rank()/suit() accessors; canonical encoding rank*4+suit; range 0..52.

Street: pub enum Street { Preflop, Flop, Turn, River, Showdown }

PlayerStatus: pub enum PlayerStatus { Waiting, Active, Folded, AllIn, SittingOut }

Seat: pub struct Seat { stack: u64, commitment: u64, status: PlayerStatus, hole_cards: Option<[Card; 2]>, last_action: Option<Action> }

Action: pub enum Action with variants Fold/Check/Call/Bet/Raise/AllIn (each carrying seat: usize; Bet/Raise/AllIn also amount: u64). All amounts are u64; Raise.amount is "total bet TO" (not delta); AllIn.amount is exact stack at action time.

TableConfig: pub struct TableConfig { small_blind: u64, big_blind: u64, ante: u64, max_buy_in: u64, min_buy_in: u64, max_seats: usize }

RngSource: pub trait RngSource: Send with fn fill_bytes(&mut self, dest: &mut [u8]) and fn next_u64(&mut self) -> u64. Blanket-implemented for any T: RngCore + Send.

CommitReveal: pub struct CommitReveal { seed: [u8; 32], hash: [u8; 32] } with associated functions generate() -> Result<Self, RngError>, into_rng(self) -> ChaCha20Rng, verify(seed, hash) -> bool (constant-time).

RngError: thiserror enum with Entropy(#[from] getrandom::Error) variant.
</interfaces>
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Task 1: Implement state module (Card, Street, Seat, PlayerStatus, Action, TableConfig)</name>
  <files>
    rust/crates/poker-engine/src/lib.rs,
    rust/crates/poker-engine/src/state/mod.rs,
    rust/crates/poker-engine/src/state/card.rs,
    rust/crates/poker-engine/src/state/street.rs,
    rust/crates/poker-engine/src/state/seat.rs,
    rust/crates/poker-engine/src/state/action.rs,
    rust/crates/poker-engine/src/state/config.rs
  </files>
  <behavior>
    - Card::new(0, 0) returns Card with rank() == 0, suit() == 0
    - Card::new(12, 3) returns Card with rank() == 12 (Ace), suit() == 3 (spades)
    - Card encoding round-trips: for r in 0..13, s in 0..4: Card::new(r,s).rank()==r and .suit()==s
    - All public types derive Serialize and Deserialize
    - Action::seat() returns the inner seat usize for every variant
    - PlayerStatus has 5 variants: Waiting, Active, Folded, AllIn, SittingOut
    - Street has 5 variants: Preflop, Flop, Turn, River, Showdown
    - Seat::stack and Seat::commitment are u64 (not u32, not f32 — Pitfall 4)
    - serde JSON round-trip preserves all fields exactly
  </behavior>
  <read_first>
    - rust/crates/poker-core/src/lib.rs (existing reference shapes — borrow PARTIAL ideas, but ALL chip amounts MUST be u64 not u32)
    - .planning/phases/01-game-engine-generalization/01-RESEARCH.md (sections "Code Examples → Card Type and Encoding"; "Recommended Project Structure → state/")
    - .planning/research/PITFALLS.md (Pitfall 4 — floating-point chip math; Pitfall 13 — pot rounding)
    - rust/crates/poker-engine/src/lib.rs (current placeholder content from Plan 01)
  </read_first>
  <action>
1. Update `rust/crates/poker-engine/src/lib.rs` to declare modules and re-exports. Replace placeholder with:

    //! poker-engine — generalized n-player Texas Hold'em engine.
    pub mod state;
    pub mod rng;
    pub use state::{Action, Card, PlayerStatus, Seat, Street, TableConfig};
    pub use rng::{CommitReveal, RngError, RngSource};

2. Create `rust/crates/poker-engine/src/state/mod.rs` declaring submodules `action`, `card`, `config`, `seat`, `street` and re-exporting `Action`, `Card`, `TableConfig`, `PlayerStatus`, `Seat`, `Street`.

3. Create `rust/crates/poker-engine/src/state/card.rs` with `pub struct Card(pub u8)`. Provide:
   - `pub fn new(rank: u8, suit: u8) -> Self` with debug_assert on rank<13 and suit<4, returning `Card(rank * 4 + suit)`
   - `pub fn rank(self) -> u8` returning `self.0 / 4`
   - `pub fn suit(self) -> u8` returning `self.0 % 4`
   - Derive: `Clone, Copy, Debug, PartialEq, Eq, Hash, Serialize, Deserialize`
   - `#[cfg(test)]` module with two tests: `card_round_trip` (loop r=0..13, s=0..4 verifying rank/suit), `serde_round_trip` (Card::new(12,3) -> serde_json::to_string -> from_str -> equal)

4. Create `rust/crates/poker-engine/src/state/street.rs`:
   - `#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, Serialize, Deserialize)]`
   - `#[serde(rename_all = "snake_case")]`
   - `pub enum Street { Preflop, Flop, Turn, River, Showdown }`

5. Create `rust/crates/poker-engine/src/state/seat.rs`:
   - Imports: `serde::{Deserialize, Serialize}`, `crate::state::action::Action`, `crate::state::card::Card`
   - `pub enum PlayerStatus { Waiting, Active, Folded, AllIn, SittingOut }` with same derives plus `Copy`, plus `#[serde(rename_all = "snake_case")]`
   - `pub struct Seat { pub stack: u64, pub commitment: u64, pub status: PlayerStatus, pub hole_cards: Option<[Card; 2]>, pub last_action: Option<Action> }`
   - Derives on Seat: `Clone, Debug, Serialize, Deserialize`

6. Create `rust/crates/poker-engine/src/state/action.rs`:
   - `#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]`
   - `#[serde(tag = "kind", rename_all = "snake_case")]`
   - `pub enum Action` with variants `Fold { seat: usize }`, `Check { seat: usize }`, `Call { seat: usize }`, `Bet { seat: usize, amount: u64 }`, `Raise { seat: usize, amount: u64 }`, `AllIn { seat: usize, amount: u64 }`
   - `impl Action { pub fn seat(&self) -> usize { ... } }` matching all variants
   - `#[cfg(test)]` test `seat_accessor` with three asserts (Fold seat 7, Bet seat 3, AllIn seat 5)

7. Create `rust/crates/poker-engine/src/state/config.rs`:
   - `pub struct TableConfig { pub small_blind: u64, pub big_blind: u64, pub ante: u64, pub max_buy_in: u64, pub min_buy_in: u64, pub max_seats: usize }`
   - Derive: `Clone, Debug, Serialize, Deserialize`
   - `impl TableConfig { pub fn nlh_default() -> Self { Self { small_blind: 50, big_blind: 100, ante: 0, max_buy_in: 200_000, min_buy_in: 10_000, max_seats: 9 } } }`

Concrete code skeletons live in RESEARCH.md sections "Code Examples → Card Type" and "Event Enum Design → Snapshot Types". Adapt those skeletons to the file/module names above.

Verify by running `cargo test -p poker-engine state::`. All tests must pass and the test count must be at least 3.
  </action>
  <verify>
    <automated>cd rust && cargo test -p poker-engine state:: 2>&1 | tee /tmp/state-test.log && grep -q "test result: ok" /tmp/state-test.log && grep -q "pub stack: u64" crates/poker-engine/src/state/seat.rs && grep -q "pub enum PlayerStatus" crates/poker-engine/src/state/seat.rs && grep -q "pub enum Action" crates/poker-engine/src/state/action.rs</automated>
  </verify>
  <done>
    - All state submodules compile cleanly
    - state::tests pass (card_round_trip, serde_round_trip, seat_accessor — at least 3 tests)
    - All chip amounts use u64 (search confirms no u32/f32/f64 in state/seat.rs or state/config.rs)
    - poker_engine::{Card, Street, Seat, PlayerStatus, Action, TableConfig} are publicly accessible
    - Implements: D-06 (seat-index per state primitives), D-08 module layout
  </done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Implement rng module (RngSource trait, CommitReveal protocol, RngError) with integration tests and entropy bench</name>
  <files>
    rust/crates/poker-engine/src/rng/mod.rs,
    rust/crates/poker-engine/src/rng/source.rs,
    rust/crates/poker-engine/src/rng/commit.rs,
    rust/crates/poker-engine/src/rng/error.rs,
    rust/crates/poker-engine/tests/rng_commit.rs,
    rust/crates/poker-engine/benches/engine.rs
  </files>
  <behavior>
    - CommitReveal::generate() produces 32-byte seed (sourced from getrandom::fill) and 32-byte SHA-256 hash
    - CommitReveal::verify(seed, hash) returns true iff Sha256::digest(seed) equals hash; uses constant-time compare
    - CommitReveal::into_rng() returns ChaCha20Rng::from_seed(seed); same seed yields identical next_u64() sequence over 1000 draws
    - Two CommitReveal::generate() calls produce different seeds (entropy works)
    - RngSource trait has fill_bytes and next_u64 methods; blanket impl for any T: RngCore + Send
    - tests/rng_commit.rs has integration tests: round-trip, reproducibility, tamper detection, blanket-impl exercise
    - criterion bench `rng_entropy` shuffles a 52-card deck 10_000 times and reports ns/iter; pure smoke (statistical chi-squared lands in Plan 05 once shuffle-on-deck pathway exists)
    - clippy with -D warnings passes (no thread_rng, no rand::rng)
  </behavior>
  <read_first>
    - .planning/phases/01-game-engine-generalization/01-RESEARCH.md (section "Commit-Reveal RNG Protocol" — full code skeleton including constant-time compare; section "Don't Hand-Roll" — getrandom + sha2 + rand_chacha entries)
    - .planning/research/PITFALLS.md (Pitfall 5 — RNG vulnerability; Pitfall 11 — non-deterministic agent)
    - rust/crates/poker-engine/src/lib.rs (Task 1 already declared `pub mod rng;`)
    - rust/crates/poker-engine/tests/rng_commit.rs (current Plan 01 stub — replace fully with real tests)
    - rust/crates/poker-engine/benches/engine.rs (current Plan 01 placeholder — extend with rng_entropy bench)
  </read_first>
  <action>
1. Create `rust/crates/poker-engine/src/rng/mod.rs` with: `pub mod commit; pub mod error; pub mod source;` and re-exports `pub use commit::CommitReveal; pub use error::RngError; pub use source::RngSource;`. Add a doc comment noting D-05 enforcement.

2. Create `rust/crates/poker-engine/src/rng/source.rs`:

       use rand_core::RngCore;
       pub trait RngSource: Send {
           fn fill_bytes(&mut self, dest: &mut [u8]);
           fn next_u64(&mut self) -> u64;
       }
       impl<R: RngCore + Send> RngSource for R {
           fn fill_bytes(&mut self, dest: &mut [u8]) { RngCore::fill_bytes(self, dest); }
           fn next_u64(&mut self) -> u64 { RngCore::next_u64(self) }
       }

3. Create `rust/crates/poker-engine/src/rng/error.rs`:

       use thiserror::Error;
       #[derive(Error, Debug)]
       pub enum RngError {
           #[error("entropy source failed: {0}")]
           Entropy(#[from] getrandom::Error),
       }

4. Create `rust/crates/poker-engine/src/rng/commit.rs` per the verbatim skeleton in RESEARCH.md "Commit-Reveal RNG Protocol → Code Skeleton". Specifically:
   - `pub struct CommitReveal { pub seed: [u8; 32], pub hash: [u8; 32] }`
   - `pub fn generate() -> Result<Self, RngError>` calling `getrandom::fill(&mut seed)?` and `Sha256::digest(seed)`
   - `pub fn into_rng(self) -> ChaCha20Rng` returning `ChaCha20Rng::from_seed(self.seed)`
   - `pub fn verify(seed: &[u8; 32], hash: &[u8; 32]) -> bool` using a private `constant_time_eq` helper that XOR-folds bytes and compares to 0
   - Internal `#[cfg(test)]` module with these tests:
     - `generate_then_verify_roundtrip`: assert verify(seed, hash) is true on a freshly-generated pair
     - `tampered_seed_fails_verify`: flip 1 bit of seed; assert verify returns false
     - `same_seed_gives_same_stream`: build two ChaCha20Rng from `[42u8; 32]`; assert next_u64 equal across 1000 draws
     - `different_generate_calls_yield_different_seeds`: call generate() twice; assert seeds differ (extremely unlikely to collide in CSPRNG)

5. REPLACE `rust/crates/poker-engine/tests/rng_commit.rs` (currently a Plan 01 stub) with public-API integration tests:
   - Use `poker_engine::{CommitReveal, RngSource}`
   - Test `public_api_round_trip`: generate, verify, then build two CommitReveal copies with the same seed, call .into_rng() and .next_u64() — values must match
   - Test `tampered_seed_rejected`: flip a byte; verify returns false
   - Test `rng_source_blanket_works`: take CommitReveal, call into_rng() to get ChaCha20Rng, dispatch fill_bytes via the RngSource trait, and assert buffer length is 16

6. EXTEND `rust/crates/poker-engine/benches/engine.rs` with a new criterion bench named `rng_entropy` that:
   - Takes a fresh CommitReveal seed each iteration (CommitReveal::generate, into_rng)
   - Shuffles a Vec<Card> of 52 cards via Fisher-Yates using the RngSource (use `rng.next_u64() % (i+1) as u64`)
   - Runs through criterion::Criterion::bench_function
   - Add an additional `criterion_group!` and update `criterion_main!` to include both `placeholder` and `rng_entropy`
   - Note in a doc comment: "Statistical chi-squared analysis lives in tests/exhaustive_eval.rs once Plan 05 wires deck shuffles into the engine"

Concrete reference code lives at RESEARCH.md "Commit-Reveal RNG Protocol → Code Skeleton" lines for `CommitReveal` and at "Code Examples → Deck Build + Shuffle" for the Fisher-Yates loop.

Verify by running:
- `cargo test -p poker-engine rng::` — internal unit tests pass
- `cargo test -p poker-engine --test rng_commit` — integration tests pass
- `cargo clippy -p poker-engine -- -D warnings` — clippy passes (D-05 no thread_rng)
- `cargo bench -p poker-engine --no-run` — bench harness compiles
  </action>
  <verify>
    <automated>cd rust && cargo test -p poker-engine rng:: 2>&1 | tee /tmp/rng-unit.log && grep -q "test result: ok" /tmp/rng-unit.log && cargo test -p poker-engine --test rng_commit 2>&1 | tee /tmp/rng-int.log && grep -q "test result: ok" /tmp/rng-int.log && cargo clippy -p poker-engine -- -D warnings 2>&1 && cargo bench -p poker-engine --no-run 2>&1</automated>
  </verify>
  <done>
    - rng module compiles and exports CommitReveal, RngError, RngSource at crate root
    - At least 4 internal tests + 3 integration tests pass
    - clippy -D warnings passes (proves D-05 enforcement is active and engine code does not violate it)
    - criterion bench harness compiles with rng_entropy added
    - tests/rng_commit.rs uses ONLY public API (no `pub(crate)` access)
    - Implements: D-05 (commit-reveal RNG), ENGINE-04 (cryptographic randomness), TEST-07 foundation (entropy bench)
  </done>
</task>

</tasks>

<verification>
Run from `/Users/sujal/Desktop/Workspaces/Poker/rust/`:

1. `cargo build -p poker-engine` — must build with zero warnings
2. `cargo test -p poker-engine` — at least 7 tests must pass (3 state + 4 rng unit + 3 rng integration)
3. `cargo clippy -p poker-engine -- -D warnings` — must pass (D-05 enforcement live)
4. `cargo bench -p poker-engine --no-run` — must compile (rng_entropy bench added)
5. `grep -rn "thread_rng\\|rand::rng" crates/poker-engine/src` — must produce zero hits
6. `grep -rn "f32\\|f64" crates/poker-engine/src/state` — must produce zero hits (Pitfall 4)
</verification>

<success_criteria>
- poker-engine crate exposes Card, Street, Seat, PlayerStatus, Action, TableConfig from `state` module
- poker-engine crate exposes RngSource, CommitReveal, RngError from `rng` module
- All chip amounts are u64 (Pitfall 4 protected)
- CommitReveal protocol works: generate -> verify -> into_rng -> reproducible stream
- clippy disallowed-methods enforcement active (build passes; engine code compliant)
- criterion bench harness compiles with rng_entropy bench
- tests/rng_commit.rs has at least 3 integration tests covering ENGINE-04 public API
- All Plans 03-07 can `use poker_engine::{state types, rng types}` without further changes
</success_criteria>

<output>
After completion, create `.planning/phases/01-game-engine-generalization/01-02-SUMMARY.md` covering:
- state module: 5 files, 6 types exported
- rng module: 4 files, 3 types exported (RngSource, CommitReveal, RngError)
- Tests added: ~7 unit/integration tests passing
- Bench: rng_entropy added to benches/engine.rs
- Decisions implemented: D-05 (commit-reveal), D-06 (seat-index foundation), D-08 (module layout), D-10 (RngError thiserror)
- Requirements addressed: ENGINE-04, TEST-07 foundation
- Pitfalls prevented: 4 (u64 chips), 5 (CSPRNG), 6 (rs-poker version pins via Cargo.toml)
</output>
