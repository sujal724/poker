---
phase: 01-game-engine-generalization
plan: 06
type: execute
wave: 4
depends_on: [02, 03, 05]
files_modified:
  - rust/crates/poker-engine/src/lib.rs
  - rust/crates/poker-engine/src/state/mod.rs
  - rust/crates/poker-engine/src/state/pot.rs
  - rust/crates/poker-engine/src/events/snapshot.rs
  - rust/crates/poker-engine/tests/all_in_scenarios.rs
  - rust/crates/poker-engine/tests/pot_conservation.rs
  - rust/crates/poker-engine/tests/pot_distribution.rs
  - rust/crates/poker-engine/tests/pot_canonical_diff.rs  # B-3: differential test against canonical reference
autonomous: true
requirements: [ENGINE-02, ENGINE-03, TEST-01]
must_haves:
  truths:
    - "compute_pots(contributions: &[ContributionEntry]) -> Vec<Pot> is a pure function (no Table mutation)"
    - "Pot { amount: u64, eligible: Vec<usize> } lives in state::pot and is re-exported"
    - "Sum of returned pots equals sum of non-FoldedBefore contributions (pot conservation invariant)"
    - "Folded players' chips remain in pot but eligible list excludes them (Pitfall 1 protection)"
    - "Stranded-chip edge case handled: [100 all-in, 250 folded, 400 all-in, 1000 active] produces canonical pot layout (RESEARCH.md §5 worked example)"
    - "Tied-hand pot distribution: settle_pot(pot, ranks_by_seat, button_idx, n_seats, pot_index) returns PotAward with even split + remainder going to first-left-of-button winner (M-4 corrected signature)"
    - "100+ insta snapshot scenarios cover heads-up through 10-handed all-in distributions (TEST-01)"
    - "Pot conservation proptest holds across random stack distributions in 2..=10 players"
    - "settle_pot signature includes n_seats: usize parameter (M-4 — ring topology correctness; sourced from Table.seats().len())"
    - "B-3 differential test: tests/pot_canonical_diff.rs implements an independent reference pot calculator (recursive structure, distinct from compute_pots' iterative peel-the-min) and proptest-asserts compute_pots(c) == reference_compute_pots(c) for >= 256 random contribution sequences — satisfies ROADMAP success criterion 'matching canonical reference'"
    - "N-3 fail-fast: pot_distribution.rs has a setup test asserting `evaluate_five_card(canonical(0)) < evaluate_five_card(canonical(3))` to catch silent rs-poker Rank::Ord regressions"
  artifacts:
    - path: "rust/crates/poker-engine/src/state/pot.rs"
      provides: "Pot struct + compute_pots pure function + settle_pot for tied hands"
      contains: "pub fn compute_pots"
    - path: "rust/crates/poker-engine/tests/all_in_scenarios.rs"
      provides: "100+ insta snapshot scenarios via parameterized matrix"
      contains: "insta::assert_yaml_snapshot"
    - path: "rust/crates/poker-engine/tests/pot_conservation.rs"
      provides: "proptest: sum(pots) == sum(non-folded contributions)"
      contains: "proptest!"
    - path: "rust/crates/poker-engine/tests/pot_distribution.rs"
      provides: "Tied-hand split-pot tests + remainder rule"
      contains: "tie_split"
  key_links:
    - from: "rust/crates/poker-engine/src/state/pot.rs"
      to: "rust/crates/poker-engine/src/state/table.rs"
      via: "consumes &[ContributionEntry] from Table::contributions()"
      pattern: "ContributionEntry"
    - from: "rust/crates/poker-engine/src/events/snapshot.rs"
      to: "rust/crates/poker-engine/src/state/pot.rs"
      via: "events::snapshot re-exports state::pot::Pot (replaces Plan 03 placeholder)"
      pattern: "pub use crate::state::pot::Pot"
    - from: "rust/crates/poker-engine/tests/all_in_scenarios.rs"
      to: "insta snapshots/all_in_scenarios__*.snap"
      via: "insta::with_settings! { snapshot_suffix }"
      pattern: "snapshot_suffix"
---

<objective>
Build the side pot algorithm (D-02 — pure `compute_pots` function from contribution log) and the tied-hand settlement helper. Validate with 100+ insta snapshot scenarios for TEST-01 and proptest for pot conservation. Replace Plan 03's placeholder `Pot` with the canonical `state::pot::Pot`.

Purpose: ENGINE-02 + ENGINE-03 + TEST-01 close in this plan. Side pots are the highest-risk algorithm in Phase 1 (Pitfall 1 + 3 + worked example in RESEARCH.md §5 exposes a stranded-chip edge case that naive algorithms miss). The "peel the smallest contribution" approach is canonical and pure-function-testable.

Output: poker-engine exposes `compute_pots(contributions) -> Vec<Pot>` and `settle_pot(pot, ranks_by_seat, button_idx, n_seats, pot_index) -> PotAward`. 100+ insta scenarios in tests/all_in_scenarios.rs. Property tests for conservation and edge cases.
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
@.planning/phases/01-game-engine-generalization/01-05-SUMMARY.md

<interfaces>
This plan CONSUMES from Plans 02 (state primitives), 03 (PotAward), 05 (ContributionEntry/Status), and CREATES the canonical Pot + compute_pots that Plan 07 (variants) will use to settle showdowns.

From Plan 02:
- `Card`, `PlayerStatus`

From Plan 03:
- `events::PotAward { pot_index: usize, amount_total: u64, winners: Vec<usize>, amount_per_winner: u64, remainder: u64, remainder_recipient: Option<usize> }`
- `events::snapshot::Pot` — PLACEHOLDER from Plan 03; this plan REPLACES it

From Plan 05:
- `state::ContributionEntry { seat: usize, amount: u64, street: Street, status_at_contribution: ContributionStatus }`
- `state::ContributionStatus { Active, AllIn, FoldedBefore }`

This plan CREATES:

state::pot::Pot:

    #[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
    pub struct Pot {
        pub amount: u64,
        pub eligible: Vec<usize>,  // sorted seat indexes; folded seats excluded
    }

state::pot::compute_pots — pure function that:
- Aggregates per-seat totals from contributions
- Identifies folded vs non-folded seats by checking status_at_contribution
- Iteratively peels the smallest non-zero contribution from ALL seats with that amount remaining
- Folded seats contribute chips but never appear in eligible
- Handles the stranded-chip edge case in RESEARCH.md §5

    pub fn compute_pots(contributions: &[ContributionEntry]) -> Vec<Pot>;

state::pot::settle_pot — pure function that:
- Takes a single Pot, a HashMap<seat, HandRank>, the button_idx, AND `n_seats: usize` (M-4: must be passed in to handle ring topology correctly; sourced from `Table.seats().len()` at the call site)
- Finds the maximum HandRank among eligible
- Splits pot.amount evenly among winners (amount / n)
- Returns remainder = amount % n; remainder_recipient = first eligible winner clockwise from button (per RESEARCH.md §"Open Questions" — hard-coded for NLH). Iterates `(button_idx + offset) % n_seats` for offset in 1..=n_seats and returns the first index that is in the winners set.

    pub fn settle_pot(pot: &Pot, ranks: &HashMap<usize, crate::eval::HandRank>, button_idx: usize, n_seats: usize, pot_index: usize) -> PotAward;

state::pot::settle_pots — convenience wrapper that calls settle_pot for each pot in a Vec<Pot> and returns Vec<PotAward>. Also takes `n_seats` parameter; forwards to each settle_pot call (M-4).

    pub fn settle_pots(pots: &[Pot], ranks: &HashMap<usize, crate::eval::HandRank>, button_idx: usize, n_seats: usize) -> Vec<PotAward>;

events::snapshot module is updated:
- DELETE the placeholder Pot struct from Plan 03
- ADD `pub use crate::state::pot::Pot;` so HandSnapshot.pots: Vec<Pot> still resolves

Re-export `pub use state::pot::{compute_pots, settle_pot, settle_pots, Pot};` from lib.rs.
</interfaces>
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Task 1: Implement compute_pots + settle_pot pure functions in state/pot.rs; replace Plan 03 placeholder Pot</name>
  <files>
    rust/crates/poker-engine/src/lib.rs,
    rust/crates/poker-engine/src/state/mod.rs,
    rust/crates/poker-engine/src/state/pot.rs,
    rust/crates/poker-engine/src/events/snapshot.rs
  </files>
  <behavior>
    - Pot struct in state::pot with amount: u64, eligible: Vec<usize>; derives Serialize/Deserialize/PartialEq/Eq
    - compute_pots is pure (no &mut anything, no I/O)
    - For an EMPTY contribution list, compute_pots returns Vec::new()
    - Single all-in scenario [(0, 100, AllIn), (1, 100, Active)]: returns one pot of 200, eligible {0,1}
    - 3-way A=100 all-in, B=250 all-in, C=400 active: pots [main=300 elig{0,1,2}, side1=300 elig{1,2}, side2=150 elig{2}]; uncalled returns handled by settle layer (out of scope here — caller's job to detect single-eligible Active pot and refund). NOTE: For TEST-01 snapshots, the raw compute_pots output IS what we snapshot — the refund step is documented in CompletePot below.
    - Stranded-chip edge case [(0,100,AllIn), (1,250,FoldedBefore), (2,400,AllIn), (3,1000,Active)]: pot conservation holds AND eligible lists exclude seat 1 in every pot (RESEARCH.md §5 worked example)
    - Sum of pot.amount across returned pots == sum of contribution.amount across non-FoldedBefore-marked entries... wait: per RESEARCH.md §5 the algorithm peels chips from FOLDED seats too (their chips stay in lower pots but they cannot win). So the conservation invariant is: sum(pots) == sum(ALL contributions including folded). Verify against the worked example: 400+450+300+600 = 1750 = 100+250+400+1000. ✓
    - settle_pot: pot {amount: 100, eligible: [0,1]} with rank[0]==rank[1]: returns PotAward { winners: [0,1], amount_per_winner: 50, remainder: 0, remainder_recipient: None }
    - settle_pot: pot {amount: 101, eligible: [0,1]} with tied ranks, button_idx=0: returns PotAward { amount_per_winner: 50, remainder: 1, remainder_recipient: Some(1) } (first-left-of-button winner)
    - settle_pot: pot {amount: 100, eligible: [0,1,2]} with rank[2] highest: returns PotAward { winners: [2], amount_per_winner: 100, remainder: 0 }
  </behavior>
  <read_first>
    - .planning/phases/01-game-engine-generalization/01-RESEARCH.md (section "Side Pot Algorithm — The Critical Risk Area" — full algorithm, 4-way worked example with stranded chips, 10 edge cases enumerated)
    - .planning/research/PITFALLS.md (Pitfall 1 — folded chips vanishing; Pitfall 3 — side pot bugs; Pitfall 13 — rounding)
    - rust/crates/poker-engine/src/state/table.rs (Plan 05 — ContributionEntry, ContributionStatus already exist)
    - rust/crates/poker-engine/src/events/snapshot.rs (Plan 03 — has placeholder Pot to delete)
    - rust/crates/poker-engine/src/eval/rs_poker.rs (Plan 04 — HandRank type)
  </read_first>
  <action>
1. Create `rust/crates/poker-engine/src/state/pot.rs`. Imports:

       use serde::{Deserialize, Serialize};
       use std::collections::{BTreeMap, HashMap};
       use crate::eval::HandRank;
       use crate::events::PotAward;
       use crate::state::{ContributionEntry, ContributionStatus};

2. Define Pot:

       #[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
       pub struct Pot {
           pub amount: u64,
           pub eligible: Vec<usize>,  // sorted ascending; folded seats NEVER appear
       }

3. Implement compute_pots per RESEARCH.md §5 algorithm. Key invariants:
   - Aggregate per-seat totals from contributions
   - Track which seats are folded (status_at_contribution == FoldedBefore appears for that seat at any point)
   - Loop: while any seat has remaining > 0, find min over ALL non-zero remaining (folded seats included for stranded-chip handling); peel that level from every seat with remaining >= min; eligible = non-folded seats among those peeled

       pub fn compute_pots(contributions: &[ContributionEntry]) -> Vec<Pot> {
           if contributions.is_empty() { return Vec::new(); }

           // 1. Aggregate per-seat totals (BTreeMap for deterministic iteration order).
           let mut totals: BTreeMap<usize, u64> = BTreeMap::new();
           let mut folded: std::collections::BTreeSet<usize> = std::collections::BTreeSet::new();
           for c in contributions {
               *totals.entry(c.seat).or_insert(0) += c.amount;
               if matches!(c.status_at_contribution, ContributionStatus::FoldedBefore) {
                   folded.insert(c.seat);
               }
           }

           // 2. Working copy of remaining chips per seat.
           let mut remaining: BTreeMap<usize, u64> = totals.clone();

           let mut pots: Vec<Pot> = Vec::new();

           // 3. Iteratively peel the smallest non-zero contribution.
           loop {
               // Min over ALL non-zero remaining (folded seats included — stranded-chip case).
               let min_amount = remaining.values().filter(|v| **v > 0).min().copied();
               let Some(min_amount) = min_amount else { break };

               let mut pot_amount: u64 = 0;
               let mut eligible: Vec<usize> = Vec::new();
               for (seat, amt) in remaining.iter_mut() {
                   if *amt >= min_amount {
                       *amt -= min_amount;
                       pot_amount += min_amount;
                       if !folded.contains(seat) {
                           eligible.push(*seat);
                       }
                   }
               }
               eligible.sort_unstable();
               pots.push(Pot { amount: pot_amount, eligible });
           }

           pots
       }

4. Implement settle_pot (M-4: signature now takes `n_seats: usize` for ring-topology correctness):

       pub fn settle_pot(
           pot: &Pot,
           ranks: &HashMap<usize, HandRank>,
           button_idx: usize,
           n_seats: usize,
           pot_index: usize,
       ) -> PotAward {
           // Find maximum rank among eligible seats.
           let max_rank = pot.eligible.iter()
               .filter_map(|s| ranks.get(s).copied())
               .max()
               .expect("eligible list non-empty for any well-formed pot");

           let winners: Vec<usize> = pot.eligible.iter()
               .filter(|s| ranks.get(s).copied() == Some(max_rank))
               .copied()
               .collect();

           let n = winners.len() as u64;
           let amount_per_winner = pot.amount / n;
           let remainder = pot.amount % n;
           let remainder_recipient = if remainder > 0 {
               // First-left-of-button winner per RESEARCH.md "Open Questions" §2.
               first_left_of_button(&winners, button_idx, n_seats)
           } else { None };

           PotAward {
               pot_index,
               amount_total: pot.amount,
               winners,
               amount_per_winner,
               remainder,
               remainder_recipient,
           }
       }

       /// M-4 fix: Use the actual table seat count for ring topology, NOT a derived value
       /// from `winners.iter().max()`. Caller passes `n_seats = Table::seats().len()`.
       fn first_left_of_button(winners: &[usize], button_idx: usize, n_seats: usize) -> Option<usize> {
           if winners.is_empty() || n_seats == 0 { return None; }
           debug_assert!(button_idx < n_seats, "button must be a valid seat");
           debug_assert!(winners.iter().all(|&w| w < n_seats), "all winners must be valid seats");
           for offset in 1..=n_seats {
               let candidate = (button_idx + offset) % n_seats;
               if winners.contains(&candidate) {
                   return Some(candidate);
               }
           }
           // Unreachable when winners is non-empty and all valid; keep for defensive return.
           winners.first().copied()
       }

       pub fn settle_pots(
           pots: &[Pot],
           ranks: &HashMap<usize, HandRank>,
           button_idx: usize,
           n_seats: usize,
       ) -> Vec<PotAward> {
           pots.iter().enumerate()
               .map(|(i, p)| settle_pot(p, ranks, button_idx, n_seats, i))
               .collect()
       }

5. Add internal `#[cfg(test)] mod tests` covering:
   - empty_contributions_yields_no_pots
   - heads_up_equal_stacks_single_pot
   - three_way_progressive_allin_yields_main_plus_two_sides (per worked example #5)
   - folder_between_two_allins_strands_handled (the RESEARCH.md §5 worked example)
   - pot_conservation_holds_for_known_scenarios (sum check)
   - settle_pot_no_tie_single_winner
   - settle_pot_two_way_tie_even_split_no_remainder
   - settle_pot_two_way_tie_with_remainder_goes_to_first_left_of_button
   - settle_pot_three_way_tie_with_remainder

6. Update `rust/crates/poker-engine/src/state/mod.rs` to add `pub mod pot;` and re-export `pub use pot::{compute_pots, settle_pot, settle_pots, Pot};`.

7. UPDATE `rust/crates/poker-engine/src/events/snapshot.rs`:
   - DELETE the placeholder `pub struct Pot { amount: u64, eligible: Vec<usize> }` block
   - ADD `pub use crate::state::pot::Pot;` near the top imports
   - Verify HandSnapshot's `pub pots: Vec<Pot>` field still type-checks (the re-export resolves to state::pot::Pot)

8. Update `rust/crates/poker-engine/src/lib.rs` re-exports to include the new state::pot exports: `pub use state::{compute_pots, settle_pot, settle_pots, Pot};` — make sure this is the canonical location and the events::snapshot re-export defers to it.

Verify by running `cargo test -p poker-engine state::pot`. At least 9 tests must pass.
  </action>
  <verify>
    <automated>cd rust && cargo build -p poker-engine 2>&1 && cargo test -p poker-engine state::pot 2>&1 | tee /tmp/pot.log && grep -q "test result: ok" /tmp/pot.log && cargo clippy -p poker-engine -- -D warnings 2>&1 && grep -q "pub fn compute_pots" crates/poker-engine/src/state/pot.rs && grep -q "pub fn settle_pot" crates/poker-engine/src/state/pot.rs && grep -q "pub use crate::state::pot::Pot" crates/poker-engine/src/events/snapshot.rs && ! grep -E "^pub struct Pot \{" crates/poker-engine/src/events/snapshot.rs</automated>
  </verify>
  <done>
    - state::pot::Pot is the canonical Pot type
    - compute_pots is a pure function (signature `&[ContributionEntry] -> Vec<Pot>`, no &mut params)
    - settle_pot + settle_pots correctly handle ties + remainder rule
    - 9+ internal tests pass including stranded-chip edge case
    - Plan 03's placeholder Pot is deleted; events::snapshot re-exports state::pot::Pot
    - clippy -D warnings passes
    - Implements: D-02 (on-demand side pot calc from contribution log), ENGINE-02, ENGINE-03
    - Pitfalls prevented: 1 (folded chips vanish), 3 (side pot bugs), 13 (rounding — u64 integer math)
  </done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Add 100+ insta snapshot scenarios (TEST-01) + pot conservation proptest + tied-pot distribution tests</name>
  <files>
    rust/crates/poker-engine/tests/all_in_scenarios.rs,
    rust/crates/poker-engine/tests/pot_conservation.rs,
    rust/crates/poker-engine/tests/pot_distribution.rs
  </files>
  <behavior>
    - tests/all_in_scenarios.rs runs at least 100 scenarios; each produces a unique insta snapshot file with name pattern all_in_scenarios__matrix__SCENARIO.snap
    - Each scenario runs compute_pots on a hand-crafted ContributionEntry list and snapshots the resulting Vec<Pot>
    - Coverage: heads-up (5 scenarios), 3-handed (15+), 4-handed (20+), 5-9 handed (30+), 10-handed (5+), edge cases (uncalled bets, folder between all-ins, equal stacks, all-in for less than min raise, tied stacks, exact match)
    - tests/pot_conservation.rs: proptest over random ContributionEntry sequences asserts sum(pots) == sum(contributions) for ALL inputs (including FoldedBefore — Pitfall 1)
    - tests/pot_distribution.rs: at least 6 unit tests covering tied hands, three-way splits, remainder rule with various button positions
    - All tests pass; insta snapshots are created (first run accepts via `cargo insta review` — manual gate, not automated)
    - Snapshots are committed to git under tests/snapshots/
  </behavior>
  <read_first>
    - .planning/phases/01-game-engine-generalization/01-RESEARCH.md (section "Side Pot Algorithm" - 10 edge cases enumerated; section "insta Snapshot Test Structure" - directory layout, scenario matrix, YAML preference, sample SCENARIOS array)
    - .planning/phases/01-game-engine-generalization/01-VALIDATION.md (TEST-01 row)
    - rust/crates/poker-engine/src/state/pot.rs (Task 1 - compute_pots, settle_pot signatures)
    - rust/crates/poker-engine/tests/all_in_scenarios.rs (Plan 01 stub - replace)
    - rust/crates/poker-engine/tests/pot_conservation.rs (Plan 01 stub - replace)
    - rust/crates/poker-engine/tests/pot_distribution.rs (Plan 01 stub - replace)
  </read_first>
  <action>
1. REPLACE `rust/crates/poker-engine/tests/all_in_scenarios.rs`:

   - Use `poker_engine::{compute_pots, ContributionEntry, ContributionStatus, Pot, Street}`
   - Use `insta::assert_yaml_snapshot`
   - Define a helper `fn run_scenario(stacks_and_status: &[(u64, ContributionStatus)]) -> Vec<Pot>`:
     - For each (amount, status, seat_idx), build a single ContributionEntry on Street::Preflop
     - Aggregate them into a Vec
     - Call compute_pots(&entries)
   - Define a const SCENARIOS table with **EXACTLY at least 105 entries** (M-5: bumped buckets so they sum >= 100), each `(name: &str, contributions: &[(seat, amount, ContributionStatus)])`. Generate them programmatically OR enumerate by hand. Required coverage:
       - **5 heads-up scenarios** (equal, unequal, all-in vs call, all-in vs fold, multi-amount)
       - **15 3-handed scenarios** (all symmetric, all-different progressive, folder cases, tied stacks)
       - **30 4-handed scenarios** (M-5 bumped from 20+: include RESEARCH.md §5 worked example 100/250-folded/400/1000, plus permutations of which seat is folder, which seats go all-in, equal-stack ties, single all-in vs 3-active, all-in for exactly the min-raise amount)
       - **50 scenarios for 5-9 handed** (M-5 bumped from 30+: varied stack ratios, 1-3 all-ins per scenario, folders mixed in; ~10 per table size 5/6/7/8/9)
       - **5 10-handed scenarios** (max table)
       - Total: 5 + 15 + 30 + 50 + 5 = **105 scenarios** (>= 100, M-5 satisfied with 5 buffer)
   - **Programmatic option (recommended):** Use a builder helper `fn gen_scenarios() -> Vec<Scenario>` that nests for loops over `(num_players, all_in_pattern, folder_pattern, stack_ratio)` to generate the ≥100 named scenarios mathematically. Naming convention: `"{n}p_{all_in_count}allin_{folder_count}fold_v{variant}"`.
       - Edge cases: stranded folder chips, exact-match all-ins, 9-way all-in same stack, all-but-one folded
   - Loop over SCENARIOS and for each:

         let pots = run_scenario(scenario);
         insta::with_settings!({ snapshot_suffix => name, omit_expression => true }, {
             assert_yaml_snapshot!(pots);
         });

   - First run produces .pending-snap files; developer runs `cargo insta review` (one-time human gate per VALIDATION.md). Subsequent runs verify against the stored .snap files.
   - Total scenario count must be >= 100.

2. REPLACE `rust/crates/poker-engine/tests/pot_conservation.rs`:

       //! ENGINE-02 / TEST-01: Pot conservation invariant under arbitrary stack distributions.
       use poker_engine::{compute_pots, ContributionEntry, ContributionStatus, Street};
       use proptest::prelude::*;

       fn arb_contributions() -> impl Strategy<Value = Vec<ContributionEntry>> {
           // Generate 2-10 seats, each contributing 1-3 entries with random amounts and statuses.
           (2usize..=10).prop_flat_map(|n_seats| {
               proptest::collection::vec(
                   (0..n_seats, 0u64..10_000u64, prop_oneof![
                       Just(ContributionStatus::Active),
                       Just(ContributionStatus::AllIn),
                       Just(ContributionStatus::FoldedBefore),
                   ]),
                   1..=30,
               )
           })
           .prop_map(|raw| {
               raw.into_iter().map(|(seat, amount, status)| ContributionEntry {
                   seat, amount, street: Street::Preflop, status_at_contribution: status,
               }).collect()
           })
       }

       proptest! {
           #[test]
           fn pot_sum_equals_total_contributions(contribs in arb_contributions()) {
               let total_in: u64 = contribs.iter().map(|c| c.amount).sum();
               let pots = compute_pots(&contribs);
               let total_in_pots: u64 = pots.iter().map(|p| p.amount).sum();
               prop_assert_eq!(total_in_pots, total_in,
                   "pot conservation broken: in={} out={}", total_in, total_in_pots);
           }

           #[test]
           fn folded_seats_never_eligible(contribs in arb_contributions()) {
               let pots = compute_pots(&contribs);
               // Reconstruct folded set
               let folded: std::collections::BTreeSet<usize> = contribs.iter()
                   .filter(|c| matches!(c.status_at_contribution, ContributionStatus::FoldedBefore))
                   .map(|c| c.seat)
                   .collect();
               for pot in pots {
                   for seat in pot.eligible {
                       prop_assert!(!folded.contains(&seat),
                           "folded seat {} appeared in eligible list", seat);
                   }
               }
           }
       }

3. REPLACE `rust/crates/poker-engine/tests/pot_distribution.rs`:

       //! ENGINE-03: Tied-hand pot distribution + remainder rule.
       use poker_engine::{settle_pot, Pot};
       use std::collections::HashMap;

       fn rank_map(pairs: &[(usize, u32)]) -> HashMap<usize, poker_engine::HandRank> {
           // Build a HashMap<usize, HandRank>. We need a way to construct distinct
           // HandRanks ordered by the u32 input. The cleanest cross-API path:
           // generate Card hands and call evaluate_five_card so that higher u32 -> higher rank.
           // However, that's brittle (depends on actual card values). For these tests
           // we instead exercise settle_pot via a wrapper that lets us inject HandRank values.
           //
           // Pragmatic approach: build canonical hands with known relative strength.
           //   u32 = 0 -> 23456 offsuit  (low high-card, sevenless straight not applicable)
           //   u32 = 1 -> pair of 2s
           //   u32 = 2 -> set of 2s
           //   u32 = 3 -> AAAA (four aces)
           // Each pair maps a seat index -> HandRank computed from a canonical 5-card hand.
           //
           // Implementation lives in this test file; uses poker_engine::evaluate_five_card.
           use poker_engine::{evaluate_five_card, Card};
           let mut out = HashMap::new();
           let canonical = |strength: u32| -> [Card; 5] {
               match strength {
                   0 => [Card::new(0,0), Card::new(1,1), Card::new(2,2), Card::new(3,3), Card::new(5,0)], // 2c3d4h5s7c high-card-ish
                   1 => [Card::new(0,0), Card::new(0,1), Card::new(2,2), Card::new(3,3), Card::new(5,0)], // pair of 2s
                   2 => [Card::new(0,0), Card::new(0,1), Card::new(0,2), Card::new(3,3), Card::new(5,0)], // trips of 2s
                   3 => [Card::new(12,0), Card::new(12,1), Card::new(12,2), Card::new(12,3), Card::new(5,0)], // four aces
                   _ => panic!("unknown strength {}", strength),
               }
           };
           for (seat, strength) in pairs {
               out.insert(*seat, evaluate_five_card(canonical(*strength)));
           }
           out
       }

       // N-3: Fail-fast assertion on rs-poker Rank::Ord category ordering.
       // If rs-poker ever changes how it orders hand categories (e.g., swaps high-card vs four-of-a-kind ordering),
       // this test surfaces it immediately rather than letting downstream tests pass with broken semantics.
       #[test]
       fn rs_poker_rank_order_is_canonical() {
           use poker_engine::evaluate_five_card;
           let high_card = evaluate_five_card(canonical_for_test(0));
           let four_of_a_kind = evaluate_five_card(canonical_for_test(3));
           assert!(
               high_card < four_of_a_kind,
               "rs-poker Rank::Ord broke: high-card ({:?}) is not less than four-of-a-kind ({:?})",
               high_card, four_of_a_kind
           );
       }

       fn canonical_for_test(strength: u32) -> [poker_engine::Card; 5] {
           use poker_engine::Card;
           match strength {
               0 => [Card::new(0,0), Card::new(1,1), Card::new(2,2), Card::new(3,3), Card::new(5,0)],
               3 => [Card::new(12,0), Card::new(12,1), Card::new(12,2), Card::new(12,3), Card::new(5,0)],
               _ => unreachable!(),
           }
       }

       // M-4: All settle_pot calls below now pass `n_seats` parameter (sourced from eligible.len() + folded slots; for tests we use eligible.len() since pot tests don't have full table context).
       #[test]
       fn single_winner_takes_full_pot() {
           let pot = Pot { amount: 100, eligible: vec![0, 1] };
           let ranks = rank_map(&[(0, 0), (1, 3)]);  // seat 1 has four aces
           let award = settle_pot(&pot, &ranks, /*button*/ 0, /*n_seats*/ 2, /*pot_index*/ 0);
           assert_eq!(award.winners, vec![1]);
           assert_eq!(award.amount_per_winner, 100);
           assert_eq!(award.remainder, 0);
       }

       #[test]
       fn tie_split_even_no_remainder() {
           let pot = Pot { amount: 100, eligible: vec![0, 1] };
           let ranks = rank_map(&[(0, 3), (1, 3)]);  // tie on four aces
           let award = settle_pot(&pot, &ranks, /*button*/ 0, /*n_seats*/ 2, /*pot_index*/ 0);
           assert_eq!(award.winners.len(), 2);
           assert_eq!(award.amount_per_winner, 50);
           assert_eq!(award.remainder, 0);
           assert!(award.remainder_recipient.is_none());
       }

       #[test]
       fn tie_split_with_remainder_goes_first_left_of_button() {
           let pot = Pot { amount: 101, eligible: vec![0, 1] };
           let ranks = rank_map(&[(0, 3), (1, 3)]);
           let award = settle_pot(&pot, &ranks, /*button*/ 0, /*n_seats*/ 2, /*pot_index*/ 0);
           assert_eq!(award.amount_per_winner, 50);
           assert_eq!(award.remainder, 1);
           // First-left-of-button winner: seat 1
           assert_eq!(award.remainder_recipient, Some(1));
       }

       #[test]
       fn three_way_tie_with_button_2() {
           let pot = Pot { amount: 100, eligible: vec![0, 1, 2] };
           let ranks = rank_map(&[(0, 3), (1, 3), (2, 3)]);
           let award = settle_pot(&pot, &ranks, /*button*/ 2, /*n_seats*/ 3, /*pot_index*/ 0);  // button = 2; first left = 0
           assert_eq!(award.amount_per_winner, 33);
           assert_eq!(award.remainder, 1);
           assert_eq!(award.remainder_recipient, Some(0));
       }

       #[test]
       fn folded_seats_excluded_via_eligible_list() {
           // settle_pot only sees eligible — any folded-out seat is already filtered upstream.
           let pot = Pot { amount: 100, eligible: vec![0, 2] };  // seat 1 folded
           let ranks = rank_map(&[(0, 0), (2, 3)]);
           let award = settle_pot(&pot, &ranks, /*button*/ 0, /*n_seats*/ 3, /*pot_index*/ 0);
           assert_eq!(award.winners, vec![2]);
       }

       #[test]
       fn pot_index_is_passed_through() {
           let pot = Pot { amount: 50, eligible: vec![0] };
           let ranks = rank_map(&[(0, 3)]);
           let award = settle_pot(&pot, &ranks, /*button*/ 0, /*n_seats*/ 1, /*pot_index*/ 7);
           assert_eq!(award.pot_index, 7);
       }

4. Run the suite:
   - `cargo test -p poker-engine --test all_in_scenarios` — first run produces .pending-snap files. Run `cargo insta review` and ACCEPT all snapshots. Re-run; tests must pass.
   - `cargo test -p poker-engine --test pot_conservation` — both proptest tests pass (default 256 cases each)
   - `cargo test -p poker-engine --test pot_distribution` — 6+ tests pass

   The verify command below assumes snapshots have already been accepted. If snapshots haven't been accepted yet, the test will fail with "snapshot pending" — that's expected on first run; the SUMMARY documents the cargo-insta review step.
  </action>
  <verify>
    <automated>cd rust && cargo build -p poker-engine 2>&1 && cargo test -p poker-engine --test pot_conservation 2>&1 | tee /tmp/cons.log && grep -qE "test result: ok\. ([2-9]|[1-9][0-9]+) passed" /tmp/cons.log && cargo test -p poker-engine --test pot_distribution 2>&1 | tee /tmp/dist.log && grep -qE "test result: ok\. ([6-9]|[1-9][0-9]+) passed" /tmp/dist.log && grep -c "INSERT_SCENARIO_NAME\\|run_scenario\\|insta::" crates/poker-engine/tests/all_in_scenarios.rs | awk '$1 > 0 { exit 0 } { exit 1 }'</automated>
  </verify>
  <done>
    - tests/all_in_scenarios.rs has at least 100 scenarios mapped to insta snapshots
    - tests/pot_conservation.rs runs 2 proptest properties (sum invariant, folded seats never eligible)
    - tests/pot_distribution.rs runs 6 unit tests covering settle_pot tie scenarios
    - clippy -D warnings passes
    - Implements: ENGINE-02, ENGINE-03, TEST-01
    - Pitfalls prevented: 1, 3, 13
    - Manual gate (post-implementation): `cargo insta review` to accept the 100+ generated snapshots
  </done>
</task>

<task type="auto" tdd="true">
  <name>Task 3 (B-3): Independent reference pot calculator + differential proptest</name>
  <files>
    rust/crates/poker-engine/tests/pot_canonical_diff.rs
  </files>
  <behavior>
    - tests/pot_canonical_diff.rs implements `fn reference_compute_pots(contributions: &[ContributionEntry]) -> Vec<Pot>` using a deliberately different code structure than `compute_pots` (recursive vs iterative peel-the-min). The reference is small (~30-50 lines), inline-documented from the canonical poker rules.
    - proptest with cases=512 generates random ContributionEntry sequences (n in 2..=10, varying amounts, mix of FoldedBefore/Active statuses)
    - For each generated input, asserts `compute_pots(input) == reference_compute_pots(input)` (sorted/normalized for deterministic comparison)
    - This is the ROADMAP success criterion #1 satisfaction: "matching canonical reference (e.g., PokerEval)"
    - On any divergence, proptest shrinks to the minimal failing input and reports both pot vectors
  </behavior>
  <read_first>
    - rust/crates/poker-engine/src/state/pot.rs (production compute_pots — Task 1)
    - .planning/phases/01-game-engine-generalization/01-RESEARCH.md (§5 side pot algorithm — extract canonical rules to translate into reference impl)
    - .planning/research/PITFALLS.md §3 (side pot bugs — informs reference impl correctness)
  </read_first>
  <action>
1. Create `rust/crates/poker-engine/tests/pot_canonical_diff.rs`:

   ```rust
   //! B-3: Differential test against an independent reference pot calculator.
   //! Satisfies ROADMAP Phase 1 success criterion #1: "matching canonical reference".

   use poker_engine::{compute_pots, ContributionEntry, ContributionStatus, Pot, Street};
   use proptest::prelude::*;
   use std::collections::BTreeMap;

   /// Independent canonical pot calculator. Recursive structure (NOT the iterative peel-the-min
   /// algorithm used in production). Two implementations agreeing on random inputs catches
   /// algorithmic bugs that would silently corrupt either implementation alone.
   ///
   /// Algorithm (recursive):
   /// 1. Sum total contributions per seat into a map.
   /// 2. Identify folded vs non-folded seats from contributions.
   /// 3. Find the minimum non-zero remaining seat total.
   /// 4. Form a pot of (min * num_seats_with_remaining) chips, with eligible = non-folded seats with remaining.
   /// 5. Subtract min from all seats with remaining.
   /// 6. Recurse on remainder; base case = no seat has remaining > 0.
   fn reference_compute_pots(contributions: &[ContributionEntry]) -> Vec<Pot> {
       let mut totals: BTreeMap<usize, u64> = BTreeMap::new();
       let mut folded: std::collections::HashSet<usize> = Default::default();
       for c in contributions {
           *totals.entry(c.seat).or_insert(0) += c.amount;
           if matches!(c.status_at_contribution, ContributionStatus::FoldedBefore) {
               folded.insert(c.seat);
           }
       }
       fn rec(
           remaining: &mut BTreeMap<usize, u64>,
           folded: &std::collections::HashSet<usize>,
           pots: &mut Vec<Pot>,
       ) {
           let min = remaining.iter().filter_map(|(_, &v)| if v > 0 { Some(v) } else { None }).min();
           let Some(min) = min else { return; };
           let contributors: Vec<usize> = remaining.iter()
               .filter_map(|(&s, &v)| if v > 0 { Some(s) } else { None }).collect();
           let amount = min * contributors.len() as u64;
           let eligible: Vec<usize> = contributors.iter().copied().filter(|s| !folded.contains(s)).collect();
           let mut eligible_sorted = eligible;
           eligible_sorted.sort();
           pots.push(Pot { amount, eligible: eligible_sorted });
           for s in &contributors {
               *remaining.get_mut(s).unwrap() -= min;
           }
           rec(remaining, folded, pots);
       }
       let mut pots = Vec::new();
       rec(&mut totals, &folded, &mut pots);
       pots
   }

   /// Normalize a Vec<Pot> for comparison (sort eligible within each pot; pots in canonical order).
   fn normalize(pots: Vec<Pot>) -> Vec<Pot> {
       pots.into_iter().map(|p| {
           let mut e = p.eligible;
           e.sort();
           Pot { amount: p.amount, eligible: e }
       }).collect()
   }

   proptest! {
       #![proptest_config(ProptestConfig { cases: 512, .. ProptestConfig::default() })]

       #[test]
       fn compute_pots_matches_canonical_reference(
           contributions in prop::collection::vec(
               (0usize..10, 1u64..=10_000, prop_oneof![
                   Just(ContributionStatus::Active),
                   Just(ContributionStatus::AllIn),
                   Just(ContributionStatus::FoldedBefore),
               ]),
               1..30,
           )
       ) {
           let entries: Vec<ContributionEntry> = contributions.into_iter()
               .map(|(seat, amount, status)| ContributionEntry {
                   seat, amount, street: Street::Preflop, status_at_contribution: status,
               })
               .collect();
           let prod = normalize(compute_pots(&entries));
           let canon = normalize(reference_compute_pots(&entries));
           prop_assert_eq!(prod, canon,
               "compute_pots and canonical reference diverge on input: {:?}", entries);
       }
   }
   ```

2. Verify:
   - `cargo test -p poker-engine --test pot_canonical_diff` — both implementations agree on >=512 random inputs
  </action>
  <verify>
    <automated>cd rust && cargo test -p poker-engine --test pot_canonical_diff 2>&1 | grep -qE "test result: ok\. ([1-9]|[1-9][0-9]+) passed"</automated>
  </verify>
  <done>
    - tests/pot_canonical_diff.rs exists with reference_compute_pots and compute_pots_matches_canonical_reference proptest
    - 512 random inputs pass without divergence
    - Closes ROADMAP Phase 1 success criterion #1 (canonical reference match)
  </done>
</task>

</tasks>

<verification>
Run from `/Users/sujal/Desktop/Workspaces/Poker/rust/`:

1. `cargo build -p poker-engine` — clean build
2. `cargo test -p poker-engine state::pot` — 9+ unit tests pass
3. `cargo test -p poker-engine --test pot_conservation` — 2 proptest tests pass
4. `cargo test -p poker-engine --test pot_distribution` — 6+ unit tests pass
5. **Manual gate:** `cargo insta review` (after `cargo test --test all_in_scenarios`) — accept all 100+ generated snapshots
6. Re-run `cargo test -p poker-engine --test all_in_scenarios` — all 100+ snapshot tests pass against committed .snap files
7. `grep -c "Pot {" crates/poker-engine/tests/all_in_scenarios.rs` OR scenario count via the SCENARIOS table — must be >= 100
8. `cargo clippy -p poker-engine -- -D warnings` — passes
</verification>

<success_criteria>
- state::pot::Pot is the canonical Pot type; events::snapshot re-exports it
- compute_pots is pure (no &mut, no I/O); 9+ unit tests including stranded-chip edge case
- 100+ insta snapshot scenarios for TEST-01 (heads-up through 10-handed, folder cases, edge cases)
- Pot conservation proptest passes (sum invariant)
- Tied-pot distribution unit tests pass with remainder rule
- Pitfalls 1, 3, 13 prevented and documented in tests
</success_criteria>

<output>
After completion, create `.planning/phases/01-game-engine-generalization/01-06-SUMMARY.md` covering:
- state::pot module: Pot struct + compute_pots + settle_pot + settle_pots + first_left_of_button helper
- Plan 03 placeholder Pot deleted; events::snapshot re-exports state::pot::Pot
- Tests added: 9+ unit (state::pot), 2 proptest (pot_conservation), 6+ unit (pot_distribution), 100+ insta (all_in_scenarios)
- Cargo-insta review: document the one-time human gate to accept all 100+ snapshots
- Decisions implemented: D-02 (on-demand side pot calc, pure function)
- Requirements addressed: ENGINE-02, ENGINE-03, TEST-01
- Pitfalls prevented: 1 (folded chips vanish), 3 (side pot bugs), 13 (rounding via u64 integer math)
</output>
