"""Command line: detect, check and report."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .checks import run
from .detect import CARDS, PLATFORMS, detect
from .findings import to_dicts
from .report import ReportError, load, merge, render
from .rules import SEVERITIES
from .tokens import ConfigError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ui-review-skill", description="Review app UI against the guidelines of its platforms."
    )
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser(
        "detect", help="show which platforms a project ships to, and which rule cards fit"
    )
    one.add_argument("path", type=Path, nargs="?", default=Path("."))
    one.add_argument("--json", action="store_true", help="print JSON")
    two = commands.add_parser("check", help="check contrast, tap targets, focus, text size, zoom and motion")
    two.add_argument("path", type=Path, nargs="?", default=Path("."), help="project folder or one file")
    two.add_argument(
        "--platform",
        action="append",
        choices=PLATFORMS,
        help="use this platform instead of detecting it; can be repeated",
    )
    two.add_argument("--config", type=Path, help="settings file (default: ui-review.toml in the project)")
    two.add_argument(
        "--min-severity",
        choices=SEVERITIES,
        default="P3",
        help="leave out less important findings (default: P3, show all)",
    )
    two.add_argument("--json", action="store_true", help="print JSON")
    two.add_argument("--save", type=Path, metavar="FILE", help="also write the JSON to FILE")
    three = commands.add_parser("report", help="compare with the last review and print Markdown")
    three.add_argument("run", type=Path, help="JSON from `check --save`, with your own findings added")
    three.add_argument("--previous", type=Path, metavar="FILE", help="the review.json of the last time")
    three.add_argument("--save", type=Path, metavar="FILE", help="write the merged review.json here")
    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    try:
        return {"detect": _detect, "check": _check, "report": _report}[args.command](args)
    except (ConfigError, ReportError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


def _dump(data: dict) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def _detect(args: argparse.Namespace) -> int:
    if not args.path.is_dir():
        raise ConfigError(f"{args.path} is not a folder")
    result = detect(args.path)
    if args.json:
        print(
            _dump({**result, "cards": sorted({f"cards/{CARDS[p]}.md" for p in result["platforms"]})}), end=""
        )
    elif not result["platforms"]:
        print("No platform found. Choose one with --platform, or set platforms in ui-review.toml.")
    for platform, evidence in () if args.json else result["platforms"].items():
        more = f" and {len(evidence) - 2} more" if len(evidence) > 2 else ""
        print(f"{platform:<8} cards/{CARDS[platform]}.md   {', '.join(evidence[:2])}{more}")
    return 0 if result["platforms"] else 1


def _check(args: argparse.Namespace) -> int:
    if not args.path.exists():
        raise ConfigError(f"{args.path} does not exist")
    platforms, findings = run(args.path, args.platform, args.config)
    if not platforms:
        raise ConfigError("no platform found; choose one with --platform, or set platforms in ui-review.toml")
    items = [item for item in to_dicts(findings) if item["severity"] <= args.min_severity]
    data = {"version": 1, "platforms": platforms, "findings": items}
    if args.save:
        args.save.write_text(_dump(data), "utf-8")
    if args.json:
        print(_dump(data), end="")
        return 1 if items else 0
    for item in items:
        print(
            f"{item['evidence']}: {item['severity']} {item['rule']} [{item['platform']}, {item['kind']}] {item['message']}"
        )
        print(f"    {item['fix']}")
    print(f"{len(items)} finding{'' if len(items) == 1 else 's'} for {', '.join(platforms)}")
    return 1 if items else 0


def _report(args: argparse.Namespace) -> int:
    review = merge(load(args.run), load(args.previous) if args.previous else None)
    if args.save:
        args.save.write_text(_dump(review), "utf-8")
    print(render(review), end="")
    return 0
