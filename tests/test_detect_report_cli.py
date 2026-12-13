import json
import re
from pathlib import Path

import pytest

from ui_review_skill.cli import main
from ui_review_skill.detect import detect
from ui_review_skill.report import merge, render
from ui_review_skill.rules import SOURCES

ROOT = Path(__file__).parent.parent
CARD = re.compile(r"- \[([a-z]+\.[a-z0-9-]+)\] (.+) Source: <(https://[^>]+)>")


def make(root, files):
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    return list(detect(root)["platforms"])


@pytest.mark.parametrize(
    ("files", "platforms"),
    [
        (
            {
                "pubspec.yaml": "dependencies:\n  flutter:\n    sdk: flutter\n",
                "ios/a": "",
                "android/a": "",
                "x.html": "",
            },
            ["ios", "android"],
        ),
        ({"pubspec.yaml": "name: a_dart_tool\n"}, []),
        ({"package.json": '{"dependencies": {"react-native": "1"}}', "ios/a": ""}, ["ios"]),
        ({"package.json": '{"devDependencies": {"electron": "1"}}'}, ["macos", "windows", "web"]),
        ({"package.json": "{}", "src/index.html": ""}, ["web"]),
        ({"node_modules/x/a.html": "", "package.json": "not json"}, []),
        ({"App.xcodeproj/project.pbxproj": "MACOSX_DEPLOYMENT_TARGET = 14;"}, ["macos"]),
        ({"A.swift": "import SwiftUI\n"}, ["ios"]),
        ({"app/src/main/AndroidManifest.xml": ""}, ["android"]),
        ({"a.csproj": "<UseMaui>true</UseMaui> net10.0-android;net10.0-windows10.0"}, ["android", "windows"]),
    ],
)
def test_detect(tmp_path, files, platforms):
    assert make(tmp_path, files) == platforms


def finding(key, **more):
    return {
        "id": key,
        "severity": "P1",
        "platform": "web",
        "rule": "web.contrast",
        "evidence": "a.css:1",
        "message": "m",
        "fix": "f",
        **more,
    }


def statuses(now, before):
    return {f["id"]: f["status"] for f in merge({"findings": now}, {"findings": before})["findings"]}


def test_merge_marks_new_open_and_fixed():
    assert statuses([finding("a"), finding("b")], [finding("b"), finding("c")]) == {
        "a": "new",
        "b": "open",
        "c": "fixed",
    }
    assert statuses([finding("c")], [finding("c", status="fixed"), finding("d", status="fixed")]) == {
        "c": "new"
    }


def test_judgment_stays_open_until_it_is_closed():
    old = [finding("j", kind="judgment")]
    assert statuses([], old) == {"j": "open"}
    assert statuses([finding("j", status="fixed")], old) == {"j": "fixed"}


def test_markdown_is_safe():
    evil = finding(
        "x",
        message="<img src=x> | @team [a](https://evil.test)",
        evidence="a|b`.css:1",
        source="javascript:alert(1)",
    )
    text = render(merge({"findings": [evil]}, None))
    row = next(line for line in text.splitlines() if "img" in line)
    assert "<img" not in text and "@team" not in text and "https://" not in text and "javascript" not in text
    assert len(re.findall(r"(?<!\\)\|", row)) == 7


def test_round_trip(tmp_path, capsys):
    page = tmp_path / "a.css"
    page.write_text("button { width: 9px }")
    run, review = str(tmp_path / "run.json"), str(tmp_path / "review.json")
    assert main(["check", str(tmp_path), "--save", run]) == 1
    assert "a.css:1: P1 web.target-size [web, heuristic]" in capsys.readouterr().out
    assert main(["report", run, "--save", review]) == 0
    assert "### New (1)" in capsys.readouterr().out
    page.write_text("button { width: 44px }")
    assert main(["check", str(tmp_path), "--save", run]) == 0
    assert main(["report", run, "--previous", review]) == 0
    assert "### Fixed (1)" in capsys.readouterr().out


def test_wrong_use_is_two(tmp_path, capsys):
    assert main(["check", str(tmp_path / "gone")]) == 2
    assert main(["check", str(tmp_path)]) == 2
    (tmp_path / "bad.json").write_text('{"findings": [{"id": "x"}]}')
    assert main(["report", str(tmp_path / "bad.json")]) == 2
    assert "finding 1 needs text in: severity" in capsys.readouterr().err


def test_minimum_severity(tmp_path, capsys):
    (tmp_path / "a.css").write_text("html { scroll-behavior: smooth }")
    assert main(["check", str(tmp_path)]) == 1
    assert main(["check", str(tmp_path), "--min-severity", "P2", "--json"]) == 0


def test_example_finds_every_kind_of_problem(capsys):
    main(["check", str(ROOT / "examples"), "--json"])
    rules = {f["rule"] for f in json.loads(capsys.readouterr().out)["findings"]}
    assert rules == {
        "web.contrast",
        "web.target-size",
        "web.focus-visible",
        "web.resize-text",
        "web.reduced-motion",
    }


def test_cards_are_short_linked_and_match_the_checks():
    cards = {}
    for path in (ROOT / "skills/ui-review/cards").glob("*.md"):
        lines = [line for line in path.read_text("utf-8").splitlines() if line.startswith("- ")]
        assert 12 <= len(lines) <= 20 and path.stat().st_size <= 8192
        for line in lines:
            match = CARD.fullmatch(line)
            assert match and match[1].startswith(path.stem + "."), line
            assert len(match[2]) <= 240 and match[1] not in cards
            cards[match[1]] = match[3]
    assert {rule: cards.get(rule) for rule in SOURCES} == SOURCES
