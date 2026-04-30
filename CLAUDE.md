<!-- GSD:project-start source:PROJECT.md -->
## Project

**Poker: Generalized n-Player Agentic Training Suite**

A multi-user, multi-variant poker platform supporting real-time multiplayer games, AI agent training, and human learning. Combines a high-performance Rust poker engine with a modern web platform to enable live tables, tournaments, and agentic decision-making across various poker formats (Texas Hold'em, PLO, short-deck, etc).

**Core Value:** **Players (human and AI) can learn and compete in real-time multiplayer poker with transparent decision reasoning.**

This means:
- Live games where humans and AI agents play together
- Clear visibility into decision logic for learning
- Support for training agents through competitive play
- Platform generalized enough for research and casual play

### Constraints

- **Rebuild philosophy** — Use existing Rust engine concepts, rebuild systems/architecture for generalization
- **Web-first** — Prioritize browser-based play over mobile
- **Open learning** — Game logic transparent (show decisions, reasoning where possible)
- **Single codebase** — Avoid splitting into separate API/frontend repos initially
<!-- GSD:project-end -->

<!-- GSD:stack-start source:codebase/STACK.md -->
## Technology Stack

## Languages
- **Rust** (1.94.0) - Game engine, algorithm implementations, Python binding layer
- **Python** (3.12.10) - Research, feature extraction, web application, training
## Runtime
- **Compiler:** rustc 1.94.0 (2026-03-02)
- **Toolchain:** Cargo 1.94.0 (2026-01-15)
- **Edition:** 2021
- **MSRV:** Not specified in codebase (defaults to latest stable)
- **Interpreter:** Python 3.12.10
- **Requirement:** >= 3.12
- **Virtual Environment:** Present at `python/.venv/`
- **Rust:** Cargo (workspace manager at `rust/Cargo.toml`)
- **Python:** pip/setuptools (build backend: setuptools 68+)
- **Python Build Tool:** Maturin 1.12.6 (Rust/Python binding compiler)
## Build System
- **Structure:** Monorepo with 8 crates
- **Config:** `rust/Cargo.toml` (resolver: 2)
- **Crates:**
- **Project:** `interpretable-poker` 0.1.0
- **Config:** `python/pyproject.toml`
- **Build system:** setuptools >= 68
- **Build backend:** setuptools.build_meta
- **Python paths:** `["src"]` for imports
## Frameworks & Key Dependencies
- **PyO3** (0.22) - Python FFI and extension module bindings
- **FastAPI** (0.135.1) - Web application framework
- **Starlette** (0.52.1) - ASGI application framework (FastAPI dependency)
- **Pydantic** (2.12.5) - Data validation and settings
- **Uvicorn** (0.42.0) - ASGI server runtime
- **Pytest** (9.0.2) - Test runner
- **HTTPx** (0.28.1) - HTTP client for testing
- **Click** (8.3.1) - CLI utilities
- **Pygments** (2.19.2) - Syntax highlighting
- **scikit-optimize** (via OCT/CART/XGBoost references in config)
## Configuration Files
- Workspace manifest: `rust/Cargo.toml`
- Per-crate manifests: `rust/crates/*/Cargo.toml`
- Main config: `python/pyproject.toml`
- Repository root: `/Users/sujal/Desktop/Workspaces/Poker/`
- Documentation: `docs/archive/` (historical specs)
## Development Setup
- Rust toolchain (rustc 1.94+, cargo)
- Python 3.12+
- Build tools: setuptools >= 68, Maturin 1.12.6
## Platform Requirements
- macOS, Linux, or Windows (Rust/Python compatible)
- No container requirements detected
- **Python 3.12+** for application runtime
- **Rust standard library** for compiled bindings
- **ASGI server** (Uvicorn) for web deployment
<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->
## Conventions

## Naming Patterns
- Lowercase with underscores: `config.py`, `features.py`, `rust_bridge.py`
- Test files: `test_*.py` (e.g., `test_features.py`, `test_web.py`)
- Package directories: lowercase with underscores: `interpretable_poker`
- snake_case: `build()`, `_card_features()`, `_parse_card()`, `export_decision_snapshot()`
- Private methods/functions prefixed with single underscore: `_to_snapshot()`, `_get_table()`, `_require_module()`
- Type hints on all parameters and return types: `def build(self, snapshot: DecisionSnapshot) -> FeatureVector:`
- snake_case: `pot_size`, `hero_cards`, `board_cards`, `grouped`, `vectors`
- Constants in ALL_CAPS: `TABLES`, `FRONTEND_HTML`
- Descriptive names reflecting domain: `hero_stack`, `villain_stack`, `action_index`
- PascalCase: `FeatureVectorBuilder`, `ExperimentConfig`, `DecisionSnapshot`, `TrainingPipeline`
- Dataclass use indicated: `@dataclass(slots=True)` for data-holding classes
- Protocol classes for interfaces: `class LearnerBackend(Protocol):`
- lowercase with hyphens: `poker-core`, `poker-engine`, `poker-abstractions`
- Crate names: hyphenated (e.g., `poker-py` in `crates/poker-py/Cargo.toml`)
- snake_case: `join_seat()`, `start_hand()`, `public_state()`, `apply_action()`
- Constructor convention: `new()` (e.g., `Table::new()`, `Self::new()`)
- Factory methods: descriptive names like `hunl()`, `paper_default()`
- Private methods: no underscore prefix (Rust convention; privacy via crate visibility)
- PascalCase: `TableConfig`, `PlayerState`, `Street`, `ActionChoice`
- Enum variants: PascalCase: `Street::Preflop`, `PlayerStatus::Active`, `ActionChoice::Fold`
- Struct field names: snake_case: `seat_count`, `hole_cards`, `betting_limit`
- Used implicitly in array bounds and match patterns; no explicit ALL_CAPS naming observed
- Magic numbers avoided; use named constants in TableConfig defaults
## Code Style
- No explicit formatter configured (.prettierrc, black config absent)
- Observed style: 4-space indentation (Python default)
- Line length: reasonable limits observed, no excessive long lines
- Imports grouped: future imports first, then standard library, then local imports
- No explicit formatter configured (.rustfmt.toml absent)
- Default Rust formatter style assumed
- 4-space indentation
- Brace style: allman-like in Rust convention
- Python: No .eslintrc, .pylintrc, or similar configuration files detected
- Rust: No clippy configuration (clippy.toml absent)
- Type checking: Enforced via Python type hints in source code; Rust compiler enforces at compile time
- No pre-commit hooks or CI/CD validation currently configured
- Python: 4 spaces (standard)
- Rust: 4 spaces (standard)
- No tabs observed
- Blank lines: Used to separate logical sections (imports, class definitions, method groups)
## Import Organization
- Top-level crate imports: `use poker_abstractions::ActionAbstraction;`
- Relative imports within crate: `use poker_core::{ActionChoice, BettingLimit, ...};`
- Grouped by crate origin (external, then internal)
- Python: No alias config observed; standard package imports
- Rust: Workspace members imported via crate names (poker_core, poker_abstractions, etc.)
- FastAPI: Relative imports within app (e.g., `from interpretable_poker.web.app import app`)
## Error Handling
- Dataclass validation via Pydantic models: `class CreateTableRequest(BaseModel):`
- Field validation: `Field(ge=2, le=9)` for integer bounds
- Runtime errors via exceptions: `HTTPException(status_code=404, detail="...")`
- Optional error handling with exception checks:
- None coalescing for optional returns: `label = payload["label"] if payload["label"] is not None else "unlabeled"`
- Result types as primary error mechanism: `pub type EngineResult<T> = Result<T, &'static str>;`
- Error strings in static slices: `Err("seat is outside configured table bounds")`
- Error propagation via `map_err()`: `self.inner.join_seat(seat).map_err(|err| pyo3::exceptions::PyValueError::new_err(err))`
- Safe navigation with `Option`: `self.players.get(self.action_index).map(...)`
- Assertion via `expect()` in tests with descriptive messages
## Logging
- No logging imports observed (no logging module usage)
- Status messages in web app via return values and HTTP responses
- Error details returned in HTTPException details
- Debug derives used: `#[derive(Clone, Debug, ...)]` for printability
- No println! or logging observed in library code
- PyO3 error conversion for Python integration
## Comments & Documentation
- Used selectively, not pervasive
- Example: `class FeatureVectorBuilder: """Build deterministic, paper-inspired per-street feature vectors."""`
- Format: Single-line docstrings for classes; methods generally lack docstrings
- No type stub files (.pyi) observed
- No doc comments (///) observed in library code
- Code self-documenting via descriptive names and clear structure
- Example: Struct names like `PlayerStatus`, `ActionChoice` are self-explanatory
- Python: Minimal; logic is generally self-documenting via naming
- Rust: No inline comments observed; code intent conveyed through naming and structure
- Python: Full type hints on functions and parameters
- Rust: Type system enforces at compile time
## Function Design
- Python functions: Generally 5-30 lines; complex logic (like `_card_features`) up to 20 lines with clear purpose
- Rust methods: Similar range; `deck()` helper 18 lines, `apply_action()` 25 lines
- Use of `self` for instance methods
- Dataclass/object parameters passed as whole objects: `def build(self, snapshot: DecisionSnapshot)`
- Optional parameters with type unions: `amount: int | None = None`
- `&mut self` for state-mutating methods: `pub fn join_seat(&mut self, seat: usize)`
- `&self` for read-only methods: `pub fn current_request(&self) -> Option<ActionRequest>`
- Error results wrapped: `pub fn join_seat(&mut self, seat: usize) -> EngineResult<()>`
- Explicit return types: `-> FeatureVector`, `-> dict`, `-> None`
- Dataclass returns for compound data: `return TrainedPolicy(...)`
- Dict returns for flexible payloads: `return {"table_id": ..., "state": ...}`
- Optional returns for absent data: `-> list[float]`
- Result-wrapped returns for fallible operations: `EngineResult<()>` (Result type alias)
- Option for nullable returns: `fn current_request(&self) -> Option<ActionRequest>`
- Direct struct returns for data: `pub fn public_state(&self) -> HandSnapshot`
## Module Design
- No __all__ lists observed; all public functions/classes exported
- Package init files minimal or empty: `src/interpretable_poker/__init__.py` contains only docstring
- Modules are importable by name: `from interpretable_poker.features import FeatureVectorBuilder`
- pub visibility for public API: `pub struct Table`, `pub fn new()`
- Private implementation details via privacy (no pub prefix)
- Type aliases for ergonomics: `pub type EngineResult<T> = Result<T, &'static str>;`
- Not used; imports are direct from specific modules
- Example: `from interpretable_poker.config import ExperimentConfig` (not re-exported from __init__)
- Not observed; each crate exposes its public API via its lib.rs
- Dependencies explicitly imported: `use poker_abstractions::ActionAbstraction;`
- `config.py`: Configuration dataclasses (LearnerConfig, ExperimentConfig)
- `features.py`: Feature engineering (FeatureVectorBuilder, FeatureVector)
- `learners.py`: ML backend contracts and implementations (CartLearner, TrainedPolicy)
- `snapshots.py`: Game state data models (DecisionSnapshot, Street)
- `web/app.py`: FastAPI application and routing
- `rust_bridge.py`: Python bindings to Rust poker engine
- `poker-core`: Fundamental enums (Street, ActionChoice, PlayerStatus)
- `poker-engine`: Main game table logic
- `poker-abstractions`: Action abstraction definitions
- `poker-py`: Python FFI bindings (PyO3)
- `poker-api`: API data structures (DecisionSnapshot, ActionRequest)
## Type Safety
- Full type hints: Required on function signatures
- Modern union syntax: `int | None` instead of `Optional[int]`
- Dataclass types: Explicit field types with slots optimization: `@dataclass(slots=True)`
- No type checking tool configured (mypy, pyright absent), but code is annotated for future tooling
- Runtime validation via Pydantic: `class CreateTableRequest(BaseModel):` with Field constraints
- Compile-time type safety enforced by compiler
- Result types for error paths: `Result<T, &'static str>`
- Option types for nullable values: `Option<ActionRequest>`
- Ownership and borrowing prevent data races at compile time
- Enums for sum types: `Street`, `ActionChoice`, `PlayerStatus`
## Style Violations & Consistency
- Consistent use of type hints across Python codebase
- Consistent naming conventions (snake_case functions, PascalCase classes)
- No observed style conflicts or violations
- Type annotations complete but not validated by CI
- No formatter configured (Black, Ruff, or similar for Python)
- No linter configured (Pylint, Flake8 for Python; Clippy rules explicit for Rust)
- No type checker configured (mypy, pyright)
- No pre-commit hooks to enforce conventions
- No CI/CD to validate style on commits
## Special Patterns
- `slots=True`: Memory efficiency
- Automatic `__init__`, `__repr__`, `__eq__`
- Type annotations built-in
- Immutable defaults via field assignments
- Pre-configured game variants
- Complex initialization logic encapsulated
- Structural typing (duck typing with type hints)
- Backend abstraction without inheritance
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->
## Architecture

## Pattern Overview
- Separation of concerns: core game types, API contracts, engine logic, algorithm implementations (CFR, abstractions, variants)
- Language specialization: Rust for computational performance, Python for research/training/web
- FFI bridge via PyO3 for Python-Rust interoperability
- Data serialization-friendly: snapshots and contracts for hand/decision export
- Pluggable design patterns: policies, abstractions, game variants
## Layers
- Purpose: Define fundamental poker concepts and state types
- Location: `rust/crates/poker-core/src/lib.rs`
- Contains: Enums (Street, PlayerStatus, ActionChoice, BettingLimit), data classes (PlayerState, TableConfig)
- Depends on: None (zero dependencies)
- Used by: All other Rust crates depend on core types
- Purpose: Define request/response and snapshot interfaces for game state queries
- Location: `rust/crates/poker-api/src/lib.rs`
- Contains: ActionRequest (what a player must decide), HandSnapshot (public game state), DecisionSnapshot (decision context), ReplayEvent, PolicyProvider trait
- Depends on: poker-core
- Used by: poker-engine, poker-cfr, poker-py
- Purpose: Implement Texas Hold'em game simulation and state machine
- Location: `rust/crates/poker-engine/src/lib.rs` (359 lines)
- Contains: Table struct with game loop logic (join_seat, start_hand, apply_action, advance_street), deck generation, action validation
- Depends on: poker-abstractions, poker-api, poker-core
- Used by: poker-cli, poker-py, implicitly by CFR
- Purpose: Define action space abstractions for decision-making (dimensionality reduction)
- Location: `rust/crates/poker-abstractions/src/lib.rs`
- Contains: ActionAbstraction struct with street-by-street action sets (e.g., paper_default with fold/call/raise(200)/raise(500) preflop)
- Depends on: poker-core
- Used by: poker-engine, poker-cli, poker-py
- poker-cfr: Implements Counterfactual Regret Minimization algorithm for solver
- poker-variants: Game variant definitions and factories
- Purpose: Expose Rust engine to Python via PyO3 FFI bridge
- Location: `rust/crates/poker-py/src/lib.rs` (200+ lines)
- Contains: BoundTable class with pyo3 method bindings, action name codec (parse_action/action_name), snapshot serialization to Python dicts
- Depends on: poker-abstractions, poker-api, poker-core, poker-engine, pyo3
- Used by: Python package via compiled cdylib
- snapshots: Python data classes mirroring Rust DecisionSnapshot
- rust_bridge: Python wrapper around poker-py bindings with error handling
- features: Feature extraction for ML training
- config: Experiment configuration
- learners: ML model training contracts
- pipeline: Training orchestration
- Purpose: HTTP API and frontend for interactive play
- Location: `python/src/interpretable_poker/web/app.py` (551 lines)
- Contains: FastAPI application with table sessions, endpoints for create_table/join_seat/apply_action, embedded HTML frontend
- Depends on: rust_bridge, snapshots
- Exports: HTTP REST API
- Purpose: Command-line interface for testing engine
- Location: `rust/crates/poker-cli/src/main.rs`
- Contains: Simple example: create HUNL table, seat 2 players, start hand, print action request
- Depends on: poker-abstractions, poker-core, poker-engine
## Data Flow
- Engine owns all game state (Table struct)
- State is read-only for query operations (public_state, export_decision_snapshot)
- State is mutated only by explicit action application (apply_action) - deterministic
- No global state; each Table instance is independent
- Python wraps Rust state; state remains in Rust (no copying after each action)
## Key Abstractions
- Purpose: Map continuous betting amounts to discrete action choices per street
- Examples: `ActionAbstraction::paper_default()` defines 4 actions preflop (fold, call, raise 200, raise 500), varying per street
- Pattern: Pluggable via Table constructor; enables dimensionality reduction for algorithms
- Purpose: Any object that can choose an action given ActionRequest
- Pattern: Implemented by learned models, rule-based agents, humans
- Not yet instantiated; framework is in place
- Purpose: Immutable game parameters (variant, seat count, blinds, betting limit, starting stack, abstraction reference)
- Pattern: Factory methods (hunl()) for preset games; can be customized before table creation
- Serialization-friendly for snapshots
- Purpose: Serialize a single decision point for training
- Pattern: Hero-centric view (hero_cards visible, villain_stack visible but cards hidden)
- Immutable; created via export_decision_snapshot
## Entry Points
- Location: `rust/crates/poker-cli/src/main.rs`
- Triggers: `cargo run --bin poker-cli` or `./target/release/poker-cli`
- Responsibilities: Create HUNL table, seat players, start hand, print action info
- Location: `python/src/interpretable_poker/web/app.py`
- Triggers: `fastapi run app` or `uvicorn interpretable_poker.web.app:app`
- Responsibilities: HTTP API for table creation, seat joining, action application; serve HTML frontend on /
- Entry: TrainingPipeline.from_default_hunl() or direct instantiation
- Responsibilities: Feature extraction, learner fitting per street
- No CLI yet; used programmatically
## Error Handling
- `EngineResult<T> = Result<T, &'static str>` - lightweight error handling
- Validators: seat bounds, duplicate seats, action amount bounds, minimum player count
- Example: `join_seat(0)` returns `Err("seat is outside configured table bounds")` or `Ok(())`
- `BoundTable` wraps Rust errors via pyo3
- Example: `apply_action("invalid_action")` raises `PyValueError("action string is not recognized")`
- `_require_module()` raises `RuntimeError` if poker-py not in venv
- FastAPI's built-in validation via Pydantic (BettingLimit enum, Field constraints)
- Example: `CreateTableRequest.seat_count` requires 2-9 via Field(ge=2, le=9)
## Cross-Cutting Concerns
- Rust: Defensive checks in engine (seat bounds, action validity)
- Python: Pydantic for HTTP request validation; Rust error propagation via PyO3
- Table takes ActionAbstraction at construction; legal_actions derived from abstraction on every action request
- No hardcoded action sets; game logic is abstraction-agnostic
<!-- GSD:architecture-end -->

<!-- GSD:workflow-start source:GSD defaults -->
## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:
- `/gsd:quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd:debug` for investigation and bug fixing
- `/gsd:execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->



<!-- GSD:profile-start -->
## Developer Profile

> Profile not yet configured. Run `/gsd:profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
