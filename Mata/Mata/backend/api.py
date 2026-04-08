from __future__ import annotations

import uuid

from fastapi import FastAPI, HTTPException

from backend.app.env import EmailTriageOpenEnv
from backend.app.models import Action
from backend.app.tasks import available_tasks
from backend.app.training_db import fetch_events, fetch_summary, init_db, log_event

app = FastAPI(title="Mata OpenEnv Backend", version="1.0.0")

ENV_CACHE: dict[str, EmailTriageOpenEnv] = {}


@app.on_event("startup")
def startup() -> None:
    init_db()


def _get_env(task_id: str) -> EmailTriageOpenEnv:
    if task_id not in available_tasks():
        raise HTTPException(status_code=404, detail=f"Unknown task_id: {task_id}")
    if task_id not in ENV_CACHE:
        ENV_CACHE[task_id] = EmailTriageOpenEnv(task_id=task_id)
    return ENV_CACHE[task_id]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/tasks")
def tasks() -> dict[str, list[str]]:
    return {"tasks": available_tasks()}


@app.post("/reset/{task_id}")
def reset(task_id: str) -> dict:
    env = _get_env(task_id)
    return env.reset().model_dump()


@app.get("/state/{task_id}")
def state(task_id: str) -> dict:
    env = _get_env(task_id)
    return env.state().model_dump()


@app.post("/step/{task_id}")
def step(task_id: str, action: Action, session_id: str | None = None) -> dict:
    env = _get_env(task_id)
    obs, reward, done, info = env.step(action)

    sid = session_id or str(uuid.uuid4())
    log_event(
        session_id=sid,
        task_id=task_id,
        step=obs.step_count,
        email_id=info.get("email_id"),
        action=action.model_dump(),
        reward=reward.score,
        done=done,
        feedback=reward.feedback,
        info=info,
    )

    return {
        "observation": obs.model_dump(),
        "reward": reward.model_dump(),
        "done": done,
        "info": info,
        "session_id": sid,
    }


@app.get("/training/summary")
def training_summary() -> dict:
    return fetch_summary()


@app.get("/training/events")
def training_events(limit: int = 200) -> dict:
    return {"events": fetch_events(limit=limit)}
