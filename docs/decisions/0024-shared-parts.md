# 0024. Every page is built from the same parts

**The problem.** Pages were made one after another, so some had a green panel at the top, some only a
title, and the same kind of choice looked different from page to page.

**The parts.** Before adding a new look, use one of these:

| Part | For | Where |
|---|---|---|
| `Banner` | the top of a page: title, one line, the main thing to do | `components/Stage.tsx` |
| `Stage` | any panel where the robot is, such as the interview itself | `components/Stage.tsx` |
| `EmptyStage` | a page with nothing in it yet, and a wrong address | `components/Stage.tsx` |
| `Card` | everything else, with an icon next to its title | `components/ui.tsx` |
| `Tiles` | choosing one of a few things, each with a picture | `components/Tiles.tsx` |
| `Tabs` | showing one part of a page | `components/ui.tsx` |

**The stage is dark in both themes.** It sets the dark colours for what's inside it, so buttons and text
on it need no colours of their own.

**The interviewers' colours** come from turning the hue of one picture (`Robot`, `who`), so there is one
picture to load and the face still moves. The name is always there too, so nobody has to tell them
apart by colour.

**Movement** in the stage is slow and only decoration. It stops for people who ask for less motion.
