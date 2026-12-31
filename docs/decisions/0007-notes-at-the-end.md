# 0007. Changing notes go at the end of the prompt

**Choice:** the instructions and the conversation stay word-for-word the same between turns.
Anything that changes, such as the time left, is added after them.

**Why:** Ollama remembers what it has already read, but only up to the first difference. The
time note used to sit near the top, so the whole interview was read again every turn.

**Measured with llama3.2:** 2.0, 3.0 and 3.4 seconds over three turns with the note at the
top; 1.9, 1.2 and 1.1 with it at the end.

**Two related fixes:** every call now asks for the same memory size, because a different one
makes Ollama reload the model. And very long interviews drop old turns in blocks, not one at
a time, for the same reason.
