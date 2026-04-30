# Codebase Structure

**Analysis Date:** 2026-04-30

## Directory Layout

```
Poker/
├── rust/                               # High-performance engine and bindings
│   ├── Cargo.toml                      # Workspace manifest (8 member crates)
│   ├── Cargo.lock                      # Dependency lock file
│   └── crates/
│       ├── poker-core/                 # Core domain types
│       │   ├── Cargo.toml              # No dependencies
│       │   └── src/lib.rs              # Enums: Street, PlayerStatus, ActionChoice, BettingLimit; Structs: PlayerState, TableConfig
│       ├── poker-api/                  # Game request/response contracts
│       │   ├── Cargo.toml              # Depends: poker-core
│       │   └── src/lib.rs              # ActionRequest, HandSnapshot, DecisionSnapshot, ReplayEvent, PolicyProvider trait
│       ├── poker-abstractions/         # Action space abstractions
│       │   ├── Cargo.toml              # Depends: poker-core
│       │   └── src/lib.rs              # ActionAbstraction with per-street action sets (paper_default example)
│       ├── poker-engine/               # Main game simulation engine
│       │   ├── Cargo.toml              # Depends: poker-abstractions, poker-api, poker-core
│       │   └── src/lib.rs              # Table struct (359 lines) with game loop; join_seat, start_hand, apply_action, public_state, export_decision_snapshot; 8 unit tests
│       ├── poker-variants/             # Game variant definitions
│       │   ├── Cargo.toml              # Depends: poker-core
│       │   └── src/lib.rs              # GameVariant trait; HeadsUpNoLimitTexasHoldem implementation
│       ├── poker-cfr/                  # Counterfactual Regret Minimization algorithm
│       │   ├── Cargo.toml              # Depends: poker-api, poker-core
│       │   └── src/lib.rs              # RegretTable for regret accumulation; discounted_cfr_step function
│       ├── poker-cli/                  # Command-line interface
│       │   ├── Cargo.toml              # Depends: poker-abstractions, poker-core, poker-engine
│       │   └── src/main.rs             # Simple example: create HUNL, seat 2, start, print request
│       └── poker-py/                   # Python bindings via PyO3
│           ├── Cargo.toml              # Depends: poker-abstractions, poker-api, poker-core, poker-engine, pyo3 0.22; crate-type: cdylib
│           └── src/lib.rs              # BoundTable pyclass with methods; codec functions (action_name, parse_action, street_name, limit_name); decision_snapshot_to_py serializer
│
├── python/                             # Research, training, and web components
│   ├── Cargo.toml                      # Not present - only rust/Cargo.toml
│   ├── pyproject.toml                  # Project metadata; requires Python 3.12+; setuptools backend
│   ├── src/interpretable_poker/        # Main package
│   │   ├── __init__.py                 # Empty docstring module
│   │   ├── snapshots.py                # Street enum (Enum); DecisionSnapshot dataclass
│   │   ├── rust_bridge.py              # BoundTable wrapper, _to_snapshot converter, sample_hunl_snapshot helper; lazy poker_py import
│   │   ├── config.py                   # LearnerKind enum (OCT, CART, XGBOOST, NEURAL_NET); LearnerConfig, ExperimentConfig with default_hunl factory
│   │   ├── features.py                 # FeatureVectorBuilder: build(snapshot) → FeatureVector; card_features (31 dims), betting_features (4 dims)
│   │   ├── learners.py                 # TrainedPolicy dataclass; LearnerBackend protocol; CartLearner placeholder
│   │   ├── pipeline.py                 # TrainingPipeline with fit(snapshots) → TrainingRun; groups snapshots by street, fits learner per street
│   │   └── web/
│   │       ├── __init__.py             # Empty
│   │       ├── app.py                  # FastAPI application (551 lines); CreateTableRequest, JoinSeatRequest, ApplyActionRequest Pydantic models; TABLES dict for session management; embedded HTML frontend; endpoints: GET /, POST /tables, POST /tables/{table_id}/seats, POST /tables/{table_id}/actions
│   │       └── static/                 # Static assets (if any)
│   ├── tests/
│   │   ├── test_config.py              # Tests for ExperimentConfig
│   │   ├── test_features.py            # Tests for FeatureVectorBuilder
│   │   └── test_web.py                 # Tests for FastAPI app
│   ├── interpretable_poker/            # Legacy symlink or build artifact directory (parallel to src/)
│   │   └── __pycache__/
│   └── .venv/                          # Virtual environment (not committed)
│
├── docs/                               # Documentation and archived specs
│   └── archive/
│       └── workstreams/
│           └── interpretable-poker/
│               └── core/
│                   └── specs/
│
├── .gitignore                          # Git ignore rules
├── README.md                           # Project overview: Rust + Python poker platform
└── .planning/
    └── codebase/                       # Architecture/structure analysis (this directory)
```

## Directory Purposes

**rust/:**
- Purpose: Single Cargo workspace housing core engine, abstractions, algorithms, CLI, and Python bindings
- Contains: 8 crates with shared dependencies; compiled to binaries and cdylib
- Key files: `Cargo.toml` (workspace definition), `Cargo.lock` (pinned versions)

**rust/crates/poker-core/:**
- Purpose: Zero-dependency domain types
- Contains: Enums (Street, PlayerStatus, ActionChoice, BettingLimit), data structs (PlayerState, TableConfig)
- Key files: `src/lib.rs` (70 lines)
- Rationale: Foundational types used by all other crates; no external dependencies ensures stability

**rust/crates/poker-api/:**
- Purpose: Request/response contracts and traits for API consumers
- Contains: ActionRequest (actor decision prompt), HandSnapshot (public game view), DecisionSnapshot (training sample), ReplayEvent, PolicyProvider trait
- Key files: `src/lib.rs` (50 lines)
- Rationale: Separates contract definitions from implementation; enables multiple engine implementations

**rust/crates/poker-abstractions/:**
- Purpose: Dimensionality reduction for action spaces
- Contains: ActionAbstraction struct mapping streets to action sets; paper_default preset
- Key files: `src/lib.rs` (54 lines)
- Rationale: Isolates abstraction logic; allows swapping abstractions at table creation

**rust/crates/poker-engine/:**
- Purpose: Game simulation and state machine
- Contains: Table struct with join_seat, start_hand, apply_action, advance_street, export_decision_snapshot; deck generation; event log
- Key files: `src/lib.rs` (359 lines with 8 unit tests)
- Rationale: Largest crate; all game logic concentrated here; well-tested

**rust/crates/poker-variants/:**
- Purpose: Game variant definitions
- Contains: GameVariant trait; HeadsUpNoLimitTexasHoldem struct
- Key files: `src/lib.rs` (30 lines)
- Rationale: Extensible for future games; trait-based design

**rust/crates/poker-cfr/:**
- Purpose: Solver algorithms (CFR)
- Contains: RegretTable for accumulating regrets; discounted_cfr_step function
- Key files: `src/lib.rs` (32 lines)
- Rationale: Separates algorithm from engine; can be iterated independently

**rust/crates/poker-cli/:**
- Purpose: Executable for testing engine from command line
- Contains: main.rs with HUNL table setup and hand progression
- Key files: `src/main.rs` (18 lines)
- Rationale: Quick smoke test without Python; useful for debugging

**rust/crates/poker-py/:**
- Purpose: Python bindings via PyO3
- Contains: BoundTable pyclass; action/street/limit codec functions; snapshot serialization to Python dicts
- Key files: `src/lib.rs` (200+ lines)
- Rationale: FFI boundary; single responsibility of translating Rust types to Python

**python/src/interpretable_poker/:**
- Purpose: Main research package
- Contains: Snapshots, Rust bridge, feature extraction, config, learners, training pipeline, web API
- Key files: `__init__.py`, snapshots.py, rust_bridge.py, features.py, config.py, learners.py, pipeline.py, web/app.py
- Rationale: Unified package for all Python logic

**python/src/interpretable_poker/snapshots.py:**
- Purpose: Python data types mirroring Rust snapshots
- Contains: Street enum, DecisionSnapshot dataclass
- Rationale: Type safety and IDE support; mirrors Rust layer

**python/src/interpretable_poker/rust_bridge.py:**
- Purpose: Wrapper around poker-py Rust bindings with error handling
- Contains: BoundTable class (hunl, no_limit, pot_limit factories); _to_snapshot converter; sample_hunl_snapshot
- Rationale: Insulates Python code from Rust FFI details; centralizes import error handling

**python/src/interpretable_poker/features.py:**
- Purpose: Feature extraction for ML training
- Contains: FeatureVector dataclass; FeatureVectorBuilder with build, _card_features, _betting_features
- Rationale: Decouples feature engineering from training logic

**python/src/interpretable_poker/config.py:**
- Purpose: Configuration objects for experiments
- Contains: LearnerKind enum, LearnerConfig, ExperimentConfig with default_hunl
- Rationale: Centralized configuration; factories for presets

**python/src/interpretable_poker/learners.py:**
- Purpose: ML model training contracts
- Contains: TrainedPolicy dataclass, LearnerBackend protocol, CartLearner placeholder
- Rationale: Protocol-based design enables swapping learners (sklearn, xgboost, neural net)

**python/src/interpretable_poker/pipeline.py:**
- Purpose: Training orchestration
- Contains: TrainingPipeline with fit method; groups snapshots by street, builds features, trains learner per street
- Rationale: Composition of feature builder + learner; orchestrates end-to-end training

**python/src/interpretable_poker/web/app.py:**
- Purpose: HTTP API and web frontend for interactive play
- Contains: FastAPI app, table session management, endpoints (POST /tables, POST /tables/{id}/seats, POST /tables/{id}/actions), embedded HTML/CSS/JS frontend
- Key files: app.py (551 lines)
- Rationale: Exposes engine to browser; single file for simplicity

**python/tests/:**
- Purpose: Test suite
- Contains: test_config.py, test_features.py, test_web.py
- Rationale: pytest integration; tests for config, features, web routes

**docs/:**
- Purpose: Design documentation and archived specifications
- Rationale: Historical record; not used by current code

## Key File Locations

**Entry Points:**
- Rust CLI: `rust/crates/poker-cli/src/main.rs` (creates HUNL, starts hand, prints action)
- Python Web: `python/src/interpretable_poker/web/app.py` (FastAPI app, main() at module level)
- Python Training: `python/src/interpretable_poker/pipeline.py::TrainingPipeline.fit()`

**Configuration:**
- Workspace: `rust/Cargo.toml` (8 member crates)
- Python project: `python/pyproject.toml` (requires Python 3.12)
- Python test config: embedded in pyproject.toml (pythonpath=["src"], testpaths=["tests"])

**Core Logic:**
- Game engine: `rust/crates/poker-engine/src/lib.rs` (359 lines)
- Game types: `rust/crates/poker-core/src/lib.rs` (70 lines)
- API contracts: `rust/crates/poker-api/src/lib.rs` (50 lines)
- Abstractions: `rust/crates/poker-abstractions/src/lib.rs` (54 lines)

**Testing:**
- Rust engine tests: embedded in `rust/crates/poker-engine/src/lib.rs` (8 tests)
- Python tests: `python/tests/` (3 test files)
- Test command: `pytest python/tests/` or `pytest` from project root

**FFI Bridge:**
- Rust to Python: `rust/crates/poker-py/src/lib.rs` (compiles to poker_py.so/pyd)
- Python wrapper: `python/src/interpretable_poker/rust_bridge.py` (BoundTable class)

## Naming Conventions

**Files:**
- Rust: `lib.rs` (library crates), `main.rs` (executable)
- Python: `lowercase_with_underscores.py` (modules); matches domain (features.py, learners.py, pipeline.py)

**Directories:**
- Rust: `kebab-case` (poker-core, poker-engine)
- Python: `lowercase_with_underscores` (interpretable_poker, web)

**Rust types:**
- Structs: PascalCase (Table, PlayerState, ActionRequest)
- Enums: PascalCase (Street, ActionChoice, PlayerStatus)
- Functions: snake_case (join_seat, start_hand)
- Type aliases: snake_case (EngineResult)

**Python types:**
- Classes: PascalCase (TrainingPipeline, FeatureVectorBuilder, CartLearner)
- Enums: PascalCase (Street, LearnerKind)
- Functions: snake_case (_to_snapshot, _card_features)
- Constants: UPPERCASE (TABLES dict, FRONTEND_HTML)
- Dataclasses: PascalCase (@dataclass slots=True pattern)

## Where to Add New Code

**New Game Variant:**
1. Define variant type in `rust/crates/poker-variants/src/lib.rs` (implement GameVariant trait)
2. Add factory method to `rust/crates/poker-core/src/lib.rs` (TableConfig::new_variant)
3. Export via poker-py if Python support needed

**New Feature Extractor:**
1. Add method to `FeatureVectorBuilder` in `python/src/interpretable_poker/features.py`
2. Update feature vector length calculation
3. Update tests in `python/tests/test_features.py`

**New Learner/Algorithm:**
1. Create new file in `python/src/interpretable_poker/` (e.g., `xgboost_learner.py`)
2. Implement LearnerBackend protocol
3. Update `pipeline.py` to instantiate new learner based on config

**Rust Algorithm (CFR Enhancement):**
1. Add implementation to `rust/crates/poker-cfr/src/lib.rs`
2. Keep API in `poker-api` if it affects contract
3. Update CLI to test if standalone utility needed

**Web Endpoint:**
1. Add route handler in `python/src/interpretable_poker/web/app.py`
2. Define Pydantic request/response models in same file
3. Add test in `python/tests/test_web.py`

**Python-Rust Bridge Enhancement:**
1. Add pyo3 method to `BoundTable` in `rust/crates/poker-py/src/lib.rs`
2. Add Python wrapper in `python/src/interpretable_poker/rust_bridge.py`
3. Update serialization helpers if returning new types

## Special Directories

**rust/target/:**
- Purpose: Build artifacts (binaries, libraries, compiled dependencies)
- Generated: Yes (by Cargo)
- Committed: No (.gitignore excludes)

**python/.venv/:**
- Purpose: Virtual environment with installed Python packages
- Generated: Yes (by venv or pyenv)
- Committed: No (.gitignore excludes)

**python/__pycache__/:**
- Purpose: Compiled Python bytecode cache
- Generated: Yes (by Python interpreter)
- Committed: No (.gitignore excludes)

**docs/archive/:**
- Purpose: Historical design documents and specifications
- Generated: No
- Committed: Yes (for reference)

---

*Structure analysis: 2026-04-30*
