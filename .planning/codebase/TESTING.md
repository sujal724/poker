# Testing Patterns

**Analysis Date:** 2026-04-30

## Test Framework

**Python:**
- Runner: pytest
- Config: `python/pyproject.toml`
- Test path configuration: `pythonpath = ["src"]`, `testpaths = ["tests"]`

**Rust:**
- Native: Rust's built-in test framework using `#[cfg(test)]` and `#[test]` attributes
- Tests run with `cargo test`
- No external test runner (e.g., no Criterion or similar)

**Run Commands:**

Python:
```bash
pytest                 # Run all tests
pytest -v              # Verbose output
pytest --cov           # Coverage report
pytest tests/          # Run tests from tests directory
```

Rust:
```bash
cargo test             # Run all tests in workspace
cargo test --lib       # Run library tests only
cargo test --release   # Run tests in release mode
```

## Test File Organization

**Python:**
- Location: `python/tests/` (separate from source code)
- Naming: `test_*.py` (e.g., `test_features.py`, `test_config.py`, `test_web.py`)
- Colocated with implementation, referenced via import paths
- Test files import from `src/interpretable_poker/` modules

**Rust:**
- Location: Inline within library files (same as implementation)
- Naming: Module-level `mod tests { #[test] fn ... }` blocks
- Contained in `#[cfg(test)]` conditional compilation blocks
- Example: `poker-engine/src/lib.rs` (lines 240-359) contains test module

## Test Structure

**Python Test Pattern:**

```python
def test_feature_builder_combines_card_and_betting_features() -> None:
    # Setup
    snapshot = DecisionSnapshot(...)
    
    # Exercise
    vector = FeatureVectorBuilder().build(snapshot)
    
    # Assert
    assert len(vector.values) == 35
    assert vector.label == "call"
```

Key characteristics:
- Functions prefixed with `test_`
- Return type annotation: `-> None`
- Type hints on parameters (e.g., `snapshot: DecisionSnapshot`)
- Pure assertion-based validation using `assert`
- Descriptive test names that document behavior
- No test decorators or fixtures currently in use

**Rust Test Pattern:**

```rust
#[test]
fn start_hand_requires_two_players() {
    let mut table = Table::new(TableConfig::hunl(), ActionAbstraction::paper_default());
    let error = table.start_hand().expect_err("hand start should fail");
    assert_eq!(error, "at least two players are required to start a hand");
}
```

Key characteristics:
- `#[test]` macro decoration
- Inline within `#[cfg(test)]` modules
- Setup phase creates test objects (Table, Config, etc.)
- Use of `expect_err()` for error testing
- `assert_eq!` for comparison assertions
- Descriptive test names with snake_case
- Comments in assertions clarify intent

## Mocking & Test Helpers

**Python:**

- No mocking framework currently in use (no unittest.mock, pytest-mock)
- Uses real object construction for test setup
- Example: `DecisionSnapshot` created directly with test data
- Rust bindings wrapped in `BoundTable` for Python integration tests

**Rust:**

- No mocking framework in use
- Tests use real instances of structs
- Configuration objects (TableConfig, ActionAbstraction) created directly
- Error cases tested using `Result` type's `expect_err()` method

## Test Coverage

**Python:**

Test files:
- `python/tests/test_features.py` (86 lines) - Feature vector builder
- `python/tests/test_config.py` (22 lines) - Configuration objects
- `python/tests/test_web.py` (102 lines) - FastAPI endpoints and integration

Test organization:
- Feature tests: Builder with snapshot input
- Config tests: Default configuration construction
- Web tests: Full integration via FastAPI TestClient (HTTP simulation)

**Rust:**

Test coverage in:
- `poker-engine/src/lib.rs` (lines 240-359, 11 test functions):
  - `start_hand_requires_two_players()` - Error validation
  - `join_seat_rejects_out_of_range_and_duplicate_seats()` - Boundary validation
  - `action_application_updates_pot_and_public_snapshot()` - State mutation
  - `export_decision_snapshot_reflects_current_actor_view()` - Data export
  - `pot_limit_request_caps_max_raise_to_pot_plus_call()` - Betting rules
  - `start_hand_deals_unique_hole_cards_to_each_player()` - Card distribution
  - `preflop_round_advances_to_flop_after_all_players_act()` - Round progression
  - `consecutive_hands_do_not_reuse_the_same_hole_cards()` - State reset

No coverage measurements currently enforced.

## Test Types

**Unit Tests (Python):**

- `test_features.py`: FeatureVectorBuilder functionality
- `test_config.py`: ExperimentConfig construction and defaults
- Focus: Individual class/method behavior in isolation

Example:
```python
def test_feature_builder_combines_card_and_betting_features() -> None:
    snapshot = DecisionSnapshot(...)
    vector = FeatureVectorBuilder().build(snapshot)
    assert len(vector.values) == 35
```

**Unit Tests (Rust):**

- Located in poker-engine: Table state mutations, action validation
- Focus: Core game logic without external dependencies

Example:
```rust
#[test]
fn action_application_updates_pot_and_public_snapshot() {
    let mut table = Table::new(...);
    table.join_seat(0).expect("...");
    table.join_seat(1).expect("...");
    table.start_hand().expect("...");
    table.apply_action(ActionChoice::Call);
    assert_eq!(snapshot.hand_id, 1);
}
```

**Integration Tests (Python):**

- `test_web.py`: End-to-end API testing via FastAPI TestClient
- Tests full request/response cycle through FastAPI app
- Verifies Rust bindings work correctly with Python
- Covers table creation, player joining, action application, hand progression

Examples:
```python
def test_can_create_join_and_start_a_multiplayer_table() -> None:
    client = TestClient(app)
    create_response = client.post("/api/tables", json={"seat_count": 4})
    table_id = create_response.json()["table_id"]
    # ... continues with join and start operations
```

**E2E Tests:**
- Not formally structured but `test_web.py` functions as end-to-end verification
- Tests full game flow: table creation → seat joining → hand start → action application

## Common Patterns

**Result Handling (Rust):**

```rust
let error = table.start_hand().expect_err("hand start should fail");
assert_eq!(error, "at least two players are required to start a hand");

// Or success case:
table.join_seat(0).expect("seat 0 should be free");
```

Pattern: Use `expect_err()` for testing error cases with Result types, check error message content.

**Setup Pattern (Rust):**

```rust
let mut table = Table::new(TableConfig::hunl(), ActionAbstraction::paper_default());
table.join_seat(0).expect("seat 0 should be free");
table.join_seat(1).expect("seat 1 should be free");
table.start_hand().expect("two players should be enough");
```

Arrange-Act-Assert within each test function; no setup/teardown methods.

**API Testing (Python):**

```python
client = TestClient(app)
response = client.post("/api/tables", json={"seat_count": 4})
table_id = response.json()["table_id"]
assert response.status_code == 200
```

Uses FastAPI's TestClient for HTTP simulation without server startup.

**Data Construction (Python):**

```python
snapshot = DecisionSnapshot(
    street=Street.PREFLOP,
    pot_size=150,
    to_call=50,
    hero_stack=19_900,
    villain_stack=19_950,
    hero_cards=["As", "Kd"],
    board_cards=[],
    actions_this_street=["small_blind", "big_blind"],
    legal_actions=["fold", "call", "raise_half_pot"],
    label="call",
)
```

Dataclass initialization with keyword arguments; uses realistic game values and card notation (e.g., "As", "Kd").

## CI/CD Test Execution

**Current State:**

- No CI/CD pipeline currently configured
- No GitHub Actions workflows (no `.github/workflows/` directory)
- Tests must be run manually locally

**To Run Tests Locally:**

Python:
```bash
cd python
pytest
```

Rust:
```bash
cd rust
cargo test
```

## Test Coverage Gaps

- **Rust**: Limited error path coverage in some crates (e.g., poker-api, poker-abstractions have no tests)
- **Python**: No tests for `learners.py` (CartLearner), `snapshots.py` (data models)
- **Integration**: Limited cross-language testing (Rust→Python bridge is tested via test_web.py but not exhaustively)
- **Web**: No tests for HTML rendering details or JavaScript behavior
- **Coverage reporting**: Not enforced; no minimum coverage threshold

---

*Testing analysis: 2026-04-30*
