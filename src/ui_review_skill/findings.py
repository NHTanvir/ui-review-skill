"""One finding, and the stable id that lets a later run recognise it."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from .rules import SOURCES


@dataclass(frozen=True)
class Finding:
    rule: str
    platform: str
    severity: str
    file: str
    line: int
    message: str
    fix: str
    key: str  # what was found (a selector, a widget), without the line number
    measured: bool = False  # True only when every number came from the code itself


def to_dicts(findings: list[Finding]) -> list[dict]:
    """Ids depend on rule, platform, file and key, so a finding keeps its id when lines move."""
    seen: dict[str, int] = {}
    result = []
    for item in sorted(findings, key=lambda f: (f.severity, f.file, f.line, f.rule, f.platform, f.key)):
        raw = "|".join((item.rule, item.platform, item.file, item.key))
        seen[raw] = seen.get(raw, 0) + 1
        digest = hashlib.sha256(f"{raw}|{seen[raw]}".encode()).hexdigest()[:8]
        result.append(
            {
                "id": f"{item.rule.split('.', 1)[1]}-{digest}",
                "severity": item.severity,
                "platform": item.platform,
                "rule": item.rule,
                "kind": "measured" if item.measured else "heuristic",
                "evidence": f"{item.file}:{item.line}" if item.line else item.file,
                "message": item.message,
                "fix": item.fix,
                "source": SOURCES[item.rule],
            }
        )
    return result
