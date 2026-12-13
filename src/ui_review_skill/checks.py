"""Run every check that fits the project, with the settings from ui-review.toml."""

from __future__ import annotations

import fnmatch
import tomllib
from pathlib import Path

from .css import parse_css
from .detect import CARDS, PLATFORMS, detect
from .files import read, walk
from .findings import Finding
from .native import READERS, check_native
from .tokens import ConfigError, check_pairs, load_tokens
from .web import check_web, themes

WEB = (".css", ".html", ".htm", ".vue", ".svelte")
CONFIG = "ui-review.toml"


def load_config(path: Path) -> dict:
    try:
        data = tomllib.loads(path.read_text("utf-8"))
    except (OSError, ValueError) as error:
        raise ConfigError(f"cannot read {path.name}: {error}") from None
    if unknown := set(data) - {"platforms", "ignore", "tokens", "pairs"}:
        raise ConfigError(f"{path.name}: unknown setting {', '.join(sorted(unknown))}")
    for key in ("platforms", "ignore", "tokens"):
        value = data.get(key, [])
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise ConfigError(f"{path.name}: {key} must be a list of strings")
    if wrong := set(data.get("platforms", [])) - set(PLATFORMS):
        raise ConfigError(
            f"{path.name}: unknown platform {', '.join(sorted(wrong))}; use {', '.join(PLATFORMS)}"
        )
    pairs = data.get("pairs", [])
    good = isinstance(pairs, list) and all(
        isinstance(pair, dict)
        and isinstance(pair.get("text"), str)
        and isinstance(pair.get("background"), str)
        for pair in pairs
    )
    if not good:
        raise ConfigError(f"{path.name}: every [[pairs]] needs text and background")
    if pairs and not data.get("tokens"):
        raise ConfigError(f'{path.name}: [[pairs]] needs tokens = ["file.json"]')
    return data


def run(
    path: Path, platforms: list[str] | None = None, config_path: Path | None = None
) -> tuple[list[str], list[Finding]]:
    """Return the platforms and the findings. `path` is a project folder or one file."""
    root = path if path.is_dir() else path.parent
    if config_path is None and (root / CONFIG).is_file():
        config_path = root / CONFIG
    config = load_config(config_path) if config_path else {}
    chosen = (
        platforms or config.get("platforms") or (list(detect(root)["platforms"]) if path.is_dir() else [])
    )
    if not chosen:
        suffix = path.suffix if path.is_file() else ""
        chosen = list(READERS[suffix][1]) if suffix in READERS else ["web"] if suffix in WEB else []
    files: dict[str, str] = {}
    for folder, _, names in walk(root) if path.is_dir() else [(root, [], [path.name])]:
        for name in names:
            relative = (folder / name).relative_to(root).as_posix()
            wanted = name.endswith((*WEB, *READERS)) and not name.endswith(".min.css")
            if wanted and not any(fnmatch.fnmatch(relative, pattern) for pattern in config.get("ignore", [])):
                files[relative] = read(folder / name)
    found: list[Finding] = []
    if "web" in chosen:
        found += check_web({name: text for name, text in files.items() if name.endswith(WEB)})
    for name, text in files.items():
        found += check_native(name, text, chosen)
    if config.get("pairs") and config_path:
        tokens: dict[str, object] = {}
        for name in config["tokens"]:
            source = config_path.parent / name
            tokens |= themes(parse_css(read(source)))[""] if name.endswith(".css") else load_tokens(source)
        platform = "web" if "web" in chosen or not chosen else chosen[0]
        found += check_pairs(
            config["pairs"], tokens, platform, f"{CARDS[platform]}.contrast", config["tokens"][0]
        )
    return chosen, found
