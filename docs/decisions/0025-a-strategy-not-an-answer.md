# 0025. A strategy, not an answer, and who writes which part

**Choice:** the flow and the text of its steps are fixed in code. The local model only adds short cues.

**What we tried first,** with Llama 3.2 (3B) on the same questions:

| The model was asked for | What came back |
|---|---|
| A hint for every step | Empty or unusable |
| The hint rewritten for this question | Good for half; for the rest it copied our own text |
| The same, without showing our text | Vague, and not about the step ("Describe the situation in detail") |
| Two or three cues of a few words | Concrete and on the subject. **Kept** |

Two more changes made the cues fit: the model is told what the person talked about (before that it
suggested medical images to someone who had built a churn model), and it gets one question at a time
(with two, both got the same cues).

**What the code throws away:** cues with "I", "my" or "we" (an answer to recite), numbers nobody mentioned, long
ones, repeats, and anything from the example in the instructions.

**Cost:** about ten seconds for each question, after the report can already be read. Cues can still be
general. The steps don't depend on them.
