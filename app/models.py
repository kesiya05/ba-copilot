"""The shape of a project spec."""
from typing import Literal

from pydantic import BaseModel, Field


class Requirement(BaseModel):
    id: str = ""
    text: str
    type: Literal["functional", "non-functional"] = "functional"
    priority: Literal["must", "should", "could"] = "should"
    quote: str = Field("", description="Exact words from the transcript")
    grounded: bool = True


class UserStory(BaseModel):
    requirement_id: str = ""
    story: str
    criteria: list[str] = []


class Action(BaseModel):
    task: str
    owner: str = "Unassigned"
    due: str = ""


class Issue(BaseModel):
    kind: Literal["vague", "conflict", "unsupported"]
    detail: str
    refs: list[str] = []


class Spec(BaseModel):
    summary: str = ""
    requirements: list[Requirement] = []
    stories: list[UserStory] = []
    decisions: list[str] = []
    actions: list[Action] = []
    risks: list[str] = []
    issues: list[Issue] = []
    engine: str = "demo"
    seconds: float = 0
    cost_usd: float = 0
