"""Load config.toml and expose it as a dictionary.

Python 3.10 has no tomllib, so tomli is used; on 3.11 and later tomllib would do.
"""

from __future__ import annotations

from pathlib import Path

try:  # Python 3.11+
    import tomllib as _toml
except ModuleNotFoundError:  # Python 3.10
    import tomli as _toml

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.toml"


def load_config(path: Path | str | None = None) -> dict:
    with open(path or CONFIG_PATH, "rb") as handle:
        return _toml.load(handle)


def resolve(relative: str) -> Path:
    """Resolve a config path against the project root, never the working directory."""
    return ROOT / relative
