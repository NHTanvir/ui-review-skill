---
name: ui-review
description: Reviews the UI of an app against the guidelines of the platforms it ships to (iOS, macOS, Android, Windows, web) and writes a report that a pull request can track. Use when asked to review a screen, check accessibility, contrast, tap targets, focus or text size, or prepare a design review of a Flutter, SwiftUI, Compose, XAML, Electron, Tauri or web project.
---

# UI review

Review only. Do not change the UI unless the user asks for it.

## 1. Find the platforms

```
ui-review-skill detect .
```

If the command is missing, ask the user before you install it with `pip install git+https://github.com/NHTanvir/ui-review-skill`. You can also work without it: look at the project files yourself, skip step 3 and say so in your answer.

Read only the rule cards that `detect` names:

- iOS and macOS: [cards/apple.md](cards/apple.md)
- Android: [cards/material.md](cards/material.md)
- Windows: [cards/fluent.md](cards/fluent.md)
- Web: [cards/web.md](cards/web.md)

An app for several platforms gets separate findings for each. Never judge an Android screen by an Apple rule.

## 2. Keep the last review

If the project already has a `review.json`, it is the last review. Do not overwrite it before step 5.

## 3. Run the checks

```
ui-review-skill check . --save run.json
```

Exit code 0 means no findings, 1 means findings, 2 means a wrong path or setting. Open the code behind each finding marked `heuristic`. Remove it from `run.json` if it is wrong, and tell the user which ones you removed. Findings marked `measured` come straight from values in the code.

## 4. Add what needs judgment

Look at the screens or screenshots and go through the cards. Add a finding to `findings` in `run.json` only when you can point at a file and line or at a part of a screenshot:

```json
{
  "id": "onboarding-no-way-out",
  "severity": "P1",
  "platform": "ios",
  "rule": "apple.modal-exit",
  "kind": "judgment",
  "evidence": "Onboarding.swift:31",
  "message": "The full-screen onboarding cannot be closed",
  "fix": "Add a Close button to the toolbar."
}
```

- Reuse the `id` of a problem that is already in `review.json`.
- A judgment finding stays open until you add it with `"status": "fixed"`. Do that only after you checked the fix.
- Choose the severity with [reference/severity.md](reference/severity.md).

## 5. Write the report

```
ui-review-skill report run.json --previous review.json --save review.json > review.md
```

Leave out `--previous` the first time. Show `review.md` to the user. Post it on a pull request only if the user asks.
