# How good is the AI?

Made by `python evals/run.py`, which runs the real model on fixed interviews and checks the
results with plain rules. Small numbers of cases, so read these as a warning system, not as a grade.

Model: `llama3.2` for the interviewer, `llama3.2` for reports.

## The interviewer

11 replies in 2 interviews. Half of the replies were complete within 4.5 seconds.

| A reply | Kept |
|---|---|
| asks exactly one question | 11 of 11 |
| is short enough to say (45 words) | 11 of 11 |
| gives no empty praise | 11 of 11 |
| doesn't mention its instructions | 11 of 11 |
| doesn't repeat a question | 11 of 11 |
| is about the answer, the topic or the resume | 11 of 11 |

Some of the replies:

> **Answer:** I studied statistics, and for the last two years I've been a data analyst at a telecom company, mostly working on customer churn.  
> **Reply:** Mm, I see. So, you've been working on customer churn at a telecom company - can you walk me through a specific project you worked on, and what insights you gained from it?

> **Answer:** I built a churn model with gradient boosting. Recall went from sixty to eighty percent, because we added the call center data, which nobody had used before.  
> **Reply:** So, adding call center data improved recall from 60 to 80 percent - how did you incorporate that data into your model, specifically with gradient boosting?

> **Answer:** I'm not sure, honestly. I don't remember.  
> **Reply:** That's fine. How would you design an experiment to test the effectiveness of a new machine learning algorithm on a real-world dataset, without a control group to compare against?

## The report writer

Three made-up interviews with the same questions and very different answers.

| Interview | Score | Time to write |
|---|---|---|
| strong | 76 | 99 s |
| mixed | 57 | 72 s |
| weak | 23 | 73 s |

| Rule | Kept |
|---|---|
| every report could be read | yes |
| strong > mixed > weak | yes |
| strong and weak are at least 25 apart | yes |
| the weak interview scores under 50 | yes |
| speaks to the person as "you" | yes |
| doesn't guess at confidence or feelings | yes |
| doesn't say a finished interview was cut short | yes |
