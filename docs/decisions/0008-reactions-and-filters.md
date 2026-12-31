# 0008. Instant reactions, and rules enforced in code

**Choice:** a short reaction ("Okay, got it.") plays the moment you finish, while the real
reply is still being written. Rules that matter are enforced in code as well as in the prompt.

**Why:** a small model on a normal processor needs a few seconds. People fill that gap with
small sounds, and silence there is what feels robotic.

**What the code enforces**, because a small model doesn't reliably follow instructions:
- One question per turn. Writing stops at the first question mark.
- No empty praise ("That's a great approach").
- No second reaction after the first, and no reaction used twice in a row.

**A lesson:** example dialogues in the prompt leaked. The model told a candidate about a
"recommendation service" that only existed in the example. The prompt now shows only generic
questions.

**Cost:** the reaction is chosen by simple rules, so now and then it won't quite fit.
