# Android and Material rule cards

The wording is our own. Open the link before you argue about a detail.

- [material.touch-target] Touch targets are at least 48 by 48 dp, even if the drawn part is smaller. Source: <https://developer.android.com/guide/topics/ui/accessibility/apps>
- [material.touch-overlap] Compose widens the touch area of small clickable parts. Give them 48 dp of room, or neighbours can overlap. Source: <https://developer.android.com/develop/ui/compose/accessibility/api-defaults>
- [material.contrast] Text needs 4.5:1. From 18 sp, or 14 sp in bold, 3:1 is enough. Source: <https://developer.android.com/guide/topics/ui/accessibility/apps>
- [material.non-text-contrast] Icons and other parts that are not text need 3:1 against what is behind them. Source: <https://developer.android.com/design/ui/mobile/guides/foundations/accessibility>
- [material.text-size] Body text is 12 sp or larger. Source: <https://developer.android.com/design/ui/mobile/guides/foundations/accessibility>
- [material.scalable-text] Give text sizes in sp, so that they follow the font size people choose. Source: <https://developer.android.com/design/ui/mobile/guides/foundations/accessibility>
- [material.color-alone] Back up colour with a shape, a position, a pattern or words. Source: <https://developer.android.com/guide/topics/ui/accessibility/principles>
- [material.labels] Describe icons and images for TalkBack, and set the description of pure decoration to null. Source: <https://developer.android.com/guide/topics/ui/accessibility/principles>
- [material.gesture-alternative] Anything a swipe or a long press does can also be done in another way, such as a button. Source: <https://developer.android.com/design/ui/mobile/guides/foundations/accessibility>
- [material.edge-to-edge] Draw behind the system bars, but keep tap and drag targets out of the system gesture areas. Source: <https://developer.android.com/design/ui/mobile/guides/layout-and-content/edge-to-edge>
- [material.system-bar-icons] Choose the icon style of the status bar so that its icons stay readable on your content. Source: <https://developer.android.com/design/ui/mobile/guides/foundations/system-bars>
- [material.back] Support predictive back, so that people see where the gesture leads before they finish it. Source: <https://developer.android.com/design/ui/mobile/guides/patterns/predictive-back>
- [material.navigation-bar] A navigation bar holds three to five destinations of equal weight, the same ones on every screen. Source: <https://developer.android.com/develop/ui/compose/components/navigation-bar>
- [material.snackbar] Use a snackbar for short news that should not interrupt, such as a delete with Undo. Source: <https://developer.android.com/develop/ui/compose/components/snackbar>
- [material.dialog] A dialog interrupts. Keep it for a confirmation or input that the task really needs. Source: <https://developer.android.com/develop/ui/compose/components/dialog>
- [material.permission] Ask for a permission when its feature is used, let people say no, and keep the rest of the app working. Source: <https://developer.android.com/training/permissions/requesting>
- [material.theme] Support light and dark, and bring your own colours for when dynamic colour is not available. Source: <https://developer.android.com/design/ui/mobile/guides/styles/themes>
- [material.adaptive] Let the layout follow the window size, which can change at any time, not the device type. Source: <https://developer.android.com/develop/ui/compose/layouts/adaptive>
- [material.button-emphasis] Use a filled button for the main action, and outlined or text buttons for the rest. Source: <https://developer.android.com/develop/ui/compose/components/button>
