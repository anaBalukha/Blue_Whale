"""Local development HTTP interface for Blue Whale."""

import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from .act import act
from .rate_limit import RequestLimiter
from .guard import allow, check_secrets
from .chat import chat_turn
from .sessions import SessionStore, SessionError
from .session_chat import session_chat
from . import planner


@asynccontextmanager
async def lifespan(application):
    try:
        check_secrets()
    except SystemExit as exc:
        raise RuntimeError(str(exc)) from None

    yield


app = FastAPI(title="Blue Whale", lifespan=lifespan)

app.state.request_limiter = RequestLimiter()
app.state.sessions = SessionStore()


@app.middleware("http")
async def enforce_request_budget(request, call_next):
    if (
        request.method == "POST"
        and request.url.path in {"/act", "/chat", "/session", "/plan", "/plan/confirm"}
    ):
        allowed, retry_after = allow(
            "local-http",
            limiter=app.state.request_limiter,
            return_retry=True,
        )

        if not allowed:
            return JSONResponse(
                status_code=429,
                headers={
                    "Retry-After": str(retry_after)
                },
                content={
                    "error": {
                        "code": "RATE_LIMITED",
                        "message": (
                            "Request limit reached. "
                            "Try again later."
                        ),
                    }
                },
            )

    return await call_next(request)



class Ask(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(
        min_length=3,
        max_length=500,
    )


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "INVALID_INPUT",
                "message": "Provide a valid question.",
            }
        },
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/act")
def act_endpoint(
    body: Ask,
    x_caller_id: str | None = Header(
        default=None,
        max_length=80,
    ),
):
    try:
        return act(
            body.question,
            caller=x_caller_id,
        ).to_dict()

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Tool conversation unavailable. Check the service.",
        ) from None


def sse(events):
    for kind, payload in events:
        data = json.dumps(
            payload,
            ensure_ascii=False,
        )

        yield f"event: {kind}\ndata: {data}\n\n"


def require_session(token):
    try:
        return app.state.sessions.snapshot(token)
    except SessionError:
        raise HTTPException(
            status_code=401,
            detail="Session unavailable.",
        ) from None


@app.post("/session")
def create_session():
    try:
        token = app.state.sessions.create()
    except SessionError:
        raise HTTPException(
            status_code=503,
            detail="Session capacity reached.",
        ) from None

    return JSONResponse(
        status_code=201,
        content={
            "session_token": token,
            "expires_in_seconds": 3600,
            "memory_delete_path": "/me/memory",
        },
        headers={"Cache-Control": "no-store"},
    )


@app.get("/me/memory")
def inspect_memory(
    x_session_token: str | None = Header(
        default=None,
        max_length=80,
    ),
):
    try:
        result = app.state.sessions.inspect(x_session_token)
    except SessionError:
        raise HTTPException(
            status_code=401,
            detail="Session unavailable.",
        ) from None

    return JSONResponse(
        content=result,
        headers={"Cache-Control": "no-store"},
    )


@app.delete("/me/memory")
def delete_memory(
    x_session_token: str | None = Header(
        default=None,
        max_length=80,
    ),
):
    try:
        result = app.state.sessions.forget(x_session_token)
    except SessionError:
        raise HTTPException(
            status_code=401,
            detail="Session unavailable.",
        ) from None

    return JSONResponse(
        content=result,
        headers={"Cache-Control": "no-store"},
    )


@app.post("/chat")
def chat_endpoint(
    body: Ask,
    x_caller_id: str | None = Header(
        default=None,
        max_length=80,
    ),
    x_session_token: str | None = Header(
        default=None,
        max_length=80,
    ),
):
    if x_session_token is None:
        events = chat_turn(
            body.question,
            caller=x_caller_id,
        )
    else:
        snapshot = require_session(x_session_token)

        events = session_chat(
            app.state.sessions,
            snapshot,
            body.question,
        )

    return StreamingResponse(
        sse(events),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-store",
            "X-Accel-Buffering": "no",
        },
    )

class PlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    goal: str = Field(
        min_length=3,
        max_length=500,
    )


class ConfirmRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action_ids: list[str] = Field(
        min_length=1,
        max_length=1,
    )


@app.post("/plan")
def create_plan(
    body: PlanRequest,
    x_session_token: str | None = Header(
        default=None,
        max_length=80,
    ),
):
    snapshot = require_session(x_session_token)

    try:
        result = planner.run(
            body.goal,
            app.state.sessions,
            snapshot,
        )
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Planning unavailable. Try again later.",
        ) from None

    return JSONResponse(
        content=result,
        headers={"Cache-Control": "no-store"},
    )


@app.post("/plan/confirm")
def confirm_plan(
    body: ConfirmRequest,
    x_session_token: str | None = Header(
        default=None,
        max_length=80,
    ),
):
    import re

    require_session(x_session_token)

    action_id = body.action_ids[0]

    if not re.fullmatch(
        r"[A-Za-z0-9_-]{32}",
        action_id,
    ):
        raise HTTPException(
            status_code=422,
            detail="Invalid action ID.",
        )

    try:
        checkpoint = (
            app.state.sessions.confirm_checkpoint(
                x_session_token,
                action_id,
            )
        )

    except SessionError:
        raise HTTPException(
            status_code=401,
            detail="Session unavailable.",
        ) from None

    if checkpoint is None:
        return JSONResponse(
            content={
                "status": "not_applied",
                "applied": 0,
            },
            headers={"Cache-Control": "no-store"},
        )

    return JSONResponse(
        content={
            "status": "confirmed",
            "applied": 1,
            "checkpoint": {
                "version": checkpoint.version,
                "decisions": checkpoint.decisions,
            },
            "memory_delete_path": "/me/memory",
        },
        headers={"Cache-Control": "no-store"},
    )
