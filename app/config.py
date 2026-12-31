"""
Central app configuration. Reads from environment variables / .env file.
Keep every tunable (limits, secrets, model names) here — nothing hardcoded
elsewhere in the app.
"""
import os
import secrets
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SECRET_FILE = Path(os.environ.get("JWT_SECRET_FILE") or PROJECT_ROOT / ".jwt_secret")
# Values that have been published in this repository, so they protect nothing.
PUBLIC_SECRETS = {"", "change-me", "change-me-in-production"}


class Settings(BaseSettings):
    app_name: str = "AI Live Interviewer"
    environment: str = "development"

    # Database — SQLite by default (zero setup). Swap to a Postgres URL later
    # without changing any application code.
    database_url: str = "sqlite:///./ai_live_interviewer.db"

    # Auth
    jwt_secret: str = ""  # empty = a private one is generated, see load_or_create_secret
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7  # 1 week

    # Local AI stack — no API keys, no cost. Requires Ollama running locally
    # (https://ollama.com) with a model pulled, e.g. `ollama pull llama3.2`.
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"

    # Model used to write the end-of-interview performance report. Leave empty
    # to reuse OLLAMA_MODEL. A bigger model (e.g. qwen2.5:7b) judges better but
    # is slower on CPU; the report is written in the background after you finish.
    ollama_eval_model: str = ""

    # Speech-to-text: faster-whisper, runs locally on CPU. Downloads the model
    # automatically on first use (cached under ~/.cache/huggingface).
    whisper_model: str = "base.en"

    # Text-to-speech: Piper, runs locally on CPU. Voice is downloaded once by
    # scripts/setup-local-ai.sh (python -m piper.download_voices <voice>).
    piper_voice: str = "en_US-lessac-medium"

    # "auto" = Kokoro when its files are in voices/, otherwise Piper. "piper" forces Piper.
    tts_engine: str = "auto"
    tts_threads: int = 6

    # Tokens the interviewer can keep in mind. Every call uses the same number, because
    # Ollama reloads the model (many seconds) whenever it changes.
    llm_context: int = 8192

    # Cost / usage limits
    max_interview_duration_seconds: int = 7200
    max_daily_interviews_per_user: int = 10

    # Unrecognised .env entries (leftovers from old edits) are ignored, not fatal.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


def load_or_create_secret(path: Path = SECRET_FILE) -> str:
    """The key that signs login cookies. Anyone who knows it can log in as anyone, so
    when none is configured we generate one and keep it in a git-ignored file."""
    if path.is_file():
        saved = path.read_text().strip()
        if len(saved) >= 32:
            return saved
    secret = secrets.token_urlsafe(48)
    path.write_text(secret + "\n")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass  # NTFS and similar drives have no Unix permissions
    return secret


settings = Settings()
if settings.jwt_secret.strip() in PUBLIC_SECRETS:
    settings.jwt_secret = load_or_create_secret()
