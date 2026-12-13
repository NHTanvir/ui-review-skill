# ui-review-skill — AI UI review skill for iOS, Android, Windows and web, with a PR-ready report

[![CI](https://github.com/NHTanvir/ui-review-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/NHTanvir/ui-review-skill/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

An agent skill and a command line tool for people who ship one app to several platforms. It finds out which platforms your project targets, gives the agent only the rules for those, checks the basics in code, and writes a report that a pull request can track.

## Install

The skill:

```
npx skills add NHTanvir/ui-review-skill
```

Or copy `skills/ui-review/` into `.claude/skills/`. The command line tool needs Python 3.11 or newer and has no other dependencies:

```
pip install git+https://github.com/NHTanvir/ui-review-skill
```

## Use

Ask your agent: "Review the UI of this app and write a report for the pull request." Or run the steps yourself. This is a small Flutter project with one 36 by 36 button:

```
$ ui-review-skill detect .
ios      cards/apple.md   pubspec.yaml (Flutter, ios/)
android  cards/material.md   pubspec.yaml (Flutter, android/)

$ ui-review-skill check .
lib/toolbar.dart:1: P2 apple.hit-region [ios, heuristic] Flutter IconButton is 36 by 36; the minimum is 44 by 44 pt
    Give the tappable area 44 by 44 pt; the visible shape can stay small.
lib/toolbar.dart:1: P2 material.touch-target [android, heuristic] Flutter IconButton is 36 by 36; the minimum is 48 by 48 dp
    Give the tappable area 48 by 48 dp; the visible shape can stay small.
2 findings for ios, android
```

Save the run and turn it into Markdown:

```
$ ui-review-skill check . --save run.json
$ ui-review-skill report run.json --save review.json
## UI review

2 new, 0 still open, 0 fixed. Platforms: ios, android.

### New (2)

| Severity | Platform | Rule | Where | Problem | Fix |
|---|---|---|---|---|---|
| P2 | ios | [`apple.hit-region`](https://developer.apple.com/design/human-interface-guidelines/buttons) | `lib/toolbar.dart:1` | Flutter IconButton is 36 by 36; the minimum is 44 by 44 pt (heuristic) | Give the tappable area 44 by 44 pt; the visible shape can stay small. |
| P2 | android | [`material.touch-target`](https://developer.android.com/guide/topics/ui/accessibility/apps) | `lib/toolbar.dart:1` | Flutter IconButton is 36 by 36; the minimum is 48 by 48 dp (heuristic) | Give the tappable area 48 by 48 dp; the visible shape can stay small. |
```

Next time, add `--previous review.json`. Each finding is then new, still open or fixed. A finding keeps its id when its line moves.

[examples/shop.html](examples/shop.html) has one of each web problem, and [examples/ui-review.toml](examples/ui-review.toml) shows the settings.

## Options

| Command | Option | Meaning |
|---|---|---|
| `detect [PATH]` | `--json` | Print JSON |
| `check [PATH]` | `--platform NAME` | Use `ios`, `macos`, `android`, `windows` or `web` instead of detecting. Can be repeated |
| | `--config FILE` | Settings file. Default: `ui-review.toml` in the project |
| | `--min-severity P2` | Leave out less important findings. Default: `P3`, which shows all |
| | `--json`, `--save FILE` | Print JSON, or write it to a file |
| `report RUN` | `--previous FILE` | The `review.json` of the last time |
| | `--save FILE` | Write the merged `review.json` |

| Exit code | Meaning |
|---|---|
| 0 | No findings, or the report was written |
| 1 | `check` found something, or `detect` found no platform |
| 2 | Wrong use, or a file that cannot be read |

## What `check` tests

| Check | Reads | Rule |
|---|---|---|
| Contrast | CSS, token pairs | 4.5:1, or 3:1 for large text |
| Tap target | CSS, SwiftUI, Compose, Android XML, Flutter, XAML | Web 24 by 24 CSS px, iOS 44 by 44 pt, macOS 20 by 20 pt, Android 48 by 48 dp, Windows 40 by 40 epx (or 32 high when 120 wide) |
| Focus | CSS | `outline: none` needs a visible replacement |
| Text size | SwiftUI, UIKit, Compose, Android XML, Flutter, XAML | iOS 11 pt, macOS 10 pt, Android 12 sp, Windows 12 px |
| Zoom | HTML, CSS | No blocked zoom, no text sized only from the window |
| Motion | CSS | Movement needs a `prefers-reduced-motion` style |

Each finding says `measured` or `heuristic`. Measured means that the numbers come straight from your code. Heuristic means that a pattern matched, and somebody should look. The other rules in the [rule cards](skills/ui-review/cards) need judgment and are for the agent. Each card is our own wording with a link to the official page.

## When to use something else

Use this one when your app ships beyond Apple platforms, or when you want checks for CI and a report for the pull request. If you build mainly for Apple platforms and want deep coverage of the Human Interface Guidelines, use [apple-design-skill](https://github.com/dickwu/apple-design-skill). To test a running web page in a browser, use a tool such as [axe-core](https://github.com/dequelabs/axe-core).

## Questions

### What is the minimum tap target size on iOS, Android and the web?

Apple asks for a hit region of [44 by 44 pt](https://developer.apple.com/design/human-interface-guidelines/buttons) for buttons, and Android for [48 by 48 dp](https://developer.android.com/guide/topics/ui/accessibility/apps). On the web, [WCAG 2.2 AA](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html) asks for 24 by 24 CSS px. The web rule has exceptions: enough space around the target, links in a sentence, another control for the same job, unchanged browser controls, and sizes that are essential.

### How do I review a Flutter app's UI for both iOS and Android?

Run `ui-review-skill check .` in the project. It sees the `ios/` and `android/` folders and tests each size against both platforms, so a 46 by 46 button is fine on iOS and gets a finding for Android.

### How do I check the color contrast of design tokens in CI?

List your token files and the pairs to test in `ui-review.toml`, then run `ui-review-skill check .`. It reads Design Tokens JSON with aliases, and CSS custom properties. The exit code is 1 when a pair is too weak.

### How do I get a design review from Claude Code as a PR comment?

Install the skill and ask for a review. The agent adds its own findings to those of `check` and writes `review.md`. You can post that file with `gh pr comment --body-file review.md`.

## Limits

- It reads source files. It does not open your app or a browser, and it does not look at screenshots; your agent can do that.
- Sass, Less, Tailwind classes, inline styles, CSS-in-JS and React Native styles are not checked. Run it on your compiled CSS.
- A text colour without a background is only tested for plain elements such as `p`, against the page background.
- The Swift, Kotlin, Dart and XAML checks are patterns, not parsers. They were tested on small samples, not on large real apps, and they miss sizes that come from variables.
- WCAG has no smallest font size, so there is no such check for the web.
- Passing every check does not mean that an app is accessible or meets WCAG. Test with people and with a screen reader.

## Contributing

```
pip install -e ".[dev]"
ruff check .
pytest
```

A new rule needs an official page that really says it. Write it in your own words.

## License

[MIT](LICENSE). Apple, Google, Microsoft and the W3C have nothing to do with this project.
