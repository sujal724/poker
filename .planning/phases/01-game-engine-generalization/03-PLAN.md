---
phase: 01-game-engine-generalization
plan: 03
type: execute
wave: 2
depends_on: [01, 02]
files_modified:
  - rust/crates/poker-engine/src/lib.rs
  - rust/crates/poker-engine/src/events/mod.rs
  - rust/crates/poker-engine/src/events/event.rs
  - rust/crates/poker-engine/src/events/snapshot.rs
  - rust/crates/poker-engine/src/events/error.rs
  - rust/crates/poker-engine/src/events/codec.rs
  - rust/crates/poker-engine/tests/events_codec.rs
autonomous: true
requirements: [ENGINE-07]
must_haves:
  truths:
    - "Event enum has exactly 10 variants covering hand lifecycle (HandStarted/BlindsPosted/HoleCardsDealt/ActionApplied/StreetAdvanced/UncalledBetReturned/ShowdownRevealed/PotsAwarded/HandCompleted/PlayerSatOut) — M-1 corrected from 9"
    - "HandSnapshot and DecisionSnapshot read-model types exist"
    - "PotAward struct exists with winners + amount_per_winner + remainder fields"
    - "Every Event/Snapshot/PotAward type derives Serialize and Deserialize"
    - "Event round-trips through serde_json (JSON storage codec — D-11)"
    - "Event round-trips through rmp-serde (MessagePack hot-path codec — D-11)"
    - "Schema-evolution attributes (#[serde(default)]) are present on optional fields"
    - "EventError thiserror enum exists"
  artifacts:
    - path: "rust/crates/poker-engine/src/events/event.rs"
      provides: "Event enum + supporting types (PotAward, SeatAssignment, SitOutReason)"
      contains: "pub enum Event"
    - path: "rust/crates/poker-engine/src/events/snapshot.rs"
      provides: "HandSnapshot + DecisionSnapshot read models"
      contains: "pub struct HandSnapshot"
    - path: "rust/crates/poker-engine/src/events/error.rs"
      provides: "EventError thiserror enum"
      contains: "pub enum EventError"
    - path: "rust/crates/poker-engine/src/events/codec.rs"
      provides: "Dual-codec helpers (to_json/from_json/to_msgpack/from_msgpack)"
      contains: "pub fn to_json"
    - path: "rust/crates/poker-engine/tests/events_codec.rs"
      provides: "Round-trip integration tests for both JSON and MessagePack"
      contains: "json_round_trip"
  key_links:
    - from: "rust/crates/poker-engine/src/events/event.rs"
      to: "crate::state (Action, Card, Street, TableConfig)"
      via: "use poker_engine::state::*"
      pattern: "use crate::state"
    - from: "rust/crates/poker-engine/src/events/codec.rs"
      to: "serde_json + rmp-serde"
      via: "fn to_json/from_json/to_msgpack/from_msgpack"
      pattern: "(serde_json|rmp_serde)::"
    - from: "rust/crates/poker-engine/src/lib.rs"
      to: "src/events/mod.rs"
      via: "pub mod events;"
      pattern: "pub mod events"
---

<objective>
Define the Event enum (canonical wire format and replay format per D-01), HandSnapshot/DecisionSnapshot read models, and dual-codec helpers (serde_json + rmp-serde per D-11). This is a Wave 1 leaf module — depends only on Plan 02's state types and runs in parallel with Plan 04.

Purpose: D-01 Event log is the single source of truth for state transitions. D-11 dual-codec design lets Phase 2 use JSON for storage and MessagePack for WebSocket hot path with one set of derives. This plan locks the event vocabulary so Plan 05 (engine state machine + apply()) and Plan 07 (variants) can consume it.

Output: poker-engine crate exports `Event`, `HandSnapshot`, `DecisionSnapshot`, `PotAward`, `EventError`, plus codec helpers. Integration tests prove every Event variant round-trips through both JSON and MessagePack identically.
</objective>

<execution_context>
@$HOME/.claude/get-shit-done/workflows/execute-plan.md
@$HOME/.claude/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/phases/01-game-engine-generalization/01-CONTEXT.md
@.planning/phases/01-game-engine-generalization/01-RESEARCH.md
@.planning/phases/01-game-engine-generalization/01-02-SUMMARY.md

# Reference codebase (consult for shape — DO NOT modify):
@rust/crates/poker-api/src/lib.rs

<interfaces>
This plan CONSUMES state types from Plan 02 and CREATES the event vocabulary that Plan 05 (engine state machine) and Plan 07 (variants) will consume.

From Plan 02 (already exported on the crate root):
- poker_engine::Action (Fold/Check/Call/Bet/Raise/AllIn with seat + amount)
- poker_engine::Card (u8 0..52)
- poker_engine::Street (Preflop/Flop/Turn/River/Showdown)
- poker_engine::TableConfig (u64 amounts, max_seats)
- poker_engine::PlayerStatus (Waiting/Active/Folded/AllIn/SittingOut)

This plan CREATES:
Event enum: pub enum Event with #[serde(tag = "type", rename_all = "snake_case")]. Variants with payload shapes:
- HandStarted { hand_id: u64, variant_id: String, config: TableConfig, seat_assignments: Vec<SeatAssignment>, dealer_idx: usize, seed_hash: [u8; 32], timestamp_ms: u64 }
- BlindsPosted { small_blind_seat: usize, small_blind_amount: u64, big_blind_seat: usize, big_blind_amount: u64, antes: Vec<(usize, u64)> }
- HoleCardsDealt { deck_consumed: usize }  // cards intentionally omitted (privacy)
- ActionApplied { seat: usize, action: Action, amount: u64, contribution_delta: u64, resulting_status: PlayerStatus, street: Street }
- StreetAdvanced { from: Street, to: Street, board_cards_revealed: Vec<Card>, deck_consumed: usize }
- UncalledBetReturned { seat: usize, amount: u64 }
- ShowdownRevealed { revealed: Vec<(usize, [Card; 2])> }
- PotsAwarded { pots: Vec<PotAward> }
- HandCompleted { hand_id: u64, revealed_seed: [u8; 32], final_stacks: Vec<(usize, u64)>, timestamp_ms: u64 }
- PlayerSatOut { seat: usize, reason: SitOutReason }

PotAward: pub struct PotAward { pot_index: usize, amount_total: u64, winners: Vec<usize>, amount_per_winner: u64, remainder: u64, remainder_recipient: Option<usize> }

SeatAssignment: pub struct SeatAssignment { seat: usize, player_id: String, starting_stack: u64 }

SitOutReason: pub enum SitOutReason { Disconnected, Timeout, Voluntary }

HandSnapshot: pub struct HandSnapshot { hand_id: u64, config: TableConfig, street: Street, board: Vec<Card>, pots: Vec<Pot>, seats: Vec<SeatPublic>, action_idx: Option<usize>, committed_seed_hash: Option<[u8; 32]> } — note: Pot type comes from Plan 06 (state::pot). For this plan, define a minimal `Pot { amount: u64, eligible: Vec<usize> }` placeholder in events/snapshot.rs that Plan 06 will replace by re-export.

SeatPublic: pub struct SeatPublic { seat: usize, stack: u64, status: PlayerStatus, last_action: Option<Action> } — public-only seat view (no hole_cards).

DecisionSnapshot: pub struct DecisionSnapshot { hand: HandSnapshot, hero_seat: usize, hero_hole_cards: [Card; 2], legal_actions: Vec<Action>, min_raise: u64, max_raise: u64, to_call: u64 }

EventError: thiserror enum with at least one variant: SerializeError(String).

Codec helpers in events/codec.rs:
- pub fn to_json<T: Serialize>(value: &T) -> Result<String, EventError>
- pub fn from_json<T: DeserializeOwned>(s: &str) -> Result<T, EventError>
- pub fn to_msgpack<T: Serialize>(value: &T) -> Result<Vec<u8>, EventError>
- pub fn from_msgpack<T: DeserializeOwned>(b: &[u8]) -> Result<T, EventError>

All event/snapshot types derive: Clone, Debug, Serialize, Deserialize, PartialEq.
Optional fields use #[serde(default)] for forward-compat (Pitfall 5 — schema evolution).
</interfaces>
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Task 1: Define Event enum, supporting types (PotAward/SeatAssignment/SitOutReason), and EventError</name>
  <files>
    rust/crates/poker-engine/src/lib.rs,
    rust/crates/poker-engine/src/events/mod.rs,
    rust/crates/poker-engine/src/events/event.rs,
    rust/crates/poker-engine/src/events/error.rs
  </files>
  <behavior>
    - Event enum has exactly the 10 variants specified in interfaces section
    - Every variant has correct field types (per RESEARCH.md "Event Enum Design")
    - Every payload type derives Clone + Debug + Serialize + Deserialize + PartialEq
    - Event uses #[serde(tag = "type", rename_all = "snake_case")] discriminator
    - Optional/added-later fields tagged with #[serde(default)] (Pitfall 5)
    - PotAward.remainder_recipient is Option<usize> with #[serde(default)]
    - SitOutReason enum has Disconnected/Timeout/Voluntary
    - EventError has at least SerializeError(String) variant
    - poker_engine::{Event, PotAward, SeatAssignment, SitOutReason, EventError} are publicly accessible
  </behavior>
  <read_first>
    - .planning/phases/01-game-engine-generalization/01-RESEARCH.md (section "Event Enum Design → Comprehensive Event Catalog" — the verbatim Event variant list and field shapes)
    - .planning/phases/01-game-engine-generalization/01-RESEARCH.md (section "Common Pitfalls → Pitfall 5: Event Replay Drift on Schema Evolution")
    - rust/crates/poker-api/src/lib.rs (existing ReplayEvent reference shape — borrow concept, not verbatim)
    - rust/crates/poker-engine/src/lib.rs (Plan 02 left it with `pub mod state; pub mod rng;` and re-exports)
    - rust/crates/poker-engine/src/state/action.rs (Action enum we re-use)
  </read_first>
  <action>
1. Update `rust/crates/poker-engine/src/lib.rs`. Add `pub mod events;` and add re-exports `pub use events::{DecisionSnapshot, Event, EventError, HandSnapshot, PotAward, SeatAssignment, SeatPublic, SitOutReason};` plus the Pot placeholder noted below.

2. Create `rust/crates/poker-engine/src/events/mod.rs` declaring submodules `codec`, `error`, `event`, `snapshot` and re-exporting their public types.

3. Create `rust/crates/poker-engine/src/events/error.rs`:

       use thiserror::Error;
       #[derive(Error, Debug)]
       pub enum EventError {
           #[error("serialization failed: {0}")]
           SerializeError(String),
           #[error("deserialization failed: {0}")]
           DeserializeError(String),
       }

4. Create `rust/crates/poker-engine/src/events/event.rs`. Imports:
   - `serde::{Deserialize, Serialize}`
   - `crate::state::{Action, Card, PlayerStatus, Street, TableConfig}`

   Define helper types FIRST:
   - `pub struct SeatAssignment { pub seat: usize, pub player_id: String, pub starting_stack: u64 }` — derive Clone+Debug+Serialize+Deserialize+PartialEq+Eq
   - `pub enum SitOutReason { Disconnected, Timeout, Voluntary }` — same derives + Copy + #[serde(rename_all = "snake_case")]
   - `pub struct PotAward { pub pot_index: usize, pub amount_total: u64, pub winners: Vec<usize>, pub amount_per_winner: u64, pub remainder: u64, #[serde(default)] pub remainder_recipient: Option<usize> }` — derive Clone+Debug+Serialize+Deserialize+PartialEq+Eq

   Then define Event:

       #[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
       #[serde(tag = "type", rename_all = "snake_case")]
       pub enum Event {
           HandStarted { hand_id: u64, variant_id: String, config: TableConfig, seat_assignments: Vec<SeatAssignment>, dealer_idx: usize, seed_hash: [u8; 32], #[serde(default)] timestamp_ms: u64 },
           BlindsPosted { small_blind_seat: usize, small_blind_amount: u64, big_blind_seat: usize, big_blind_amount: u64, #[serde(default)] antes: Vec<(usize, u64)> },
           HoleCardsDealt { deck_consumed: usize },
           ActionApplied { seat: usize, action: Action, amount: u64, contribution_delta: u64, resulting_status: PlayerStatus, street: Street },
           StreetAdvanced { from: Street, to: Street, board_cards_revealed: Vec<Card>, deck_consumed: usize },
           UncalledBetReturned { seat: usize, amount: u64 },
           ShowdownRevealed { revealed: Vec<(usize, [Card; 2])> },
           PotsAwarded { pots: Vec<PotAward> },
           HandCompleted { hand_id: u64, revealed_seed: [u8; 32], final_stacks: Vec<(usize, u64)>, #[serde(default)] timestamp_ms: u64 },
           PlayerSatOut { seat: usize, reason: SitOutReason },
       }

   IMPORTANT: TableConfig must derive PartialEq + Eq for Event to derive PartialEq + Eq. If Plan 02 didn't include those derives, add them now to `state/config.rs`. Do the same for `Seat` only if needed by HandSnapshot (likely not — HandSnapshot uses SeatPublic).

   Add internal `#[cfg(test)]` test `event_variant_count_is_ten` that builds a Vec of 10 distinct Event variants and asserts `assert_eq!(events.len(), 10)`. This catches accidental variant deletion in future refactors.

5. Verify with `cargo build -p poker-engine && cargo test -p poker-engine events::event`.

DECISION rationale recap (per CONTEXT.md):
- D-01 single-mutator: Event log is the canonical mutation pathway. apply() in Plan 05 reads these variants.
- D-11 dual codec: serde derives drive both JSON and MessagePack — added in Task 2.
- Pitfall 5: forward-compat via #[serde(default)] on optional/timestamp fields.
  </action>
  <verify>
    <automated>cd rust && cargo build -p poker-engine 2>&1 && cargo test -p poker-engine events::event 2>&1 | tee /tmp/events-test.log && grep -q "test result: ok" /tmp/events-test.log && grep -c "HandStarted\|BlindsPosted\|HoleCardsDealt\|ActionApplied\|StreetAdvanced\|UncalledBetReturned\|ShowdownRevealed\|PotsAwarded\|HandCompleted\|PlayerSatOut" crates/poker-engine/src/events/event.rs | awk '$1 >= 10 { exit 0 } { exit 1 }'</automated>
  </verify>
  <done>
    - Event enum has all 10 variants compiled
    - PotAward, SeatAssignment, SitOutReason types exist and derive Serialize/Deserialize
    - EventError enum exists with at least SerializeError + DeserializeError variants
    - poker_engine::{Event, PotAward, SeatAssignment, SitOutReason, EventError} are crate-public
    - Test event_variant_count_is_ten passes
    - Implements D-01 (event log canonical), D-10 (per-module thiserror)
  </done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Define HandSnapshot/DecisionSnapshot read models, dual-codec helpers, and round-trip tests</name>
  <files>
    rust/crates/poker-engine/src/events/snapshot.rs,
    rust/crates/poker-engine/src/events/codec.rs,
    rust/crates/poker-engine/tests/events_codec.rs
  </files>
  <behavior>
    - HandSnapshot struct exists with the documented fields
    - DecisionSnapshot struct exists with hero_seat + hero_hole_cards + legal_actions + min/max_raise + to_call
    - SeatPublic struct exists (no hole_cards — Pitfall 6 privacy)
    - Pot placeholder struct exists in events/snapshot.rs with `amount: u64, eligible: Vec<usize>` (Plan 06 will move this to state/pot.rs and re-export from there)
    - Codec helpers compile and successfully round-trip every Event variant
    - JSON round-trip: serde_json::to_string -> serde_json::from_str returns equal Event
    - MessagePack round-trip: rmp_serde::to_vec_named -> rmp_serde::from_slice returns equal Event
    - Integration test exercises ALL 10 Event variants for both codecs
    - Schema-drift test: Decode an old-style payload (missing the new `timestamp_ms` field) and assert default value (0) is filled in (Pitfall 5)
  </behavior>
  <read_first>
    - rust/crates/poker-engine/src/events/event.rs (Task 1 created this — Event variant list)
    - .planning/phases/01-game-engine-generalization/01-RESEARCH.md (section "Event Enum Design → Snapshot Types"; section "Standard Stack" — rmp-serde 1.3 API)
    - rust/crates/poker-engine/Cargo.toml (Plan 01 added serde_json + rmp-serde as workspace deps)
  </read_first>
  <action>
1. Create `rust/crates/poker-engine/src/events/snapshot.rs`:

   Imports:

       use serde::{Deserialize, Serialize};
       use crate::state::{Action, Card, PlayerStatus, Street, TableConfig};
       use crate::events::event::PotAward;

   Define a placeholder Pot type (Plan 06 will replace with state::pot::Pot via re-export and remove this stub):

       #[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
       pub struct Pot {
           pub amount: u64,
           pub eligible: Vec<usize>,
       }

   Define SeatPublic (privacy: hole_cards excluded):

       #[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
       pub struct SeatPublic {
           pub seat: usize,
           pub stack: u64,
           pub status: PlayerStatus,
           pub last_action: Option<Action>,
       }

   Define HandSnapshot:

       #[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
       pub struct HandSnapshot {
           pub hand_id: u64,
           pub config: TableConfig,
           pub street: Street,
           pub board: Vec<Card>,
           pub pots: Vec<Pot>,
           pub seats: Vec<SeatPublic>,
           pub action_idx: Option<usize>,
           #[serde(default)]
           pub committed_seed_hash: Option<[u8; 32]>,
       }

   Define DecisionSnapshot (excludes Eq because hero_hole_cards is [Card; 2] which derives Eq, fine — keep PartialEq + Eq):

       #[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
       pub struct DecisionSnapshot {
           pub hand: HandSnapshot,
           pub hero_seat: usize,
           pub hero_hole_cards: [Card; 2],
           pub legal_actions: Vec<Action>,
           pub min_raise: u64,
           pub max_raise: u64,
           pub to_call: u64,
       }

   IMPORTANT: TableConfig must derive PartialEq + Eq. If Plan 02 didn't, add `, PartialEq, Eq` to its derive list now.

2. Create `rust/crates/poker-engine/src/events/codec.rs`:

   Imports:

       use serde::{de::DeserializeOwned, Serialize};
       use crate::events::error::EventError;

   Four functions:

       pub fn to_json<T: Serialize>(value: &T) -> Result<String, EventError> {
           serde_json::to_string(value).map_err(|e| EventError::SerializeError(e.to_string()))
       }
       pub fn from_json<T: DeserializeOwned>(s: &str) -> Result<T, EventError> {
           serde_json::from_str(s).map_err(|e| EventError::DeserializeError(e.to_string()))
       }
       pub fn to_msgpack<T: Serialize>(value: &T) -> Result<Vec<u8>, EventError> {
           rmp_serde::to_vec_named(value).map_err(|e| EventError::SerializeError(e.to_string()))
       }
       pub fn from_msgpack<T: DeserializeOwned>(b: &[u8]) -> Result<T, EventError> {
           rmp_serde::from_slice(b).map_err(|e| EventError::DeserializeError(e.to_string()))
       }

   Use `to_vec_named` (not `to_vec`) so MessagePack output preserves field names — this guarantees forward-compat with #[serde(default)] (Pitfall 5).

   Add a `#[cfg(test)]` module with a single round-trip test on a HandStarted Event covering both codecs.

3. Update `rust/crates/poker-engine/src/events/mod.rs` to declare and re-export new types: `pub use snapshot::{DecisionSnapshot, HandSnapshot, Pot, SeatPublic};`. Re-export codec helpers `pub use codec::{from_json, from_msgpack, to_json, to_msgpack};`.

4. Update `rust/crates/poker-engine/src/lib.rs` re-exports to include `Pot`, `SeatPublic`, `DecisionSnapshot`, `HandSnapshot` and codec helpers (`to_json`, `from_json`, `to_msgpack`, `from_msgpack`).

5. REPLACE `rust/crates/poker-engine/tests/events_codec.rs` (currently does not exist — create it). Note: this is a NEW test file, not in the Plan 01 stub list. Add a minimal stub at top: doc-comment "// ENGINE-07 / D-11: Event dual-codec round-trip tests." Then implement these tests using only the public crate API:

   - `json_round_trip_all_variants`: Build a Vec<Event> with 10 entries, one per variant. For each, call to_json -> from_json -> assert equality.
   - `msgpack_round_trip_all_variants`: Same vector, to_msgpack -> from_msgpack -> assert equality.
   - `schema_evolution_default_field_filled`: Build a HandStarted JSON string MISSING the `timestamp_ms` field. Decode via from_json::<Event>(...). Assert the resulting timestamp_ms == 0 (Pitfall 5).
   - `pot_award_omitting_remainder_recipient_decodes`: Build a PotAward JSON string MISSING `remainder_recipient` field. Decode and assert remainder_recipient == None.

   Each test must use only public re-exports from `poker_engine`.

Verify by running:
- `cargo build -p poker-engine` — clean
- `cargo test -p poker-engine events::` — internal codec test passes
- `cargo test -p poker-engine --test events_codec` — all 4 integration tests pass
- `cargo clippy -p poker-engine -- -D warnings` — passes
  </action>
  <verify>
    <automated>cd rust && cargo build -p poker-engine 2>&1 && cargo test -p poker-engine events:: 2>&1 | tee /tmp/events-mod.log && grep -q "test result: ok" /tmp/events-mod.log && cargo test -p poker-engine --test events_codec 2>&1 | tee /tmp/events-codec.log && grep -qE "test result: ok\. ([4-9]|[1-9][0-9]+) passed" /tmp/events-codec.log && cargo clippy -p poker-engine -- -D warnings 2>&1</automated>
  </verify>
  <done>
    - HandSnapshot, DecisionSnapshot, SeatPublic, Pot (placeholder) types exist and derive Serialize/Deserialize/PartialEq/Eq
    - codec module exposes to_json/from_json/to_msgpack/from_msgpack returning Result<_, EventError>
    - Integration test events_codec passes 4 tests covering: JSON round-trip 10 variants, MessagePack round-trip 10 variants, schema evolution (timestamp_ms default), schema evolution (remainder_recipient default)
    - clippy -D warnings passes
    - Implements: D-11 (dual codec), Pitfall 5 (schema evolution defaults)
    - Note: Plan 06 will replace events::snapshot::Pot with state::pot::Pot via re-export
  </done>
</task>

</tasks>

<verification>
Run from `/Users/sujal/Desktop/Workspaces/Poker/rust/`:

1. `cargo build -p poker-engine` — clean build, zero warnings
2. `cargo test -p poker-engine` — at least 11 tests pass (Plan 02's 7 + Plan 03's variant_count + 4 codec round-trips)
3. `cargo test -p poker-engine --test events_codec` — exactly 4 tests pass
4. `cargo clippy -p poker-engine -- -D warnings` — passes
5. `grep -c "Event::" crates/poker-engine/tests/events_codec.rs` — must show >= 10 (one per variant)
6. `grep -q "to_vec_named" crates/poker-engine/src/events/codec.rs` — MessagePack uses named (not positional) encoding for forward compat
</verification>

<success_criteria>
- Event enum exposes 10 variants per RESEARCH.md "Event Enum Design"
- HandSnapshot + DecisionSnapshot + PotAward types exist and serialize correctly
- Both JSON and MessagePack codecs round-trip every Event variant
- Schema-evolution defaults (Pitfall 5) work for at least 2 fields (timestamp_ms, remainder_recipient)
- All event/snapshot types derive PartialEq+Eq (enables apply()/replay() equality assertions in Plan 05)
- Plan 05 (engine apply) and Plan 07 (variants) can `use poker_engine::Event` directly
</success_criteria>

<output>
After completion, create `.planning/phases/01-game-engine-generalization/01-03-SUMMARY.md` covering:
- events module: 4 files (mod, event, snapshot, error, codec)
- Event variant count and field shapes
- Snapshot types (HandSnapshot, DecisionSnapshot, SeatPublic, Pot placeholder)
- Codec helpers and which crates they wrap (serde_json, rmp-serde with to_vec_named)
- 4+ integration tests in tests/events_codec.rs
- Decisions implemented: D-01 (event log), D-10 (EventError), D-11 (dual codec)
- Requirements addressed: ENGINE-07 foundation (replay determinism via canonical Event log)
- Pitfalls prevented: 5 (#[serde(default)]), 6 (privacy via SeatPublic excluding hole_cards)
- Note for Plan 06: events::snapshot::Pot is a placeholder; Plan 06 introduces state::pot::Pot and either re-exports it through events::snapshot or moves consumers to state::pot
</output>
