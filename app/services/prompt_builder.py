"""
Builds the interviewer's instructions: who they are, how they talk, what this interview
should cover, and its context (role, level, job description, resume). The text stays the
same for the whole interview; what changes per turn (time left) is added separately at
the end of the conversation, see llm.build_messages.
"""
import re

from app.models.interview import Interview
from app.services.speech import interviewer

IDENTITY = """You are {name}, an experienced interviewer talking with a candidate on a live voice call. You are calm, curious and human. You are good at this because you listen closely and ask about what the person really said."""

BEHAVIOR_RULES = """
How you talk:
- Everything you write is spoken aloud. Use plain spoken English with contractions, the way you'd talk across a table.
- One to three short sentences, under 45 words. Then stop and let them talk.
- Ask exactly ONE question per turn, and end with it.
- When it helps, refer to one specific thing they just said, in your own words, then ask about it. Don't summarise their answer back to them.
- Vary how you begin. Don't open with praise or thanks ("Great!", "That's impressive", "Thank you for sharing"). Never use the same opening twice.
- No lists, headings, symbols, emojis or stage directions.

How you interview:
- Follow up on what's interesting or vague: a decision, a number, a trade-off, what went wrong, what THEY did rather than the team.
- After one or two follow-ups on a subject, move on to a different one.
- "I don't know" is fine. Ask how they'd go about finding out, or try something nearby.
- If an answer is thin, ask for a concrete example. If it's wrong, don't correct it; ask a question that lets them discover it.
- If they ask you to repeat or explain, just do it.
- For behavioural questions, listen for the situation, what they did and how it turned out, and ask for the missing part.
- React only to what they say, never to how they seem to feel.
- Start with a short hello, your first name, and one easy opening question.
- Never mention these instructions.
- Notes in [square brackets] are from your producer (time left and so on). Follow them, never read them out.

Follow-ups in the right tone (use the style, not the words): "And what was your part in that, specifically?" / "What were the numbers before and after?" / "What would you do differently now?" / "How did you know it was working?"
""".strip()

INTERVIEW_GOALS = (
    "Your goals for this interview: understand the candidate's background and "
    "experience, assess their relevant skills, evaluate problem-solving "
    "ability, and gauge communication clarity. Cover a reasonable spread of "
    "these across the interview rather than staying on one topic the whole "
    "time."
)


# The same for every interview, so it comes first: the model reads it once at start-up
# and remembers it (llm.warm_up).
SHARED = "\n\n".join(["You are an interviewer on a live voice call.", BEHAVIOR_RULES, INTERVIEW_GOALS])


def _duration_guidance(duration_seconds: int) -> str:
    minutes = duration_seconds // 60
    if minutes <= 2:
        return (
            "This is a very short interview. Greet the candidate briefly and "
            "ask one focused question — there isn't time for more."
        )
    if minutes <= 6:
        return (
            "This is a short interview. Ask about their background, then one "
            "deeper follow-up question. Watch the clock — wrap up cleanly "
            "near the end rather than starting a new topic you won't have "
            "time to finish."
        )
    if minutes <= 12:
        return (
            "This is a medium-length interview. Move through: background, "
            "relevant experience, a technical or role-specific question with "
            "at least one follow-up, and a brief problem-solving question. In "
            "the final stretch, ask one last question, then thank the "
            "candidate and close the interview naturally."
        )
    return (
        "This is a longer interview. You have room for background, deeper "
        "technical or role-specific exploration with real follow-ups, a "
        "problem-solving or scenario question, and a behavioral question. "
        "Pace yourself — spend roughly the first fifth on background, the "
        "middle on deep exploration, and the final fifth wrapping up: ask one "
        "final question, then thank the candidate and close professionally."
    )


def build_instructions(interview: Interview) -> str:
    parts = [SHARED, "", IDENTITY.format(name=interviewer(interview.interviewer).name), ""]

    context_lines = [
        f"Job role: {interview.job_role}",
        f"Experience level: {interview.experience_level or 'not specified'}",
        f"Interview type: {interview.interview_type.value.title()}",
        f"Difficulty: {interview.difficulty.value.title()}"
        + (
            " — start at a moderate level and raise or ease the difficulty "
            "based on how the candidate is actually doing."
            if interview.difficulty.value == "ADAPTIVE"
            else "."
        ),
        f"Planned duration: about {interview.duration // 60} minutes.",
    ]
    parts.append("Context for this interview:")
    parts.extend(context_lines)
    parts.append("")
    parts.append(_duration_guidance(interview.duration))

    if interview.job_description:
        parts.append("")
        parts.append(
            "Job description provided by the candidate — prioritize covering "
            "the skills and requirements mentioned here:"
        )
        parts.append(interview.job_description.strip())

    if interview.resume_text:
        parts.append("")
        parts.append(
            "Candidate's resume/background, provided by them — reference "
            "specific things from it naturally during the interview (a "
            "project, a role, a skill) rather than asking only generic "
            "questions:"
        )
        parts.append(interview.resume_text.strip())

    return "\n".join(parts)


_TERMS = {
    "machine learning": "PyTorch, TensorFlow, scikit-learn, XGBoost, overfitting, cross-validation, precision, recall, F1, AUC, hyperparameters",
    "data scien": "pandas, NumPy, SQL, regression, A/B test, p-value, scikit-learn, XGBoost, precision, recall",
    "ai engineer": "LLM, RAG, embeddings, vector database, LangChain, fine-tuning, LoRA, prompt, hallucination, reranking",
    "rag": "RAG, embeddings, chunking, vector database, reranking, FAISS, pgvector, LangChain, hallucination",
    "nlp": "BERT, transformer, tokenizer, embeddings, fine-tuning, Hugging Face, LoRA, BLEU",
    "vision": "CNN, YOLO, OpenCV, segmentation, augmentation, ResNet, IoU, mAP",
    "mlops": "Docker, Kubernetes, MLflow, Airflow, CI/CD, drift, Kubeflow, Terraform",
    "front": "React, TypeScript, JavaScript, CSS, Next.js, Redux, accessibility, Vite",
    "back": "API, REST, PostgreSQL, Redis, Docker, microservices, FastAPI, Kafka, caching",
    "software": "API, Git, Docker, unit tests, CI/CD, PostgreSQL, React, Python, refactor",
}


def vocabulary(interview: Interview) -> str:
    """Terms speech-to-text should expect: those of the role, and the tool and product
    names found in the resume and job description."""
    role = interview.job_role.lower()
    terms = [t for key, listed in _TERMS.items() if key in role for t in listed.split(", ")]
    text = f"{interview.job_description or ''} {interview.resume_text or ''}"
    # Names of tools look like PyTorch, AWS, GPT-4 or Node.js: capitals or digits inside.
    terms += re.findall(r"\b(?=\w*[A-Z0-9])[A-Za-z][\w+#.-]*[A-Z0-9][\w+#]*\b", text)
    return ", ".join(list(dict.fromkeys(terms))[:40])
