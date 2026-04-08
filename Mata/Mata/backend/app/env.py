from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import Action, EmailMessage, Observation, Reward, State
from .tasks import TASK_SPECS, available_tasks, evaluate_step


class EmailTriageOpenEnv:
    """OpenEnv-compatible email triage environment with step/reset/state APIs."""

    def __init__(self, task_id: str = "spam_triage_easy") -> None:
        if task_id not in TASK_SPECS:
            raise ValueError(f"Unknown task_id '{task_id}'. Available: {available_tasks()}")

        self.task_id = task_id
        self.spec = TASK_SPECS[task_id]
        self._dataset = self._load_dataset(self.spec.dataset_file)
        self._cursor = 0
        self._done = False
        self._action_history: list[Action] = []
        self._cumulative_score = 0.0
        self._last_feedback = ""

    def _load_dataset(self, file_name: str) -> list[dict[str, Any]]:
        data_path = Path(__file__).parent / "data" / file_name
        with data_path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def reset(self) -> Observation:
        self._cursor = 0
        self._done = False
        self._action_history = []
        self._cumulative_score = 0.0
        self._last_feedback = "Environment reset."
        return self._build_observation()

    def state(self) -> State:
        hidden_truth = []
        for item in self._dataset:
            hidden_truth.append(
                {
                    "id": item["id"],
                    "spam_label": item["spam_label"],
                    "intent": item["intent"],
                    "should_escalate": item["should_escalate"],
                    "required_keywords": item.get("required_keywords", []),
                }
            )

        return State(
            task_id=self.task_id,
            difficulty=self.spec.difficulty,
            cursor=self._cursor,
            done=self._done,
            cumulative_score=round(self._cumulative_score, 4),
            action_history=self._action_history,
            hidden_truth=hidden_truth,
        )

    def step(self, action: Action) -> tuple[Observation, Reward, bool, dict[str, Any]]:
        if self._done:
            reward = Reward(score=0.0, progress=1.0, feedback="Episode already finished.")
            return self._build_observation(), reward, True, {"warning": "call reset()"}

        truth = self._dataset[self._cursor]
        repeated = False
        if len(self._action_history) >= 2:
            repeated = action.model_dump() == self._action_history[-1].model_dump() == self._action_history[-2].model_dump()

        progress = (self._cursor + 1) / len(self._dataset)
        score, feedback = evaluate_step(self.task_id, truth, action.model_dump(), progress, repeated)

        self._action_history.append(action)
        self._cumulative_score += score
        self._last_feedback = feedback

        self._cursor += 1
        if self._cursor >= len(self._dataset):
            self._done = True

        reward = Reward(score=round(score, 4), progress=round(progress, 4), feedback=feedback)
        info = {
            "task_id": self.task_id,
            "email_id": truth["id"],
            "running_avg_score": round(self._cumulative_score / max(1, len(self._action_history)), 4),
            "remaining": max(0, len(self._dataset) - self._cursor),
        }

        return self._build_observation(), reward, self._done, info

    def _build_observation(self) -> Observation:
        current_email = None
        remaining = max(0, len(self._dataset) - self._cursor)
        if not self._done and self._cursor < len(self._dataset):
            raw = self._dataset[self._cursor]
            current_email = EmailMessage(
                id=raw["id"],
                sender=raw["sender"],
                subject=raw["subject"],
                body=raw["body"],
            )

        return Observation(
            task_id=self.task_id,
            difficulty=self.spec.difficulty,
            objective=self.spec.objective,
            current_email=current_email,
            step_count=len(self._action_history),
            remaining=remaining,
            running_score=round(self._cumulative_score, 4),
            last_feedback=self._last_feedback,
        )
