# 0009. Code directs the interview, the model finds the words

**Choice:** `app/voice/director.py` holds the plan of topics and gives the model one short
instruction per turn, such as "That was thin. Ask for one concrete example."

**Why:** a 3-billion-parameter model that has to plan, judge and talk at once stays on one
subject or jumps around. One small task at a time it does well.

**How it decides:**
- About one topic per two and a half minutes, starting with the candidate's background.
- One to three follow-ups per topic, depending on how much time is left.
- Two "I don't know" answers in a row: change the subject.
- Two good answers in a row make it harder, two thin ones easier (when set to Adaptive).

**Cost:** judging an answer by its length and concrete words is rough. It only steers the next
question. The scores in the report come from the model reading the whole transcript.
