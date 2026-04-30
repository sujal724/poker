# Coding Conventions

**Analysis Date:** 2026-04-30

## Naming Patterns

**Python Files:**
- Lowercase with underscores: `config.py`, `features.py`, `rust_bridge.py`
- Test files: `test_*.py` (e.g., `test_features.py`, `test_web.py`)
- Package directories: lowercase with underscores: `interpretable_poker`

**Python Functions:**
- snake_case: `build()`, `_card_features()`, `_parse_card()`, `export_decision_snapshot()`
- Private methods/functions prefixed with single underscore: `_to_snapshot()`, `_get_table()`, `_require_module()`
- Type hints on all parameters and return types: `def build(self, snapshot: DecisionSnapshot) -> FeatureVector:`

**Python Variables:**
- snake_case: `pot_size`, `hero_cards`, `board_cards`, `grouped`, `vectors`
- Constants in ALL_CAPS: `TABLES`, `FRONTEND_HTML`
- Descriptive names reflecting domain: `hero_stack`, `villain_stack`, `action_index`

**Python Classes:**
- PascalCase: `FeatureVectorBuilder`, `ExperimentConfig`, `DecisionSnapshot`, `TrainingPipeline`
- Dataclass use indicated: `@dataclass(slots=True)` for data-holding classes
- Protocol classes for interfaces: `class LearnerBackend(Protocol):`

**Rust Files:**
- lowercase with hyphens: `poker-core`, `poker-engine`, `poker-abstractions`
- Crate names: hyphenated (e.g., `poker-py` in `crates/poker-py/Cargo.toml`)

**Rust Functions/Methods:**
- snake_case: `join_seat()`, `start_hand()`, `public_state()`, `apply_action()`
- Constructor convention: `new()` (e.g., `Table::new()`, `Self::new()`)
- Factory methods: descriptive names like `hunl()`, `paper_default()`
- Private methods: no underscore prefix (Rust convention; privacy via crate visibility)

**Rust Structs/Enums:**
- PascalCase: `TableConfig`, `PlayerState`, `Street`, `ActionChoice`
- Enum variants: PascalCase: `Street::Preflop`, `PlayerStatus::Active`, `ActionChoice::Fold`
- Struct field names: snake_case: `seat_count`, `hole_cards`, `betting_limit`

**Rust Constants/Statics:**
- Used implicitly in array bounds and match patterns; no explicit ALL_CAPS naming observed
- Magic numbers avoided; use named constants in TableConfig defaults

## Code Style

**Formatting:**

Python:
- No explicit formatter configured (.prettierrc, black config absent)
- Observed style: 4-space indentation (Python default)
- Line length: reasonable limits observed, no excessive long lines
- Imports grouped: future imports first, then standard library, then local imports
  ```python
  from __future__ import annotations
  from dataclasses import dataclass
  from interpretable_poker.snapshots import Street
  ```

Rust:
- No explicit formatter configured (.rustfmt.toml absent)
- Default Rust formatter style assumed
- 4-space indentation
- Brace style: allman-like in Rust convention

**Linting:**

- Python: No .eslintrc, .pylintrc, or similar configuration files detected
- Rust: No clippy configuration (clippy.toml absent)
- Type checking: Enforced via Python type hints in source code; Rust compiler enforces at compile time
- No pre-commit hooks or CI/CD validation currently configured

**Indentation & Whitespace:**

- Python: 4 spaces (standard)
- Rust: 4 spaces (standard)
- No tabs observed
- Blank lines: Used to separate logical sections (imports, class definitions, method groups)

## Import Organization

**Python Import Order:**

1. Future imports: `from __future__ import annotations`
2. Standard library: `from dataclasses import dataclass`, `from enum import Enum`, `from typing import Protocol`
3. Third-party: `from fastapi import FastAPI`, `from pydantic import BaseModel`
4. Local application: `from interpretable_poker.config import ...`, `from interpretable_poker.snapshots import ...`

Example from `config.py`:
```python
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from interpretable_poker.snapshots import Street
```

**Rust Module Organization:**

- Top-level crate imports: `use poker_abstractions::ActionAbstraction;`
- Relative imports within crate: `use poker_core::{ActionChoice, BettingLimit, ...};`
- Grouped by crate origin (external, then internal)

Example from `poker-py/src/lib.rs`:
```rust
use poker_abstractions::ActionAbstraction;
use poker_api::{ActionRequest, DecisionSnapshot, HandSnapshot, ReplayEvent};
use poker_core::{ActionChoice, BettingLimit, PlayerState, PlayerStatus, Street, TableConfig};
use poker_engine::Table;
use pyo3::prelude::*;
```

**Path Aliases:**

- Python: No alias config observed; standard package imports
- Rust: Workspace members imported via crate names (poker_core, poker_abstractions, etc.)
- FastAPI: Relative imports within app (e.g., `from interpretable_poker.web.app import app`)

## Error Handling

**Python:**

- Dataclass validation via Pydantic models: `class CreateTableRequest(BaseModel):`
- Field validation: `Field(ge=2, le=9)` for integer bounds
- Runtime errors via exceptions: `HTTPException(status_code=404, detail="...")`
- Optional error handling with exception checks:
  ```python
  try:
      import poker_py
  except ImportError as exc:
      poker_py = None
      _IMPORT_ERROR = exc
  ```
- None coalescing for optional returns: `label = payload["label"] if payload["label"] is not None else "unlabeled"`

**Rust:**

- Result types as primary error mechanism: `pub type EngineResult<T> = Result<T, &'static str>;`
- Error strings in static slices: `Err("seat is outside configured table bounds")`
- Error propagation via `map_err()`: `self.inner.join_seat(seat).map_err(|err| pyo3::exceptions::PyValueError::new_err(err))`
- Safe navigation with `Option`: `self.players.get(self.action_index).map(...)`
- Assertion via `expect()` in tests with descriptive messages

## Logging

**Framework:** console/print-based (no structured logging library detected)

**Python:**
- No logging imports observed (no logging module usage)
- Status messages in web app via return values and HTTP responses
- Error details returned in HTTPException details

**Rust:**
- Debug derives used: `#[derive(Clone, Debug, ...)]` for printability
- No println! or logging observed in library code
- PyO3 error conversion for Python integration

## Comments & Documentation

**Python Docstrings:**

- Used selectively, not pervasive
- Example: `class FeatureVectorBuilder: """Build deterministic, paper-inspired per-street feature vectors."""`
- Format: Single-line docstrings for classes; methods generally lack docstrings
- No type stub files (.pyi) observed

**Rust Documentation:**

- No doc comments (///) observed in library code
- Code self-documenting via descriptive names and clear structure
- Example: Struct names like `PlayerStatus`, `ActionChoice` are self-explanatory

**Inline Comments:**

- Python: Minimal; logic is generally self-documenting via naming
- Rust: No inline comments observed; code intent conveyed through naming and structure

**Type Information:**

- Python: Full type hints on functions and parameters
  - `def build(self, snapshot: DecisionSnapshot) -> FeatureVector:`
  - `def _parse_card(self, card: str) -> tuple[float, float]:`
  - Modern syntax: `list[float]`, `dict[str, str]`, `Street | None`

- Rust: Type system enforces at compile time
  - Explicit types on struct fields: `pub seat: usize`, `pub stack: u32`
  - Generic Result types: `EngineResult<T>`

## Function Design

**Size:**
- Python functions: Generally 5-30 lines; complex logic (like `_card_features`) up to 20 lines with clear purpose
- Rust methods: Similar range; `deck()` helper 18 lines, `apply_action()` 25 lines

**Parameters:**

Python pattern:
- Use of `self` for instance methods
- Dataclass/object parameters passed as whole objects: `def build(self, snapshot: DecisionSnapshot)`
- Optional parameters with type unions: `amount: int | None = None`

Rust pattern:
- `&mut self` for state-mutating methods: `pub fn join_seat(&mut self, seat: usize)`
- `&self` for read-only methods: `pub fn current_request(&self) -> Option<ActionRequest>`
- Error results wrapped: `pub fn join_seat(&mut self, seat: usize) -> EngineResult<()>`

**Return Values:**

Python:
- Explicit return types: `-> FeatureVector`, `-> dict`, `-> None`
- Dataclass returns for compound data: `return TrainedPolicy(...)`
- Dict returns for flexible payloads: `return {"table_id": ..., "state": ...}`
- Optional returns for absent data: `-> list[float]`

Rust:
- Result-wrapped returns for fallible operations: `EngineResult<()>` (Result type alias)
- Option for nullable returns: `fn current_request(&self) -> Option<ActionRequest>`
- Direct struct returns for data: `pub fn public_state(&self) -> HandSnapshot`

## Module Design

**Exports:**

Python:
- No __all__ lists observed; all public functions/classes exported
- Package init files minimal or empty: `src/interpretable_poker/__init__.py` contains only docstring
- Modules are importable by name: `from interpretable_poker.features import FeatureVectorBuilder`

Rust:
- pub visibility for public API: `pub struct Table`, `pub fn new()`
- Private implementation details via privacy (no pub prefix)
- Type aliases for ergonomics: `pub type EngineResult<T> = Result<T, &'static str>;`

**Barrel Files:**

Python:
- Not used; imports are direct from specific modules
- Example: `from interpretable_poker.config import ExperimentConfig` (not re-exported from __init__)

Rust:
- Not observed; each crate exposes its public API via its lib.rs
- Dependencies explicitly imported: `use poker_abstractions::ActionAbstraction;`

**Cohesion:**

Python modules:
- `config.py`: Configuration dataclasses (LearnerConfig, ExperimentConfig)
- `features.py`: Feature engineering (FeatureVectorBuilder, FeatureVector)
- `learners.py`: ML backend contracts and implementations (CartLearner, TrainedPolicy)
- `snapshots.py`: Game state data models (DecisionSnapshot, Street)
- `web/app.py`: FastAPI application and routing
- `rust_bridge.py`: Python bindings to Rust poker engine

Rust crates:
- `poker-core`: Fundamental enums (Street, ActionChoice, PlayerStatus)
- `poker-engine`: Main game table logic
- `poker-abstractions`: Action abstraction definitions
- `poker-py`: Python FFI bindings (PyO3)
- `poker-api`: API data structures (DecisionSnapshot, ActionRequest)

## Type Safety

**Python:**

- Full type hints: Required on function signatures
- Modern union syntax: `int | None` instead of `Optional[int]`
- Dataclass types: Explicit field types with slots optimization: `@dataclass(slots=True)`
- No type checking tool configured (mypy, pyright absent), but code is annotated for future tooling
- Runtime validation via Pydantic: `class CreateTableRequest(BaseModel):` with Field constraints

**Rust:**

- Compile-time type safety enforced by compiler
- Result types for error paths: `Result<T, &'static str>`
- Option types for nullable values: `Option<ActionRequest>`
- Ownership and borrowing prevent data races at compile time
- Enums for sum types: `Street`, `ActionChoice`, `PlayerStatus`

## Style Violations & Consistency

**Observed:**
- Consistent use of type hints across Python codebase
- Consistent naming conventions (snake_case functions, PascalCase classes)
- No observed style conflicts or violations
- Type annotations complete but not validated by CI

**Gaps:**
- No formatter configured (Black, Ruff, or similar for Python)
- No linter configured (Pylint, Flake8 for Python; Clippy rules explicit for Rust)
- No type checker configured (mypy, pyright)
- No pre-commit hooks to enforce conventions
- No CI/CD to validate style on commits

## Special Patterns

**Dataclass Usage (Python):**

Pattern observed throughout:
```python
@dataclass(slots=True)
class ExperimentConfig:
    variant: str
    seat_count: int
    abstraction: str
    learner: LearnerConfig
```

Benefits used:
- `slots=True`: Memory efficiency
- Automatic `__init__`, `__repr__`, `__eq__`
- Type annotations built-in
- Immutable defaults via field assignments

**Factory Methods (Rust):**

Pattern in config creation:
```rust
impl TableConfig {
    pub fn hunl() -> Self {
        Self {
            variant: "hunl".to_string(),
            seat_count: 2,
            small_blind: 50,
            big_blind: 100,
            // ...
        }
    }
}
```

Used for:
- Pre-configured game variants
- Complex initialization logic encapsulated

**Protocol/Interface Pattern (Python):**

```python
class LearnerBackend(Protocol):
    def fit(self, street: Street, rows: list[FeatureVector]) -> TrainedPolicy:
        ...
```

Used for:
- Structural typing (duck typing with type hints)
- Backend abstraction without inheritance

---

*Convention analysis: 2026-04-30*
