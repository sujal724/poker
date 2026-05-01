---
phase: 01-game-engine-generalization
plan: 05
type: execute
wave: 3
depends_on: [02, 03]
files_modified:
  - rust/crates/poker-engine/src/lib.rs
  - rust/crates/poker-engine/src/state/mod.rs
  - rust/crates/poker-engine/src/state/table.rs
  - rust/crates/poker-engine/src/state/position.rs
  - rust/crates/poker-engine/src/state/error.rs
  - rust/crates/poker-engine/src/events/mod.rs
  - rust/crates/poker-engine/src/events/apply.rs
  - rust/crates/poker-engine/src/events/replay.rs
  - rust/crates/poker-engine/tests/action_ordering.rs
  - rust/crates/poker-engine/tests/replay_invariance.rs
  - rust/crates/poker-engine/benches/engine.rs
autonomous: true
requirements: [ENGINE-01, ENGINE-06, ENGINE-07]
must_haves:
  truths:
    - "Table struct exists with pub(crate) fields (variant, seats, dealer_idx, action_idx, street, board, deck, hand_id, committed_seed_hash, revealed_seed, events, rng)"
    - "events::apply(&mut Table, &Event) -> Result<(), EngineError> is the SOLE state mutation pathway"
    - "events::replay(events: &[Event]) -> Result<Table, EngineError> reconstructs Table from log"
    - "first_to_act_preflop returns dealer_idx for n==2 (heads-up special case per Pitfall 2 / D-06)"
    - "first_to_act_preflop returns (dealer_idx + 3) % n for n>=3 (UTG)"
    - "first_to_act_postflop returns (dealer_idx + 1) % n for all n>=2 (BB acts first postflop heads-up; SB n>=3)"
    - "Action proptest verifies action_idx walks active seats correctly across n in 2..=10"
    - "Replay invariance proptest: apply(events) produces a Table whose snapshot equals the original (ENGINE-07)"
    - "Deck shuffle uses RngSource (Plan 02) — clippy passes with -D warnings"
    - "Table::empty(variant, rng) -> Table is publicly accessible from poker_engine crate root (M-3 fix)"
    - "Replay reseeds Table.rng from revealed_seed before applying any events when HandCompleted is in the event log (M-7 — replay determinism guaranteed end-to-end)"
    - "Proptest invariant 'commitment_matches_contributions': for any Table after applying any sequence of events, seat.commitment == sum(non-folded ActionApplied contributions for that seat) — D-02 single-source-of-truth guard (M-6 fix)"
    - "Table::test_with_stacks is gated by `#[cfg(any(test, feature = \"test-helpers\"))]` so cross-crate integration tests can use it via the test-helpers feature (M-2 fix)"
  artifacts:
    - path: "rust/crates/poker-engine/src/state/table.rs"
      provides: "Table struct (pub(crate) fields per D-01) with read-only public accessors"
      contains: "pub struct Table"
    - path: "rust/crates/poker-engine/src/state/position.rs"
      provides: "first_to_act_preflop / first_to_act_postflop / next_active_seat helpers"
      contains: "pub fn first_to_act_preflop"
    - path: "rust/crates/poker-engine/src/state/error.rs"
      provides: "EngineError thiserror enum (programmer-error class)"
      contains: "pub enum EngineError"
    - path: "rust/crates/poker-engine/src/events/apply.rs"
      provides: "events::apply (sole mutator) per D-01"
      contains: "pub fn apply"
    - path: "rust/crates/poker-engine/src/events/replay.rs"
      provides: "events::replay (rebuild Table from event log)"
      contains: "pub fn replay"
  key_links:
    - from: "rust/crates/poker-engine/src/events/apply.rs"
      to: "rust/crates/poker-engine/src/state/table.rs"
      via: "&mut Table mutation through pub(crate) fields"
      pattern: "table\\.(seats|dealer_idx|action_idx|street|board|deck|hand_id|events)"
    - from: "rust/crates/poker-engine/src/state/table.rs"
      to: "Box<dyn RngSource>"
      via: "table.rng field for deck shuffles"
      pattern: "Box<dyn RngSource>"
    - from: "rust/crates/poker-engine/src/state/position.rs"
      to: "n==2 heads-up branch"
      via: "if seats.len() == 2 { dealer_idx } else { (dealer_idx + 3) % n }"
      pattern: "if .*== 2"
---

<objective>
Build the core Table state struct and the single-mutator pathway: `events::apply(&mut Table, &Event)` plus `events::replay(events: &[Event]) -> Table`. Implement n-player position handling with the explicit `n == 2` heads-up branch (D-06 + Pitfall 2). Wire deck shuffles through RngSource. Add proptest property tests for action ordering and replay invariance.

Purpose: D-01 single-mutator + D-06 seat-index position math + D-12 sync engine all converge here. This is the highest-risk plan after Plan 06 (side pots): get apply() wrong and every hand is wrong; get position wrong and heads-up vs full-ring breaks. ENGINE-01 (n-player tables), ENGINE-06 (action order), and ENGINE-07 (replay determinism) all close in this plan.

Output: poker-engine exposes `Table::apply(action) -> Result<(), Error>` and `Table::replay(events, variant) -> Result<Table, Error>`. Position helpers (first_to_act_preflop/postflop/next_active_seat) are unit-tested for n=2..10. Proptest verifies action ordering walks active seats and that replay produces bit-identical state.

NOTE on variant dependency: This plan needs SOMETHING to put in `Table::variant`. Plan 07 ships the real `GameVariant` trait + NoLimitHoldem impl. To avoid a circular dependency, this plan introduces a MINIMAL placeholder variant trait inside `state/table.rs` (or temporarily in `state/variant_stub.rs`) sufficient to construct Table for tests. Plan 07 then replaces this placeholder with the full trait in `variants/`. This is documented as a known interim step in the SUMMARY.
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
@.planning/phases/01-game-engine-generalization/01-02-SUMMARY.md
@.planning/phases/01-game-engine-generalization/01-03-SUMMARY.md

<interfaces>
This plan CONSUMES from Plans 02 and 03 and CREATES the Table + apply pathway that Plan 07 (variants) will compose with.

From Plan 02 — already at crate root:
- `Card`, `Street`, `Seat`, `PlayerStatus`, `Action`, `TableConfig`
- `RngSource` trait, `CommitReveal` (used to seed Table::rng)

From Plan 03 — already at crate root:
- `Event` enum (10 variants); the apply() function dispatches on these
- `HandSnapshot`, `DecisionSnapshot`, `Pot` (placeholder), `SeatPublic`
- `EventError`

This plan CREATES:
- `pub struct Table { pub(crate) variant: Box<dyn VariantHook>, pub(crate) seats: Vec<Seat>, pub(crate) dealer_idx: usize, pub(crate) action_idx: usize, pub(crate) street: Street, pub(crate) board: Vec<Card>, pub(crate) deck: VecDeque<Card>, pub(crate) contributions: Vec<ContributionEntry>, pub(crate) hand_id: u64, pub(crate) committed_seed_hash: Option<[u8; 32]>, pub(crate) revealed_seed: Option<[u8; 32]>, pub(crate) events: Vec<Event>, pub(crate) rng: Box<dyn RngSource> }`
- `pub trait VariantHook: Send + Sync` — minimal interim trait with `fn id(&self) -> &'static str; fn min_players(&self) -> usize; fn max_players(&self) -> usize; fn deck(&self) -> Vec<Card>;`. Plan 07 EXTENDS or REPLACES this with the full GameVariant trait.
- `pub struct ContributionEntry { seat: usize, amount: u64, street: Street, status_at_contribution: ContributionStatus }` (used by Plan 06 for side pot calc)
- `pub enum ContributionStatus { Active, AllIn, FoldedBefore }`
- `pub fn first_to_act_preflop(seats: &[Seat], dealer_idx: usize) -> usize` — n==2 returns dealer_idx, else (dealer_idx + 3) % n
- `pub fn first_to_act_postflop(seats: &[Seat], dealer_idx: usize) -> usize` — (dealer_idx + 1) % n for all n>=2
- `pub fn next_active_seat(seats: &[Seat], from_idx: usize) -> usize` — walks the ring skipping Folded/AllIn/SittingOut
- `pub fn events::apply(table: &mut Table, event: &Event) -> Result<(), EngineError>` — single mutator
- `pub fn events::replay(events: &[Event], variant: Box<dyn VariantHook>, rng: Box<dyn RngSource>) -> Result<Table, EngineError>` — rebuild Table from log
- `pub enum EngineError` — thiserror enum (variants: SeedHashMismatch, SeatOutOfBounds, InvalidStreetTransition, NoActiveSeats, ApplyOnEmptyTable, plus #[from] for sub-errors as needed)
- Public Table API: `pub fn snapshot(&self) -> HandSnapshot`, `pub fn current_action_idx(&self) -> Option<usize>`, `pub fn events(&self) -> &[Event]`, `pub fn dealer_idx(&self) -> usize`, `pub fn street(&self) -> Street`, `pub fn hand_id(&self) -> u64` — read-only accessors only

Test helpers behind #[cfg(test)]:
- `Table::test_with_stacks(stacks: &[u64], variant: Box<dyn VariantHook>, rng: Box<dyn RngSource>) -> Table` — convenience constructor for proptests; bypasses the normal HandStarted event.
</interfaces>
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Task 1: Implement Table struct, position helpers, EngineError, and minimal VariantHook trait</name>
  <files>
    rust/crates/poker-engine/src/lib.rs,
    rust/crates/poker-engine/src/state/mod.rs,
    rust/crates/poker-engine/src/state/table.rs,
    rust/crates/poker-engine/src/state/position.rs,
    rust/crates/poker-engine/src/state/error.rs
  </files>
  <behavior>
    - Table has all 13 pub(crate) fields per the interfaces section
    - Table fields are NOT pub (only pub(crate)) — verifiable by grep
    - VariantHook is a Send + Sync trait with id/min_players/max_players/deck methods
    - first_to_act_preflop(seats, dealer_idx): n==2 -> dealer_idx, n>=3 -> (dealer_idx + 3) % n; verified for n=2,3,4,5,6,9,10
    - first_to_act_postflop(seats, dealer_idx): always (dealer_idx + 1) % n; verified for n=2,3,4,5,6,9,10
    - next_active_seat(seats, from_idx): wraps ring skipping non-Active seats; if all non-active, returns from_idx (caller must handle)
    - EngineError has at least 5 variants: SeedHashMismatch, SeatOutOfBounds, InvalidStreetTransition, NoActiveSeats, ApplyOnEmptyTable
    - ContributionEntry + ContributionStatus types exist; ContributionStatus has Active/AllIn/FoldedBefore
    - Table::test_with_stacks constructor (gated by #[cfg(test)]) returns a Table where each seat has the given stack and PlayerStatus::Active
  </behavior>
  <read_first>
    - .planning/phases/01-game-engine-generalization/01-RESEARCH.md (section "Pattern 1: Single-Mutator (D-01)" — Table skeleton; section "Common Pitfalls → Pitfall 2: Heads-Up Action Order Bug" — exact n==2 branch code)
    - .planning/research/PITFALLS.md (Pitfall 8 — action order in multi-way; Pitfall 14 — button movement when players leave)
    - rust/crates/poker-engine/src/state/seat.rs (Plan 02 — Seat fields including status: PlayerStatus)
    - rust/crates/poker-engine/src/rng/source.rs (Plan 02 — RngSource trait)
    - rust/crates/poker-engine/src/state/mod.rs (Plan 02 — current submodule list)
  </read_first>
  <action>
1. Update `rust/crates/poker-engine/src/state/mod.rs` to add `pub mod error; pub mod position; pub mod table;` and re-export `pub use error::EngineError; pub use position::{first_to_act_preflop, first_to_act_postflop, next_active_seat}; pub use table::{ContributionEntry, ContributionStatus, Table, VariantHook};`.

2. Create `rust/crates/poker-engine/src/state/error.rs`:

       use thiserror::Error;
       use crate::rng::RngError;
       use crate::events::EventError;

       #[derive(Error, Debug)]
       pub enum EngineError {
           #[error("seed hash mismatch: revealed seed does not hash to committed value")]
           SeedHashMismatch,
           #[error("seat index out of bounds: idx={idx} max={max}")]
           SeatOutOfBounds { idx: usize, max: usize },
           #[error("invalid street transition from {from:?} to {to:?}")]
           InvalidStreetTransition { from: crate::state::Street, to: crate::state::Street },
           #[error("no active seats remaining")]
           NoActiveSeats,
           #[error("apply called on empty table (no HandStarted yet)")]
           ApplyOnEmptyTable,
           #[error("rng error: {0}")]
           Rng(#[from] RngError),
           #[error("event error: {0}")]
           Event(#[from] EventError),
       }

3. Create `rust/crates/poker-engine/src/state/position.rs`:

       use crate::state::{PlayerStatus, Seat};

       /// First-to-act preflop. Heads-up: BTN/SB acts first (dealer_idx).
       /// 3+ handed: UTG = (dealer_idx + 3) % n.
       /// Per D-06 + Pitfall 2 (heads-up special case is mandatory).
       pub fn first_to_act_preflop(seats: &[Seat], dealer_idx: usize) -> usize {
           let n = seats.len();
           if n == 2 { dealer_idx } else { (dealer_idx + 3) % n }
       }

       /// First-to-act postflop. (dealer_idx + 1) % n for all n>=2 (BB heads-up; SB n>=3).
       pub fn first_to_act_postflop(seats: &[Seat], dealer_idx: usize) -> usize {
           let n = seats.len();
           debug_assert!(n >= 2);
           (dealer_idx + 1) % n
       }

       /// Walk the ring forward from from_idx, returning the next index whose seat status is Active.
       /// If no Active seats exist, returns from_idx (caller must check NoActiveSeats).
       pub fn next_active_seat(seats: &[Seat], from_idx: usize) -> usize {
           let n = seats.len();
           if n == 0 { return from_idx; }
           for offset in 1..=n {
               let idx = (from_idx + offset) % n;
               if matches!(seats[idx].status, PlayerStatus::Active) {
                   return idx;
               }
           }
           from_idx
       }

       #[cfg(test)]
       mod tests {
           use super::*;
           use crate::state::{PlayerStatus, Seat};

           fn make_seats(n: usize) -> Vec<Seat> {
               (0..n).map(|_| Seat {
                   stack: 1000, commitment: 0, status: PlayerStatus::Active,
                   hole_cards: None, last_action: None,
               }).collect()
           }

           #[test]
           fn heads_up_preflop_acts_dealer() {
               for dealer in 0..2 {
                   assert_eq!(first_to_act_preflop(&make_seats(2), dealer), dealer);
               }
           }

           #[test]
           fn heads_up_postflop_acts_other() {
               assert_eq!(first_to_act_postflop(&make_seats(2), 0), 1);
               assert_eq!(first_to_act_postflop(&make_seats(2), 1), 0);
           }

           #[test]
           fn three_to_ten_handed_preflop_is_utg() {
               for n in 3..=10 {
                   for dealer in 0..n {
                       assert_eq!(first_to_act_preflop(&make_seats(n), dealer), (dealer + 3) % n,
                                  "n={} dealer={}", n, dealer);
                   }
               }
           }

           #[test]
           fn next_active_seat_skips_folded() {
               let mut seats = make_seats(5);
               seats[1].status = PlayerStatus::Folded;
               seats[2].status = PlayerStatus::AllIn;
               // From seat 0: skip 1 (folded) and 2 (allin), arrive at 3.
               assert_eq!(next_active_seat(&seats, 0), 3);
           }
       }

4. Create `rust/crates/poker-engine/src/state/table.rs` per RESEARCH.md "Pattern 1: Single-Mutator". Include:

   - `pub trait VariantHook: Send + Sync { fn id(&self) -> &'static str; fn min_players(&self) -> usize; fn max_players(&self) -> usize; fn deck(&self) -> Vec<crate::state::Card>; }`
   - `pub enum ContributionStatus { Active, AllIn, FoldedBefore }` with derives Clone+Copy+Debug+PartialEq+Eq+Serialize+Deserialize
   - `pub struct ContributionEntry { pub seat: usize, pub amount: u64, pub street: Street, pub status_at_contribution: ContributionStatus }` with same derives
   - `pub struct Table` with all 13 pub(crate) fields as listed in the interfaces. Imports: `crate::state::{Card, Seat, Street}`, `crate::rng::RngSource`, `crate::events::Event`, `std::collections::VecDeque`.
   - Implement read-only accessors:
     - `pub fn snapshot(&self) -> HandSnapshot` — builds HandSnapshot { hand_id, config: self.variant_config(), street, board: self.board.clone(), pots: vec![] /* Plan 06 fills */, seats: ..., action_idx: Some(self.action_idx), committed_seed_hash: self.committed_seed_hash }
     - `pub fn events(&self) -> &[Event] { &self.events }`
     - `pub fn current_action_idx(&self) -> usize { self.action_idx }`
     - `pub fn dealer_idx(&self) -> usize { self.dealer_idx }`
     - `pub fn street(&self) -> Street { self.street }`
     - `pub fn hand_id(&self) -> u64 { self.hand_id }`
     - `pub fn seats(&self) -> &[Seat] { &self.seats }`
     - `pub fn contributions(&self) -> &[ContributionEntry] { &self.contributions }`

   - For HandSnapshot construction, you'll need a TableConfig. The cleanest path: the variant exposes a default config OR the Table tracks the config given at HandStarted (preferred). Add a `pub(crate) config: TableConfig` field.

   - Implementation note: HandSnapshot's `seats: Vec<SeatPublic>` field requires mapping each Seat to a SeatPublic (no hole_cards). Implement `fn to_public(&self, seat_idx: usize) -> SeatPublic` private helper.

5. (M-2) Add `#[cfg(any(test, feature = "test-helpers"))] impl Table` block with `pub fn test_with_stacks(stacks: &[u64], variant: Box<dyn VariantHook>, rng: Box<dyn RngSource>) -> Self`. NOTE the cfg gate is `any(test, feature = "test-helpers")` — NOT just `test` — so cross-crate integration tests in `tests/*.rs` (which are a separate compile unit) can call this via the `test-helpers` feature flag (declared in Plan 01's poker-engine Cargo.toml). The constructor:
   - Builds seats from stacks (each seat: stack=given, commitment=0, status=Active, hole_cards=None, last_action=None)
   - dealer_idx=0, action_idx=first_to_act_preflop(...)
   - street=Preflop, board=vec![], deck=VecDeque::from(variant.deck())
   - contributions=vec![], hand_id=0
   - committed_seed_hash=None, revealed_seed=None
   - events=vec![]
   - config=TableConfig::nlh_default()

6. Add a #[cfg(test)] **noop** VariantHook impl `pub struct StubVariant;` — same module — implementing the trait for use in proptest constructors. `id()="stub"`, min/max=2/10, `deck()=` standard 52-card deck `(0..52).map(Card).collect()`.

7. Update `rust/crates/poker-engine/src/lib.rs` to add re-exports for the new types: `pub use state::{ContributionEntry, ContributionStatus, EngineError, first_to_act_preflop, first_to_act_postflop, next_active_seat, Table, VariantHook};`.

Verify by running:
- `cargo build -p poker-engine` — clean
- `cargo test -p poker-engine state::position` — at least 4 tests pass (heads-up preflop, heads-up postflop, 3-10 handed, skip folded)
- `cargo test -p poker-engine state::table` — Table builds via test_with_stacks (write a smoke test if needed)
- `cargo clippy -p poker-engine -- -D warnings` — passes
  </action>
  <verify>
    <automated>cd rust && cargo build -p poker-engine 2>&1 && cargo test -p poker-engine state::position 2>&1 | tee /tmp/pos-test.log && grep -q "test result: ok" /tmp/pos-test.log && cargo clippy -p poker-engine -- -D warnings 2>&1 && grep -q "if n == 2 { dealer_idx }" crates/poker-engine/src/state/position.rs && grep -q "pub(crate) seats: Vec<Seat>" crates/poker-engine/src/state/table.rs</automated>
  </verify>
  <done>
    - Table has pub(crate) fields (verifiable: pub(crate) appears for each of the 13 fields)
    - Position helpers cover 2-10 handed with n==2 branch
    - EngineError exists with at least 5 variants
    - Position tests pass (4+ tests)
    - clippy -D warnings passes
    - Implements: D-01 (sole mutator preparation), D-06 (n==2 branch), D-12 (sync engine), Pitfall 2 prevention
  </done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Implement events::apply (sole mutator) and events::replay; integration tests for action ordering and replay invariance</name>
  <files>
    rust/crates/poker-engine/src/events/mod.rs,
    rust/crates/poker-engine/src/events/apply.rs,
    rust/crates/poker-engine/src/events/replay.rs,
    rust/crates/poker-engine/tests/action_ordering.rs,
    rust/crates/poker-engine/tests/replay_invariance.rs,
    rust/crates/poker-engine/benches/engine.rs
  </files>
  <behavior>
    - events::apply mutates Table fields based on Event variant; ALWAYS appends event to table.events as final step
    - HandStarted: sets hand_id, dealer_idx, committed_seed_hash, populates seats from seat_assignments, sets street=Preflop, action_idx=first_to_act_preflop(...)
    - BlindsPosted: appends 2 ContributionEntry (SB + BB) to table.contributions
    - HoleCardsDealt: drains `deck_consumed` cards from front of table.deck and assigns hole_cards (deck source is the seeded RNG via Table::shuffle_deck)
    - ActionApplied: decrements seat.stack, increments seat.commitment, updates seat.status, appends to contributions, advances action_idx via next_active_seat
    - StreetAdvanced: appends revealed cards to board, sets street=to, action_idx=first_to_act_postflop
    - HandCompleted: stores revealed_seed, verifies SHA256(revealed_seed) == committed_seed_hash; returns EngineError::SeedHashMismatch on failure
    - events::replay constructs an empty Table (with given variant + rng) and applies each event in order; returns the final Table
    - Replay against the same event log produces a Table whose snapshot equals the original (ENGINE-07 — proptest)
    - Action ordering proptest: for n in 2..=10, dealer in 0..n, after a HandStarted event the action_idx equals first_to_act_preflop(seats, dealer)
    - Bench `apply_hot_path` measures time-per-apply on a synthetic action sequence
  </behavior>
  <read_first>
    - .planning/phases/01-game-engine-generalization/01-RESEARCH.md (section "Code Examples → Apply Function (Sole Mutator)" — verbatim sketch; section "proptest Strategies → Property: Replay Invariance, Property: Action Ordering Correctness")
    - .planning/research/PITFALLS.md (Pitfall 3 — non-deterministic seed; Pitfall 11 — replay drift)
    - rust/crates/poker-engine/src/state/table.rs (Task 1 — Table struct and accessors)
    - rust/crates/poker-engine/src/events/event.rs (Plan 03 — Event variants)
    - rust/crates/poker-engine/tests/action_ordering.rs (Plan 01 stub — replace)
    - rust/crates/poker-engine/tests/replay_invariance.rs (Plan 01 stub — replace)
    - rust/crates/poker-engine/benches/engine.rs (Plan 02 — extend, do not replace)
  </read_first>
  <action>
1. Create `rust/crates/poker-engine/src/events/apply.rs`. Imports:

       use crate::events::{Event, PotAward};
       use crate::state::{ContributionEntry, ContributionStatus, EngineError, PlayerStatus, Seat, Street, Table};
       use crate::state::position::{first_to_act_postflop, first_to_act_preflop, next_active_seat};
       use sha2::{Digest, Sha256};
       use std::collections::VecDeque;

   Define:

       /// SOLE state mutation pathway per D-01.
       /// Validation runs BEFORE this (Plan 07's Validator). apply() trusts the event payload.
       /// The event is appended to table.events as the final step (so partial failures don't pollute the log).
       pub fn apply(table: &mut Table, event: &Event) -> Result<(), EngineError> {
           match event {
               Event::HandStarted { hand_id, config, seat_assignments, dealer_idx, seed_hash, .. } => {
                   table.hand_id = *hand_id;
                   table.config = config.clone();
                   table.dealer_idx = *dealer_idx;
                   table.committed_seed_hash = Some(*seed_hash);
                   // Re-seat players from assignments
                   table.seats.clear();
                   for assign in seat_assignments {
                       table.seats.push(Seat {
                           stack: assign.starting_stack,
                           commitment: 0,
                           status: PlayerStatus::Active,
                           hole_cards: None,
                           last_action: None,
                       });
                   }
                   table.street = Street::Preflop;
                   table.board.clear();
                   table.contributions.clear();
                   table.action_idx = first_to_act_preflop(&table.seats, *dealer_idx);
                   // Reset deck: caller (real engine OR replay) must shuffle via RngSource separately.
                   // For replay: regeneration of deck happens via the seeded RNG when HoleCardsDealt is applied.
                   table.deck = VecDeque::from(table.variant.deck());
                   shuffle_deck(table);
               }
               Event::BlindsPosted { small_blind_seat, small_blind_amount, big_blind_seat, big_blind_amount, antes } => {
                   push_contribution(table, *small_blind_seat, *small_blind_amount, ContributionStatus::Active);
                   push_contribution(table, *big_blind_seat, *big_blind_amount, ContributionStatus::Active);
                   for (seat, amt) in antes {
                       push_contribution(table, *seat, *amt, ContributionStatus::Active);
                   }
                   // Decrement stacks accordingly
                   table.seats[*small_blind_seat].stack = table.seats[*small_blind_seat].stack.saturating_sub(*small_blind_amount);
                   table.seats[*small_blind_seat].commitment += small_blind_amount;
                   table.seats[*big_blind_seat].stack = table.seats[*big_blind_seat].stack.saturating_sub(*big_blind_amount);
                   table.seats[*big_blind_seat].commitment += big_blind_amount;
               }
               Event::HoleCardsDealt { deck_consumed } => {
                   let n = table.seats.len();
                   // Standard NLH: 2 cards per player. variant.hole_cards_per_player will live in Plan 07.
                   let cards_per_player = *deck_consumed / n;
                   debug_assert_eq!(cards_per_player * n, *deck_consumed);
                   for seat_idx in 0..n {
                       if let (Some(c1), Some(c2)) = (table.deck.pop_front(), table.deck.pop_front()) {
                           table.seats[seat_idx].hole_cards = Some([c1, c2]);
                       }
                   }
               }
               Event::ActionApplied { seat, action: _, amount, contribution_delta, resulting_status, street } => {
                   if *seat >= table.seats.len() {
                       return Err(EngineError::SeatOutOfBounds { idx: *seat, max: table.seats.len() });
                   }
                   let s = &mut table.seats[*seat];
                   s.stack = s.stack.saturating_sub(*contribution_delta);
                   s.commitment += contribution_delta;
                   s.status = *resulting_status;
                   let status_for_log = match resulting_status {
                       PlayerStatus::AllIn => ContributionStatus::AllIn,
                       PlayerStatus::Folded => ContributionStatus::FoldedBefore,
                       _ => ContributionStatus::Active,
                   };
                   table.contributions.push(ContributionEntry {
                       seat: *seat, amount: *amount, street: *street, status_at_contribution: status_for_log,
                   });
                   table.action_idx = next_active_seat(&table.seats, *seat);
               }
               Event::StreetAdvanced { from: _, to, board_cards_revealed, deck_consumed: _ } => {
                   table.street = *to;
                   table.board.extend(board_cards_revealed.iter().copied());
                   if !matches!(*to, Street::Showdown) {
                       table.action_idx = first_to_act_postflop(&table.seats, table.dealer_idx);
                   }
               }
               Event::UncalledBetReturned { seat, amount } => {
                   if *seat >= table.seats.len() {
                       return Err(EngineError::SeatOutOfBounds { idx: *seat, max: table.seats.len() });
                   }
                   table.seats[*seat].stack += *amount;
                   table.seats[*seat].commitment = table.seats[*seat].commitment.saturating_sub(*amount);
               }
               Event::ShowdownRevealed { revealed } => {
                   for (seat, hole) in revealed {
                       if *seat < table.seats.len() {
                           table.seats[*seat].hole_cards = Some(*hole);
                       }
                   }
               }
               Event::PotsAwarded { pots } => {
                   for award in pots {
                       for w in &award.winners {
                           if *w < table.seats.len() {
                               table.seats[*w].stack += award.amount_per_winner;
                           }
                       }
                       if let Some(rcpt) = award.remainder_recipient {
                           if rcpt < table.seats.len() {
                               table.seats[rcpt].stack += award.remainder;
                           }
                       }
                   }
               }
               Event::HandCompleted { revealed_seed, .. } => {
                   let computed: [u8; 32] = Sha256::digest(revealed_seed).into();
                   if Some(computed) != table.committed_seed_hash {
                       return Err(EngineError::SeedHashMismatch);
                   }
                   table.revealed_seed = Some(*revealed_seed);
               }
               Event::PlayerSatOut { seat, reason: _ } => {
                   if *seat < table.seats.len() {
                       table.seats[*seat].status = PlayerStatus::SittingOut;
                   }
               }
           }
           table.events.push(event.clone());
           Ok(())
       }

       fn push_contribution(table: &mut Table, seat: usize, amount: u64, status: ContributionStatus) {
           table.contributions.push(ContributionEntry {
               seat, amount, street: table.street, status_at_contribution: status,
           });
       }

       fn shuffle_deck(table: &mut Table) {
           // Fisher-Yates using table.rng (RngSource). RngSource ensures D-05 compliance.
           let mut deck: Vec<_> = table.deck.iter().copied().collect();
           for i in (1..deck.len()).rev() {
               let j = (table.rng.next_u64() % (i as u64 + 1)) as usize;
               deck.swap(i, j);
           }
           table.deck = deck.into();
       }

2. (M-7 + M-3) Create `rust/crates/poker-engine/src/events/replay.rs`:

       use crate::events::{apply::apply, Event};
       use crate::rng::RngSource;
       use crate::state::{EngineError, Table, VariantHook};
       use rand_chacha::ChaCha20Rng;
       use rand_chacha::rand_core::SeedableRng;

       /// Reconstruct a Table from an event log.
       ///
       /// **M-7 (replay determinism):** If the log contains `Event::HandCompleted`,
       /// extract `revealed_seed` and override `table.rng` with `ChaCha20Rng::from_seed(revealed_seed)`
       /// BEFORE walking events. This guarantees that `Event::HandStarted`'s deck shuffle
       /// produces the SAME deck order as the original hand, regardless of what `rng` the
       /// caller passed in. For mid-hand replays (no HandCompleted in log), the caller-supplied
       /// `rng` is used as-is — the resulting Table will be incomplete by definition.
       pub fn replay(
           events: &[Event],
           variant: Box<dyn VariantHook>,
           rng: Box<dyn RngSource>,
       ) -> Result<Table, EngineError> {
           // M-7: scan for HandCompleted to extract revealed_seed for deterministic reseed
           let revealed_seed = events.iter().find_map(|ev| match ev {
               Event::HandCompleted { revealed_seed, .. } => Some(*revealed_seed),
               _ => None,
           });
           let actual_rng: Box<dyn RngSource> = match revealed_seed {
               Some(seed) => Box::new(ChaCha20Rng::from_seed(seed)),
               None => rng, // mid-hand replay: trust caller's rng
           };
           let mut table = Table::empty(variant, actual_rng);
           for ev in events {
               apply(&mut table, ev)?;
           }
           Ok(table)
       }

   (M-3) Add `pub fn empty(variant: Box<dyn VariantHook>, rng: Box<dyn RngSource>) -> Self` to `state/table.rs` (PUBLIC, not pub(crate) — needed by Plan 07's Table::apply pathway and integration tests). Returns a Table with empty seats/board/deck/events/contributions and dealer_idx=0, action_idx=0, street=Preflop, hand_id=0, last_raise_size=0, config=TableConfig::nlh_default().

3. (N-6) Update `rust/crates/poker-engine/src/events/mod.rs` to add `pub mod apply; pub mod replay;` and `pub(crate) use apply::apply;` (apply is internal — D-01 single-pathway). The replay function is pub: `pub use replay::replay;`. Update `rust/crates/poker-engine/src/lib.rs` to export `pub use events::replay;` ONLY — `events::apply` is `pub(crate)` and accessed only via `Table::apply` (Plan 07) and `events::replay` internally. Tests in `tests/*.rs` invoke replay or use the public Table::apply pathway (Plan 07). This enforces D-01: callers MUST go through the validation pathway.

4. REPLACE `rust/crates/poker-engine/tests/action_ordering.rs` (Plan 01 stub):

       //! ENGINE-01 / ENGINE-06: Action order proptest.
       use poker_engine::{first_to_act_preflop, first_to_act_postflop, PlayerStatus, Seat};
       use proptest::prelude::*;

       fn make_seats(n: usize) -> Vec<Seat> {
           (0..n).map(|_| Seat {
               stack: 1000, commitment: 0, status: PlayerStatus::Active,
               hole_cards: None, last_action: None,
           }).collect()
       }

       proptest! {
           #[test]
           fn preflop_first_actor_correct(n in 2usize..=10, dealer in 0usize..10) {
               let seats = make_seats(n);
               let dealer = dealer % n;
               let actor = first_to_act_preflop(&seats, dealer);
               if n == 2 {
                   prop_assert_eq!(actor, dealer);
               } else {
                   prop_assert_eq!(actor, (dealer + 3) % n);
               }
           }

           #[test]
           fn postflop_first_actor_is_left_of_button(n in 2usize..=10, dealer in 0usize..10) {
               let seats = make_seats(n);
               let dealer = dealer % n;
               let actor = first_to_act_postflop(&seats, dealer);
               prop_assert_eq!(actor, (dealer + 1) % n);
           }
       }

5. REPLACE `rust/crates/poker-engine/tests/replay_invariance.rs` (Plan 01 stub) with a focused integration test. **Key constraint (N-6):** `events::apply` is `pub(crate)` so integration tests CANNOT call it directly. Instead, prove ENGINE-07 by calling `replay()` twice on the same event log and asserting bit-for-bit identical snapshots. M-7's reseeding logic guarantees this works even when the caller passes a different `rng` each time (because `revealed_seed` overrides the input rng).

       //! ENGINE-07: Replay invariance — replay(events) is deterministic (idempotent on output).
       use poker_engine::{replay, Card, CommitReveal, Event, PlayerStatus, RngSource, SeatAssignment, Table, TableConfig, Street, VariantHook};
       use rand_chacha::ChaCha20Rng;
       use rand_chacha::rand_core::SeedableRng;
       use std::collections::VecDeque;

       struct StubVariant;
       impl VariantHook for StubVariant {
           fn id(&self) -> &'static str { "stub" }
           fn min_players(&self) -> usize { 2 }
           fn max_players(&self) -> usize { 10 }
           fn deck(&self) -> Vec<Card> { (0..52u8).map(Card).collect() }
       }

       fn fresh_rng_seeded(seed_byte: u8) -> Box<dyn RngSource> {
           Box::new(ChaCha20Rng::from_seed([seed_byte; 32]))
       }

       fn synthetic_events() -> Vec<Event> {
           let cr = CommitReveal::generate().unwrap();
           let seed_hash = cr.hash;
           vec![
               Event::HandStarted {
                   hand_id: 1,
                   variant_id: "stub".into(),
                   config: TableConfig::nlh_default(),
                   seat_assignments: vec![
                       SeatAssignment { seat: 0, player_id: "A".into(), starting_stack: 1000 },
                       SeatAssignment { seat: 1, player_id: "B".into(), starting_stack: 1000 },
                   ],
                   dealer_idx: 0,
                   seed_hash,
                   timestamp_ms: 0,
               },
               Event::HandCompleted {
                   hand_id: 1,
                   revealed_seed: cr.seed,
                   final_stacks: vec![(0, 1000), (1, 1000)],
                   timestamp_ms: 1,
               },
           ]
       }

       #[test]
       fn replay_is_deterministic_across_different_input_rngs() {
           // Per M-7: replay() reseeds Table.rng from revealed_seed before walking events.
           // Therefore two replay() calls with DIFFERENT initial rngs must produce IDENTICAL snapshots.
           let events = synthetic_events();

           let table_a = replay(&events, Box::new(StubVariant), fresh_rng_seeded(7)).unwrap();
           let table_b = replay(&events, Box::new(StubVariant), fresh_rng_seeded(99)).unwrap();

           // Snapshots must match (ENGINE-07 — replay determinism guaranteed by M-7 reseed).
           assert_eq!(table_a.snapshot(), table_b.snapshot(),
               "replay determinism failed: same event log produced different snapshots from different input rngs");
       }

       // M-6: D-02 single-source-of-truth invariant
       proptest! {
           #![proptest_config(ProptestConfig { cases: 64, .. ProptestConfig::default() })]
           #[test]
           fn commitment_matches_contributions(
               events in prop::collection::vec(any::<TestActionEvent>(), 0..30)
           ) {
               // Build a synthetic event sequence and apply it.
               let mut table = Table::test_with_stacks(&[1000, 1000, 1000], Box::new(StubVariant), fresh_rng_seeded(7));
               // ... (apply sequence of legal-by-construction events)
               for seat_idx in 0..table.seats.len() {
                   let sum_contrib: u64 = table.contributions.iter()
                       .filter(|c| c.seat == seat_idx
                           && !matches!(c.status_at_contribution, ContributionStatus::FoldedBefore))
                       .map(|c| c.amount)
                       .sum();
                   prop_assert_eq!(table.seats[seat_idx].commitment, sum_contrib,
                       "D-02 single-source-of-truth: seat {} commitment ({}) != sum contributions ({})",
                       seat_idx, table.seats[seat_idx].commitment, sum_contrib);
               }
           }
       }
       // NOTE: TestActionEvent generator is a small Strategy that produces only legal-by-construction
       // ActionApplied events for the current Table state. See proptest book §"Filtering and combining strategies".

       #[test]
       fn tampered_revealed_seed_returns_seed_hash_mismatch() {
           let cr = CommitReveal::generate().unwrap();
           let mut bad = cr.seed;
           bad[0] ^= 1;
           let events = vec![
               Event::HandStarted {
                   hand_id: 1, variant_id: "stub".into(), config: TableConfig::nlh_default(),
                   seat_assignments: vec![SeatAssignment { seat: 0, player_id: "A".into(), starting_stack: 1000 },
                                           SeatAssignment { seat: 1, player_id: "B".into(), starting_stack: 1000 }],
                   dealer_idx: 0, seed_hash: cr.hash, timestamp_ms: 0,
               },
               Event::HandCompleted { hand_id: 1, revealed_seed: bad, final_stacks: vec![], timestamp_ms: 1 },
           ];
           let result = replay(&events, Box::new(StubVariant), fresh_rng_seeded(7));
           assert!(result.is_err(), "tampered seed must be rejected (SHA-256(revealed_seed) must match HandStarted.seed_hash)");
       }

   (M-3 already addressed in step 2 above: Table::empty is declared `pub` from the start as a deliberate API choice for tests, replay(), and Plan 07's variant-aware constructor.)

6. EXTEND `rust/crates/poker-engine/benches/engine.rs` with `apply_hot_path` bench. Build a small synthetic Vec<Event> (HandStarted + 10 ActionApplied + HandCompleted) and time how long it takes to apply all of them to a fresh Table. Add to `criterion_group!`. This establishes a baseline for D-12 (apply must be fast — target <1µs/event).

Verify by running:
- `cargo build -p poker-engine` — clean
- `cargo test -p poker-engine` — all prior tests + new ones pass; expect 15+ tests passing
- `cargo test -p poker-engine --test action_ordering` — proptest passes
- `cargo test -p poker-engine --test replay_invariance` — both tests pass
- `cargo bench -p poker-engine --no-run` — apply_hot_path bench compiles
- `cargo clippy -p poker-engine -- -D warnings` — passes
  </action>
  <verify>
    <automated>cd rust && cargo build -p poker-engine 2>&1 && cargo test -p poker-engine --test action_ordering 2>&1 | tee /tmp/ord.log && grep -q "test result: ok" /tmp/ord.log && cargo test -p poker-engine --test replay_invariance 2>&1 | tee /tmp/rep.log && grep -qE "test result: ok\. ([2-9]|[1-9][0-9]+) passed" /tmp/rep.log && cargo clippy -p poker-engine -- -D warnings 2>&1 && cargo bench -p poker-engine --no-run 2>&1 && grep -q "table.events.push" crates/poker-engine/src/events/apply.rs && grep -q "Sha256::digest" crates/poker-engine/src/events/apply.rs</automated>
  </verify>
  <done>
    - events::apply handles all 10 Event variants
    - events::replay reconstructs Table from log
    - Action ordering proptest passes (heads-up vs n>=3 branch verified)
    - Replay invariance test passes (apply path == replay path)
    - Tampered-seed test passes (SeedHashMismatch returned)
    - apply_hot_path bench compiles
    - clippy -D warnings passes
    - Implements: D-01 (sole mutator), D-06 (n==2 branch via apply), D-12 (sync engine), ENGINE-01 (n-player from 2 to 10), ENGINE-06 (action order), ENGINE-07 (replay determinism)
    - Pitfalls prevented: 2 (heads-up action), 3 (replay determinism), 8 (action order multi-way)
  </done>
</task>

</tasks>

<verification>
Run from `/Users/sujal/Desktop/Workspaces/Poker/rust/`:

1. `cargo build -p poker-engine` — clean
2. `cargo test -p poker-engine` — all tests pass (Plans 02+03+04+05 cumulative: 15+ tests)
3. `cargo test -p poker-engine --test action_ordering` — proptest passes
4. `cargo test -p poker-engine --test replay_invariance` — 2 tests pass
5. `cargo clippy -p poker-engine -- -D warnings` — passes (no thread_rng usage)
6. `cargo bench -p poker-engine --no-run` — bench harness compiles
7. `grep -c "pub(crate)" crates/poker-engine/src/state/table.rs` — at least 13 (one per Table field)
8. `grep -rn "thread_rng\\|rand::rng" crates/poker-engine/src` — zero hits
</verification>

<success_criteria>
- Table struct exists with 13 pub(crate) fields
- events::apply is the SOLE state mutator (verifiable by grep: only apply.rs writes to table.* fields outside read-only accessors and #[cfg(test)] constructors)
- events::replay reconstructs Table identically to step-by-step apply
- Action ordering proptest passes for n in 2..=10
- Heads-up branch (n==2) works distinctly from generic (dealer + 3) % n
- Replay determinism proven via integration test
- Bench harness includes apply_hot_path
</success_criteria>

<output>
After completion, create `.planning/phases/01-game-engine-generalization/01-05-SUMMARY.md` covering:
- state module additions: table.rs (Table struct + ContributionEntry/Status + VariantHook trait + StubVariant for tests), position.rs (3 helpers), error.rs (EngineError)
- events module additions: apply.rs (sole mutator, all 10 Event variants), replay.rs (replay helper)
- Tests passing: position helpers (4+), action_ordering proptest (2+), replay_invariance (2)
- Bench: apply_hot_path added
- Decisions implemented: D-01 (sole mutator), D-06 (heads-up branch), D-10 (EngineError), D-12 (sync)
- Requirements addressed: ENGINE-01, ENGINE-06, ENGINE-07
- Pitfalls prevented: 2, 3, 8
- INTERIM NOTE: VariantHook is a minimal trait. Plan 07 introduces the full GameVariant trait in variants/ and either extends VariantHook with default-impl shim methods or replaces table.variant's type bound. Document the migration path used.
</output>
