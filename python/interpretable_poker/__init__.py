from pathlib import Path

# Make the src-layout package importable for runtime tools like uvicorn when
# executed from the `python/` directory without requiring a prior editable install.
_SRC_PACKAGE = Path(__file__).resolve().parent.parent / "src" / "interpretable_poker"
__path__ = [str(_SRC_PACKAGE)]
