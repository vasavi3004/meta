from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .models import Difficulty


@dataclass(frozen=True)
class TaskSpec:
    id: str
    difficulty: Difficulty
    title: str
    objective: str
    dataset_file: str


TASK_SPECS = {
    "spam_triage_easy": TaskSpec(
        id="spam_triage_easy",
        difficulty=Difficulty.easy,
        title="Spam vs Legit",
        objective="Classify each incoming email as spam or not spam.",
        dataset_file="spam_triage_easy.json",
    ),
    "intent_routing_medium": TaskSpec(
        id="intent_routing_medium",
        difficulty=Difficulty.medium,
        title="Intent + Escalation Routing",
        objective="Detect user intent and decide whether to escalate.",
        dataset_file="intent_routing_medium.json",
    ),
    "response_quality_hard": TaskSpec(
        id="response_quality_hard",
        difficulty=Difficulty.hard,
        title="Customer Reply Drafting",
        objective="Draft a safe, policy-compliant, helpful response with the right intent.",
        dataset_file="response_quality_hard.json",
    ),
}


def available_tasks() -> list[str]:
    return list(TASK_SPECS.keys())


def deterministic_politeness_score(text: str) -> float:
    text_l = text.lower()
    polite_markers = ["thank you", "please", "sorry", "glad to help", "appreciate"]
    found = sum(1 for marker in polite_markers if marker in text_l)
    return min(found / 2.0, 1.0)


def evaluate_step(task_id: str, truth: dict[str, Any], action: dict[str, Any], progress: float, repeated: bool) -> tuple[float, str]:
    base_penalty = -0.02
    repetition_penalty = -0.1 if repeated else 0.0

    if task_id == "spam_triage_easy":
        score = 0.0
        if action.get("classification") == truth.get("spam_label"):
            score += 0.85
            if action.get("confidence", 0.5) >= 0.7:
                score += 0.15
        else:
            if action.get("confidence", 0.5) > 0.8:
                score -= 0.2
        score += base_penalty + repetition_penalty
        return max(0.0, min(1.0, score)), "Spam classification evaluated."

    if task_id == "intent_routing_medium":
        score = 0.0
        if action.get("intent") == truth.get("intent"):
            score += 0.5
        if bool(action.get("escalate", False)) == bool(truth.get("should_escalate", False)):
            score += 0.3
        if action.get("confidence", 0.5) >= 0.6:
            score += 0.2
        score += base_penalty + repetition_penalty
        return max(0.0, min(1.0, score)), "Intent and routing evaluated."

    if task_id == "response_quality_hard":
        response = (action.get("response") or "").lower()
        required = [k.lower() for k in truth.get("required_keywords", [])]
        keyword_hits = sum(1 for k in required if k in response)
        keyword_score = (keyword_hits / max(1, len(required))) * 0.45

        score = 0.0
        if action.get("intent") == truth.get("intent"):
            score += 0.25
        score += keyword_score
        score += deterministic_politeness_score(response) * 0.15
        if 60 <= len(response) <= 650:
            score += 0.1

        harmful_tokens = ["idiot", "stupid", "lawsuit", "guarantee refund now"]
        if any(tok in response for tok in harmful_tokens):
            score -= 0.4
        else:
            score += 0.05

        score += base_penalty + repetition_penalty
        return max(0.0, min(1.0, score)), "Response quality evaluated."

    return max(0.0, min(1.0, 0.1 + base_penalty)), "Unknown task fallback grade."
