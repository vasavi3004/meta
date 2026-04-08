from __future__ import annotations

from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field


class Difficulty(str, Enum):
    easy = "easy"
    medium = "medium"
    hard = "hard"


class EmailMessage(BaseModel):
    id: str
    sender: str
    subject: str
    body: str


class Observation(BaseModel):
    task_id: str
    difficulty: Difficulty
    objective: str
    current_email: Optional[EmailMessage] = None
    step_count: int = 0
    remaining: int = 0
    running_score: float = 0.0
    last_feedback: str = ""


class Action(BaseModel):
    action_type: Literal["classify", "route", "draft_reply", "ignore", "noop"]
    classification: Optional[Literal["spam", "not_spam"]] = None
    intent: Optional[Literal["refund", "complaint", "inquiry", "account", "bug", "other"]] = None
    escalate: bool = False
    response: str = ""
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)


class Reward(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    progress: float = Field(ge=0.0, le=1.0)
    feedback: str


class HiddenEmailTruth(BaseModel):
    id: str
    spam_label: str
    intent: str
    should_escalate: bool
    required_keywords: list[str]


class State(BaseModel):
    task_id: str
    difficulty: Difficulty
    cursor: int
    done: bool
    cumulative_score: float
    action_history: list[Action]
    hidden_truth: list[HiddenEmailTruth]
