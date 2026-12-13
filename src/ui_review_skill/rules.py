"""The rules that `check` can test, with the official page for each. The same ids are in the rule cards."""

APPLE = "https://developer.apple.com/design/human-interface-guidelines/"
ANDROID = "https://developer.android.com/"
WINDOWS = "https://learn.microsoft.com/en-us/windows/apps/"
WCAG = "https://www.w3.org/WAI/WCAG22/Understanding/"

SOURCES = {
    "web.contrast": WCAG + "contrast-minimum.html",
    "web.target-size": WCAG + "target-size-minimum.html",
    "web.focus-visible": WCAG + "focus-visible.html",
    "web.resize-text": WCAG + "resize-text.html",
    "web.reduced-motion": WCAG + "animation-from-interactions.html",
    "apple.contrast": APPLE + "accessibility",
    "apple.hit-region": APPLE + "buttons",
    "apple.control-size": APPLE + "accessibility",
    "apple.text-size": APPLE + "typography",
    "material.contrast": ANDROID + "guide/topics/ui/accessibility/apps",
    "material.touch-target": ANDROID + "guide/topics/ui/accessibility/apps",
    "material.text-size": ANDROID + "design/ui/mobile/guides/foundations/accessibility",
    "material.scalable-text": ANDROID + "design/ui/mobile/guides/foundations/accessibility",
    "fluent.contrast": WINDOWS + "design/accessibility/accessible-text-requirements",
    "fluent.touch-target": WINDOWS + "develop/input/touch-interactions",
    "fluent.text-size": WINDOWS + "design/signature-experiences/typography",
}
SEVERITIES = ("P0", "P1", "P2", "P3")
