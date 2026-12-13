"""Contrast of design-token pairs, from Design Tokens (DTCG) JSON files or CSS custom properties."""

from __future__ import annotations

import json
import re
from pathlib import Path

from .colors import Color, contrast, parse_color, ratio_text
from .findings import Finding


class ConfigError(Exception):
    """The config or a token file cannot be used. The message says why."""


def load_tokens(path: Path) -> dict[str, object]:
    """Flatten {"color": {"text": {"$value": ...}}} to {"color.text": ...}."""
    try:
        data = json.loads(path.read_text("utf-8"))
    except (OSError, ValueError, RecursionError) as error:
        raise ConfigError(f"cannot read the token file {path.name}: {error}") from None
    flat: dict[str, object] = {}
    queue = [("", data)]
    while queue:
        name, node = queue.pop()
        if isinstance(node, dict):
            if "$value" in node:
                flat[name] = node["$value"]
            queue += [
                (f"{name}.{key}" if name else key, child)
                for key, child in node.items()
                if not key.startswith("$")
            ]
    return flat


def token_color(name: str, tokens: dict[str, object]) -> Color:
    value, seen = tokens.get(name), [name]
    while isinstance(value, str) and (
        alias := re.fullmatch(r"\{([^{}]+)\}|var\(\s*(--[-\w]+)\s*\)", value.strip())
    ):
        target = alias[1] or alias[2]
        if target in seen:
            raise ConfigError(f"the token {name} refers to itself: {' -> '.join([*seen, target])}")
        seen.append(target)
        value = tokens.get(target)
    if value is None:
        raise ConfigError(f"there is no token named {seen[-1]}")
    color = None
    if isinstance(value, str):
        color = parse_color(value)
    elif isinstance(value, dict) and value.get("colorSpace", "srgb") == "srgb":
        parts = value.get("components")
        if (
            isinstance(parts, list)
            and len(parts) == 3
            and all(isinstance(part, int | float) for part in parts)
        ):
            color = (float(parts[0]), float(parts[1]), float(parts[2]), float(value.get("alpha", 1)))
    if color is None:
        raise ConfigError(f"the token {name} is not a colour this tool can read: {value!r}")
    return color


def check_pairs(
    pairs: list[dict], tokens: dict[str, object], platform: str, rule: str, file: str
) -> list[Finding]:
    found = []
    for pair in pairs:
        text, background = token_color(pair["text"], tokens), token_color(pair["background"], tokens)
        if background[3] < 1:
            raise ConfigError(
                f"the background token {pair['background']} is see-through, so its contrast is unknown"
            )
        needed, ratio = 3.0 if pair.get("large") else 4.5, contrast(text, background)
        if ratio < needed - 1e-9:
            found.append(
                Finding(rule, platform, "P1", file, 0,
                        f"`{pair['text']}` on `{pair['background']}` has a contrast of {ratio_text(ratio)}; it needs {needed:g}:1",
                        "Change one of the two tokens.", f"{pair['text']} on {pair['background']}", True)
            )  # fmt: skip
    return found
