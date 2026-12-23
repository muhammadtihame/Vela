"""Structured task planner converting reasoning-provider output into validated AgentPlans."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from app.agent.tool_router import evaluate_confirmation_policy
from app.providers.base import ProviderUnavailableError, ReasoningProvider
from app.schemas.agent import AgentPlan, AgentPlanStep


async def generate_plan(
    instruction: str,
    *,
    platform: str,
    screen_context: str,
    untrusted_detected: bool,
    reasoning_provider: ReasoningProvider | None,
    max_steps: int = 12,
) -> tuple[AgentPlan, bool]:
    """Generate a structured AgentPlan.

    Returns (plan, used_provider). If no reasoning provider is available, raises
    ProviderUnavailableError rather than faking AI reasoning in production.
    """
    if reasoning_provider is None:
        raise ProviderUnavailableError(
            "No reasoning provider available to create an execution plan."
        )

    raw_plan: dict[str, Any] = await reasoning_provider.plan(
        instruction=instruction,
        context={
            "platform": platform,
            "screen_context": screen_context,
            "untrusted_content_detected": untrusted_detected,
        },
    )

    goal = str(raw_plan.get("goal") or instruction).strip()
    raw_steps = raw_plan.get("steps") or []
    steps: list[AgentPlanStep] = []
    for idx, step in enumerate(raw_steps[:max_steps]):
        if not isinstance(step, dict):
            continue
        action_name = str(step.get("action") or "inspect_screen")
        target = step.get("target")
        value = step.get("value")
        model_confirm = bool(step.get("requires_confirmation", False))
        requires_confirm, _ = evaluate_confirmation_policy(
            action_name,
            str(target) if target is not None else None,
            str(value) if value is not None else None,
            instruction=instruction,
            model_requested=model_confirm,
        )
        steps.append(
            AgentPlanStep(
                index=idx,
                action=action_name,
                target=str(target) if target is not None else None,
                value=str(value) if value is not None else None,
                requires_confirmation=requires_confirm,
                status="pending",
            )
        )

    plan = AgentPlan(
        plan_id=str(uuid.uuid4()),
        goal=goal,
        steps=steps,
        created_at=datetime.now(UTC),
        untrusted_content_detected=untrusted_detected,
    )
    return plan, True
