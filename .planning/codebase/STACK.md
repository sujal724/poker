# Technology Stack

**Analysis Date:** 2026-04-30

## Languages

**Primary:**
- **Rust** (1.94.0) - Game engine, algorithm implementations, Python binding layer
  - Edition: 2021
  - Core logic: `rust/crates/poker-core/`
  - Variants, abstractions, CFR solver
- **Python** (3.12.10) - Research, feature extraction, web application, training
  - Minimum: 3.12
  - Entry point: `python/src/interpretable_poker/`

## Runtime

**Rust Environment:**
- **Compiler:** rustc 1.94.0 (2026-03-02)
- **Toolchain:** Cargo 1.94.0 (2026-01-15)
- **Edition:** 2021
- **MSRV:** Not specified in codebase (defaults to latest stable)

**Python Environment:**
- **Interpreter:** Python 3.12.10
- **Requirement:** >= 3.12
- **Virtual Environment:** Present at `python/.venv/`

**Package Managers:**
- **Rust:** Cargo (workspace manager at `rust/Cargo.toml`)
- **Python:** pip/setuptools (build backend: setuptools 68+)
- **Python Build Tool:** Maturin 1.12.6 (Rust/Python binding compiler)

## Build System

**Rust Workspace:**
- **Structure:** Monorepo with 8 crates
- **Config:** `rust/Cargo.toml` (resolver: 2)
- **Crates:**
  - `poker-core` - Core data types and rules engine
  - `poker-api` - Public API layer (depends: poker-core)
  - `poker-engine` - Game state and simulation (depends: poker-core, poker-abstractions, poker-api)
  - `poker-abstractions` - Hand abstractions (depends: poker-core)
  - `poker-variants` - Game variants (depends: poker-core)
  - `poker-cfr` - Counterfactual regret minimization solver (depends: poker-core, poker-api)
  - `poker-cli` - Command-line interface binary (depends: poker-core, poker-abstractions, poker-engine)
  - `poker-py` - Python binding via PyO3 (depends: all other crates)

**Python Build:**
- **Project:** `interpretable-poker` 0.1.0
- **Config:** `python/pyproject.toml`
- **Build system:** setuptools >= 68
- **Build backend:** setuptools.build_meta
- **Python paths:** `["src"]` for imports

## Frameworks & Key Dependencies

**Rust Crates:**
- **PyO3** (0.22) - Python FFI and extension module bindings
  - Features: extension-module
  - Used in: `poker-py` → binds Rust game engine to Python

**Python Libraries:**
- **FastAPI** (0.135.1) - Web application framework
  - Entry point: `python/src/interpretable_poker/web/app.py`
  - Routes: /api/tables/*, / (frontend)
- **Starlette** (0.52.1) - ASGI application framework (FastAPI dependency)
- **Pydantic** (2.12.5) - Data validation and settings
  - Used for: API request/response models
- **Uvicorn** (0.42.0) - ASGI server runtime
- **Pytest** (9.0.2) - Test runner
  - Config: `python/pyproject.toml` → testpaths: ["tests"]
  - Test locations: `python/tests/test_*.py`

**Python Testing/CI:**
- **HTTPx** (0.28.1) - HTTP client for testing
- **Click** (8.3.1) - CLI utilities
- **Pygments** (2.19.2) - Syntax highlighting

**Python ML/Analytics:**
- **scikit-optimize** (via OCT/CART/XGBoost references in config)
  - Supported learners: OCT, CART, XGBoost, NEURAL_NET
  - Config: `python/src/interpretable_poker/config.py` → LearnerKind enum

## Configuration Files

**Rust:**
- Workspace manifest: `rust/Cargo.toml`
- Per-crate manifests: `rust/crates/*/Cargo.toml`

**Python:**
- Main config: `python/pyproject.toml`
  - Build requires: setuptools >= 68
  - Test config: pytest with pythonpath ["src"]

**Project-level:**
- Repository root: `/Users/sujal/Desktop/Workspaces/Poker/`
- Documentation: `docs/archive/` (historical specs)

## Development Setup

**Required Tools:**
- Rust toolchain (rustc 1.94+, cargo)
- Python 3.12+
- Build tools: setuptools >= 68, Maturin 1.12.6

**Build Sequence:**
1. Compile Rust workspace: `cargo build -p poker-py`
2. Maturin builds PyO3 bindings: `maturin build` (wheels for Python)
3. Install Python: `pip install -e python/`

**Test Execution:**
```bash
cd python && pytest tests/
```

## Platform Requirements

**Development:**
- macOS, Linux, or Windows (Rust/Python compatible)
- No container requirements detected

**Runtime:**
- **Python 3.12+** for application runtime
- **Rust standard library** for compiled bindings
- **ASGI server** (Uvicorn) for web deployment

---

*Stack analysis: 2026-04-30*
