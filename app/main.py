import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import RedirectResponse

from app.api.router import router as api_router
from app.migrate import upgrade_database
from app.routers import live, web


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

app.add_middleware(GZipMiddleware, minimum_size=1000)
app.include_router(api_router)  # typed JSON API, /api/v1
app.include_router(live.router)  # the live spoken conversation
app.mount("/static", web.BuiltFiles(directory=web.STATIC), name="static")
app.include_router(web.router)  # the React app: last, because it answers every other address


# The pages load nothing from other sites, so nothing else needs to be allowed. Styles may
# be inline because the charts and animations set sizes that way.
SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; "
        "connect-src 'self' ws: wss:; media-src 'self' blob:; object-src 'none'; base-uri 'self'; "
        "form-action 'self'; frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",
    "Permissions-Policy": "microphone=(self), camera=(), geolocation=()",
}


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    if not request.url.path.startswith(("/docs", "/redoc")):       # the API's own docs page loads from a CDN
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
    return response


@app.middleware("http")
async def redirect_wildcard_host(request: Request, call_next):
    """Browsers block the microphone on http://0.0.0.0. If someone arrives that
    way (e.g. by clicking the link uvicorn prints), send them to localhost."""
    host = request.headers.get("host", "")
    if host.startswith("0.0.0.0"):
        target = request.url.replace(netloc=host.replace("0.0.0.0", "localhost", 1))
        return RedirectResponse(str(target), status_code=307)
    return await call_next(request)
