import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.router import router as api_router
from app.migrate import upgrade_database
from app.routers import auth, dashboard, interviews, live, pages, voice_local

def warm_up_models():
    """Preload the LLM, speech-to-text model and voice in the background so the first
    interview turn isn't slow. Failures are ignored (e.g. Ollama not running yet)."""
    def work():
        try:
            from app.services.llm import warm_up
            from app.services.prompt_builder import SHARED
            warm_up(SHARED)
        except Exception as e:
            print(f"[warm-up] LLM not preloaded: {e}")
        try:
            from app.services.stt import _get_model
            _get_model()
        except Exception as e:
            print(f"[warm-up] Speech-to-text not preloaded: {e}")
        try:
            from app.services.speech import speak
            speak("Ready when you are.")
        except Exception as e:
            print(f"[warm-up] Voice not preloaded: {e}")

        # Reports that were still being written when the server last stopped.
        try:
            from app.services.evaluation import resume_unfinished
            resume_unfinished()
        except Exception as e:
            print(f"[start-up] Unfinished reports not resumed: {e}")

    threading.Thread(target=work, daemon=True).start()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    warm_up_models()
    yield


app = FastAPI(title="AI Live Interviewer", lifespan=lifespan)

# Creates the database on first run and upgrades an existing one (see migrations/).
upgrade_database()

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(api_router)  # typed JSON API, /api/v1
app.include_router(pages.router)
app.include_router(auth.router)
app.include_router(interviews.router)
app.include_router(live.router)  # the live spoken conversation
app.include_router(voice_local.router)  # push-to-talk, used by the old interview page
app.include_router(dashboard.router)  # per-user dashboard, reports, transcript downloads


@app.middleware("http")
async def redirect_wildcard_host(request: Request, call_next):
    """Browsers block the microphone on http://0.0.0.0. If someone arrives that
    way (e.g. by clicking the link uvicorn prints), send them to localhost."""
    host = request.headers.get("host", "")
    if host.startswith("0.0.0.0"):
        target = request.url.replace(netloc=host.replace("0.0.0.0", "localhost", 1))
        return RedirectResponse(str(target), status_code=307)
    return await call_next(request)


@app.exception_handler(StarletteHTTPException)
async def auth_redirect_handler(request: Request, exc: StarletteHTTPException):
    """If a page route requires login and the user isn't authenticated,
    send them to /login instead of showing a raw 401 JSON error."""
    if exc.status_code == 401 and "text/html" in request.headers.get("accept", ""):
        return RedirectResponse(url="/login", status_code=303)
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
