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
        "how they frame a business problem as a machine learning problem", "feature engineering and data leakage",
        "choosing a metric and validating a model", "handling imbalanced or messy data", "overfitting and how they spot it",
        "putting a model into production", "monitoring a live model and dealing with drift", "making training or inference faster")),
    Role("ai-engineer", "AI Engineer", AI, "Build products on top of language models", (
        "choosing between prompting, retrieval and fine-tuning", "designing a retrieval pipeline", "reducing hallucinations",
        "measuring the quality of an AI feature", "controlling cost and latency", "tool use and agents that can fail",
        "guarding against prompt injection and unsafe output", "shipping an AI feature to real users")),
    Role("rag-engineer", "RAG Engineer", AI, "Ground language models in documents", (
        "splitting documents into chunks", "choosing an embedding model", "hybrid search and reranking",
        "measuring retrieval quality", "what to do when the answer isn't in the documents", "keeping an index up to date",
        "access rights on private documents", "latency of a retrieval pipeline")),
    Role("data-scientist", "Data Scientist", AI, "Turn data into decisions", (
        "designing an experiment", "explaining a result to someone who isn't technical", "cleaning and exploring messy data",
        "choosing between a simple and a complex model", "correlation and cause", "a SQL or data manipulation problem",
        "an analysis that changed a decision", "statistical significance in practice")),
    Role("nlp-engineer", "NLP Engineer", AI, "Make software understand language", (
        "how attention works, in plain words", "tokenisation and its pitfalls", "fine-tuning a language model",
        "evaluating generated text", "working with little labelled data", "handling several languages",
        "making a language model smaller or faster", "a text classification problem")),
    Role("cv-engineer", "Computer Vision Engineer", AI, "Make software understand images", (
        "data augmentation", "detection compared with segmentation", "convolutional networks compared with vision transformers",
        "labelling images and label quality", "running a vision model on a small device", "failures in bad light or odd angles",
        "choosing a metric for detection", "transfer learning")),
    Role("mlops-engineer", "MLOps Engineer", AI, "Keep machine learning running reliably", (
        "automating training and deployment", "tracking experiments and versions of data", "rolling out a new model safely",
        "monitoring data and model quality", "scaling model serving", "an incident they handled",
        "infrastructure as code", "controlling the cost of graphics cards")),
    Role("software-engineer", "Software Engineer", SOFT, "Design, build and maintain software", (
        "designing a system from scratch", "a hard bug and how they found it", "testing strategy", "code review",
        "choosing data structures", "dealing with old code", "performance problems", "working with a deadline")),
    Role("frontend-developer", "Frontend Developer", SOFT, "Build what people see and use", (
        "managing state", "making pages load fast", "accessibility", "component design", "working with designers",
        "testing user interfaces", "handling errors and loading", "browser differences")),
    Role("backend-developer", "Backend Developer", SOFT, "Build services and data behind the scenes", (
        "designing an API", "database modelling and indexes", "caching", "handling failures between services",
        "security of user data", "queues and background work", "scaling a service", "logging and monitoring")),
    Role("ui-ux-designer", "UI/UX Designer", OTHER, "Design products people enjoy using", (
        "their design process on a real project", "user research", "handling critical feedback", "accessible design",
        "design systems", "working with developers", "measuring whether a design worked", "simplifying a complex flow")),
    Role("product-manager", "Product Manager", OTHER, "Decide what to build and why", (
        "prioritising a roadmap", "saying no to a stakeholder", "defining success for a feature", "learning from users",
        "a launch that went badly", "working with engineers", "a decision made with little data", "sizing an opportunity")),
    Role("marketing-manager", "Marketing Manager", OTHER, "Reach and win customers", (
        "planning a campaign", "measuring return on spend", "knowing the target customer", "a campaign that failed",
        "working with sales", "positioning against a competitor", "content and channels", "a limited budget")),
    Role("customer-support", "Customer Support", OTHER, "Help customers and keep them happy", (
        "calming an angry customer", "explaining something technical simply", "handling many requests at once",
        "when to escalate", "turning complaints into improvements", "a time they couldn't give what was asked",
        "learning a product quickly", "tone in writing")),
]
BY_TITLE = {r.title.lower(): r for r in ROLES}

BEHAVIORAL = (
    "a disagreement in a team and how it ended", "a mistake they made and what they learned", "a goal they had to work hard for",
    "working under pressure", "taking the lead without being asked", "feedback that was hard to hear",
    "learning something quickly", "a decision they would make differently now",
)
HR = (
    "why this role and why now", "the kind of team they do their best work in", "what they want to learn next",
    "strengths, with an example", "something they are working to improve", "how they organise their week",
    "what they would need to do well in the first months", "what they look for in a manager",
)
GENERAL = (
    "a piece of work they are proud of", "a difficult problem and how they went at it", "how they judge the quality of their own work",
    "the tools and methods they rely on", "how they plan their work", "working with people from other fields",
    "keeping up with changes in the field", "a project that didn't go to plan",
)


def topics_for(role: str, kind: str) -> list:
    """Topics in the order an interviewer would raise them."""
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
