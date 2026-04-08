#!/usr/bin/env python3
"""
Inference Script for Mata OpenEnv
===================================

Runs AI agent inference against the OpenEnv backend using OpenAI API client.
Required environment variables:
    - API_BASE_URL    (default: https://api.openai.com/v1)
    - MODEL_NAME      (default: gpt-4o-mini)
    - HF_TOKEN or OPENAI_API_KEY or API_KEY (required for authentication)
    - LOCAL_IMAGE_NAME (optional, for docker-image based OpenEnv workflows)

Output format (STDOUT):
  [START] task=<task_name> env=mata-email-ops model=<model_name>
  [STEP]  step=<n> action=<action_str> reward=<0.00> done=<true|false> error=<msg|null>
  [END]   success=<true|false> steps=<n> score=<score> rewards=<r1,r2,...,rn>
"""

import json
import os
import sys
from typing import Any

from openai import OpenAI

from backend.app.env import EmailTriageOpenEnv
from backend.app.models import Action
from backend.app.tasks import available_tasks


def safe_json_parse(text: str) -> dict[str, Any]:
    """Parse JSON with fallback for incomplete responses."""
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                pass
    return {}


def build_prompt(obs: dict[str, Any]) -> str:
    """Build LLM prompt for task."""
    email = obs.get("current_email")
    if not email:
        return "Task complete."
    
    return (
        "You are an email operations agent. Return ONLY strict JSON with keys: "
        "action_type, classification, intent, escalate, response, confidence. "
        "Choose action_type from classify/route/draft_reply/ignore/noop.\n"
        f"Task: {obs['task_id']}\n"
        f"Objective: {obs['objective']}\n"
        f"Sender: {email['sender']}\n"
        f"Subject: {email['subject']}\n"
        f"Body: {email['body']}\n\n"
        "Return a valid JSON object only."
    )


def run_task(task_id: str, client: OpenAI, model: str) -> dict[str, Any]:
    """Run a single task and return results."""
    env = EmailTriageOpenEnv(task_id=task_id)
    obs = env.reset()
    
    rewards: list[float] = []
    step_count = 0

    print(f"[START] task={task_id} env=mata-email-ops model={model}", flush=True)

    while obs.current_email is not None:
        step_count += 1

        prompt = build_prompt(obs.model_dump())

        try:
            response = client.chat.completions.create(
                model=model,
                temperature=0,
                seed=42,
                messages=[
                    {
                        "role": "system",
                        "content": "You are precise and follow JSON schemas exactly.",
                    },
                    {"role": "user", "content": prompt},
                ],
            )

            content = response.choices[0].message.content or "{}"
            payload = safe_json_parse(content)

            action = Action.model_validate(payload)
            next_obs, reward, done, info = env.step(action)

            reward_val = reward.score
            rewards.append(reward_val)

            print(
                f"[STEP] step={step_count} action={action.action_type} "
                f"reward={reward_val:.2f} done={str(done).lower()} error=null",
                flush=True,
            )

            obs = next_obs
            if done:
                break

        except Exception as e:
            last_error = str(e).replace("\n", " ").strip()
            print(
                f"[STEP] step={step_count} action=error "
                f"reward=0.00 done=true error={last_error}",
                flush=True,
            )
            break

    avg_score = (
        sum(rewards) / len(rewards) if rewards else 0.0
    )
    success = len(rewards) > 0 and avg_score > 0.0
    
    reward_str = ",".join(f"{r:.2f}" for r in rewards)
    
    print(
        f"[END] success={str(success).lower()} steps={step_count} "
        f"score={avg_score:.2f} rewards={reward_str}",
        flush=True,
    )
    
    return {
        "task_id": task_id,
        "success": success,
        "steps": step_count,
        "score": avg_score,
        "rewards": rewards,
    }


def main() -> None:
    """Run inference across all tasks."""
    api_key = os.getenv("HF_TOKEN") or os.getenv("OPENAI_API_KEY") or os.getenv("API_KEY")
    if not api_key:
        print("[END] success=false steps=0 score=0.00 rewards=", flush=True)
        sys.exit(1)

    api_base = os.getenv("API_BASE_URL", "https://api.openai.com/v1")
    model = os.getenv("MODEL_NAME", "gpt-4o-mini")
    _local_image_name = os.getenv("LOCAL_IMAGE_NAME", "")

    client = OpenAI(api_key=api_key, base_url=api_base)

    results = {}
    for task_id in available_tasks():
        result = run_task(task_id, client, model)
        results[task_id] = result

    with open("inference_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)


if __name__ == "__main__":
    main()
