# 0015. Which questions are saved, and how a new answer is judged

**Choice:** when a report is written, every answer under 70 becomes a practice question
(`app/services/practice.py`). A new answer is judged on its own by a short prompt whose reply has
to follow a fixed structure. From 75 on, the question counts as done.

**Why under 70:** the report calls 60 to 74 "acceptable". Saving only the failures would hide
the answers that are easiest to turn into good ones.

**Rules in code, not in the prompt**
- Writing a report again replaces its questions, except those you worked on or bookmarked.
- The same question isn't saved twice, whatever its punctuation.
- An answer under eight words can't score above 35.
- A spoken answer is shown as text before it's judged, because speech recognition mishears.

**Made-up facts:** the stronger version may only use what you said, with [brackets] where a
number is missing. The small local model doesn't always follow that, so read it as a direction,
not as text to learn by heart.

**Privacy:** the sound of a practice answer is turned into text and not kept. Deleting an
interview deletes its questions; ones you worked on stay, without what was said in the interview.
