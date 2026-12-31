"""The roles you can practise for, and what an interview for each should cover."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Role:
    id: str
    title: str
    group: str
    blurb: str
    topics: tuple


AI, SOFT, OTHER = "AI and machine learning", "Software", "Business and design"

ROLES = [
    Role("ml-engineer", "Machine Learning Engineer", AI, "Train models and run them in production", (
        "a machine learning project they worked on", "feature engineering and data leakage",
        "choosing a metric and validating a model", "handling imbalanced or messy data", "overfitting and how they spot it",
        "putting a model into production", "monitoring a live model and dealing with drift", "making training or inference faster")),
    Role("ai-engineer", "AI Engineer", AI, "Build products on top of language models", (
        "choosing between prompting, retrieval and fine-tuning", "designing a retrieval pipeline", "reducing hallucinations",
        "measuring the quality of an AI feature", "controlling cost and latency", "tool use and agents that can fail",
        "guarding against prompt injection and unsafe output", "defining success for an AI product")),
    Role("rag-engineer", "RAG Engineer", AI, "Ground language models in documents", (
        "splitting documents into chunks", "choosing an embedding model", "hybrid search and reranking",
        "measuring retrieval quality", "reducing made-up answers", "keeping an index up to date",
        "metadata filters, such as who may see a document", "latency of a retrieval pipeline")),
    Role("data-scientist", "Data Scientist", AI, "Turn data into decisions", (
        "designing an experiment", "finding out whether a product idea is a good one", "cleaning and exploring messy data",
        "choosing between a simple and a complex model", "correlation and cause", "a SQL or data manipulation problem",
        "finding out why a metric moved", "statistical significance in practice")),
    Role("nlp-engineer", "NLP Engineer", AI, "Make software understand language", (
        "how attention works, in plain words", "tokenisation and its pitfalls", "fine-tuning a language model",
        "mistakes in generated text", "preparing text, such as stemming and lemmatisation", "handling several languages",
        "making a language model smaller or faster", "a text classification problem")),
    Role("cv-engineer", "Computer Vision Engineer", AI, "Make software understand images", (
        "data augmentation", "segmenting images", "how convolutional networks work",
        "preparing images before training", "running a vision model on a small device", "changing light",
        "evaluating a vision model", "transfer learning")),
    Role("mlops-engineer", "MLOps Engineer", AI, "Keep machine learning running reliably", (
        "automating training and deployment", "tracking experiments and versions of data", "rolling out a new model safely",
        "monitoring data and model quality", "scaling model serving", "a model that did worse after launch",
        "infrastructure as code", "choosing and paying for computing power")),
    Role("software-engineer", "Software Engineer", SOFT, "Design, build and maintain software", (
        "designing a system from scratch", "a hard bug and how they found it", "testing strategy", "code review",
        "choosing data structures", "dealing with old code", "performance problems", "setting priorities when everything is urgent")),
    Role("frontend-developer", "Frontend Developer", SOFT, "Build what people see and use", (
        "storing data in the browser", "making pages load fast", "accessibility", "rendering on the server or in the browser", "keeping front-end code maintainable",
        "testing user interfaces", "front-end security", "browser differences")),
    Role("backend-developer", "Backend Developer", SOFT, "Build services and data behind the scenes", (
        "designing an API", "choosing and modelling a database", "caching", "handling failures between services",
        "security of user data", "queues and background work", "scaling a service", "logging and monitoring")),
    Role("ui-ux-designer", "UI/UX Designer", OTHER, "Design products people enjoy using", (
        "their design process on a real project", "user research", "handling critical feedback", "accessible design",
        "a favourite piece of their portfolio", "working with developers", "measuring whether a design worked", "how they would improve an existing product")),
    Role("product-manager", "Product Manager", OTHER, "Decide what to build and why", (
        "prioritising a roadmap", "tension between stakeholders", "defining success for a feature", "learning from users",
        "a product decision that turned out wrong", "working with engineers", "a feature they had to stop", "finding out why a number suddenly changed")),
    Role("marketing-manager", "Marketing Manager", OTHER, "Reach and win customers", (
        "bringing a product to market", "measuring return on spend", "knowing the target customer", "a campaign that failed",
        "what to do when sales fall", "positioning against a competitor", "content and channels", "a limited budget")),
    Role("customer-support", "Customer Support", OTHER, "Help customers and keep them happy", (
        "calming an angry customer", "a technical problem they couldn't answer", "handling many requests at once",
        "judgement when no rule covers a case", "improving a support process", "a time they couldn't give what was asked",
        "learning a new skill", "tone in writing")),
]
BY_TITLE = {r.title.lower(): r for r in ROLES}

BEHAVIORAL = (
    "a conflict and how they resolved it", "a mistake they made and what they learned", "a goal they reached and how",
    "a stressful situation", "taking the lead without the title", "a time they didn't communicate well",
    "a creative solution they came up with", "setting priorities",
)
HR = (
    "why they want this job", "what they know about the company", "strengths, with an example",
    "something they are working to improve", "how colleagues would describe them", "what matters to them in a job",
    "what makes a good manager", "working in a group or alone",
)
GENERAL = (
    "a piece of work they are proud of", "a difficult problem and how they went at it", "how they judge the quality of their own work",
    "the tools and methods they rely on", "how they plan their work", "working with people from other fields",
    "keeping up with changes in the field", "a project that didn't go to plan",
)


def topics_for(role: str, kind: str) -> list:
    """Topics in the order an interviewer would raise them. The ones that fit the kind of
    interview come first; the rest are only reached in a long one."""
    first = _main_topics(role, kind)
    known = BY_TITLE.get(role.strip().lower())
    more = [*(known.topics if known and kind != "HR" else ()), *BEHAVIORAL, *GENERAL]
    return list(dict.fromkeys([*first, *more]))


def _main_topics(role: str, kind: str) -> list:
    known = BY_TITLE.get(role.strip().lower())
    technical = known.topics if known else GENERAL
    if kind == "HR":
        return list(HR)
    if kind == "BEHAVIORAL":
        return list(BEHAVIORAL)
    if kind == "TECHNICAL":
        return list(technical)
    mixed = []
    for i in range(4):
        mixed += [technical[2 * i], technical[2 * i + 1], BEHAVIORAL[2 * i]]
    return mixed
