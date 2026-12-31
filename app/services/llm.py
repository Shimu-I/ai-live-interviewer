"""
Streams the AI interviewer's reply from a local Ollama model, one finished
sentence at a time, so the voice can start speaking after the first sentence
instead of waiting for the whole answer. No API key, no per-token cost.

Requires Ollama running locally with a model pulled:  ollama pull llama3.2
"""
import json

import httpx

from app.config import settings
from app.services.text_utils import pop_first_clause, pop_sentences

OPENING_NUDGE = "(The interview is starting now. Greet the candidate briefly and ask your first question.)"


class LLMError(Exception):
    """Raised when the local model can't be reached or misbehaves."""


def build_messages(system_prompt: str, history: list, note: str | None = None) -> list:
    """The note (time left and so on) changes every turn, so it goes at the very end.
    Ollama only re-reads what comes after the first difference; with the note at the top
    it re-read the whole interview each turn, and got slower as the interview went on.
    It is attached to the last message because some models move every system message to
    the top."""
    messages = [{"role": "system", "content": system_prompt}] + [dict(m) for m in history]
    if messages[-1]["role"] != "user":
        messages.append({"role": "user", "content": OPENING_NUDGE if not history else "(The candidate is waiting for you.)"})
    if note:
        messages[-1]["content"] += f"\n\n[Note to you: {note}]"
    return messages


def trim_history(history: list, max_chars: int = 18000, keep_chars: int = 11000) -> list:
    """Long interviews outgrow the model's memory. Old turns are dropped in one big block
    now and then, not one per turn, so the cache above stays valid in between."""
    total = sum(len(m["content"]) for m in history)
    if total <= max_chars:
        return history
    # The cut point only depends on how many whole blocks are over, so it stays put.
    block = max_chars - keep_chars
    to_drop = ((total - max_chars) // block + 1) * block
    dropped = 0
    for i, m in enumerate(history):
        if dropped >= to_drop and m["role"] == "assistant":
            return history[i:]
        dropped += len(m["content"])
    return history[-2:]


async def stream_sentences(system_prompt: str, history: list, note: str | None = None, quick: bool = False):
    """
    history = [{"role": "assistant"|"user", "content": str}, ...] oldest first.
    Async generator yielding complete, speakable sentences as the model writes them.
    quick=True yields opening clauses on their own, so speech can start sooner. It covers
    the first two pieces, because the first may be praise that is never spoken.
    """
    messages = build_messages(system_prompt, trim_history(history), note)

    payload = {
        "model": settings.ollama_model,
        "messages": messages,
        "stream": True,
        "keep_alive": "30m",  # keep the model in RAM between turns
        "options": {"temperature": 0.7, "num_predict": 160, "num_ctx": settings.llm_context},
    }

    buffer, given = "", 0
    try:
        timeout = httpx.Timeout(180.0, connect=10.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", f"{settings.ollama_host}/api/chat", json=payload) as response:
                if response.status_code >= 400:
                    body = (await response.aread()).decode("utf-8", errors="ignore")
                    raise LLMError(f"Ollama error ({response.status_code}): {body[:300]}")
                async for line in response.aiter_lines():
                    if not line.strip():
                        continue
                    data = json.loads(line)
                    if data.get("error"):
                        raise LLMError(f"Ollama error: {data['error']}")
                    piece = (data.get("message") or {}).get("content", "")
                    if piece:
                        buffer += piece
                        sentences, buffer = pop_sentences(buffer)
                        if quick and given < 2 and not sentences:
                            clause, buffer = pop_first_clause(buffer)
                            sentences = [clause] if clause else []
                        given += len(sentences)
                        for sentence in sentences:
                            yield sentence
                    if data.get("done"):
                        break
    except httpx.ConnectError:
        raise LLMError(
            f"Couldn't reach Ollama at {settings.ollama_host}. Make sure Ollama is running "
            f"(`ollama serve`) and the model is pulled: `ollama pull {settings.ollama_model}`."
        )
    except httpx.ReadTimeout:
        raise LLMError("The local model took too long to answer. Try a smaller model (see OLLAMA_MODEL in .env).")

    sentences, _ = pop_sentences(buffer, final=True)
    for sentence in sentences:
        yield sentence


def warm_up(shared_prompt: str = "") -> None:
    """Loads the model ahead of time, with the same settings the interview uses, so the
    first turn doesn't pay for it. Safe to fail (Ollama may not be running yet)."""
    httpx.post(
        f"{settings.ollama_host}/api/generate",
        json={"model": settings.ollama_model, "system": shared_prompt, "prompt": "Ready?" if shared_prompt else "",
              "stream": False, "keep_alive": "30m", "options": {"num_ctx": settings.llm_context, "num_predict": 1}},
        timeout=180.0,
    )


async def prime(system_prompt: str, history: list) -> None:
    """Has the model read the conversation so far, so the reply starts sooner. Best effort."""
    payload = {
        "model": settings.ollama_model,
        "messages": [{"role": "system", "content": system_prompt}] + trim_history(history),
        "stream": False,
        "keep_alive": "30m",
        "options": {"num_predict": 1, "num_ctx": settings.llm_context},
    }
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            await client.post(f"{settings.ollama_host}/api/chat", json=payload)
    except httpx.HTTPError:
        pass
