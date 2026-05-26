---
phase: 01-game-engine-generalization
plan: 07
type: execute
wave: 5
depends_on: [04, 05, 06]
files_modified:
  - rust/crates/poker-engine/src/lib.rs
  - rust/crates/poker-engine/src/variants/mod.rs
  - rust/crates/poker-engine/src/variants/trait_def.rs
  - rust/crates/poker-engine/src/variants/nlh.rs
  - rust/crates/poker-engine/src/validation/mod.rs
  - rust/crates/poker-engine/src/validation/validator.rs
  - rust/crates/poker-engine/src/validation/error.rs
  - rust/crates/poker-engine/src/validation/rules/mod.rs
  - rust/crates/poker-engine/src/validation/rules/turn_order.rs
  - rust/crates/poker-engine/src/validation/rules/street_open.rs
  - rust/crates/poker-engine/src/validation/rules/action_legality.rs
  - rust/crates/poker-engine/src/validation/rules/stack_bounds.rs
  - rust/crates/poker-engine/src/validation/rules/min_bet.rs
  - rust/crates/poker-engine/src/validation/rules/min_raise.rs
  - rust/crates/poker-engine/src/validation/rules/all_in_bounds.rs
  - rust/crates/poker-engine/src/validation/rules/duplicate_action.rs
  - rust/crates/poker-engine/src/state/table.rs
  - rust/crates/poker-engine/src/events/apply.rs  # M-8: update last_raise_size on HandStarted (=big_blind) and ActionApplied (Bet/Raise/AllIn delta)
  - rust/crates/poker-engine/tests/validation_rules.rs
  - rust/crates/poker-engine/tests/replay_invariance.rs
autonomous: true
requirements: [ENGINE-01, ENGINE-08]
must_haves:
  truths:
    - "GameVariant trait exists with full surface (id, min/max_players, hole_cards_per_player, board_size, street_plan, betting_structure, validation_rules, evaluate_hand, settle_pots, deck)"
    - "NoLimitHoldem implements GameVariant: id=nlh, min/max=2/10, hole_cards=2, board=5, NLH street plan, NoLimit betting"
    - "NoLimitHoldem.evaluate_hand wraps eval::evaluate_seven_card from Plan 04"
    - "NoLimitHoldem.settle_pots wraps state::pot::settle_pots from Plan 06"
    - "Validator + Rule trait exist; Validator::for_variant composes rule list from variant.validation_rules"
    - "ValidationError thiserror enum derives Serialize and has at least 8 variants"
    - "Each of the 8 NLH validation rules has at least one positive (legal) and one negative (illegal) test case"
    - "Table::apply(action) validates via Validator before mutating via events::apply (single end-to-end pathway)"
    - "Crate-level Error facade composes ValidationError, EngineError, RngError, EventError, EvalError via #[from]"
    - "M-8: events/apply.rs Event::HandStarted handler sets table.last_raise_size = config.big_blind"
    - "M-8: events/apply.rs Event::ActionApplied handler sets table.last_raise_size = delta_above_max for Bet/Raise/AllIn (only when delta > 0)"
    - "M-8 verification: with last_raise_size correctly maintained, MinRaiseRule rejects a $1-over-current raise (proves rule is not neutralized)"
    - "M-2: Plan 07 tests use poker-engine = { path = \"../poker-engine\", features = [\"test-helpers\"] } in poker-py dev-deps if needed; integration tests in poker-engine itself use the workspace self-include with test-helpers feature (declared in Plan 01)"
  artifacts:
    - path: "rust/crates/poker-engine/src/variants/trait_def.rs"
      provides: "GameVariant trait + StreetTransition + BettingStructure"
      contains: "pub trait GameVariant"
    - path: "rust/crates/poker-engine/src/variants/nlh.rs"
      provides: "NoLimitHoldem GameVariant impl"
      contains: "impl GameVariant for NoLimitHoldem"
    - path: "rust/crates/poker-engine/src/validation/validator.rs"
      provides: "Validator struct + Rule trait + ValidatedAction newtype"
      contains: "pub trait Rule"
    - path: "rust/crates/poker-engine/src/validation/error.rs"
      provides: "ValidationError thiserror Serialize-derived enum"
      contains: "pub enum ValidationError"
    - path: "rust/crates/poker-engine/src/validation/rules/mod.rs"
      provides: "Module gateway re-exporting 8 concrete NLH rules"
      contains: "pub use turn_order"
  key_links:
    - from: "rust/crates/poker-engine/src/variants/nlh.rs"
      to: "rust/crates/poker-engine/src/eval/rs_poker.rs"
      via: "evaluate_hand calls evaluate_seven_card"
      pattern: "evaluate_seven_card"
    - from: "rust/crates/poker-engine/src/variants/nlh.rs"
      to: "rust/crates/poker-engine/src/state/pot.rs"
      via: "settle_pots calls state::pot::settle_pots"
      pattern: "settle_pots"
    - from: "rust/crates/poker-engine/src/state/table.rs"
      to: "rust/crates/poker-engine/src/validation/validator.rs"
      via: "Table::apply validates before mutating"
      pattern: "Validator::for_variant"
    - from: "rust/crates/poker-engine/src/state/table.rs"
      to: "rust/crates/poker-engine/src/variants/trait_def.rs"
      via: "Box dyn GameVariant replaces interim VariantHook"
      pattern: "Box<dyn GameVariant>"
---

<objective>
Define the full GameVariant trait (D-03), implement NoLimitHoldem, and build the Validator + Rule composition pattern (D-07) with 8 concrete NLH rules. Wire Table::apply(action) so it validates THEN mutates via events::apply. Replace Plan 05 interim VariantHook trait with full GameVariant.

Purpose: D-03 (pluggable variants) plus D-07 (composable validation) close in this plan. ENGINE-08 (action validation rejects illegal moves) closes here. ENGINE-01 (n-player tables) gets its final closure when NLH declares min/max players = 2/10. This is the wiring plan that ties Plan 04 evaluator + Plan 05 apply + Plan 06 pot logic into a single Table::apply pathway.

Output: poker-engine exposes GameVariant trait, NoLimitHoldem impl, Validator, Rule trait, 8 NLH Rule impls, ValidationError enum (Serialize-derived for client/agent feedback). Table::apply validates and mutates atomically. Per-rule unit tests in tests/validation_rules.rs prove each rule rejects exactly the illegal cases it targets.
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
@.planning/phases/01-game-engine-generalization/01-04-SUMMARY.md
@.planning/phases/01-game-engine-generalization/01-05-SUMMARY.md
@.planning/phases/01-game-engine-generalization/01-06-SUMMARY.md

<interfaces>
This plan CONSUMES from Plans 04, 05, 06 and CREATES the public API surface that Phase 2 will consume.

From Plan 04 (eval module):
- HandRank, evaluate_seven_card, evaluate_five_card

From Plan 05 (state + events + apply pathway):
- Table struct (pub(crate) fields, currently with Box dyn VariantHook in `variant`)
- VariantHook trait (interim — REMOVED by this plan)
- ContributionEntry, ContributionStatus, EngineError
- events::apply, events::replay
- Position helpers (first_to_act_preflop, first_to_act_postflop, next_active_seat)

From Plan 06 (state::pot):
- Pot, compute_pots, settle_pots, settle_pot

This plan CREATES:

variants/trait_def.rs:
- pub trait GameVariant: Send + Sync — full 11-method surface
- pub struct StreetTransition with from/to/cards_revealed
- pub enum BettingStructure { NoLimit, PotLimit, FixedLimit { small_bet, big_bet } }

variants/nlh.rs:
- pub struct NoLimitHoldem { config: TableConfig }
- impl GameVariant for NoLimitHoldem (all 11 methods)

validation/validator.rs:
- pub trait Rule: Send + Sync with name() and check(action, table) -> Result<(), ValidationError>
- pub struct Validator with rules field
- Validator::for_variant(variant: &dyn GameVariant) -> Self
- Validator::validate(action, table) -> Result<ValidatedAction, ValidationError>
- pub struct ValidatedAction(Action) — newtype permission slip; only Validator can construct

validation/error.rs:
- ValidationError thiserror enum derived Clone+Debug+Serialize+Deserialize+PartialEq+Eq with #[serde(tag = "kind", rename_all = "snake_case")]
- 8 variants per RESEARCH.md: NotYourTurn, StreetClosed, IllegalActionType, InsufficientStack, BetBelowMin, RaiseBelowMin, AllInMismatch, AlreadyActed

validation/rules/* — 8 concrete rules implementing Rule trait:
- TurnOrderRule, StreetOpenRule, ActionLegalityRule, StackBoundsRule, MinBetRule, MinRaiseRule, AllInBoundsRule, DuplicateActionRule

state/table.rs additions:
- pub fn Table::apply(&mut self, action: Action) -> Result<(), Error>: validates then mutates
- pub fn Table::new(variant: Box dyn GameVariant, rng: Box dyn RngSource) -> Self: real public constructor

Crate-level facade Error in src/lib.rs (D-10):
- thiserror enum composing ValidationError, EngineError, RngError, EventError, EvalError via #[from]

VariantHook MIGRATION strategy (Option B from interfaces below): Delete VariantHook entirely. Update Table.variant from `Box dyn VariantHook` to `Box dyn GameVariant`. Update Plan 05 tests to use NoLimitHoldem (or a simplified test variant impl) instead of StubVariant. This is cleaner than blanket-impl Option A.

Action -> Event derivation: Table::apply, after validation, must derive an Event::ActionApplied (or other variant where appropriate) from the validated Action. Keep this derivation in events/derive.rs (a new file) or inlined in Table::apply. For Phase 1 simplicity, inline it — the derivation logic is small (compute contribution_delta from action+seat.commitment+seat.stack, compute resulting_status).
</interfaces>
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Task 1: Define GameVariant trait + NoLimitHoldem; replace VariantHook with GameVariant in Table; add crate facade Error</name>
  <files>
    rust/crates/poker-engine/src/lib.rs,
    rust/crates/poker-engine/src/variants/mod.rs,
    rust/crates/poker-engine/src/variants/trait_def.rs,
    rust/crates/poker-engine/src/variants/nlh.rs,
    rust/crates/poker-engine/src/state/table.rs,
    rust/crates/poker-engine/tests/replay_invariance.rs
  </files>
  <behavior>
    - GameVariant trait has the full 11-method surface from interfaces
    - NoLimitHoldem implements all 11 methods correctly
    - NoLimitHoldem::id returns "nlh"
    - NoLimitHoldem::min_players is 2 and max_players is 10
    - NoLimitHoldem::hole_cards_per_player is 2; board_size is 5
    - NoLimitHoldem::street_plan returns 4 transitions: Preflop->Flop(3 cards), Flop->Turn(1), Turn->River(1), River->Showdown(0)
    - NoLimitHoldem::betting_structure returns BettingStructure::NoLimit
    - NoLimitHoldem::deck returns a 52-card deck
    - NoLimitHoldem::evaluate_hand calls evaluate_seven_card from Plan 04
    - NoLimitHoldem::settle_pots wraps state::pot::settle_pots from Plan 06
    - VariantHook trait is REMOVED; Table.variant has type Box dyn GameVariant
    - Plan 05 replay_invariance tests still pass with NoLimitHoldem substituted for StubVariant
    - Crate-level facade Error enum composes existing module errors via #[from]
    - Note: ValidationError variant of facade Error is added in Task 2
    - Note: NLH validation_rules() returns vec![] placeholder; Task 2 fills with 8 Box::new(...) entries
  </behavior>
  <read_first>
    - .planning/phases/01-game-engine-generalization/01-RESEARCH.md (section "GameVariant Trait Surface" — full trait skeleton + NLH implementation; section "rs-poker Integration → Showdown Evaluation Pattern")
    - rust/crates/poker-engine/src/state/table.rs (Plan 05 — VariantHook trait declared here, must be removed)
    - rust/crates/poker-engine/src/eval/rs_poker.rs (Plan 04 — HandRank + evaluate_seven_card)
    - rust/crates/poker-engine/src/state/pot.rs (Plan 06 — settle_pots signature)
    - rust/crates/poker-engine/tests/replay_invariance.rs (Plan 05 — uses StubVariant; needs migration)
  </read_first>
  <action>
1. Create `rust/crates/poker-engine/src/variants/mod.rs`:

       pub mod nlh;
       pub mod trait_def;
       pub use nlh::NoLimitHoldem;
       pub use trait_def::{BettingStructure, GameVariant, StreetTransition};

2. Create `rust/crates/poker-engine/src/variants/trait_def.rs`. Imports needed: serde derives for StreetTransition + BettingStructure; HashMap; HandRank (from eval); PotAward (from events); Card, Pot, Street (from state). Plus a forward-declaration of `Rule` from validation. Since validation/ doesn't exist until Task 2, declare the `validation_rules` method to return `Vec<Box<dyn crate::validation::Rule>>` — this requires Task 2 to create the validation module. To keep Task 1 buildable in isolation, comment out the import and return `vec![]` with a TODO; Task 2 wires it up.

   Define:

       pub struct StreetTransition { pub from: Street, pub to: Street, pub cards_revealed: usize }
       — derives: Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize

       pub enum BettingStructure {
           NoLimit,
           PotLimit,
           FixedLimit { small_bet: u64, big_bet: u64 },
       }
       — derives: Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize

       pub trait GameVariant: Send + Sync {
           fn id(&self) -> &'static str;
           fn min_players(&self) -> usize;
           fn max_players(&self) -> usize;
           fn hole_cards_per_player(&self) -> usize;
           fn board_size(&self) -> usize;
           fn street_plan(&self) -> &[StreetTransition];
           fn betting_structure(&self) -> BettingStructure;
           // Returns the rules to compose into Validator. Task 2 fills the actual rule types.
           fn validation_rules(&self) -> Vec<Box<dyn crate::validation::Rule>>;
           fn evaluate_hand(&self, hole: &[Card], board: &[Card]) -> HandRank;
           fn settle_pots(&self, pots: &[Pot], ranks: &std::collections::HashMap<usize, HandRank>, button_idx: usize) -> Vec<PotAward>;
           fn deck(&self) -> Vec<Card>;
       }

   IMPORTANT: This trait references `crate::validation::Rule` which doesn't exist yet. To break the circularity for Task 1's standalone build, create a minimal stub `src/validation/mod.rs` containing:

       pub trait Rule: Send + Sync {}

   Task 2 will REPLACE that stub with the full Rule trait + Validator + ValidationError. This is acceptable because the trait method signature `Vec<Box<dyn Rule>>` doesn't require any methods on Rule for Task 1's compilation.

3. Create `rust/crates/poker-engine/src/variants/nlh.rs`:

   Imports: HashMap; evaluate_seven_card and HandRank from crate::eval; PotAward from crate::events; Card, Pot, Street, TableConfig, settle_pots (the function) from crate::state; BettingStructure, GameVariant, StreetTransition from super::trait_def; Rule from crate::validation.

   Define:

       pub struct NoLimitHoldem { pub config: TableConfig }
       impl NoLimitHoldem { pub fn new(config: TableConfig) -> Self { Self { config } } }

       const NLH_STREET_PLAN: [StreetTransition; 4] = [
           StreetTransition { from: Street::Preflop, to: Street::Flop,     cards_revealed: 3 },
           StreetTransition { from: Street::Flop,    to: Street::Turn,     cards_revealed: 1 },
           StreetTransition { from: Street::Turn,    to: Street::River,    cards_revealed: 1 },
           StreetTransition { from: Street::River,   to: Street::Showdown, cards_revealed: 0 },
       ];

       impl GameVariant for NoLimitHoldem {
           fn id(&self) -> &'static str { "nlh" }
           fn min_players(&self) -> usize { 2 }
           fn max_players(&self) -> usize { 10 }
           fn hole_cards_per_player(&self) -> usize { 2 }
           fn board_size(&self) -> usize { 5 }
           fn street_plan(&self) -> &[StreetTransition] { &NLH_STREET_PLAN }
           fn betting_structure(&self) -> BettingStructure { BettingStructure::NoLimit }
           fn validation_rules(&self) -> Vec<Box<dyn Rule>> {
               // Task 2 will fill this with: Box::new(TurnOrderRule), Box::new(StreetOpenRule), ... (8 entries)
               Vec::new()
           }
           fn evaluate_hand(&self, hole: &[Card], board: &[Card]) -> HandRank {
               assert_eq!(hole.len(), 2, "NLH requires exactly 2 hole cards");
               assert_eq!(board.len(), 5, "NLH showdown requires exactly 5 board cards");
               let h = [hole[0], hole[1]];
               let b = [board[0], board[1], board[2], board[3], board[4]];
               crate::eval::evaluate_seven_card(h, b)
           }
           fn settle_pots(&self, pots: &[Pot], ranks: &HashMap<usize, HandRank>, button_idx: usize) -> Vec<PotAward> {
               crate::state::settle_pots(pots, ranks, button_idx)
           }
           fn deck(&self) -> Vec<Card> { (0..52u8).map(Card).collect() }
       }

       #[cfg(test)]
       mod tests {
           use super::*;
           use crate::state::TableConfig;

           #[test]
           fn nlh_constants_correct() {
               let v = NoLimitHoldem::new(TableConfig::nlh_default());
               assert_eq!(v.id(), "nlh");
               assert_eq!(v.min_players(), 2);
               assert_eq!(v.max_players(), 10);
               assert_eq!(v.hole_cards_per_player(), 2);
               assert_eq!(v.board_size(), 5);
               assert_eq!(v.street_plan().len(), 4);
               assert_eq!(v.deck().len(), 52);
           }
       }

4. UPDATE `rust/crates/poker-engine/src/state/table.rs`:
   - DELETE the `pub trait VariantHook` declaration
   - DELETE the `pub struct StubVariant` and its impl block (was used by Plan 05 tests)
   - Change the `pub(crate) variant: Box<dyn VariantHook>` field type to `Box<dyn crate::variants::GameVariant>`
   - Update `Table::empty(variant: Box<dyn crate::variants::GameVariant>, rng: ...)` signature similarly
   - Update `Table::test_with_stacks` similarly (still gated by #[cfg(test)])
   - Add `pub fn new(variant: Box<dyn crate::variants::GameVariant>, rng: Box<dyn crate::rng::RngSource>) -> Self` returning a Table::empty(variant, rng) — alias for the public API surface

5. UPDATE `rust/crates/poker-engine/tests/replay_invariance.rs` (Plan 05):
   - Remove `struct StubVariant` and its `impl VariantHook for StubVariant` block
   - Replace each `Box::new(StubVariant)` with `Box::new(NoLimitHoldem::new(TableConfig::nlh_default()))`
   - Update the `use poker_engine::...` line to import `NoLimitHoldem, TableConfig` instead of `VariantHook`
   - The two existing tests (`replay_produces_same_state_as_step_apply` and `tampered_revealed_seed_returns_seed_hash_mismatch`) should continue to pass

6. Create the validation module STUB at `rust/crates/poker-engine/src/validation/mod.rs`:

       //! Validation module — full implementation in Task 2 of Plan 07.
       pub trait Rule: Send + Sync {}

   Task 2 will REPLACE this file's contents with the full Validator + ValidationError + Rule trait + rules submodule.

7. UPDATE `rust/crates/poker-engine/src/lib.rs`:
   - Add `pub mod variants;` and `pub mod validation;`
   - Add re-exports `pub use variants::{BettingStructure, GameVariant, NoLimitHoldem, StreetTransition};`
   - REMOVE `VariantHook` from re-exports
   - Add a placeholder facade Error enum (no ValidationError variant yet; Task 2 adds it):

           #[derive(thiserror::Error, Debug)]
           pub enum Error {
               #[error("engine: {0}")]
               Engine(#[from] crate::state::EngineError),
               #[error("rng: {0}")]
               Rng(#[from] crate::rng::RngError),
               #[error("event: {0}")]
               Event(#[from] crate::events::EventError),
               #[error("eval: {0}")]
               Eval(#[from] crate::eval::EvalError),
           }

8. Verify by running `cargo build -p poker-engine`, `cargo test -p poker-engine variants::`, `cargo test -p poker-engine --test replay_invariance`, `cargo clippy -p poker-engine -- -D warnings`. All must succeed.

REMINDER: After Task 1, NLH::validation_rules returns vec![] — Task::apply will only call Validator with an empty rule set, so any action passes validation. Task 2 fixes this by populating the rule list.
  </action>
  <verify>
    <automated>cd rust && cargo build -p poker-engine 2>&1 && cargo test -p poker-engine variants:: 2>&1 | tee /tmp/var-test.log && grep -q "test result: ok" /tmp/var-test.log && cargo test -p poker-engine --test replay_invariance 2>&1 | tee /tmp/replay-mig.log && grep -qE "test result: ok\. ([2-9]|[1-9][0-9]+) passed" /tmp/replay-mig.log && cargo clippy -p poker-engine -- -D warnings 2>&1 && grep -q "pub trait GameVariant" crates/poker-engine/src/variants/trait_def.rs && grep -q "impl GameVariant for NoLimitHoldem" crates/poker-engine/src/variants/nlh.rs && ! grep -q "pub trait VariantHook" crates/poker-engine/src/state/table.rs</automated>
  </verify>
  <done>
    - GameVariant trait declared with all 11 methods
    - NoLimitHoldem implements GameVariant
    - VariantHook trait deleted; Table.variant is Box dyn GameVariant
    - Plan 05 replay_invariance tests pass with NoLimitHoldem substitute
    - Crate-level facade Error enum exists (without ValidationError yet)
    - Stub validation::Rule trait is in place so trait_def.rs compiles
    - clippy -D warnings passes
    - Implements: D-03 (variant pluggability foundation), D-10 (facade error)
  </done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Build Validator + 8 NLH Rule impls + ValidationError; wire Table::apply pathway; add per-rule integration tests</name>
  <files>
    rust/crates/poker-engine/src/lib.rs,
    rust/crates/poker-engine/src/validation/mod.rs,
    rust/crates/poker-engine/src/validation/validator.rs,
    rust/crates/poker-engine/src/validation/error.rs,
    rust/crates/poker-engine/src/validation/rules/mod.rs,
    rust/crates/poker-engine/src/validation/rules/turn_order.rs,
    rust/crates/poker-engine/src/validation/rules/street_open.rs,
    rust/crates/poker-engine/src/validation/rules/action_legality.rs,
    rust/crates/poker-engine/src/validation/rules/stack_bounds.rs,
    rust/crates/poker-engine/src/validation/rules/min_bet.rs,
    rust/crates/poker-engine/src/validation/rules/min_raise.rs,
    rust/crates/poker-engine/src/validation/rules/all_in_bounds.rs,
    rust/crates/poker-engine/src/validation/rules/duplicate_action.rs,
    rust/crates/poker-engine/src/variants/nlh.rs,
    rust/crates/poker-engine/src/state/table.rs,
    rust/crates/poker-engine/tests/validation_rules.rs
  </files>
  <behavior>
    - Validator::for_variant(&dyn GameVariant) returns a Validator with rules from variant.validation_rules()
    - Validator::validate runs each rule in order; first failure short-circuits
    - On success Validator::validate returns ValidatedAction wrapping the Action
    - ValidationError has 8 variants (NotYourTurn, StreetClosed, IllegalActionType, InsufficientStack, BetBelowMin, RaiseBelowMin, AllInMismatch, AlreadyActed)
    - ValidationError derives Serialize and Deserialize so Phase 2 WebSocket can return it as JSON
    - Each of the 8 NLH rules has a positive test (returns Ok) and a negative test (returns the expected ValidationError variant)
    - Table::apply validates THEN derives Event::ActionApplied THEN calls events::apply (single end-to-end pathway)
    - Acting out of turn returns Error::Validation(ValidationError::NotYourTurn { actor, expected })
    - Bet over stack returns Error::Validation(ValidationError::InsufficientStack)
    - Min-raise violation returns Error::Validation(ValidationError::RaiseBelowMin)
    - Crate-level Error has the ValidationError variant added; #[from] composition works
  </behavior>
  <read_first>
    - .planning/phases/01-game-engine-generalization/01-RESEARCH.md (section "Validator + Rule Trait Design" — full skeleton including Validator, Rule, ValidatedAction, all 8 rule names with error variants; section "Code: Example Rule" — TurnOrderRule code)
    - .planning/research/PITFALLS.md (Pitfall 8 — action order; Pitfall 9 — variant rules; Pitfall 11 — non-deterministic agent)
    - rust/crates/poker-engine/src/state/table.rs (Plan 05 + Task 1 — Table.variant is Box dyn GameVariant)
    - rust/crates/poker-engine/src/state/seat.rs (Plan 02 — Seat.commitment + status fields)
    - rust/crates/poker-engine/src/state/action.rs (Plan 02 — Action enum)
    - rust/crates/poker-engine/src/variants/nlh.rs (Task 1 — validation_rules currently returns vec![] placeholder; this task fills it)
    - rust/crates/poker-engine/tests/validation_rules.rs (Plan 01 stub — replace with real per-rule tests)
  </read_first>
  <action>
1. REPLACE `rust/crates/poker-engine/src/validation/mod.rs` (the stub from Task 1) with the full module gateway:

       pub mod error;
       pub mod rules;
       pub mod validator;
       pub use error::ValidationError;
       pub use rules::{
           ActionLegalityRule, AllInBoundsRule, DuplicateActionRule, MinBetRule, MinRaiseRule,
           StackBoundsRule, StreetOpenRule, TurnOrderRule,
       };
       pub use validator::{Rule, ValidatedAction, Validator};

2. Create `rust/crates/poker-engine/src/validation/error.rs`:

       use serde::{Deserialize, Serialize};
       use thiserror::Error;
       use crate::state::{Action, Street};

       #[derive(Error, Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
       #[serde(tag = "kind", rename_all = "snake_case")]
       pub enum ValidationError {
           #[error("not your turn: actor={actor} expected={expected}")]
           NotYourTurn { actor: usize, expected: usize },

           #[error("street closed: {street:?}")]
           StreetClosed { street: Street },

           #[error("illegal action: attempted={attempted:?} legal={legal:?}")]
           IllegalActionType { attempted: Action, legal: Vec<Action> },

           #[error("insufficient stack: requested={requested} available={available}")]
           InsufficientStack { requested: u64, available: u64 },

           #[error("bet below min: requested={requested} min={min}")]
           BetBelowMin { requested: u64, min: u64 },

           #[error("raise below min: requested={requested} min={min}")]
           RaiseBelowMin { requested: u64, min: u64 },

           #[error("all-in mismatch: stack={stack} requested={requested}")]
           AllInMismatch { stack: u64, requested: u64 },

           #[error("already acted or non-active seat: seat={seat} last={last_action:?}")]
           AlreadyActed { seat: usize, last_action: Option<Action> },
       }

3. Create `rust/crates/poker-engine/src/validation/validator.rs`:

       use crate::state::{Action, Table};
       use crate::variants::GameVariant;
       use super::error::ValidationError;

       pub trait Rule: Send + Sync {
           fn name(&self) -> &'static str;
           fn check(&self, action: &Action, table: &Table) -> Result<(), ValidationError>;
       }

       pub struct Validator { rules: Vec<Box<dyn Rule>> }

       impl Validator {
           pub fn for_variant(variant: &dyn GameVariant) -> Self {
               Self { rules: variant.validation_rules() }
           }
           pub fn validate(&self, action: &Action, table: &Table) -> Result<ValidatedAction, ValidationError> {
               for rule in &self.rules {
                   rule.check(action, table)?;
               }
               Ok(ValidatedAction(*action))
           }
       }

       /// Newtype permission slip — only Validator can construct.
       /// apply path consumes via into_inner.
       #[derive(Clone, Copy, Debug)]
       pub struct ValidatedAction(Action);

       impl ValidatedAction {
           pub(crate) fn into_inner(self) -> Action { self.0 }
       }

   IMPORTANT: REPLACE the stub `pub trait Rule: Send + Sync {}` in validation/mod.rs (from Task 1) with the full trait that has name() and check(). validator.rs is the canonical home; validation/mod.rs `pub use validator::Rule;`.

4. Create `rust/crates/poker-engine/src/validation/rules/mod.rs`:

       pub mod action_legality;
       pub mod all_in_bounds;
       pub mod duplicate_action;
       pub mod min_bet;
       pub mod min_raise;
       pub mod stack_bounds;
       pub mod street_open;
       pub mod turn_order;
       pub use action_legality::ActionLegalityRule;
       pub use all_in_bounds::AllInBoundsRule;
       pub use duplicate_action::DuplicateActionRule;
       pub use min_bet::MinBetRule;
       pub use min_raise::MinRaiseRule;
       pub use stack_bounds::StackBoundsRule;
       pub use street_open::StreetOpenRule;
       pub use turn_order::TurnOrderRule;

5. Create the 8 rule files. Each follows the same pattern:

   `rust/crates/poker-engine/src/validation/rules/turn_order.rs`:

       use crate::state::{Action, Table};
       use crate::validation::{Rule, ValidationError};

       pub struct TurnOrderRule;

       impl Rule for TurnOrderRule {
           fn name(&self) -> &'static str { "turn_order" }
           fn check(&self, action: &Action, table: &Table) -> Result<(), ValidationError> {
               let expected = table.current_action_idx();
               let actor = action.seat();
               if actor != expected {
                   return Err(ValidationError::NotYourTurn { actor, expected });
               }
               Ok(())
           }
       }

   `rust/crates/poker-engine/src/validation/rules/street_open.rs`:

       use crate::state::{Action, Street, Table};
       use crate::validation::{Rule, ValidationError};

       pub struct StreetOpenRule;

       impl Rule for StreetOpenRule {
           fn name(&self) -> &'static str { "street_open" }
           fn check(&self, _action: &Action, table: &Table) -> Result<(), ValidationError> {
               match table.street() {
                   Street::Showdown => Err(ValidationError::StreetClosed { street: Street::Showdown }),
                   _ => Ok(()),
               }
           }
       }

   `rust/crates/poker-engine/src/validation/rules/stack_bounds.rs`:

       use crate::state::{Action, Table};
       use crate::validation::{Rule, ValidationError};

       pub struct StackBoundsRule;

       impl Rule for StackBoundsRule {
           fn name(&self) -> &'static str { "stack_bounds" }
           fn check(&self, action: &Action, table: &Table) -> Result<(), ValidationError> {
               let seat_idx = action.seat();
               let stack = table.seats()[seat_idx].stack;
               let requested: u64 = match action {
                   Action::Bet { amount, .. } | Action::Raise { amount, .. } | Action::AllIn { amount, .. } => *amount,
                   // For Call, amount is computed from to_call; for Phase 1 we treat Call as bounded by stack:
                   Action::Call { .. } => 0, // Call amount derivation is variant-specific; stack-bounds is N/A here
                   Action::Fold { .. } | Action::Check { .. } => 0,
               };
               if requested > stack {
                   return Err(ValidationError::InsufficientStack { requested, available: stack });
               }
               Ok(())
           }
       }

   `rust/crates/poker-engine/src/validation/rules/min_bet.rs`: For NLH, opening Bet must be at least the big blind. Read big_blind from Table::config (add a `pub fn config(&self) -> &TableConfig` accessor to Table if not already present — Plan 05 does have it via state/table.rs):

       use crate::state::{Action, Table};
       use crate::validation::{Rule, ValidationError};

       pub struct MinBetRule;

       impl Rule for MinBetRule {
           fn name(&self) -> &'static str { "min_bet" }
           fn check(&self, action: &Action, table: &Table) -> Result<(), ValidationError> {
               if let Action::Bet { amount, .. } = action {
                   let bb = table.config().big_blind;
                   if *amount < bb {
                       return Err(ValidationError::BetBelowMin { requested: *amount, min: bb });
                   }
               }
               Ok(())
           }
       }

   `rust/crates/poker-engine/src/validation/rules/min_raise.rs`: Phase 1 keeps min-raise simple — last_raise_size tracking is engine state. Approximation: min raise total = current_max_bet + last_raise_size; if raises haven't been tracked yet, fall back to "raise must be at least 2 * big_blind". Use Table-level helper `pub fn current_max_commitment(&self) -> u64` (the highest seat.commitment among non-folded seats) and `last_raise_size: u64` field on Table (add to state/table.rs as pub(crate) field, default = config.big_blind).

       use crate::state::{Action, Table};
       use crate::validation::{Rule, ValidationError};

       pub struct MinRaiseRule;

       impl Rule for MinRaiseRule {
           fn name(&self) -> &'static str { "min_raise" }
           fn check(&self, action: &Action, table: &Table) -> Result<(), ValidationError> {
               if let Action::Raise { amount, .. } = action {
                   let min = table.current_max_commitment() + table.last_raise_size();
                   if *amount < min {
                       return Err(ValidationError::RaiseBelowMin { requested: *amount, min });
                   }
               }
               Ok(())
           }
       }

   `rust/crates/poker-engine/src/validation/rules/all_in_bounds.rs`:

       use crate::state::{Action, Table};
       use crate::validation::{Rule, ValidationError};

       pub struct AllInBoundsRule;

       impl Rule for AllInBoundsRule {
           fn name(&self) -> &'static str { "all_in_bounds" }
           fn check(&self, action: &Action, table: &Table) -> Result<(), ValidationError> {
               if let Action::AllIn { seat, amount } = action {
                   let stack = table.seats()[*seat].stack;
                   if *amount != stack {
                       return Err(ValidationError::AllInMismatch { stack, requested: *amount });
                   }
               }
               Ok(())
           }
       }

   `rust/crates/poker-engine/src/validation/rules/duplicate_action.rs`: A seat's status must be Active to legally act. Folded/AllIn/SittingOut/Waiting => AlreadyActed.

       use crate::state::{Action, PlayerStatus, Table};
       use crate::validation::{Rule, ValidationError};

       pub struct DuplicateActionRule;

       impl Rule for DuplicateActionRule {
           fn name(&self) -> &'static str { "duplicate_action" }
           fn check(&self, action: &Action, table: &Table) -> Result<(), ValidationError> {
               let seat = action.seat();
               let s = &table.seats()[seat];
               if !matches!(s.status, PlayerStatus::Active) {
                   return Err(ValidationError::AlreadyActed { seat, last_action: s.last_action });
               }
               Ok(())
           }
       }

   `rust/crates/poker-engine/src/validation/rules/action_legality.rs`: Combines partial logic — for Phase 1 we keep this rule conservative: rejects Check when there is an outstanding bet to call. Use Table::current_max_commitment vs seat.commitment.

       use crate::state::{Action, Table};
       use crate::validation::{Rule, ValidationError};

       pub struct ActionLegalityRule;

       impl Rule for ActionLegalityRule {
           fn name(&self) -> &'static str { "action_legality" }
           fn check(&self, action: &Action, table: &Table) -> Result<(), ValidationError> {
               if let Action::Check { seat } = action {
                   let max_commit = table.current_max_commitment();
                   let my_commit = table.seats()[*seat].commitment;
                   if my_commit < max_commit {
                       // Cannot Check facing a bet.
                       return Err(ValidationError::IllegalActionType {
                           attempted: *action,
                           legal: vec![
                               Action::Fold { seat: *seat },
                               Action::Call { seat: *seat },
                           ],
                       });
                   }
               }
               Ok(())
           }
       }

6. UPDATE `rust/crates/poker-engine/src/state/table.rs` to:
   - Add fields (pub(crate)): `last_raise_size: u64`. Default in `Table::empty` to `0`. **(M-8)** This field is updated by `events/apply.rs` (Plan 05's file, which Plan 07 amends — see step "M-8 events/apply.rs edits" below):
     - On `Event::HandStarted`: set `table.last_raise_size = config.big_blind` (initial open-raise minimum is at least one big-blind increment)
     - On `Event::ActionApplied { action: Action::Bet { amount } }`: compute `delta = amount - prior_max_commitment`; if delta > 0, set `table.last_raise_size = delta`
     - On `Event::ActionApplied { action: Action::Raise { to_amount } }`: compute `delta = to_amount - prior_max_commitment`; if delta > 0, set `table.last_raise_size = delta`
     - On `Event::ActionApplied { action: Action::AllIn { amount } }` when amount > prior_max_commitment: set `table.last_raise_size = amount - prior_max_commitment` ONLY IF the all-in re-opens action (i.e., delta >= prior last_raise_size); otherwise leave unchanged (short all-in does not reset min raise per WSOP rules)
     - On any other action (Fold/Check/Call): no change to last_raise_size

**M-8 events/apply.rs edits (Plan 07 owns this amendment):** Open `rust/crates/poker-engine/src/events/apply.rs` (Plan 05's file) and add the above last_raise_size update logic to the existing `Event::HandStarted` and `Event::ActionApplied` match arms. Add a unit test in apply.rs `#[cfg(test)] mod tests`:
   ```rust
   #[test]
   fn last_raise_size_updates_on_open_raise() {
       // After HandStarted with bb=10, last_raise_size == 10
       // After Bet(20) over 0, last_raise_size == 20
       // After Raise(60) over 20, last_raise_size == 40
   }
   ```
   - Add accessors: `pub fn config(&self) -> &TableConfig { &self.config }`, `pub fn last_raise_size(&self) -> u64 { self.last_raise_size }`, `pub fn current_max_commitment(&self) -> u64 { self.seats.iter().map(|s| s.commitment).max().unwrap_or(0) }`
   - Add the public `apply` method (the wiring of validate -> derive -> mutate):

         pub fn apply(&mut self, action: Action) -> Result<(), crate::Error> {
             // 1. Validate
             let validator = crate::validation::Validator::for_variant(&*self.variant);
             let validated = validator.validate(&action, self)?;
             let action = validated.into_inner();

             // 2. Derive Event from validated Action
             let event = derive_action_event(self, action);

             // 3. Apply (sole mutator)
             crate::events::apply(self, &event)?;
             Ok(())
         }

   - Add a private helper `fn derive_action_event(table: &Table, action: Action) -> crate::events::Event`:
     - For Fold: contribution_delta=0, resulting_status=Folded
     - For Check: contribution_delta=0, resulting_status=Active
     - For Call: contribution_delta = current_max_commitment - seat.commitment, resulting_status=Active (or AllIn if stack would be exhausted)
     - For Bet/Raise: contribution_delta = amount - seat.commitment, resulting_status=Active
     - For AllIn: contribution_delta = stack, resulting_status=AllIn
     - Build `Event::ActionApplied { seat, action, amount, contribution_delta, resulting_status, street: table.street }`

7. UPDATE `rust/crates/poker-engine/src/variants/nlh.rs` validation_rules() to return all 8 rules:

       fn validation_rules(&self) -> Vec<Box<dyn Rule>> {
           vec![
               Box::new(crate::validation::TurnOrderRule),
               Box::new(crate::validation::StreetOpenRule),
               Box::new(crate::validation::ActionLegalityRule),
               Box::new(crate::validation::StackBoundsRule),
               Box::new(crate::validation::MinBetRule),
               Box::new(crate::validation::MinRaiseRule),
               Box::new(crate::validation::AllInBoundsRule),
               Box::new(crate::validation::DuplicateActionRule),
           ]
       }

8. UPDATE `rust/crates/poker-engine/src/lib.rs`:
   - Update the facade Error to include the ValidationError variant:

         #[derive(thiserror::Error, Debug)]
         pub enum Error {
             #[error("validation: {0}")]
             Validation(#[from] crate::validation::ValidationError),
             #[error("engine: {0}")]
             Engine(#[from] crate::state::EngineError),
             #[error("rng: {0}")]
             Rng(#[from] crate::rng::RngError),
             #[error("event: {0}")]
             Event(#[from] crate::events::EventError),
             #[error("eval: {0}")]
             Eval(#[from] crate::eval::EvalError),
         }

   - Re-export `pub use validation::{Rule, ValidatedAction, ValidationError, Validator};`

9. REPLACE `rust/crates/poker-engine/tests/validation_rules.rs` (Plan 01 stub) with per-rule positive + negative tests. Use the public crate API: Build a Table via Table::new(NoLimitHoldem, rng) plus a HandStarted event for setup. Each test:
   - Sets up a Table with 3 seats at action_idx=0
   - Asserts Validator::for_variant(&nlh).validate(...) returns Err(expected_variant) for the negative case
   - Asserts the same Validator returns Ok for the positive case

   Required tests (16 total — one positive + one negative per rule):
   - turn_order_rule_rejects_wrong_seat / accepts_correct_seat
   - street_open_rule_rejects_showdown / accepts_preflop
   - stack_bounds_rule_rejects_overbet / accepts_in_range
   - min_bet_rule_rejects_below_bb / accepts_at_bb
   - min_raise_rule_rejects_too_small / accepts_min_raise
   - all_in_bounds_rule_rejects_mismatch / accepts_exact_stack
   - duplicate_action_rule_rejects_folded_seat / accepts_active_seat
   - action_legality_rule_rejects_check_facing_bet / accepts_check_no_bet

   Since Action and Validator are public APIs and Table needs setup, write a small helper `fn setup_table(stacks: &[u64], action_idx: usize, max_commits: &[u64]) -> Table` that returns a partially-constructed Table for testing. The cleanest path: use Table::new, then since the public API forces going through HandStarted to populate seats, EITHER (a) export a #[cfg(test)] constructor pub fn `Table::test_with(seats, dealer_idx)` from state/table.rs, OR (b) drive an actual HandStarted event. Pick (a) — re-purpose the existing test_with_stacks constructor and ensure it's #[cfg(test)] visible to integration tests via a `pub mod __test_helpers { pub use super::test_with_stacks; }` pattern, OR mark test_with_stacks as `pub` only when feature `test-helpers` is active. Simplest: gate behind `#[cfg(any(test, feature = "test-helpers"))]` and add `test-helpers` to dev-dependencies of poker-engine itself for integration tests to access it. Document the chosen approach in the SUMMARY.

10. Verify all five gates:
    - `cargo build -p poker-engine` — clean
    - `cargo test -p poker-engine validation::` — at least 8 unit tests (one per rule plus the validator) pass
    - `cargo test -p poker-engine --test validation_rules` — 16 integration tests pass
    - `cargo test -p poker-engine` — full suite (Plans 02-07) green; cumulative ~50+ tests
    - `cargo clippy -p poker-engine -- -D warnings` — passes
  </action>
  <verify>
    <automated>cd rust && cargo build -p poker-engine 2>&1 && cargo test -p poker-engine validation:: 2>&1 | tee /tmp/val-unit.log && grep -q "test result: ok" /tmp/val-unit.log && cargo test -p poker-engine --test validation_rules 2>&1 | tee /tmp/val-int.log && grep -E "test result: ok\\. (1[6-9]|[2-9][0-9]) passed" /tmp/val-int.log && cargo test -p poker-engine 2>&1 | tee /tmp/full.log && grep -q "test result: ok" /tmp/full.log && cargo clippy -p poker-engine -- -D warnings 2>&1 && grep -q "pub trait Rule" crates/poker-engine/src/validation/validator.rs && grep -q "pub enum ValidationError" crates/poker-engine/src/validation/error.rs</automated>
  </verify>
  <done>
    - validation module fully implemented (Validator, Rule trait, ValidatedAction, ValidationError, 8 rule modules)
    - 8 NLH validation rules each have positive + negative integration test (16 total)
    - Table::apply pathway: validate -> derive event -> events::apply (single function call)
    - Crate facade Error includes Validation variant via #[from]
    - NLH validation_rules returns all 8 Box::new(rule) entries (replaces Task 1 placeholder)
    - clippy -D warnings passes
    - Full cumulative test suite passes (Plans 02-07: ~50+ tests)
    - Implements: D-03 (full variant), D-07 (Validator/Rule), D-10 (facade error), ENGINE-08 (action validation), ENGINE-01 (closure: NLH min/max=2/10 declared)
    - Pitfalls prevented: 8 (action order via TurnOrderRule), 9 (variant rules via composable validation_rules), 11 (deterministic validation; same state -> same Ok/Err)
  </done>
</task>

</tasks>

<verification>
Run from `/Users/sujal/Desktop/Workspaces/Poker/rust/`:

1. `cargo build --workspace` — clean (poker-engine + poker-py)
2. `cargo test -p poker-engine` — full suite, all tests pass (cumulative across Plans 02-07: ~50+ tests)
3. `cargo test -p poker-engine --test validation_rules` — 16 per-rule integration tests pass
4. `cargo clippy --workspace -- -D warnings` — passes
5. `cargo bench -p poker-engine --no-run` — bench harness compiles
6. `grep -c "Box::new(.*Rule)" crates/poker-engine/src/variants/nlh.rs` — must be 8 (one per NLH rule)
7. `grep -q "pub fn apply" crates/poker-engine/src/state/table.rs` — Table::apply exists
8. **Phase gate (manual, the FULL exhaustive run from Plan 04):** `cargo test -p poker-engine --test exhaustive_eval -- --ignored` — completes and passes (TEST-02)
9. **Phase gate (manual, insta accept):** `cargo insta review` — accept all 100+ snapshots from Plan 06's all_in_scenarios test
10. **Phase gate (criterion):** `cargo bench -p poker-engine -- entropy` — runs the rng_entropy bench (TEST-07 sample)
</verification>

<success_criteria>
- GameVariant trait + NoLimitHoldem fully wired
- Validator + 8 NLH Rule impls + ValidationError implemented
- Table::apply provides single end-to-end pathway: validate -> derive event -> mutate
- Crate-level facade Error composes all 5 sub-errors
- 16 per-rule integration tests + 8+ internal validator tests pass
- Full test suite green (Plans 02-07 cumulative)
- clippy passes with -D warnings (D-05 enforcement still active)
- Phase gates documented: exhaustive_eval (TEST-02), insta review (TEST-01), bench entropy (TEST-07)
</success_criteria>

<output>
After completion, create `.planning/phases/01-game-engine-generalization/01-07-SUMMARY.md` covering:
- variants module: trait_def.rs (GameVariant + StreetTransition + BettingStructure), nlh.rs (NoLimitHoldem)
- validation module: error.rs (ValidationError 8 variants Serialize), validator.rs (Rule trait + Validator + ValidatedAction), rules/ (8 concrete rule files)
- Table changes: apply() method added, last_raise_size + accessors added, VariantHook removed
- Crate-level facade: Error enum with 5 variants composed via #[from]
- Tests: 8+ unit (validator), 16 integration (validation_rules), all prior plans passing cumulatively
- Decisions implemented: D-03 (variants), D-07 (Validator/Rule), D-10 (facade error)
- Requirements addressed: ENGINE-01 (final closure), ENGINE-08
- Pitfalls prevented: 8, 9, 11
- PHASE GATES (document for /gsd:verify-work):
  - cargo test -p poker-engine -- --include-ignored
  - cargo insta review (one-time human gate to accept Plan 06's snapshots)
  - cargo bench -p poker-engine -- entropy
- INTEGRATION NOTE: Phase 2 (multiplayer) consumes Table::apply, Event log via events::to_json, ValidationError via JSON serialization for client feedback
</output>
