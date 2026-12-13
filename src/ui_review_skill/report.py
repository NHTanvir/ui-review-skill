"""Compare a run with the last one, and write the result as Markdown."""

from __future__ import annotations

import json
import re
from pathlib import Path

from .rules import SEVERITIES

REQUIRED = ("id", "severity", "platform", "rule", "evidence", "message", "fix")
STATUSES = ("new", "open", "fixed")
TITLES = {"new": "New", "open": "Still open", "fixed": "Fixed"}


class ReportError(Exception):
    """A review file cannot be used. The message says why."""


def load(path: Path) -> dict:
    try:
        data = json.loads(path.read_text("utf-8"))
    except (OSError, ValueError, RecursionError) as error:
        raise ReportError(f"cannot read {path.name}: {error}") from None
    if not isinstance(data, dict) or not isinstance(data.get("findings"), list):
        raise ReportError(f'{path.name}: expected an object with a "findings" list')
    seen = set()
    for number, item in enumerate(data["findings"], 1):
        where = f"{path.name}: finding {number}"
        if not isinstance(item, dict):
            raise ReportError(f"{where} is not an object")
        if missing := [
            key for key in REQUIRED if not isinstance(item.get(key), str) or not item[key].strip()
        ]:
            raise ReportError(f"{where} needs text in: {', '.join(missing)}")
        if item["severity"] not in SEVERITIES:
            raise ReportError(f"{where}: severity must be one of {', '.join(SEVERITIES)}")
        if item.get("status", "new") not in STATUSES:
            raise ReportError(f"{where}: status must be one of {', '.join(STATUSES)}")
        if item["id"] in seen:
            raise ReportError(f"{where}: the id {item['id']} is used twice")
        seen.add(item["id"])
    return data


def merge(now: dict, before: dict | None) -> dict:
    """Give every finding a status.

    A finding of `check` is fixed when the new run no longer has it. A judgment finding (kind "judgment")
    cannot be tested again by code, so it stays open until the new file says `"status": "fixed"`.
    """
    old = {
        item["id"]: item for item in (before or {"findings": []})["findings"] if item.get("status") != "fixed"
    }
    result = []
    for item in now["findings"]:
        if item.get("status") != "fixed":
            result.append({**item, "status": "open" if item["id"] in old else "new"})
        elif item["id"] in old:
            result.append({**old[item["id"]], "status": "fixed"})
    current = {item["id"] for item in now["findings"]}
    for key, item in old.items():
        if key not in current:
            result.append({**item, "status": "open" if item.get("kind") == "judgment" else "fixed"})
    result.sort(
        key=lambda item: (STATUSES.index(item["status"]), item["severity"], item["evidence"], item["id"])
    )
    return {"version": 1, "platforms": now.get("platforms", []), "findings": result}


def cell(text: str) -> str:
    """Plain text for a Markdown table. Only `code` survives; HTML, links, mentions and pipes do not."""
    parts = re.split(r"(`[^`]+`)", " ".join(str(text).split()))
    for index, part in enumerate(parts):
        if index % 2:
            parts[index] = part.replace("|", "\\|")
            continue
        part = part.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        part = re.sub(r"([\\`*_\[\]|~#])", r"\\\1", part)
        parts[index] = part.replace("@", "@&#8203;").replace("://", ":&#8203;//")
    return "".join(parts)


def render(review: dict) -> str:
    groups = {
        status: [item for item in review["findings"] if item["status"] == status] for status in STATUSES
    }
    counts = ", ".join(f"{len(items)} {TITLES[status].lower()}" for status, items in groups.items())
    platforms = [str(name) for name in review.get("platforms", [])]
    lines = [
        "## UI review",
        "",
        f"{counts}." + (f" Platforms: {cell(', '.join(platforms))}." if platforms else ""),
    ]
    for status, items in groups.items():
        if not items:
            continue
        lines += ["", f"### {TITLES[status]} ({len(items)})", ""]
        if status == "fixed":
            lines += [
                f"- {item['severity']} {cell(item['message'])} ({_code(item['evidence'])})" for item in items
            ]
            continue
        lines += ["| Severity | Platform | Rule | Where | Problem | Fix |", "|---|---|---|---|---|---|"]
        for item in items:
            mark = " (heuristic)" if item.get("kind") == "heuristic" else ""
            row = (
                item["severity"],
                cell(item["platform"]),
                _rule(item),
                _code(item["evidence"]),
                cell(item["message"]) + mark,
                cell(item["fix"]),
            )
            lines.append("| " + " | ".join(row) + " |")
    if not review["findings"]:
        lines += ["", "Nothing to report."]
    return "\n".join(lines) + "\n"


def _code(text: str) -> str:
    return "`" + " ".join(text.replace("`", "'").split()).replace("|", "\\|") + "`"


def _rule(item: dict) -> str:
    source = item.get("source", "")
    safe = isinstance(source, str) and re.fullmatch(r"https://[\w.-]+/[\w./%#?=&-]*", source)
    return f"[{_code(item['rule'])}]({source})" if safe else _code(item["rule"])
