"""Find and read project files. Links are never followed, and big or generated files are left out."""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

SKIP = {
    "node_modules", "bower_components", "vendor", "Pods", "Carthage", "DerivedData", "build", "dist", "out",
    "bin", "obj", "target", "coverage", "venv", "__pycache__",
}  # fmt: skip
MAX_BYTES = 1_000_000


def walk(root: Path) -> Iterator[tuple[Path, list[str], list[str]]]:
    """Yield (folder, folder names, file names) in a fixed order."""
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(name for name in dirs if name not in SKIP and not name.startswith("."))
        here = Path(folder)
        yield here, list(dirs), sorted(name for name in files if not (here / name).is_symlink())


def read(path: Path) -> str:
    """Return the text, or an empty string for a file that is too big or cannot be read."""
    try:
        if path.stat().st_size > MAX_BYTES:
            return ""
        return path.read_text("utf-8", errors="replace").replace("\r\n", "\n")
    except OSError:
        return ""
