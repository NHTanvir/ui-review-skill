"""Read CSS colours and measure WCAG contrast."""

from __future__ import annotations

import math
import re

Color = tuple[float, float, float, float]  # sRGB red, green, blue and alpha, each 0 to 1

NAMES = {
    "black": "#000000", "silver": "#c0c0c0", "gray": "#808080", "grey": "#808080", "white": "#ffffff",
    "maroon": "#800000", "red": "#ff0000", "purple": "#800080", "fuchsia": "#ff00ff", "green": "#008000",
    "lime": "#00ff00", "olive": "#808000", "yellow": "#ffff00", "navy": "#000080", "blue": "#0000ff",
    "teal": "#008080", "aqua": "#00ffff", "orange": "#ffa500", "transparent": "#00000000",
}  # fmt: skip
CALL = re.compile(r"(rgba?|hsla?|oklch|oklab)\(([^()]*)\)", re.I)


def parse_color(text: str) -> Color | None:
    """Return the colour, or None when this reader does not know the notation."""
    text = text.strip().lower()
    text = NAMES.get(text, text)
    if match := re.fullmatch(r"#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})", text):
        digits = match[1]
        if len(digits) < 5:
            digits = "".join(digit * 2 for digit in digits)
        parts = [int(digits[i : i + 2], 16) / 255 for i in range(0, len(digits), 2)]
        return (parts[0], parts[1], parts[2], parts[3] if len(parts) == 4 else 1.0)
    if match := CALL.fullmatch(text):
        return _call(match[1], match[2])
    return None


def _call(name: str, arguments: str) -> Color | None:
    parts = [part for part in re.split(r"[\s,/]+", arguments.strip()) if part]
    if len(parts) not in (3, 4):
        return None
    try:
        alpha = _number(parts[3], 1) if len(parts) == 4 else 1.0
        if name.startswith("rgb"):
            red, green, blue = (_number(part, 255) / 255 for part in parts[:3])
        elif name.startswith("hsl"):
            red, green, blue = _hsl(_angle(parts[0]), _number(parts[1], 1), _number(parts[2], 1))
        elif name == "oklch":
            chroma, hue = _number(parts[1], 0.4), math.radians(_angle(parts[2]))
            red, green, blue = _oklab(_number(parts[0], 1), chroma * math.cos(hue), chroma * math.sin(hue))
        else:
            red, green, blue = _oklab(_number(parts[0], 1), _number(parts[1], 0.4), _number(parts[2], 0.4))
    except ValueError:
        return None
    return (_clamp(red), _clamp(green), _clamp(blue), _clamp(alpha))


def _clamp(value: float) -> float:
    return min(1.0, max(0.0, value))


def _number(text: str, whole: float) -> float:
    return float(text[:-1]) / 100 * whole if text.endswith("%") else float(text)


def _angle(text: str) -> float:
    for unit, factor in (("deg", 1), ("grad", 0.9), ("rad", 180 / math.pi), ("turn", 360)):
        if text.endswith(unit):
            return float(text[: -len(unit)]) * factor
    return float(text)


def _hsl(hue: float, saturation: float, lightness: float) -> tuple[float, ...]:
    saturation, lightness = _clamp(saturation), _clamp(lightness)

    def channel(n: int) -> float:
        k = (n + hue / 30) % 12
        return lightness - saturation * min(lightness, 1 - lightness) * max(-1, min(k - 3, 9 - k, 1))

    return channel(0), channel(8), channel(4)


def _oklab(lightness: float, a: float, b: float) -> tuple[float, ...]:
    long = (lightness + 0.3963377774 * a + 0.2158037573 * b) ** 3
    medium = (lightness - 0.1055613458 * a - 0.0638541728 * b) ** 3
    short = (lightness - 0.0894841775 * a - 1.2914855480 * b) ** 3
    linear = (
        4.0767416621 * long - 3.3077115913 * medium + 0.2309699292 * short,
        -1.2684380046 * long + 2.6097574011 * medium - 0.3413193965 * short,
        -0.0041960863 * long - 0.7034186147 * medium + 1.7076147010 * short,
    )
    return tuple(12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055 for c in linear)


def over(top: Color, bottom: Color) -> Color:
    """Paint a see-through colour on an opaque one."""
    alpha = top[3]
    red, green, blue = (top[i] * alpha + bottom[i] * (1 - alpha) for i in range(3))
    return (red, green, blue, 1.0)


def luminance(color: Color) -> float:
    red, green, blue = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in color[:3])
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(text: Color, background: Color) -> float:
    """WCAG contrast ratio, 1 to 21. The background must be opaque."""
    lighter, darker = sorted((luminance(over(text, background)), luminance(background)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def ratio_text(ratio: float) -> str:
    """Round down, so that 4.499 is never shown as a passing 4.50."""
    return f"{math.floor(ratio * 100 + 1e-9) / 100:.2f}:1"
