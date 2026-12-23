"""Structured agent actions, plans, execution, and confirmation schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class AgentAction(BaseModel):
    action: Literal[
        "inspect_screen",
        "identify_form_fields",
        "fill_personal_information",
        "verify_fields",
        "tap",
        "long_press",
        "scroll",
        "type_text",
        "navigate",
        "open_url",
        "ask_confirmation",
        "finish",
    ]
    target: str | None = None
    value: str | None = None
    requires_confirmation: bool = False
    reason: str | None = None
    coordinates: dict[str, int] | None = None
    scroll_direction: Literal["up", "down", "left", "right"] | None = None


class AgentPlanStep(BaseModel):
    index: int
    action: str
    target: str | None = None
    value: str | None = None
    requires_confirmation: bool = False
    status: Literal[
        "pending", "awaiting_confirmation", "running", "verified", "failed", "skipped"
    ] = "pending"
    verification_note: str | None = None


class AgentPlan(BaseModel):
    plan_id: str
    goal: str
    steps: list[AgentPlanStep]
    created_at: datetime
    untrusted_content_detected: bool = False


class MobileAction(BaseModel):
    id: str
    type: Literal["tap", "long_press", "scroll", "type", "navigate", "open_url"]
    target: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    requires_confirmation: bool = False
    confirmation_reason: str | None = None
    platform_support: dict[str, Any] = Field(default_factory=dict)


class ActionExecutionResult(BaseModel):
    action_id: str
    success: bool
    verified: bool = False
    message: str
    platform: Literal["android", "ios"]
    unsupported_on_platform: bool = False
    error_code: str | None = None
    post_state_summary: str | None = None


class AgentExecuteRequest(BaseModel):
    session_id: str
    instruction: str = Field(..., min_length=1, max_length=2000)
    platform: Literal["android", "ios"]
    screen_context: str | None = Field(default=None, max_length=10000)
    ui_tree: list[dict[str, Any]] = Field(default_factory=list)


class AgentExecuteResponse(BaseModel):
    session_id: str
    plan: AgentPlan
    next_action: MobileAction | None = None
    requires_confirmation: bool = False
    status: Literal["planned", "awaiting_confirmation", "executing", "completed", "blocked"]
    message: str
    prompt_injection_warnings: list[str] = Field(default_factory=list)


class AgentConfirmRequest(BaseModel):
    session_id: str
    action_id: str
    approved: bool
    platform: Literal["android", "ios"]
    client_result: ActionExecutionResult | None = None


class AgentConfirmResponse(BaseModel):
    session_id: str
    action_id: str
    status: Literal["approved", "rejected", "verified", "failed", "unsupported"]
    verified: bool
    message: str
    next_action: MobileAction | None = None
