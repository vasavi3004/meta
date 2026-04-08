from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from openai import OpenAI

from backend.app.env import EmailTriageOpenEnv
from backend.app.models import Action
from backend.app.tasks import available_tasks

MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
SEED = int(os.getenv("BASELINE_SEED", "7"))


def _safe_json_parse(text: str) -> dict[str, Any]:
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            return json.loads(text[start : end + 1])
        raise


def _build_prompt(obs: dict[str, Any]) -> str:
    email = obs["current_email"]
    return (
        "You are an email operations agent. Return ONLY strict JSON with keys: "
        "action_type, classification, intent, escalate, response, confidence. "
        "Choose action_type from classify/route/draft_reply/ignore/noop.\n"
        f"Task: {obs['task_id']}\n"
        f"Objective: {obs['objective']}\n"
        f"Sender: {email['sender']}\n"
        f"Subject: {email['subject']}\n"
        f"Body: {email['body']}\n"
    )


def _model_action(client: OpenAI, obs: dict[str, Any]) -> Action:
    prompt = _build_prompt(obs)
    response = client.chat.completions.create(
        model=MODEL,
        seed=SEED,
        temperature=0,
        messages=[
            {"role": "system", "content": "You are precise and follow schemas exactly."},
            {"role": "user", "content": prompt},
        ],
    )
    content = response.choices[0].message.content or "{}"
    payload = _safe_json_parse(content)
    return Action.model_validate(payload)


def run_task(task_id: str, client: OpenAI) -> float:
    env = EmailTriageOpenEnv(task_id=task_id)
    obs = env.reset()

    done = False
    while not done:
        if obs.current_email is None:
            break
        action = _model_action(client, obs.model_dump())
        obs, reward, done, _info = env.step(action)

    final_state = env.state()
    avg_score = final_state.cumulative_score / max(1, len(final_state.action_history))
    return round(avg_score, 4)


def main() -> None:
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY is required for baseline inference.")

    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    scores: dict[str, float] = {}
    for task_id in available_tasks():
        score = run_task(task_id, client)
        scores[task_id] = score
        print(f"{task_id}: {score:.4f}")

    overall = round(sum(scores.values()) / len(scores), 4)
    print(f"overall: {overall:.4f}")

    output_path = Path("baseline_scores.json")
    output_path.write_text(json.dumps({"scores": scores, "overall": overall}, indent=2), encoding="utf-8")
    print(f"saved: {output_path}")


if __name__ == "__main__":
    main()
