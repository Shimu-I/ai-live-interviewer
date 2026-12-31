"""Made-up people and what they say. Fixed, so two runs can be compared."""

INTERVIEWS = [
    {
        "role": "Data Scientist",
        "resume": "Nadia. Data analyst at a telecom company. Built a churn model with gradient boosting in Python. Made a weekly sales dashboard in Power BI. Thesis on time series forecasting of electricity demand.",
        "answers": [
            "I studied statistics, and for the last two years I've been a data analyst at a telecom company, mostly working on customer churn.",
            "I built a churn model with gradient boosting. Recall went from sixty to eighty percent, because we added the call center data, which nobody had used before.",
            "I'm not sure, honestly. I don't remember.",
            "It was fine.",
            "We compared it with a simple logistic regression first. The simple one was easier to explain, but it missed a lot of customers with short contracts.",
            "Um, I would probably watch the input data every week and compare it with the training data, and keep a small group that we don't call.",
        ],
    },
    {
        "role": "Product Manager",
        "resume": "Tom. Two years as a product manager for a food delivery app. Launched group orders. Before that, customer support lead.",
        "answers": [
            "I started in customer support and moved into product two years ago, at a food delivery app.",
            "We launched group orders. It took four months, and about nine percent of orders used it after the first quarter.",
            "Engineering wanted to rebuild the payment part first, and sales wanted the launch before summer. I cut the scope so that both could happen.",
            "Can you explain what you mean by that?",
            "I looked at support tickets every Monday, because that is where people tell you what hurts.",
        ],
    },
    {
        "role": "Data Scientist",
        "job": """About us: Nordlys is a fast growing energy company. We offer a pension and free lunch.
- Forecast electricity demand for 400,000 households with time series models
- Design and read A/B tests with the product team
- Build pipelines in Airflow and dbt
- Present findings to people without a technical background""",
        "resume": """Data analyst, telecom company
- Built a churn model with gradient boosting that the support team uses
- Made a weekly sales dashboard in Power BI for managers
Thesis: forecasting electricity demand with LSTM networks""",
        "answers": [
            "I'm a data analyst at a telecom company, and I'd like to do more modelling.",
            "I don't know, to be honest.",
            "I really don't know that either.",
            "I'm not sure. I don't know.",
            "Sorry, I don't know.",
            "I don't know. Maybe I would ask a colleague.",
        ],
    },
]

_ASK = [
    "Tell me about a model you built.", "How did you know it was good enough?", "What went wrong along the way?",
    "How would you notice it getting worse after launch?",
]
_SAY = {
    "strong": [
        "I built a churn model for a telecom company with two million customers. I used gradient boosting on usage, billing and call center data, and the support team opened its list every morning.",
        "We chose recall at a fixed number of calls, because a missed customer costs about ten times more than a needless call. On the last three months, which the model had never seen, recall went from sixty to eighty percent. Then an A/B test showed eleven percent fewer cancellations.",
        "The first version looked too good. I found that one column was only filled in after a customer cancelled, so the model was reading the answer. I removed it, and wrote a check that compares when each column gets its value with the prediction date.",
        "Three things. Each week I compare the inputs with the training data. I keep a group of two percent that nobody calls, so I can measure the real effect. And if recall falls under seventy percent, it alerts me and we retrain.",
    ],
    "mixed": [
        "I made a model that predicts which customers leave. It used Python and gradient boosting.",
        "We looked at accuracy and recall, and they were pretty good. I think recall was around eighty percent.",
        "The data was messy, so cleaning it took a long time. We fixed it step by step.",
        "I would check the results regularly and retrain the model if they got worse.",
    ],
    "weak": [
        "Um, I did some machine learning at university, like, a project.",
        "It worked, I guess. The teacher liked it.",
        "Nothing really.",
        "I don't know.",
    ],
}
REPORTS = {name: [pair for ask, say in zip(_ASK, answers) for pair in (("AI", ask), ("USER", say))] for name, answers in _SAY.items()}
