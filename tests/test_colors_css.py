import pytest

from ui_review_skill.colors import contrast, parse_color, ratio_text
from ui_review_skill.css import parse_css, subject, to_px

WHITE = parse_color("#fff")


@pytest.mark.parametrize(
    "text",
    [
        "#f00",
        "#ff0000ff",
        "rgb(255 0 0)",
        "rgba(100%, 0%, 0%, 1)",
        "hsl(0deg 100% 50%)",
        "oklch(62.8% 0.2577 29.23)",
        "Red",
    ],
)
def test_notations_of_red(text):
    assert parse_color(text) == pytest.approx((1, 0, 0, 1), abs=0.01)


def test_unknown_notation_is_none():
    assert parse_color("color-mix(in srgb, red, blue)") is None
    assert parse_color("#12345") is None


def test_contrast_numbers():
    assert contrast(parse_color("#000"), WHITE) == pytest.approx(21)
    assert contrast(parse_color("#767676"), WHITE) >= 4.5 > contrast(parse_color("#777"), WHITE)
    assert contrast(parse_color("rgb(0 0 0 / 0%)"), WHITE) == pytest.approx(1)
    assert ratio_text(4.4999) == "4.49:1"


def test_css_lines_comments_strings_and_nesting():
    rules = parse_css(
        '/* a { }\n*/\n.x {\n  content: "}; /* no */";\n  color: red !important;\n  &:hover, b { top: 0 }\n}\n@media print { p { left: 1px } }'
    )
    assert [(r.selector, r.line, r.at) for r in rules if r.selector] == [
        (".x", 3, ()),
        (".x:hover, .x b", 6, ()),
        ("p", 8, ("@media print",)),
    ]
    assert rules[0].decls["color"] == ("red", 5)
    assert rules[0].value("content") == '"}; /* no */"'


def test_deep_nesting_stays_small():
    rules = parse_css("a, b {" * 5000)
    assert len(rules) == 5000
    assert max(len(rule.selector) for rule in rules) <= 5000


def test_selector_subject_and_units():
    assert subject(".bar > a.icon:not(.x, .y)") == "a.icon:not(.x, .y)"
    assert (to_px("1.5rem"), to_px("18pt"), to_px("50%"), to_px("12")) == (24, 24, None, None)
