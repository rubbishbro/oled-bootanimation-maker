"""Optional TOML configuration files.

A config file mirrors the command line option names (with ``-`` replaced by
``_``) and may contain a ``[defaults]`` section plus per-command sections:

```toml
[defaults]
width = 128
height = 64
dither = "floyd-steinberg"

[video]
fps = 15
seconds = 6

[gif]
frames = 60
```

Command line arguments always win over configuration values.
"""

from __future__ import annotations

from pathlib import Path

try:  # Python 3.11+
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python < 3.11
    import tomli as tomllib  # type: ignore[no-redef]


def load_config(path: str | Path) -> dict:
    with open(path, "rb") as handle:
        data = tomllib.load(handle)
    if not isinstance(data, dict):
        raise ValueError("configuration root must be a table")
    return data


def config_for_command(config: dict, command: str) -> dict:
    """Merge the ``[defaults]`` section with the command specific section."""
    merged: dict = {}
    defaults = config.get("defaults", {})
    if isinstance(defaults, dict):
        merged.update(defaults)
    section = config.get(command, {})
    if isinstance(section, dict):
        merged.update(section)
    return merged
