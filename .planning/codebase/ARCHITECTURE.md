# Architecture

**Analysis Date:** 2026-04-30

## Pattern Overview

**Overall:** Layered modular architecture with language specialization - high-performance Rust engine core with Python research/training wrapper and web interface.

**Key Characteristics:**
- Separation of concerns: core game types, API contracts, engine logic, algorithm implementations (CFR, abstractions, variants)
- Language specialization: Rust for computational performance, Python for research/training/web
- FFI bridge via PyO3 for Python-Rust interoperability
- Data serialization-friendly: snapshots and contracts for hand/decision export
- Pluggable design patterns: policies, abstractions, game variants

## Layers

**Core Domain Layer (poker-core):**
- Purpose: Define fundamental poker concepts and state types
- Location: `rust/crates/poker-core/src/lib.rs`
- Contains: Enums (Street, PlayerStatus, ActionChoice, BettingLimit), data classes (PlayerState, TableConfig)
- Depends on: None (zero dependencies)
- Used by: All other Rust crates depend on core types

**API Contract Layer (poker-api):**
- Purpose: Define request/response and snapshot interfaces for game state queries
- Location: `rust/crates/poker-api/src/lib.rs`
- Contains: ActionRequest (what a player must decide), HandSnapshot (public game state), DecisionSnapshot (decision context), ReplayEvent, PolicyProvider trait
- Depends on: poker-core
- Used by: poker-engine, poker-cfr, poker-py

**Engine Layer (poker-engine):**
- Purpose: Implement Texas Hold'em game simulation and state machine
- Location: `rust/crates/poker-engine/src/lib.rs` (359 lines)
- Contains: Table struct with game loop logic (join_seat, start_hand, apply_action, advance_street), deck generation, action validation
- Depends on: poker-abstractions, poker-api, poker-core
- Used by: poker-cli, poker-py, implicitly by CFR

**Abstractions Layer (poker-abstractions):**
- Purpose: Define action space abstractions for decision-making (dimensionality reduction)
- Location: `rust/crates/poker-abstractions/src/lib.rs`
- Contains: ActionAbstraction struct with street-by-street action sets (e.g., paper_default with fold/call/raise(200)/raise(500) preflop)
- Depends on: poker-core
- Used by: poker-engine, poker-cli, poker-py

**Algorithms Layer (poker-cfr, poker-variants):**
- poker-cfr: Implements Counterfactual Regret Minimization algorithm for solver
  - Location: `rust/crates/poker-cfr/src/lib.rs`
  - Contains: RegretTable (discounted regret accumulation), CFR step function
  - Depends on: poker-api, poker-core
- poker-variants: Game variant definitions and factories
  - Location: `rust/crates/poker-variants/src/lib.rs`
  - Contains: GameVariant trait, HeadsUpNoLimitTexasHoldem implementation
  - Depends on: poker-core

**Python Bindings Layer (poker-py):**
- Purpose: Expose Rust engine to Python via PyO3 FFI bridge
- Location: `rust/crates/poker-py/src/lib.rs` (200+ lines)
- Contains: BoundTable class with pyo3 method bindings, action name codec (parse_action/action_name), snapshot serialization to Python dicts
- Depends on: poker-abstractions, poker-api, poker-core, poker-engine, pyo3
- Used by: Python package via compiled cdylib

**Python Research Layer:**
- snapshots: Python data classes mirroring Rust DecisionSnapshot
  - Location: `python/src/interpretable_poker/snapshots.py`
  - Contains: Street enum, DecisionSnapshot dataclass
- rust_bridge: Python wrapper around poker-py bindings with error handling
  - Location: `python/src/interpretable_poker/rust_bridge.py`
  - Contains: BoundTable wrapper class, _to_snapshot converter, sample_hunl_snapshot helper
  - Depends on: poker_py (Rust FFI), snapshots
- features: Feature extraction for ML training
  - Location: `python/src/interpretable_poker/features.py`
  - Contains: FeatureVectorBuilder that converts DecisionSnapshot to 35-element feature vectors (card features + betting features)
- config: Experiment configuration
  - Location: `python/src/interpretable_poker/config.py`
  - Contains: LearnerKind enum, LearnerConfig, ExperimentConfig with default_hunl factory
- learners: ML model training contracts
  - Location: `python/src/interpretable_poker/learners.py`
  - Contains: TrainedPolicy dataclass, LearnerBackend protocol, CartLearner placeholder
- pipeline: Training orchestration
  - Location: `python/src/interpretable_poker/pipeline.py`
  - Contains: TrainingPipeline that groups snapshots by street, builds features, trains learner per street

**Web/API Layer:**
- Purpose: HTTP API and frontend for interactive play
- Location: `python/src/interpretable_poker/web/app.py` (551 lines)
- Contains: FastAPI application with table sessions, endpoints for create_table/join_seat/apply_action, embedded HTML frontend
- Depends on: rust_bridge, snapshots
- Exports: HTTP REST API

**CLI Entry Point (poker-cli):**
- Purpose: Command-line interface for testing engine
- Location: `rust/crates/poker-cli/src/main.rs`
- Contains: Simple example: create HUNL table, seat 2 players, start hand, print action request
- Depends on: poker-abstractions, poker-core, poker-engine

## Data Flow

**Hand Simulation Flow:**

1. Create table with config and abstraction (poker-core + poker-abstractions)
2. Players join seats (poker-engine.join_seat)
3. Hand starts - deck dealt, blinds posted (poker-engine.start_hand)
4. Action loop:
   - Engine computes current_request: ActionRequest with legal actions from abstraction
   - Policy or player chooses action
   - Engine applies action: updates pot, player commitment, street advancement
   - Cycle continues until hand ends
5. Export decision snapshot for training: DecisionSnapshot with hero view + label

**Feature Extraction Flow (Python):**

1. DecisionSnapshot from Rust engine (via poker-py bindings)
2. FeatureVectorBuilder.build():
   - Card features: encode hero+board cards as rank/suit values, rank gap, suited, paired, board_count → 31 values
   - Betting features: pot_size, to_call, hero_stack, villain_stack → 4 values
   - Total: 35-dimensional feature vector
3. FeatureVector with label (ActionChoice) → ML pipeline

**Training Pipeline Flow:**

1. Collect DecisionSnapshots from hands (via Rust engine)
2. Group by street
3. For each street:
   - Convert to FeatureVectors
   - Fit CartLearner (placeholder, returns TrainedPolicy metadata)
4. Return TrainingRun with policies dict keyed by street

**State Management:**

- Engine owns all game state (Table struct)
- State is read-only for query operations (public_state, export_decision_snapshot)
- State is mutated only by explicit action application (apply_action) - deterministic
- No global state; each Table instance is independent
- Python wraps Rust state; state remains in Rust (no copying after each action)

## Key Abstractions

**ActionAbstraction:**
- Purpose: Map continuous betting amounts to discrete action choices per street
- Examples: `ActionAbstraction::paper_default()` defines 4 actions preflop (fold, call, raise 200, raise 500), varying per street
- Pattern: Pluggable via Table constructor; enables dimensionality reduction for algorithms

**PolicyProvider (trait in poker-api):**
- Purpose: Any object that can choose an action given ActionRequest
- Pattern: Implemented by learned models, rule-based agents, humans
- Not yet instantiated; framework is in place

**TableConfig:**
- Purpose: Immutable game parameters (variant, seat count, blinds, betting limit, starting stack, abstraction reference)
- Pattern: Factory methods (hunl()) for preset games; can be customized before table creation
- Serialization-friendly for snapshots

**DecisionSnapshot:**
- Purpose: Serialize a single decision point for training
- Pattern: Hero-centric view (hero_cards visible, villain_stack visible but cards hidden)
- Immutable; created via export_decision_snapshot

## Entry Points

**Rust CLI:**
- Location: `rust/crates/poker-cli/src/main.rs`
- Triggers: `cargo run --bin poker-cli` or `./target/release/poker-cli`
- Responsibilities: Create HUNL table, seat players, start hand, print action info

**Python Web:**
- Location: `python/src/interpretable_poker/web/app.py`
- Triggers: `fastapi run app` or `uvicorn interpretable_poker.web.app:app`
- Responsibilities: HTTP API for table creation, seat joining, action application; serve HTML frontend on /

**Python Training:**
- Entry: TrainingPipeline.from_default_hunl() or direct instantiation
- Responsibilities: Feature extraction, learner fitting per street
- No CLI yet; used programmatically

## Error Handling

**Strategy:** Rust uses Result types with string errors; Python converts to exceptions

**Patterns:**

Rust engine:
- `EngineResult<T> = Result<T, &'static str>` - lightweight error handling
- Validators: seat bounds, duplicate seats, action amount bounds, minimum player count
- Example: `join_seat(0)` returns `Err("seat is outside configured table bounds")` or `Ok(())`

Python bridges:
- `BoundTable` wraps Rust errors via pyo3
- Example: `apply_action("invalid_action")` raises `PyValueError("action string is not recognized")`
- `_require_module()` raises `RuntimeError` if poker-py not in venv

Web API:
- FastAPI's built-in validation via Pydantic (BettingLimit enum, Field constraints)
- Example: `CreateTableRequest.seat_count` requires 2-9 via Field(ge=2, le=9)

## Cross-Cutting Concerns

**Logging:** Not implemented. Console output only in CLI.

**Validation:**
- Rust: Defensive checks in engine (seat bounds, action validity)
- Python: Pydantic for HTTP request validation; Rust error propagation via PyO3

**Abstraction Decoupling:**
- Table takes ActionAbstraction at construction; legal_actions derived from abstraction on every action request
- No hardcoded action sets; game logic is abstraction-agnostic

---

*Architecture analysis: 2026-04-30*
