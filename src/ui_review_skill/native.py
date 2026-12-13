"""Rough checks for SwiftUI, Compose, Android XML, Flutter and XAML. They look for patterns, they do not compile."""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator

from .findings import Finding

TARGETS = {
    "ios": (44, "apple.hit-region", "44 by 44 pt"),
    "macos": (20, "apple.control-size", "20 by 20 pt"),
    "android": (48, "material.touch-target", "48 by 48 dp"),
    "windows": (40, "fluent.touch-target", "40 by 40 epx, or 32 high when it is 120 wide"),
    "web": (24, "web.target-size", "24 by 24 CSS px"),
}
TEXT = {
    "ios": (11, "apple.text-size", "11 pt"),
    "macos": (10, "apple.text-size", "10 pt"),
    "android": (12, "material.text-size", "12 sp"),
    "windows": (12, "fluent.text-size", "12 px"),
}
LITERAL = re.compile(
    r'"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|//[^\n]*|/\*[\s\S]*?(?:\*/|\Z)'
)
XML_COMMENT = re.compile(r"<!--[\s\S]*?(?:-->|\Z)")
TAG = re.compile(r"<([A-Za-z][\w:]*(?:\.[\w]+)*)((?:\s+[\w:.]+\s*=\s*(?:\"[^\"]*\"|'[^']*'))*)\s*/?>")
FAR, NEAR = 20_000, 4_000  # how far to look for a closing bracket, so that broken files stay fast
NUMBER = r"(\d+(?:\.\d+)?)"
FLUTTER_TAP = r"(?:IconButton|InkWell|InkResponse|GestureDetector|TextButton|ElevatedButton|OutlinedButton|FilledButton)"


def mask(text: str) -> str:
    """Blank out comments and strings, keeping every position and line."""
    return LITERAL.sub(lambda match: re.sub(r"[^\n]", " ", match[0]), text)


def close(code: str, start: int) -> int:
    """Position after the bracket that closes the one at `start`."""
    depth = 0
    for match in re.compile(r"[(){}\[\]]").finditer(code, start, start + FAR):
        depth += 1 if match[0] in "({[" else -1
        if depth <= 0:
            return match.end()
    return min(len(code), start + FAR)


def own(code: str, start: int) -> str:
    """The arguments of the call that opens at `start`, with everything nested in them blanked out."""
    inner, depth, result = code[start + 1 : min(close(code, start) - 1, start + NEAR)], 0, []
    for char in inner:
        depth -= char in ")}]"
        result.append(char if depth <= 0 or char == "\n" else " ")
        depth += char in "({["
    return "".join(result)


def chain(code: str, end: int) -> int:
    """Follow `.modifier(...) { ... }` calls from `end` and return where they stop."""
    step = re.compile(r"\s*\??\.\s*\w+(?:\s*(?=[({]))?")
    while match := step.match(code, end):
        end = match.end()
        while end < len(code) and code[end] in "({":
            end = close(code, end)
    return end


def number(pattern: str, text: str) -> float | None:
    values = [float(value) for value in re.findall(pattern, text)]
    return max(values) if values else None


def too_small(platform: str, width: float | None, height: float | None) -> bool:
    least = TARGETS[platform][0]
    if platform == "windows" and height is not None and height >= 32 and (width is None or width >= 120):
        return False
    return any(size is not None and size < least for size in (width, height))


def target(
    platform: str, file: str, line: int, what: str, width: float | None, height: float | None, note: str = ""
) -> Iterator[Finding]:
    if not too_small(platform, width, height):
        return
    least, rule, text = TARGETS[platform]
    size = " by ".join(f"{value:g}" for value in (width, height) if value is not None)
    severity = (
        "P1"
        if min(value for value in (width, height) if value is not None) < (28 if platform == "ios" else 24)
        else "P2"
    )
    fix = f"Give the tappable area {text}; the visible shape can stay small.{note}"
    yield Finding(
        rule,
        platform,
        severity,
        file,
        line,
        f"{what} is {size}; the minimum is {text}",
        fix,
        f"{what} {size}",
    )


def small_text(platform: str, file: str, line: int, size: float) -> Iterator[Finding]:
    if platform in TEXT and size < TEXT[platform][0]:
        least, rule, text = TEXT[platform]
        yield Finding(
            rule,
            platform,
            "P2",
            file,
            line,
            f"Text size {size:g} is below {text}",
            f"Use at least {text}.",
            f"text {size:g}",
        )


def swift(file: str, text: str, platform: str) -> Iterator[Finding]:
    code = mask(text)
    frame = (
        rf"\.frame\([^()]*\b(?:minWidth|width):\s*{NUMBER}",
        rf"\.frame\([^()]*\b(?:minHeight|height):\s*{NUMBER}",
    )
    for match in re.finditer(r"\bButton\b\s*(?=[({])", code):
        end = match.end()
        while group := re.compile(r"[ \t]*(?:label\s*:\s*)?(?=[({])").match(code, end):
            end = close(code, group.end())
        inner, outer = code[match.start() : end], code[end : chain(code, end)]
        area = outer if ".frame(" in outer else inner
        if ".padding" in inner + outer or (
            area is inner and re.search(r"\b(Text|Label|HStack|VStack)\b", inner)
        ):
            continue  # the label or the padding makes the button bigger than the frame in it
        line = code.count("\n", 0, match.start()) + 1
        yield from target(
            platform, file, line, "SwiftUI Button", number(frame[0], area), number(frame[1], area)
        )
    for match in re.finditer(rf"(?:\.system\(\s*size:|ofSize:|\.custom\([^()]*\bsize:)\s*{NUMBER}", code):
        yield from small_text(platform, file, code.count("\n", 0, match.start()) + 1, float(match[1]))


def kotlin(file: str, text: str, platform: str) -> Iterator[Finding]:
    code = mask(text)
    note = " Compose widens the touch area of smaller parts, but then neighbours can overlap."
    buttons = [
        (m.end(), close(code, m.end()))
        for m in re.finditer(r"\b\w*(?:IconButton|ToggleButton|Checkbox|RadioButton)\s*(?=\()", code)
    ]
    done = 0
    for match in re.finditer(r"\bModifier\b(?=\s*\.)", code):
        if match.start() < done:
            continue  # part of the chain before
        done = chain(code, match.end())
        calls = code[match.end() : done]
        tappable = re.search(r"\.\s*(clickable|combinedClickable|toggleable|selectable)\b", calls)
        in_button = any(
            a < match.start() < b and re.search(r"modifier\s*=\s*$", code[a : match.start()])
            for a, b in buttons
        )
        if not (tappable or in_button) or re.search(
            r"minimumInteractiveComponentSize|sizeIn|defaultMinSize|[a-z]+In\(", calls
        ):
            continue
        both = re.search(rf"\.\s*(?:requiredS|s)ize\(\s*{NUMBER}\.dp\s*(?:,\s*{NUMBER}\.dp\s*)?\)", calls)
        width = float(both[1]) if both else number(rf"\.\s*(?:requiredW|w)idth\(\s*{NUMBER}\.dp", calls)
        height = (
            float(both[2] or both[1])
            if both
            else number(rf"\.\s*(?:requiredH|h)eight\(\s*{NUMBER}\.dp", calls)
        )
        line = code.count("\n", 0, match.start()) + 1
        yield from target(
            platform, file, line, "Compose button" if in_button else "Compose clickable", width, height, note
        )
    for match in re.finditer(rf"\bfontSize\s*=\s*{NUMBER}\.sp\b", code):
        yield from small_text(platform, file, code.count("\n", 0, match.start()) + 1, float(match[1]))


def tags(text: str) -> Iterator[tuple[str, dict[str, str], int]]:
    code = XML_COMMENT.sub(lambda match: re.sub(r"[^\n]", " ", match[0]), text)
    for match in TAG.finditer(code):
        pairs = re.findall(r"([\w:.]+)\s*=\s*(?:\"([^\"]*)\"|'([^']*)')", match[2])
        yield match[1], {name: one or two for name, one, two in pairs}, code.count("\n", 0, match.start()) + 1


def android_xml(file: str, text: str, platform: str) -> Iterator[Finding]:
    for tag, given, line in tags(text):
        size = {}
        for axis in ("width", "height"):
            values = [given.get(f"android:{name}", "") for name in (f"layout_{axis}", f"min{axis.title()}")]
            known = [float(value[:-2]) for value in values if re.fullmatch(NUMBER + "dp", value)]
            size[axis] = max(known) if known and float(known[0]) > 0 else None  # 0dp means "fill the space"
        tappable = (
            re.search(r"(Button|CheckBox|Switch)$", tag)
            or given.get("android:clickable") == "true"
            or "android:onClick" in given
        )
        if tappable:
            yield from target(platform, file, line, f"<{tag.split('.')[-1]}>", size["width"], size["height"])
        if match := re.fullmatch(NUMBER + r"(sp|dp|dip|px|pt)", given.get("android:textSize", "")):
            if match[2] == "sp":
                yield from small_text(platform, file, line, float(match[1]))
            else:
                yield Finding("material.scalable-text", platform, "P1", file, line,
                              f"Text size {match[0]} ignores the font size that people choose in Settings",
                              "Give text sizes in sp.", f"unit {match[0]}", True)  # fmt: skip


def dart(file: str, text: str, platform: str) -> Iterator[Finding]:
    code = mask(text)

    def sides(args: str) -> tuple[float | None, float | None]:
        return number(rf"\bwidth:\s*{NUMBER}", args), number(rf"\bheight:\s*{NUMBER}", args)

    for match in re.finditer(r"\b(SizedBox|Container)\s*(?=\()", code):
        args = own(code, match.end())
        if child := re.search(rf"\bchild:\s*(?:const\s+)?({FLUTTER_TAP})\b", args):
            yield from target(
                platform, file, code.count("\n", 0, match.start()) + 1, f"Flutter {child[1]}", *sides(args)
            )
    for match in re.finditer(r"\b(GestureDetector|InkWell|InkResponse)\s*(?=\()", code):
        args = own(code, match.end())
        if child := re.search(r"\bchild:\s*(?:const\s+)?(SizedBox|Container|Icon)\s*(?=\()", args):
            inner = own(code, match.end() + 1 + child.end())
            width, height = sides(inner)
            if child[1] == "Icon":
                width = height = number(rf"\bsize:\s*{NUMBER}", inner)
            yield from target(
                platform, file, code.count("\n", 0, match.start()) + 1, f"Flutter {match[1]}", width, height
            )
    for match in re.finditer(rf"\bminimumSize:\s*[^,;]{{0,80}}?\bSize\(\s*{NUMBER}\s*,\s*{NUMBER}", code):
        line = code.count("\n", 0, match.start()) + 1
        yield from target(
            platform, file, line, "Flutter button minimumSize", float(match[1]), float(match[2])
        )
    for match in re.finditer(rf"\bfontSize:\s*{NUMBER}", code):
        yield from small_text(platform, file, code.count("\n", 0, match.start()) + 1, float(match[1]))


def xaml(file: str, text: str, platform: str) -> Iterator[Finding]:
    for tag, given, line in tags(text):
        if re.fullmatch(r"(?:\w+:)?\w*(?:Button|CheckBox|ToggleSwitch)", tag):
            size = {}
            for axis in ("Width", "Height"):
                known = [
                    float(v)
                    for v in (given.get(axis, ""), given.get(f"Min{axis}", ""))
                    if re.fullmatch(NUMBER, v)
                ]
                size[axis] = max(known) if known else None
            yield from target(platform, file, line, f"<{tag}>", size["Width"], size["Height"])
        if re.fullmatch(NUMBER, given.get("FontSize", "")):
            yield from small_text(platform, file, line, float(given["FontSize"]))


READERS = {
    ".swift": (swift, ("ios", "macos")),
    ".kt": (kotlin, ("android",)),
    ".xml": (android_xml, ("android",)),
    ".dart": (dart, ("ios", "macos", "android", "windows", "web")),
    ".xaml": (xaml, ("windows",)),
}


def check_native(file: str, text: str, platforms: Iterable[str]) -> list[Finding]:
    suffix = "." + file.rsplit(".", 1)[-1]
    if suffix not in READERS or (suffix == ".xml" and "/layout" not in f"/{file}"):
        return []
    reader, known = READERS[suffix]
    return [
        finding for platform in platforms if platform in known for finding in reader(file, text, platform)
    ]
