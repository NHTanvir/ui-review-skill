# Windows and Fluent rule cards

epx means effective pixels, the unit of XAML sizes. The wording is our own.

- [fluent.touch-target] A touch target is at least 40 by 40 epx, or 32 epx high when it is at least 120 epx wide. Source: <https://learn.microsoft.com/en-us/windows/apps/develop/input/touch-interactions>
- [fluent.touch-first] For an app mainly used by touch, go up to 44 by 44 epx with 4 epx of visible space between targets. Source: <https://learn.microsoft.com/en-us/windows/apps/develop/input/touch-interactions>
- [fluent.text-size] Text is at least 12 px in regular or 14 px in semibold. Source: <https://learn.microsoft.com/en-us/windows/apps/design/signature-experiences/typography>
- [fluent.sentence-case] Write all interface text in sentence case, titles too. Source: <https://learn.microsoft.com/en-us/windows/apps/design/signature-experiences/typography>
- [fluent.contrast] Text needs 4.5:1. Logos and the text of inactive controls are exempt. Source: <https://learn.microsoft.com/en-us/windows/apps/design/accessibility/accessible-text-requirements>
- [fluent.contrast-themes] Map your brushes to the SystemColor resources, so that contrast themes keep working. Source: <https://learn.microsoft.com/en-us/windows/apps/design/accessibility/high-contrast-themes>
- [fluent.color-alone] Do not use colour as the only way to tell something. Source: <https://learn.microsoft.com/en-us/windows/apps/design/accessibility/accessibility-checklist>
- [fluent.names] Give images and controls without text an accessible name, so that Narrator can announce them. Source: <https://learn.microsoft.com/en-us/windows/apps/design/accessibility/accessibility-checklist>
- [fluent.tab-order] Check the tab order, and make custom controls work from the keyboard. Source: <https://learn.microsoft.com/en-us/windows/apps/design/accessibility/accessibility-checklist>
- [fluent.f6-panes] In a window with several panes, let F6 jump between them. Source: <https://learn.microsoft.com/en-us/windows/apps/design/accessibility/keyboard-accessibility>
- [fluent.accelerators] Give common actions a keyboard shortcut, and show it in the menu item or the tooltip. Source: <https://learn.microsoft.com/en-us/windows/apps/develop/input/keyboard-accelerators>
- [fluent.dialog-safe-button] Every dialog has a safe button, such as Cancel or Close, that changes nothing. Source: <https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/dialogs-and-flyouts/dialogs>
- [fluent.dialog-buttons] Name dialog buttons after the answer, such as Allow and Block. Source: <https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/dialogs-and-flyouts/dialogs>
- [fluent.inline-errors] Show a validation error next to its field, not in a dialog. Source: <https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/dialogs-and-flyouts/dialogs>
- [fluent.progress] Show a percentage when the length is known. For unknown waits, use a bar if people can go on working and a ring if they cannot. Source: <https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/progress-controls>
- [fluent.navigation] Use top navigation for five or fewer equal sections, and left navigation for five to ten. Source: <https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/navigationview>
- [fluent.corners] Round windows, flyouts and dialogs by 8 px, and controls inside a page by 4 px. Source: <https://learn.microsoft.com/en-us/windows/apps/design/signature-experiences/geometry>
- [fluent.window-sizes] Check the layout below 640 px, up to 1007 px, and from 1008 px. Source: <https://learn.microsoft.com/en-us/windows/apps/design/layout/screen-sizes-and-breakpoints-for-responsive-design>
- [fluent.tooltips] Use tooltips sparingly. Text that the task needs belongs on the page. Source: <https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/tooltips>
