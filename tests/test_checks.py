import time

import pytest

from ui_review_skill.checks import run
from ui_review_skill.findings import to_dicts
from ui_review_skill.native import check_native
from ui_review_skill.tokens import ConfigError
from ui_review_skill.web import check_web


def css(text):
    return [(f.rule, f.line) for f in check_web({"a.css": text})]


def native(file, text, *platforms):
    return [f.rule for f in check_native(file, text, platforms)]


def test_contrast_below_aa():
    assert css("body { background: #fff }\np {\n  color: #999;\n}") == [("web.contrast", 3)]
    assert css("p { color: #555 }") == []


def test_contrast_large_text_needs_three_to_one():
    pair = "color: #888; background: #fff;"  # 3.54:1
    assert css(f".a {{ {pair} }}") == [("web.contrast", 1)]
    assert css(f".a {{ {pair} font-size: 24px }}") == []
    assert css(f".a {{ {pair} font-size: 19px; font-weight: 700 }}") == []
    assert css(f".a {{ {pair} font-size: 19px }}") == [("web.contrast", 1)]


def test_contrast_skips_what_it_cannot_know():
    assert css(".x { color: #fff }") == []
    assert css(".x { color: #fff; background: url(a.png) #fff }") == []
    assert css("button:disabled { color: #ccc; background: #fff }") == []


def test_contrast_resolves_variables_in_both_themes():
    text = ":root { --t: #222; --p: #fff }\n@media (prefers-color-scheme: dark) { :root { --p: #111 } }\n.x { color: var(--t); background: var(--p) }"
    found = check_web({"a.css": text})
    assert len(found) == 1 and "in the dark theme" in found[0].message


def test_variable_loop_ends():
    assert css(":root { --a: var(--b); --b: var(--a) } p { color: var(--a) }") == []


def test_button_below_24_px():
    assert css(".bar button { width: 20px; height: 20px }") == [("web.target-size", 1)]
    assert css("button { width: 24px; height: 24px }") == []


@pytest.mark.parametrize(
    "good",
    [
        "padding: 4px",
        "min-width: 24px; min-height: 24px",
        "padding: 2px 3px 2px 1px",
        "padding-block: 0; padding: 2px",
    ],
)
def test_padding_and_minimum_count(good):
    assert css(f"button {{ width: 20px; height: 20px; {good} }}") == []


def test_border_box_padding_does_not_count():
    assert css("button { width: 20px; padding: 4px; box-sizing: border-box }") == [("web.target-size", 1)]


def test_icon_inside_button_is_not_the_target():
    assert css("button svg { width: 16px; height: 16px } button::before { width: 4px }") == []


def test_outline_none_needs_a_replacement():
    assert css("button:focus { outline: none }") == [("web.focus-visible", 1)]
    assert css("button { outline: 0 } button:focus-visible { outline: 2px solid }") == []
    assert css("a:focus { outline: none; box-shadow: 0 0 0 2px blue }") == []
    assert css("a:focus:not(:focus-visible) { outline: none }") == []
    assert css("* { outline: none } a:focus-visible { outline: 2px solid }") == [("web.focus-visible", 1)]


def test_motion_needs_a_reduced_path():
    move = "@keyframes s { to { opacity: 0 } } .x { animation: s 1s }"
    assert css(move) == [("web.reduced-motion", 1)]
    assert css(move + "@media (prefers-reduced-motion: reduce) { .x { animation: none } }") == []


def test_blocked_zoom_and_window_sized_text():
    page = '<meta name="viewport" content="width=device-width, user-scalable=no">\n<style>\nh1 { font-size: 5vw }\nh2 { font-size: calc(1rem + 2vw) }\n</style>'
    assert [(f.rule, f.line) for f in check_web({"a.html": page})] == [
        ("web.resize-text", 1),
        ("web.resize-text", 3),
    ]
    assert check_web({"a.html": '<meta name="viewport" content="width=device-width, maximum-scale=5">'}) == []


def test_swiftui_button():
    small = 'Button { go() } label: {\n  Image(systemName: "x").frame(width: 30, height: 30)\n}\n'
    assert native("A.swift", small, "ios") == ["apple.hit-region"]
    assert native("A.swift", small, "macos") == []
    assert native("A.swift", small + ".frame(width: 44, height: 44)", "ios") == []
    assert native("A.swift", 'Button("Save") { }\n  .frame(width: 60, height: 30)', "ios") == [
        "apple.hit-region"
    ]
    assert native("A.swift", "// " + small.replace("\n", " "), "ios") == []
    assert native("A.swift", 'Text("a").font(.system(size: 9))', "ios") == ["apple.text-size"]


def test_compose():
    assert native("A.kt", "Box(Modifier.size(32.dp).clickable { go() })", "android") == [
        "material.touch-target"
    ]
    assert native("A.kt", "IconButton(onClick = {}, modifier = Modifier.size(36.dp)) { }", "android") == [
        "material.touch-target"
    ]
    assert (
        native("A.kt", "Box(Modifier.minimumInteractiveComponentSize().size(32.dp).clickable { })", "android")
        == []
    )
    assert native("A.kt", "Image(Modifier.size(20.dp)); Text(a, fontSize = 12.sp)", "android") == []


def test_android_layout():
    tag = '<ImageButton android:layout_width="{}" android:layout_height="{}" />'
    assert native("res/layout/a.xml", tag.format("32dp", "32dp"), "android") == ["material.touch-target"]
    assert native("res/layout/a.xml", tag.format("0dp", "48dp"), "android") == []
    assert native("res/layout/a.xml", "<!-- " + tag.format("1dp", "1dp") + " -->", "android") == []
    assert native("res/layout/a.xml", '<TextView android:textSize="14dp" />', "android") == [
        "material.scalable-text"
    ]
    assert native("res/values/a.xml", tag.format("32dp", "32dp"), "android") == []


def test_flutter_is_judged_per_platform():
    code = "SizedBox(width: 46, height: 46, child: IconButton(icon: Icon(Icons.add, size: 20)))"
    assert native("a.dart", code, "ios", "android") == ["material.touch-target"]
    code = "GestureDetector(onTap: go, child: Container(width: 20, height: 20))"
    assert native("a.dart", code, "ios", "android") == ["apple.hit-region", "material.touch-target"]
    assert native("a.dart", "Text('a', style: TextStyle(fontSize: 11))", "ios", "android") == [
        "material.text-size"
    ]


def test_xaml_allows_a_low_but_wide_button():
    assert native("A.xaml", '<Button Width="32" Height="32"/>', "windows") == ["fluent.touch-target"]
    assert native("A.xaml", '<Button Width="120" Height="32" Content="Save"/>', "windows") == []
    assert native("A.xaml", '<TextBlock FontSize="10"/>', "windows") == ["fluent.text-size"]


def test_broken_code_stays_fast():
    started = time.monotonic()
    native("a.kt", "Modifier." * 20000, "android")
    native("a.dart", "SizedBox(" * 2000, "ios")
    css("a{" * 20000)
    assert time.monotonic() - started < 15


def test_ids_survive_moved_lines():
    one, two = (to_dicts(check_web({"a.css": gap + "button { width: 9px }"})) for gap in ("", "\n\n"))
    assert one[0]["id"] == two[0]["id"] and one[0]["evidence"] != two[0]["evidence"]


def project(
    tmp_path, config, tokens='{"t": {"$value": "{g}"}, "g": {"$value": "#999"}, "p": {"$value": "#fff"}}'
):
    (tmp_path / "ui-review.toml").write_text(config)
    (tmp_path / "tokens.json").write_text(tokens)
    return tmp_path


def test_token_pair(tmp_path):
    pair = 'tokens = ["tokens.json"]\nplatforms = ["android"]\n[[pairs]]\ntext = "t"\nbackground = "p"\n'
    _, found = run(project(tmp_path, pair))
    assert [(f.rule, f.measured) for f in found] == [("material.contrast", True)]
    assert "2.84:1" in found[0].message
    assert run(
        project(
            tmp_path,
            pair.replace('"t"', '"p"').replace('background = "p"', 'background = "g"') + "large = true\n",
        )
    )[1]


def test_token_errors_are_clear(tmp_path):
    pair = 'tokens = ["tokens.json"]\n[[pairs]]\ntext = "t"\nbackground = "p"\n'
    with pytest.raises(ConfigError, match="refers to itself"):
        run(project(tmp_path, pair, '{"t": {"$value": "{t}"}, "p": {"$value": "#fff"}}'))
    with pytest.raises(ConfigError, match="no token named p"):
        run(project(tmp_path, pair, '{"t": {"$value": "#000"}}'))
    with pytest.raises(ConfigError, match="unknown setting pair"):
        run(project(tmp_path, "pair = 1"))


def test_ignored_files(tmp_path):
    (tmp_path / "old").mkdir()
    (tmp_path / "old" / "a.css").write_text("button { width: 9px }")
    assert len(run(tmp_path)[1]) == 1
    assert run(project(tmp_path, 'ignore = ["old/*"]'))[1] == []
