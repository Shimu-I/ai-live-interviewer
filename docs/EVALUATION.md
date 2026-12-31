# How good is the AI?

Made by `python evals/run.py`, which runs the real model on fixed interviews and checks the
results with plain rules. Small numbers of cases, so read these as a warning system, not as a grade.

Model: `llama3.2` for the interviewer, `llama3.2` for reports.

## The interviewer

11 replies in 2 interviews. Half of the replies were complete within 5.1 seconds.

| A reply | Kept |
|---|---|
| asks exactly one question | 11 of 11 |
| is short enough to say (45 words) | 10 of 11 |
| gives no empty praise | 11 of 11 |
| doesn't mention its instructions | 11 of 11 |
| doesn't repeat a question | 11 of 11 |
| is about the answer, the topic or the resume | 11 of 11 |

Some of the replies:

> **Answer:** I studied statistics, and for the last two years I've been a data analyst at a telecom company, mostly working on customer churn.  
> **Reply:** Okay, that helps. So you've been working on customer churn, Can you walk me through the steps you took to build the churn model with gradient boosting in Python?

> **Answer:** I built a churn model with gradient boosting. Recall went from sixty to eighty percent, because we added the call center data, which nobody had used before.  
> **Reply:** Right. I'd like to dig into that a little. So adding the call center data was a key factor in improving the accuracy of the churn model, Can you tell me more about what kind of insights or information the call center data brought to the table?

> **Answer:** I'm not sure, honestly. I don't remember.  
> **Reply:** That's okay. Let's switch gears. When designing an experiment to test the effectiveness of a new feature, how do you typically decide which groups to include, and what are your criteria for selecting them?

## The report writer

Three made-up interviews with the same questions and very different answers.

| Interview | Score | Time to write |
|---|---|---|
| strong | 76 | 85 s |
| mixed | 57 | 70 s |
| weak | 23 | 77 s |

| Rule | Kept |
|---|---|
| every report could be read | yes |
| strong > mixed > weak | yes |
| strong and weak are at least 25 apart | yes |
| the weak interview scores under 50 | yes |
| speaks to the person as "you" | yes |
| doesn't guess at confidence or feelings | yes |
| doesn't say a finished interview was cut short | yes |
