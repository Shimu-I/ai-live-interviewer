"""
Streams the AI interviewer's reply from a local Ollama model, one finished
sentence at a time, so the voice can start speaking after the first sentence
instead of waiting for the whole answer. No API key, no per-token cost.

Requires Ollama running locally with a model pulled:  ollama pull llama3.2
"""
import json

import httpx

from app.config import settings
from app.services.text_utils import pop_sentences

OPENING_NUDGE = "(The interview is starting now. Greet the candidate briefly and ask your first question.)"


class LLMError(Exception):
    """Raised when the local model can't be reached or misbehaves."""


async def stream_sentences(system_prompt: str, history: list):
    """
    history = [{"role": "assistant"|"user", "content": str}, ...] oldest first.
    Async generator yielding complete, speakable sentences as the model writes them.
    """
    messages = [{"role": "system", "content": system_prompt}] + list(history)
    if not history:
        messages.append({"role": "user", "content": OPENING_NUDGE})

    payload = {
        "model": settings.ollama_model,
        "messages": messages,
        "stream": True,
        "keep_alive": "30m",  # keep the model in RAM between turns
        "options": {"temperature": 0.7, "num_predict": 160, "num_ctx": 4096},
    }

    buffer = ""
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


def warm_up() -> None:
    """Loads the model into memory ahead of time so the first interview turn
    doesn't pay the cold-start cost. Safe to fail (Ollama may not be running yet)."""
    httpx.post(
        f"{settings.ollama_host}/api/generate",
        json={"model": settings.ollama_model, "keep_alive": "30m"},
        timeout=180.0,
    )
