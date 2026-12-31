"""The live interview connection. JSON messages both ways, plus raw microphone sound in."""
import asyncio
import json
import logging
from urllib.parse import urlsplit

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.database import SessionLocal
from app.deps import COOKIE_NAME
from app.models.interview import Interview, InterviewStatus
from app.security import decode_access_token
from app.services.lifecycle import ENDED
from app.voice.session import LiveInterview

router = APIRouter()
log = logging.getLogger("uvicorn.error")

LEAVE_SECONDS = 90          # a dropped connection or a page reload has this long to come back
MAX_AUDIO_BYTES = 64_000    # two seconds of sound; the browser sends far less at a time
_live = {}                  # interview id -> (session, websocket)
_leaving = {}               # interview id -> task that ends it if nobody returns


def _allowed(websocket: WebSocket, interview_id: str) -> bool:
    """Only this site's own pages may connect (browsers don't stop other sites from
    trying), and only the interview's owner."""
    origin = websocket.headers.get("origin")
    if origin and urlsplit(origin).netloc != websocket.headers.get("host"):
        return False
    user_id = decode_access_token(websocket.cookies.get(COOKIE_NAME) or "")
    if not user_id:
        return False
    with SessionLocal() as db:
        interview = db.get(Interview, interview_id)
        return bool(interview and interview.user_id == user_id and interview.status not in ENDED)


async def _end_if_gone(interview_id: str) -> None:
    await asyncio.sleep(LEAVE_SECONDS)
    _leaving.pop(interview_id, None)

    async def nobody(_message):
        pass

    with SessionLocal() as db:
        interview = db.get(Interview, interview_id)
        if interview is None or interview.status in ENDED or interview.started_at is None:
            return
        if interview.status.value == "PAUSED":
            return                       # paused on purpose: it can be picked up any time
    # The time nobody was there doesn't count.
    await LiveInterview(interview_id, nobody).end(InterviewStatus.QUIT, away=LEAVE_SECONDS)


@router.websocket("/ws/interviews/{interview_id}")
async def live(websocket: WebSocket, interview_id: str):
    if not _allowed(websocket, interview_id):
        await websocket.close(code=4403)
        return
    await websocket.accept()
    if task := _leaving.pop(interview_id, None):
        task.cancel()
    if old := _live.pop(interview_id, None):
        old[0].close()
        try:
            await old[1].close(code=4409)      # opened again in another tab
        except RuntimeError:
            pass

    lock = asyncio.Lock()

    async def send(message: dict) -> None:
        async with lock:
            try:
                await websocket.send_text(json.dumps(message))
            except (RuntimeError, WebSocketDisconnect):
                pass                            # closed meanwhile; the reader below notices

    session = LiveInterview(interview_id, send)
    _live[interview_id] = (session, websocket)

    async def clock():
        while True:
            await asyncio.sleep(0.5)
            try:
                await session.tick()
            except Exception:
                log.exception("live interview clock")

    session.spawn(clock())
    session.spawn(session.prepare())
    try:
        while True:
            message = await websocket.receive()
            if message["type"] == "websocket.disconnect":
                break
            if (data := message.get("bytes")) is not None:
                if len(data) <= MAX_AUDIO_BYTES:
                    await session.audio(data)
            elif message.get("text"):
                await _command(session, json.loads(message["text"]))
            if session.state == "ended":
                await websocket.close()
                break
    except (WebSocketDisconnect, RuntimeError):
        pass
    except (ValueError, TypeError, KeyError) as e:
        log.warning(f"bad message on a live interview: {e}")
        await websocket.close(code=4400)
    finally:
        session.close()
        if _live.get(interview_id, (None,))[0] is session:
            _live.pop(interview_id)
            if session.state != "ended":
                _leaving[interview_id] = asyncio.create_task(_end_if_gone(interview_id))


async def _command(session: LiveInterview, message: dict) -> None:
    kind = message["type"]
    if kind == "begin":
        await session.begin()
    elif kind == "playing":
        await session.played(int(message["turn"]), int(message["line"]))
    elif kind == "played":
        await session.played_all(int(message["turn"]))
    elif kind == "done":
        await session.finish_answer()
    elif kind == "text":
        await session.answer(str(message["text"]))
    elif kind == "mute":
        await session.mute(bool(message["on"]))
    elif kind == "pause":
        await session.pause()
    elif kind == "resume":
        await session.resume()
    elif kind == "retry":
        await session.retry()
    elif kind == "end":
        await session.end()
