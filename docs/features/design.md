# Design and accessibility

**What you see.** One green look, light or dark, that fits a phone and a desktop. The robot follows your
pointer, moves its mouth to the sound, and shows whether it listens, thinks or speaks.

The menu is one bar that stays at the top of every page, and along the bottom on a phone. On a large
screen everything is larger.

Every page starts with the same green stage and uses the same cards, tiles and tabs. Each interviewer has
a colour of their own.

**How it works.** Colours, sizes and spacing are defined once in `frontend/src/index.css` and shared
parts are in `components/ui.tsx`. If your system asks for less motion, the animations stop. Every
page is checked automatically for contrast, labels and width, in light and dark.

**In the code:** `frontend/src/components/`, `frontend/e2e/`.
**Decisions:** [0014](../decisions/0014-design-rules.md), [0023](../decisions/0023-one-frame-that-grows.md), [0024](../decisions/0024-shared-parts.md)
