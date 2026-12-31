# 0023. One menu around every page, and a size that grows with the screen

**The problem.** The menu was at the side on most pages, along the top on the start page and in the
interview, and it scrolled away there. On a 1920 pixel screen the pages stayed as small as on a laptop.

**The menu.** `Shell` in `frontend/src/components/Shell.tsx` is now the frame around every page. The
bar at the top is drawn once and stays while the page inside it changes. On a phone the links are along
the bottom, where a thumb reaches them. During an interview the same links ask first: the interview
page tells the menu how, with `setAskFirst`.

**The size.** All sizes are in `rem`, so one rule in `index.css` changes everything together: the
normal size up to 1280 pixels wide, a quarter larger at 1920, and at most half larger. The height of the
window counts too, so a low window doesn't get a page that is too tall. It starts from the browser's own
text size, so a larger setting there still works.

**What we gave up.** The menu at the side had room for the account's name. That is now shown when you
point at the log out button.

**Checked by** `frontend/e2e/pages.spec.ts`: the menu is at the same spot on six pages before and after
scrolling, and the robot doesn't cover the question at six screen sizes.
