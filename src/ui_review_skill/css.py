"""A small CSS reader: rules with line numbers, their at-rules, and nesting. It does not validate."""

from __future__ import annotations

import re
from bisect import bisect_right
from dataclasses import dataclass, field

STRING = r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\''
COMMENT = re.compile(STRING + r"|/\*.*?(?:\*/|\Z)", re.S)
DEEPEST, LONGEST = (
    16,
    2000,
)  # real nesting stays far below this; without a limit, nested lists grow without end
TOKEN = re.compile(STRING + r"|url\([^\"')]*\)|[(){};\[\]]", re.I)


@dataclass
class Rule:
    selector: str
    line: int
    at: tuple[str, ...] = ()
    decls: dict[str, tuple[str, int]] = field(default_factory=dict)  # name -> (value, line), last one wins
    file: str = ""

    def value(self, name: str) -> str:
        return self.decls.get(name, ("", 0))[0]

    def inside(self, text: str) -> bool:
        return any(text in at for at in self.at)


def blank(match: re.Match[str]) -> str:
    return re.sub(r"[^\n]", " ", match[0])


def split_top(text: str, separators: str) -> list[str]:
    """Split outside brackets, so `:is(a, b)` and `[title="a b"]` stay whole."""
    parts, depth, current = [], 0, ""
    for char in text:
        depth += (char in "([") - (char in ")]")
        if depth <= 0 and char in separators:
            parts.append(current.strip())
            current = ""
        else:
            current += char
    return [part for part in [*parts, current.strip()] if part]


def subject(selector: str) -> str:
    """The last part of one selector: what it really styles. `.bar > a.icon` gives `a.icon`."""
    return (split_top(selector, " >+~\t\n") or [""])[-1]


def _join(parent: str, child: str) -> str:
    if not parent or len(parent) * (child.count(",") + 1) + len(child) > LONGEST:
        return child
    pairs = [(p, c) for p in split_top(parent, ",") for c in split_top(child, ",")]
    return ", ".join(c.replace("&", p) if "&" in c else f"{p} {c}" for p, c in pairs)


def parse_css(text: str, first_line: int = 1) -> list[Rule]:
    text = COMMENT.sub(lambda match: blank(match) if match[0].startswith("/*") else match[0], text)
    newlines = [match.start() for match in re.finditer("\n", text)]
    rules: list[Rule] = []
    stack = [Rule("", first_line)]
    start = depth = 0

    def line_of(position: int) -> int:
        while position < len(text) and text[position].isspace():
            position += 1
        return first_line + bisect_right(newlines, position)

    def declare(end: int) -> None:
        name, colon, value = text[start:end].partition(":")
        name = name.strip()
        if colon and re.fullmatch(r"[-\w]+", name):
            value = re.sub(r"\s*!\s*important\s*$", "", value.strip(), flags=re.I)
            stack[-1].decls[name if name.startswith("--") else name.lower()] = (value, line_of(start))

    for match in TOKEN.finditer(text):
        token = match[0]
        if token in "([":
            depth += 1
        elif token in ")]":
            depth = max(0, depth - 1)
        elif token == ";" and depth == 0:
            declare(match.start())
            start = match.end()
        elif token == "{":
            prelude, parent = " ".join(text[start : match.start()].split()), stack[-1]
            if len(stack) > DEEPEST:
                rule = Rule(prelude, line_of(start), parent.at)
            elif prelude.startswith("@"):
                rule = Rule(parent.selector, line_of(start), (*parent.at, prelude.lower()))
            else:
                rule = Rule(_join(parent.selector, prelude), line_of(start), parent.at)
            stack.append(rule)
            rules.append(rule)
            start, depth = match.end(), 0
        elif token == "}":
            declare(match.start())
            if len(stack) > 1:
                stack.pop()
            start, depth = match.end(), 0
    return rules


def to_px(value: str) -> float | None:
    """Pixels for px, rem, em (both as 16 px) and pt. None for anything that depends on the layout."""
    match = re.fullmatch(r"(\d*\.?\d+)(px|rem|em|pt)?", value.strip().lower())
    if not match or (not match[2] and float(match[1])):
        return None
    return float(match[1]) * {"px": 1, "rem": 16, "em": 16, "pt": 96 / 72, None: 1}[match[2]]
