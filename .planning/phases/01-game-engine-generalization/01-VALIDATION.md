---
phase: 1
slug: game-engine-generalization
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-05-01
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | Rust `#[test]` + proptest 1.11 + insta 1.47 + criterion 0.8 |
| **Config file** | `rust/Cargo.toml` workspace `[dev-dependencies]`; per-test annotations |
| **Quick run command** | `cargo test -p poker-engine` (skips `#[ignore]`; runs in seconds) |
| **Full suite command** | `cargo test -p poker-engine -- --include-ignored && cargo bench -p poker-engine` |
| **Insta review** | `cargo insta review` (manual gate after `cargo test`) |
| **Estimated runtime** | ~10s quick, ~5min full suite |

---

## Sampling Rate

- **After every task commit:** Run `cargo test -p poker-engine` (quick subset)
- **After every plan wave:** Run full suite + `cargo insta review`
- **Before `/gsd:verify-work`:** Full suite green, all snapshots accepted
- **Max feedback latency:** 30 seconds for quick run

---

## Per-Task Verification Map

| Req ID | Behavior | Test Type | Automated Command | File Exists | Status |
|--------|----------|-----------|-------------------|-------------|--------|
| **ENGINE-01** | 2-10 player tables; positions tracked | proptest + unit | `cargo test -p poker-engine action_ordering` | ❌ Wave 0 | ⬜ pending |
| **ENGINE-02** | Side pot correctness (multi-way all-in) | proptest + insta | `cargo test -p poker-engine all_in_scenarios` | ❌ Wave 0 | ⬜ pending |
| **ENGINE-03** | Pot distribution incl. ties/splits | unit + insta | `cargo test -p poker-engine pot_distribution` | ❌ Wave 0 | ⬜ pending |
| **ENGINE-04** | Cryptographic RNG (commit-reveal) | unit | `cargo test -p poker-engine rng::commit::tests` | ❌ Wave 0 | ⬜ pending |
| **ENGINE-05** | Hand ranking deterministic | exhaustive (`#[ignore]` for fast CI) | `cargo test -p poker-engine exhaustive_eval -- --ignored` | ❌ Wave 0 | ⬜ pending |
| **ENGINE-06** | Action order respects position + street | proptest | `cargo test -p poker-engine action_ordering` | ❌ Wave 0 | ⬜ pending |
| **ENGINE-07** | Replay determinism (apply → fold → equality) | proptest | `cargo test -p poker-engine replay_invariance` | ❌ Wave 0 | ⬜ pending |
| **ENGINE-08** | Action validation rejects illegal | unit per rule | `cargo test -p poker-engine validation::rules` | ❌ Wave 0 | ⬜ pending |
| **TEST-01** | 100+ all-in scenarios | insta snapshot matrix | `cargo test -p poker-engine all_in_scenarios && cargo insta review` | ❌ Wave 0 | ⬜ pending |
| **TEST-02** | All 2,598,960 5-card hands rank correctly | exhaustive enum | `cargo test -p poker-engine exhaustive_eval -- --ignored` | ❌ Wave 0 | ⬜ pending |
| **TEST-07** | RNG bias / 10K-hand entropy | criterion + statistical assertion | `cargo bench -p poker-engine -- entropy` | ❌ Wave 0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] Add `[dev-dependencies]` for `proptest = "1.11"`, `insta = "1.47"`, `criterion = "0.8"` to `poker-engine/Cargo.toml`
- [ ] Install `cargo-insta` binary (`cargo install cargo-insta`)
- [ ] Create `rust/crates/poker-engine/tests/` directory with empty stub files for: `all_in_scenarios.rs`, `replay_invariance.rs`, `pot_conservation.rs`, `action_ordering.rs`, `exhaustive_eval.rs`, `pot_distribution.rs`, `rng_commit.rs`, `validation_rules.rs`
- [ ] Create `rust/crates/poker-engine/benches/engine.rs` (criterion harness)
- [ ] Create `rust/clippy.toml` with `disallowed-methods` config (D-05 RNG enforcement)
- [ ] Create `rust/rustfmt.toml` (default 4-space, edition 2021)
- [ ] Add `[[bench]]` entry to `poker-engine/Cargo.toml` (`harness = false`)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| (none) | — | All Phase 1 behaviors are automatable | — |

*All 11 phase requirements have automated verification.*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s for quick run
- [ ] `nyquist_compliant: true` set in frontmatter once Wave 0 complete

**Approval:** pending
