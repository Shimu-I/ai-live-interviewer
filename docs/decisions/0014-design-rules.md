# 0014. The design rules every page follows

- **Colours have jobs, not names** (`frontend/src/index.css`): page, surface, ink, muted, brand,
  warn, bad. Light and dark are two lists of values for the same jobs.
- **Chart colours are checked, not guessed:** the two series colours were run through a
  colour-blindness and contrast check for both themes. A line style or label always repeats
  what the colour says, and each chart can be read as a table.
- **One font,** Plus Jakarta Sans, served from this app, so no request goes to a font service.
- **One main action per screen.** On the setup page it stays in view with a summary of what
  you've chosen.
- **Movement means something:** the robot's face shows whose turn it is. People who ask their
  system for less motion get less motion.
- **Nothing invented:** no made-up user counts, reviews, or "confidence" score.
