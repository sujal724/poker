# Codebase Concerns

**Analysis Date:** 2026-04-30

## Critical Issues

### 1. Placeholder Machine Learning Implementation

**Severity:** High

**Problem:** The `CartLearner` in `python/src/interpretable_poker/learners.py` is a stub returning placeholder metadata with no actual training logic implemented. The learner claims to train decision trees but returns empty results.

**Files:** 
- `python/src/interpretable_poker/learners.py` (lines 23-31)

**Impact:** 
- Training pipeline cannot produce usable models
- Feature extraction pipeline (`python/src/interpretable_poker/features.py`) processes data but produces no actionable models
- Research workflows cannot progress beyond data collection phase
- No actual interpretable policy is generated from training

**Current Workaround:** Placeholder metadata includes row counts to indicate data was processed, but no model weights or tree structure.

**Fix Approach:** 
- Integrate sklearn or another tree-based learner
- Implement actual CART training with proper hyperparameter configuration
- Add model serialization and deserialization
- Create evaluation metrics and cross-validation
- Update `LearnerBackend` protocol with actual fit/predict signatures

---

### 2. Hard-Coded Betting Rules in Action Application

**Severity:** High

**Problem:** In `rust/crates/poker-engine/src/lib.rs`, the `apply_action` method (lines 167-194) hard-codes the `big_blind` as the fixed commitment amount for `Call` action. It doesn't account for variable pot sizes, prior bets, or dynamic to_call amounts across betting rounds.

**Files:**
- `rust/crates/poker-engine/src/lib.rs` (lines 173-175)

**Impact:**
- Incorrect pot calculations in multi-way pots (more than 2 players)
- Call amounts don't adjust properly to previous bets
- Betting logic breaks on streets after the preflop where to_call varies
- Can lead to incorrect hand evaluations and unfair game state

**Current Behavior:** All calls are treated as committing exactly `big_blind` amount regardless of current action state.

**Fix Approach:**
- Calculate `to_call` amount from current action request
- Track actual call requirement per street
- Fix commitment accounting for incomplete raises and side pots
- Add comprehensive tests for multi-way pots and raises

---

### 3. Missing Data Validation in Web API

**Severity:** High

**Problem:** The web API in `python/src/interpretable_poker/web/app.py` lacks input validation for action amounts. The `ApplyActionRequest` model validates that `amount >= 1` (line 25), but the action handler doesn't validate against current game state constraints (min/max raise bounds from `current_request`).

**Files:**
- `python/src/interpretable_poker/web/app.py` (lines 545-551)

**Impact:**
- Players can apply invalid raises that exceed max_raise
- Custom raise button can bypass table limits
- Client-side validation is JavaScript-based and can be bypassed
- No server-side enforcement of poker rules

**Current State:** Frontend performs validation (lines 486-493 in app.py), but server doesn't re-validate.

**Fix Approach:**
- Validate raise amounts against `min_raise` and `max_raise` from table state
- Return explicit 400 Bad Request with reason if action violates rules
- Never trust client validation; enforce on server
- Add integration tests for boundary conditions

---

### 4. Session Storage with No Cleanup or Persistence

**Severity:** Medium-High

**Problem:** The web API uses an in-memory dictionary `TABLES` (line 34) to store game sessions. Tables are created but never cleaned up, and all data is lost on server restart.

**Files:**
- `python/src/interpretable_poker/web/app.py` (lines 34, 515-522)

**Impact:**
- Memory leak: Tables accumulate indefinitely during long-running server
- No session persistence: Server restart loses all game state
- No ability to resume interrupted games
- Scalability issue: In-memory storage doesn't work for horizontal scaling or cloud deployment
- User experience: No recovery mechanism for dropped connections

**Current Behavior:** Tables stored in `TABLES: dict[str, TableSession] = {}` with UUID keys.

**Fix Approach:**
- Implement table lifecycle management (TTL, explicit cleanup)
- Add database persistence (SQLite for local, PostgreSQL for production)
- Create session recovery mechanism after server restart
- Add metrics for active table count
- Implement graceful table archival after inactivity

---

## Tech Debt

### 1. Incomplete Poker Game Implementation

**Area:** Game Logic

**Files:**
- `rust/crates/poker-engine/src/lib.rs` (entire module)
- `rust/crates/poker-core/src/lib.rs`

**Issue:** Game engine is partial - missing critical features needed for full poker gameplay:
- No showdown/hand evaluation logic
- No multi-way pot tracking (side pots)
- No all-in handling
- No dead button logic for heads-up play
- No position rotation tracking
- Action round completion logic assumes linear progression (line 190)

**Why it matters:** The engine can start hands and track basic betting, but cannot complete full hands. Useful for research snapshots but insufficient for a complete game.

**Improvement Path:**
1. Implement showdown hand evaluation using 5-card combos
2. Add side pot tracking for incomplete raises
3. Implement all-in logic with proper action suppression
4. Add button position tracking across hands
5. Write comprehensive poker rule tests

---

### 2. Python-Rust Interop Fragility

**Area:** Language Boundary

**Files:**
- `python/src/interpretable_poker/rust_bridge.py` (manual FFI conversions)
- `rust/crates/poker-py/src/lib.rs` (PyO3 mappings)

**Issue:** Manual conversion between Rust types and Python dicts. Changes to Rust types (ActionChoice, Street, etc.) require manual updates in both conversion functions and the Python dataclass definitions.

**Why it matters:** 
- Prone to drift between Rust and Python representations
- No automatic schema validation at boundary
- Hard to catch type mismatches at development time
- Expensive to maintain as either side evolves

**Improvement Path:**
1. Generate Python bindings automatically from Rust types (via serde + pyo3)
2. Create shared type definitions (perhaps via TypeScript or proto)
3. Add comprehensive round-trip tests for all types
4. Document field-by-field mapping requirements

---

### 3. Hardcoded Paper-Default Abstractions

**Area:** Action Abstraction

**Files:**
- `rust/crates/poker-abstractions/src/lib.rs` (paper_default implementation)
- `python/src/interpretable_poker/config.py` (line 36: fixed abstraction)
- `rust/crates/poker-py/src/lib.rs` (line 63, 82, 101: all use paper_default)

**Issue:** Action abstraction is hardcoded to `ActionAbstraction::paper_default()` everywhere. No pluggable abstraction system exists. Users cannot configure different betting models or research alternatives.

**Why it matters:**
- Blocks exploration of different action abstractions
- Cannot run experiments with alternative action spaces
- Violates "pluggable poker platform" stated goal in README
- Abstraction logic embedded in library, not configurable

**Improvement Path:**
1. Create `AbstractionConfig` enum with variants (PaperDefault, Aggressive, Tight, etc.)
2. Pass abstraction config through Python API
3. Add factory methods for common abstractions
4. Create trait/protocol for custom abstraction implementations

---

### 4. Missing Error Handling in Rust Engine

**Area:** Error Handling

**Files:**
- `rust/crates/poker-engine/src/lib.rs` (silent failures in apply_action)

**Issue:** The `apply_action` method (lines 167-194) doesn't validate whether an action is legal. It silently applies any action if `action_index` is valid, with no enforcement of `legal_actions` from `current_request`.

**Why it matters:**
- Invalid game states can be reached silently
- No feedback to player if action is illegal
- Debugging is hard because errors aren't surfaced
- Potential for exploits or state corruption

**Improvement Path:**
1. Make `apply_action` return `Result<(), &'static str>`
2. Validate action against legal_actions list
3. Return descriptive error messages
4. Update Python wrapper to propagate errors
5. Add tests for illegal action rejection

---

## Scalability Limitations

### 1. Deterministic Seeding Doesn't Prevent Collisions

**Area:** Hand Generation

**Files:**
- `rust/crates/poker-engine/src/lib.rs` (lines 93-109)

**Problem:** Card deck generation uses only hand_id as seed via `seed % deck.len()`. With many hands, this produces repetitive deck sequences. No true randomness, and seed space is very small (52 possibilities max).

**Current Capacity:** Theoretically produces 52 unique deck orders, then cycles. In practice, far fewer usable permutations.

**Improvement Path:**
1. Replace with proper PRNG (fastrand, rand crate)
2. Use cryptographically secure randomness if game integrity matters
3. Allow external RNG injection for deterministic testing
4. Document that current seeding is weak and not suitable for actual play

---

### 2. Feature Vector Encoding Overhead

**Area:** ML Pipeline

**Files:**
- `python/src/interpretable_poker/features.py` (lines 24-42)

**Problem:** Feature vector has 31 hard-coded features for cards + 4 for betting = 35 total. Features are computed for every snapshot. No vectorization, no batch processing support.

**Current Cost:** Single snapshot requires ~35 float allocations and string parsing per card.

**Scaling Concern:** Training pipeline (line 36 in pipeline.py) builds vectors one-by-one. No batch processing, no caching of card encodings.

**Improvement Path:**
1. Pre-compute card encodings once at startup
2. Add batch vector building capability
3. Consider numpy-based feature extraction for large datasets
4. Add feature extraction caching layer

---

### 3. Web Server Not Concurrent-Safe

**Area:** Web API

**Files:**
- `python/src/interpretable_poker/web/app.py` (line 34: mutable global TABLES dict)

**Problem:** The `TABLES` dictionary is shared mutable state without locking. FastAPI is async and multi-threaded; concurrent requests can corrupt table state.

**Current Safeguard:** Python's GIL provides incidental protection for dict operations, but is not a guarantee and doesn't work for logical consistency across multiple operations.

**Impact:** Race conditions on multi-action sequences (e.g., join + start + action in quick succession).

**Improvement Path:**
1. Add asyncio Lock or use database with ACID guarantees
2. Move to persistent session store (Redis, PostgreSQL)
3. Add transaction boundaries for multi-step operations
4. Write load tests to surface race conditions

---

## Security Considerations

### 1. No Authentication or Authorization

**Risk:** Medium

**Files:**
- `python/src/interpretable_poker/web/app.py` (all endpoints)

**Problem:** All API endpoints are completely open. No authentication, no authorization, no rate limiting. Anyone can:
- Create unlimited tables
- Join any seat in any table
- View other players' hole cards (in snapshots)
- Manipulate game state

**Current Mitigation:** None. System assumes trusted local environment.

**Recommendations:**
1. Add basic auth (API keys) for development
2. Implement session tokens for multiplayer play
3. Add rate limiting per IP/user
4. Hide hole cards from non-players in API responses
5. Audit all endpoints for information leakage

---

### 2. Hole Card Visibility in Export Functions

**Risk:** Medium

**Files:**
- `rust/crates/poker-engine/src/lib.rs` (lines 207-237: export_decision_snapshot)
- `python/src/interpretable_poker/rust_bridge.py` (lines 66-67)

**Problem:** The `export_decision_snapshot` function exposes all opponent hole cards to any player. Research use case requires this, but for actual play, this is a critical information leak.

**Current State:** Used in tests and training, but if exposed via web API without proper access control, breaks game integrity.

**Recommendations:**
1. Separate "training snapshot" (with labels, all cards) from "player snapshot" (hidden cards)
2. Add access control checks before exporting
3. Document that snapshots are research artifacts, not for player view
4. Implement separate public/private state projections

---

### 3. No Input Sanitization on String Actions

**Risk:** Low (Rust is memory-safe)

**Files:**
- `rust/crates/poker-py/src/lib.rs` (lines 170-174: parse_action)
- `python/src/interpretable_poker/web/app.py` (line 548: apply_action via JSON)

**Problem:** Action strings are parsed without bounds checking. Malformed action strings (e.g., "raise_999999999999999") could cause integer overflow or denial of service.

**Current Mitigation:** Python validation (line 25) restricts amount to `ge=1`, and Rust parses with `.parse::<u32>()` which caps at u32::MAX.

**Recommendations:**
1. Add explicit amount caps in validation (e.g., max 1,000,000 chips)
2. Add unit tests for overflow inputs
3. Consider using validated amount types

---

## Documentation Gaps

### 1. No Architecture Documentation

**Impact:** Medium

**Problem:** No ARCHITECTURE.md or design documentation explaining:
- How Rust engine connects to Python training pipeline
- Role of action abstractions in game logic
- Data flow from game snapshots → features → training
- Why certain design decisions (e.g., deterministic seeding) were made

**Blocks:** New contributors, debugging architectural issues, making design decisions.

**Solution:** Create ARCHITECTURE.md describing:
- Layer diagram (Rust engine → Python bridge → FastAPI server)
- Key abstractions and protocols
- Data flow from hand start to snapshot export

---

### 2. No Setup Instructions

**Impact:** High

**Problem:** README.md provides no build/run instructions. For someone cloning the repo:
- How to set up Rust workspace
- How to compile PyO3 bindings
- How to install Python dependencies
- How to run tests
- How to start the web server

**Blocks:** Onboarding, CI/CD setup, developer productivity.

**Current State:** Status section only says "bootstrapped for multiplayer engine."

**Solution:** Add Setup section with:
```bash
# Rust: Install and compile bindings
rustup install
cargo build --release

# Python: Create venv and install with Rust bindings
python3.12 -m venv .venv
source .venv/bin/activate
pip install maturin
maturin develop
pip install -e .

# Run tests
pytest tests/

# Start server
uvicorn interpretable_poker.web.app:app --reload
```

---

### 3. No API Documentation

**Impact:** Medium

**Files:**
- `python/src/interpretable_poker/web/app.py` (no docstrings on endpoints)

**Problem:** FastAPI endpoints (POST /api/tables, /api/tables/{id}/join, /api/tables/{id}/action) have no descriptions or parameter documentation. Frontend code in HTML is the only reference.

**Blocks:** API consumers, external integrations, frontend debugging.

**Solution:** Add docstrings and OpenAPI descriptions:
```python
@app.post("/api/tables")
def create_table(request: CreateTableRequest) -> dict:
    """
    Create a new poker table.
    
    Args:
        seat_count: Number of seats (2-9)
        ante: Ante amount per hand (default 10)
        betting_limit: "no_limit" or "pot_limit"
    
    Returns:
        {"table_id": str, "state": dict} - Table created with initial state
    """
```

---

### 4. Research Path Not Documented

**Impact:** Medium

**Problem:** README claims "paper-faithful HUNL replication pipeline" but doesn't explain:
- What paper is being replicated
- How to use the training pipeline
- What the output models should look like
- How to evaluate model quality
- How to use trained models for play

**Blocks:** Using the system for actual research, understanding design rationale.

**Solution:** Add Research.md explaining:
- Target paper and replicated approach
- Expected model format and interpretability
- Benchmark datasets
- Evaluation methodology

---

## Missing Critical Features

### 1. No Hand Showdown/Evaluation

**Problem:** Game engine cannot evaluate hands at showdown. After all betting is complete, there's no mechanism to determine winner.

**Files:** 
- `rust/crates/poker-engine/src/lib.rs` (no hand evaluation logic)
- `rust/crates/poker-core/src/lib.rs` (no hand ranking types)

**Blocks:** Playing complete hands, running historical hand replays, machine learning on real outcomes.

**Workaround:** Currently, the Showdown street is reached but hand evaluation is manually external.

**Fix Priority:** Critical for real gameplay. Low for snapshot-based research (current use case).

---

### 2. No Multi-Way Pot Support

**Problem:** Side pots are not calculated. With 3+ players and an all-in, the pot allocation is incorrect.

**Files:**
- `rust/crates/poker-engine/src/lib.rs` (no side pot tracking)

**Current Limitation:** System assumes max 2 players for decision snapshots; works for HUNL only.

**Impact:** Cannot scale to multiplayer games beyond 2 players.

**Fix Priority:** Medium for "multiplayer-capable engine" goal.

---

### 3. No Game Event Replay

**Problem:** `events` vector is populated (line 20, 84-89, 182-187) but never retrieved or persisted. No way to replay hand history.

**Files:**
- `rust/crates/poker-engine/src/lib.rs` (events collected but never exposed)
- `rust/crates/poker-py/src/lib.rs` (no method to get events)

**Current State:** Events are internal audit trail only.

**Use Case:** Debugging, machine learning labeling, hand history export.

**Fix:** Add `pub fn events(&self) -> Vec<ReplayEvent>` and expose via Python.

---

## Test Coverage Gaps

### 1. No Engine Integration Tests

**Problem:** Rust engine tests (lines 246-302) are unit tests of single operations. No end-to-end hand tests.

**Files:**
- `rust/crates/poker-engine/src/lib.rs` (tests don't cover full hand progression)

**Gap:** No tests for:
- Full hand from start to showdown
- Street advancement logic
- Action constraints across different streets
- Multi-player table progression

**Risk:** Bugs in hand progression logic can persist undetected.

**Fix:** Add integration tests for complete hand sequences.

---

### 2. No Python-Rust Round-Trip Tests

**Problem:** Web tests use mock data. No tests validating Rust snapshots stay consistent through Python FFI.

**Files:**
- `python/tests/test_features.py` (uses synthetic DecisionSnapshot, not Rust output)
- `python/tests/test_web.py` (no validation of snapshot field names)

**Gap:** If Rust struct fields change, Python code won't detect the break until runtime.

**Risk:** Field name drift, type mismatches, missing fields.

**Fix:** Add tests that:
1. Create Rust snapshot
2. Serialize to Python
3. Verify all expected fields present and types correct
4. Deserialize back to Rust
5. Compare round-trip equality

---

### 3. Insufficient Web API Error Cases

**Problem:** Web tests don't cover error paths:
- Invalid table ID (404)
- Illegal action application
- Out-of-range seat numbers
- Concurrent access race conditions
- Invalid JSON in request body

**Files:**
- `python/tests/test_web.py` (happy path only)

**Gap:** Error handling is untested; may not behave as expected.

**Fix:** Add test suite for error cases:
```python
def test_join_nonexistent_table_returns_404()
def test_invalid_seat_number_rejected()
def test_illegal_action_rejected()
def test_concurrent_joins_race_condition()
```

---

## Known Limitations & Design Decisions

### 1. Deterministic Deck Generation

**Decision:** Deck is shuffled via rotation of hand_id rather than true random.

**Rationale:** Enables deterministic testing and replayability.

**Downside:** Very limited deck variation, unsuitable for actual play.

**Use Case:** Research and testing only.

---

### 2. Hard-Coded Preflop Abstraction

**Decision:** `ActionAbstraction::paper_default()` is the only available action space.

**Rationale:** Matches specific research paper; reduces scope.

**Downside:** Cannot explore alternative action spaces; blocks research flexibility.

**Use Case:** Heads-up no-limit only; specific paper replication.

---

### 3. Single-Thread Python FastAPI Serving

**Decision:** Standard FastAPI with uvicorn, no async database calls.

**Rationale:** Simple to implement for research.

**Downside:** Not suitable for production with many concurrent players.

**Suitable For:** Local development, single-player research, demos.

---

## Recommended Priority Order for Fixes

### Phase 1: Critical (Blocks Functionality)
1. **Implement CartLearner** - ML pipeline cannot produce output
2. **Fix Call amount calculation** - Betting logic is broken beyond 2 players
3. **Add server-side action validation** - Prevent invalid game states

### Phase 2: High (Production Readiness)
4. **Implement session persistence** - Enable server restarts and scaling
5. **Add authentication** - Secure multiplayer play
6. **Document setup and API** - Enable onboarding

### Phase 3: Medium (Feature Completeness)
7. **Implement showdown evaluation** - Complete full hands
8. **Add multi-way pot support** - Support 3+ player tables
9. **Fix Rust-Python FFI fragility** - Reduce maintenance burden

### Phase 4: Nice-to-Have (Quality & Polish)
10. **Add comprehensive tests** - Improve reliability
11. **Implement alternative abstractions** - Research flexibility
12. **Add game event replay** - Hand history and debugging

---

*Concerns analysis: 2026-04-30*
