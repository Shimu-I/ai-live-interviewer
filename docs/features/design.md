# Design and accessibility

**What you see.** One green look, light or dark, that fits a phone and a desktop. The robot follows your
pointer, moves its mouth to the sound, and shows whether it listens, thinks or speaks.

**How it works.** Colours, sizes and spacing are defined once in `frontend/src/index.css` and shared
parts are in `components/ui.tsx`. If your system asks for less motion, the animations stop. Every
page is checked automatically for contrast, labels and width, in light and dark.

**In the code:** `frontend/src/components/`, `frontend/e2e/`.
**Decision:** [0014](../decisions/0014-design-rules.md)
