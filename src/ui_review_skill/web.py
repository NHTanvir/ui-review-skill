"""Checks for CSS files and the <style> blocks of HTML, Vue and Svelte files."""

from __future__ import annotations

import re

from .colors import Color, contrast, parse_color, ratio_text
from .css import Rule, parse_css, split_top, subject, to_px
from .findings import Finding

STYLE = re.compile(r"<style\b([^>]{0,300})>", re.I)
STYLE_END = re.compile(r"</style\s*>", re.I)
VIEWPORT = re.compile(r"<meta\b[^>]{0,300}\bname\s*=\s*[\"']?viewport\b[^>]{0,300}>", re.I)
CONTROL = re.compile(
    r"^(button|a|select|summary|input|\[role=[\"']?button|[^\s]{0,200}\.(btn|button|icon-button)(?![\w-]))",
    re.I,
)
PLAIN_TEXT = {
    "html",
    "body",
    "p",
    "li",
    "a",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "small",
    "label",
    "td",
    "th",
    "dd",
    "dt",
}
DISABLED = re.compile(r"disabled", re.I)
ROOTS = {":root", "html", "body", ":host"}
RING = (
    "outline",
    "outline-style",
    "box-shadow",
    "border",
    "border-color",
    "background",
    "background-color",
    "text-decoration",
)
VAR = re.compile(r"var\(\s*(--[-\w]+)\s*(?:,((?:[^()]|\([^()]*\))*))?\)")


def rules_of(name: str, text: str) -> list[Rule]:
    """All CSS rules of one file. Sass, Less and other dialects are not read."""
    rules: list[Rule] = []
    if name.endswith(".css"):
        rules = parse_css(text)
    else:
        position = 0
        while (match := STYLE.search(text, position)) and (end := STYLE_END.search(text, match.end())):
            if not re.search(r"lang\s*=\s*[\"']?(scss|sass|less|stylus)", match[1], re.I):
                rules += parse_css(text[match.end() : end.start()], text.count("\n", 0, match.end()) + 1)
            position = end.end()
    for rule in rules:
        rule.file = name
    return [rule for rule in rules if not rule.inside("@keyframes") and not rule.inside("@font-face")]


def _dark(rule: Rule) -> bool:
    return rule.inside("prefers-color-scheme: dark") or bool(re.search(r"dark", rule.selector, re.I))


def themes(rules: list[Rule]) -> dict[str, dict[str, str]]:
    """The custom properties of the page, once plain and once with the dark values on top."""
    light: dict[str, str] = {}
    dark: dict[str, str] = {}
    for rule in rules:
        target = dark if _dark(rule) else light
        if rule.at and target is light:
            continue  # a breakpoint or a container query: not the normal case
        target.update({name: value for name, (value, _) in rule.decls.items() if name.startswith("--")})
    return {"": light, " in the dark theme": light | dark} if dark else {"": light}


def resolve(value: str, variables: dict[str, str]) -> str:
    for _ in range(10):  # enough for real chains, and it stops a loop of variables
        value, count = VAR.subn(
            lambda m: variables.get(m[1], (m[2] or "").strip() or "unknown"), value, count=20
        )
        if not count or len(value) > 2000:
            break
    return value


def _background(rule: Rule, variables: dict[str, str]) -> Color | None:
    value = resolve(rule.value("background-color") or rule.value("background"), variables)
    if re.search(r"url\(|gradient\(", value, re.I):
        return None
    for part in split_top(value, " "):
        if color := parse_color(part):
            return color
    return None


def check_contrast(rules: list[Rule]) -> list[Finding]:
    found = []
    for theme, variables in themes(rules).items():
        page: Color | None = (1.0, 1.0, 1.0, 1.0) if not theme else None
        for rule in rules:
            if rule.selector in ROOTS and (not rule.at or (theme and _dark(rule))):
                page = _background(rule, variables) or page
        for rule in rules:
            names = [name for name in split_top(rule.selector, ",") if not DISABLED.search(name)]
            uses_variables = "var(" in rule.value("color") + rule.value("background") + rule.value(
                "background-color"
            )
            if (
                not names
                or not rule.value("color")
                or (theme and not uses_variables)
                or (not theme and _dark(rule))
            ):
                continue
            text = parse_color(resolve(rule.value("color"), variables))
            background, measured = _background(rule, variables), True
            if background is None and not (rule.value("background") or rule.value("background-color")):
                if not all(name.lower() in PLAIN_TEXT or name in ROOTS for name in names):
                    continue  # a class can sit on any background, so guessing would only make noise
                background, measured = page, False
            if text is None or background is None or background[3] < 1 or text[3] == 0:
                continue
            size, weight = to_px(rule.value("font-size")) or 16, rule.value("font-weight").lower()
            bold = weight == "bold" or (weight.isdigit() and int(weight) >= 700)
            needed = 3.0 if size >= 24 or (bold and size >= 18.5) else 4.5
            ratio = contrast(text, background)
            if ratio < needed - 1e-9:
                guess = "" if measured else ", measured against the page background"
                found.append(
                    Finding("web.contrast", "web", "P1", rule.file, rule.decls["color"][1],
                            f"`{', '.join(names)}` has a contrast of {ratio_text(ratio)}{theme}{guess}; it needs {needed:g}:1",
                            "Darken or lighten one of the two colours.", f"{rule.selector}{theme}", measured)
                )  # fmt: skip
    return found


def _padding(rule: Rule, axis: str) -> float:
    """Both paddings along one axis, from the shorthand or from the single sides."""
    sides = ("left", "right") if axis == "width" else ("top", "bottom")
    single = sum(to_px(rule.value(f"padding-{side}")) or 0 for side in sides)
    parts = [to_px(part) or 0 for part in rule.value("padding").split()[:4]]
    if not parts:
        return single
    top_right_bottom_left = (parts * 4)[:4] if len(parts) in (1, 2) else [*parts, parts[1]][:4]
    return (
        single
        or top_right_bottom_left[1 if axis == "width" else 0]
        + top_right_bottom_left[3 if axis == "width" else 2]
    )


def _axis(rule: Rule, axis: str) -> float | None:
    """Width or height of the box with its padding, or None when the CSS does not fix it."""
    given = to_px(rule.value(axis)) or to_px(rule.value(f"max-{axis}"))
    if given is None:
        return None
    padding = 0 if rule.value("box-sizing") == "border-box" else _padding(rule, axis)
    return max(given + padding, to_px(rule.value(f"min-{axis}")) or 0)


def check_target_size(rules: list[Rule]) -> list[Finding]:
    found = []
    for rule in rules:
        names = [
            n
            for n in split_top(rule.selector, ",")
            if CONTROL.match(subject(n)) and "::" not in n and "hidden" not in n
        ]
        if not names:
            continue
        width, height = _axis(rule, "width"), _axis(rule, "height")
        small = [
            f"{value:g} px {label}"
            for value, label in ((width, "wide"), (height, "high"))
            if value is not None and value < 24
        ]
        if small:
            line = rule.decls.get("width" if width is not None and width < 24 else "height", ("", rule.line))[
                1
            ]
            found.append(
                Finding("web.target-size", "web", "P1", rule.file, line,
                        f"`{', '.join(names)}` is {' and '.join(small)}; WCAG 2.2 AA asks for 24 by 24 CSS px",
                        "Make it at least 24 by 24 px. It also passes if a 24 px circle on it touches no other target, "
                        "or if a bigger control does the same job.", rule.selector)
            )  # fmt: skip
    return found


def _no_outline(rule: Rule) -> int:
    for name in ("outline", "outline-style", "outline-width"):
        if re.fullmatch(r"(none|0(px)?)(\s+(none|0(px)?))*", rule.value(name).strip(), re.I):
            return rule.decls[name][1]
    return 0


def _draws_focus(rule: Rule) -> bool:
    nothing = re.compile(r"(none|0(px)?|inherit|transparent)(\s+(none|0(px)?|transparent))*", re.I)
    return any(rule.value(name) and not nothing.fullmatch(rule.value(name)) for name in RING)


def _base(selector: str) -> str:
    return re.sub(r":focus(-visible|-within)?", "", selector).strip() or "*"


def check_focus(rules: list[Rule]) -> list[Finding]:
    replaced = set()
    for rule in rules:
        if _draws_focus(rule):
            replaced |= {
                _base(name) for name in split_top(rule.selector, ",") if re.search(r":focus(?!-within)", name)
            }
    found = []
    for rule in rules:
        line = _no_outline(rule)
        if not line:
            continue
        bad = []
        for name in split_top(rule.selector, ","):
            base, last = _base(name), subject(_base(name))
            element = (re.match(r"[a-z][\w-]*", last) or [""])[0]
            fine = (
                {"*", base, last, element} & replaced
                or ":focus:not(:focus-visible)" in name
                or 'tabindex="-1"' in name
            )
            on_focus = ":focus" in name
            if (
                not fine
                and not (on_focus and _draws_focus(rule))
                and (on_focus or last == "*" or CONTROL.match(last) or element == "textarea")
            ):
                bad.append(name)
        if bad:
            found.append(
                Finding("web.focus-visible", "web", "P1", rule.file, line,
                        f"`{', '.join(bad)}` removes the focus outline and nothing replaces it",
                        "Add a `:focus-visible` rule with a clear outline, or leave the browser outline alone.", rule.selector)
            )  # fmt: skip
    return found


def check_motion(rules: list[Rule]) -> list[Finding]:
    if any(rule.inside("prefers-reduced-motion") for rule in rules):
        return []
    found, files = [], set()
    for rule in rules:
        value = rule.value("animation") or rule.value("animation-name")
        smooth = rule.value("scroll-behavior").lower() == "smooth"
        if rule.file in files or not (smooth or (value and not re.match(r"none\b", value, re.I))):
            continue
        files.add(rule.file)
        line = rule.decls.get(
            "animation", rule.decls.get("animation-name", rule.decls.get("scroll-behavior", ("", rule.line)))
        )[1]
        found.append(
            Finding("web.reduced-motion", "web", "P3", rule.file, line,
                    f"`{rule.selector}` moves, and no style in this project reacts to `prefers-reduced-motion`",
                    "Add `@media (prefers-reduced-motion: reduce)` and stop or soften the movement there.", "file")
        )  # fmt: skip
    return found


def check_zoom(name: str, text: str, rules: list[Rule]) -> list[Finding]:
    found = []
    for match in VIEWPORT.finditer(text) if not name.endswith(".css") else ():
        limit = re.search(r"maximum-scale\s*=\s*([\d.]+)", match[0], re.I)
        if re.search(r"user-scalable\s*=\s*(no|0)\b", match[0], re.I) or (
            limit and float(limit[1].strip(".") or 9) < 2
        ):
            found.append(
                Finding("web.resize-text", "web", "P1", name, text.count("\n", 0, match.start()) + 1,
                        "The viewport tag stops people from zooming to 200%",
                        "Remove `user-scalable=no` and `maximum-scale`.", "viewport", True)
            )  # fmt: skip
    for rule in rules:
        if re.fullmatch(r"[\d.]+(vw|vh|vmin|vmax)", rule.value("font-size"), re.I):
            found.append(
                Finding("web.resize-text", "web", "P2", name, rule.decls["font-size"][1],
                        f"`{rule.selector}` sets its font size only from the window, so browser zoom does not enlarge it",
                        "Mix in a fixed part, like `calc(1rem + 1vw)`.", rule.selector, True)
            )  # fmt: skip
    return found


def check_web(files: dict[str, str]) -> list[Finding]:
    per_file = {name: rules_of(name, text) for name, text in files.items()}
    rules = [rule for items in per_file.values() for rule in items]
    found = check_contrast(rules) + check_target_size(rules) + check_focus(rules) + check_motion(rules)
    for name, text in files.items():
        found += check_zoom(name, text, per_file[name])
    return found
