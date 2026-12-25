"""Observe-Plan-Act-Verify Agent Orchestrator."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.planner import generate_plan
from app.agent.tool_router import build_mobile_action
from app.agent.verifier import verify_action_outcome
from app.core.config import Settings
from app.db.models import ActionLogModel, SessionModel
from app.providers.base import ProviderUnavailableError
from app.providers.registry import ProviderRegistry
from app.schemas.agent import (
    ActionExecutionResult,
    AgentConfirmResponse,
    AgentExecuteResponse,
    MobileAction,
)
from app.services.audit_service import record_audit_event
from app.services.prompt_guard import inspect_screen_content

EXECUTABLE_ACTIONS = {
    "tap",
    "long_press",
    "scroll",
    "type",
    "type_text",
    "fill_personal_information",
    "navigate",
    "open_url",
}
NON_EXECUTABLE_ACTIONS = {
    "inspect_screen",
    "identify_form_fields",
    "verify_fields",
    "ask_confirmation",
    "finish",
}


class DuplicateActionError(RuntimeError):
    """Raised when an identical action is already pending execution for a session."""


class AgentOrchestrator:
    """Coordinates Observe -> Understand -> Plan -> Policy Gate -> Act -> Verify."""

    def __init__(self, settings: Settings, registry: ProviderRegistry) -> None:
        self.settings = settings
        self.registry = registry
        self._recent_action_hashes: dict[str, set[str]] = {}

    def _action_fingerprint(self, session_id: str, action: MobileAction) -> str:
        raw = f"{session_id}:{action.type}:{action.target or ''}:{sorted(action.payload.items())}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    async def execute_instruction(
        self,
        db: AsyncSession,
        session: SessionModel,
        *,
        user_id: str,
        instruction: str,
        platform: str,
        screen_context: str | None = None,
        ui_tree: list[dict[str, object]] | None = None,
    ) -> AgentExecuteResponse:
        # 1. OBSERVE + PROMPT-INJECTION GUARD
        combined_screen = screen_context or session.last_screen_summary or ""
        if ui_tree:
            combined_screen += "\nVisible UI tree:\n" + json.dumps(
                ui_tree[:120], ensure_ascii=False, separators=(",", ":")
            )
        guard = inspect_screen_content(combined_screen)

        if guard.injection_detected:
            await record_audit_event(
                db,
                "prompt_injection_detected",
                user_id=user_id,
                session_id=session.id,
                severity="warning",
                details={"warnings": guard.warnings},
            )

        # 2. PLAN via ReasoningProvider (Strategy A or B)
        reasoning_provider = self.registry.get_reasoning(session.reasoning_provider)
        plan, _ = await generate_plan(
            instruction=instruction,
            platform=platform,
            screen_context=guard.wrapped_content,
            untrusted_detected=guard.injection_detected,
            reasoning_provider=reasoning_provider,
            max_steps=self.settings.agent_max_steps,
        )

        unsupported_steps = [
            step.action
            for step in plan.steps
            if step.action not in EXECUTABLE_ACTIONS and step.action not in NON_EXECUTABLE_ACTIONS
        ]
        if unsupported_steps:
            return AgentExecuteResponse(
                session_id=session.id,
                plan=plan,
                next_action=None,
                requires_confirmation=False,
                status="blocked",
                message=f"Unsupported planned action: {unsupported_steps[0]}",
                prompt_injection_warnings=guard.warnings,
            )

        # 3. SELECT FIRST EXECUTABLE STEP & CHECK POLICY
        first_exec_step = next(
            (step for step in plan.steps if step.action in EXECUTABLE_ACTIONS),
            None,
        )
        if first_exec_step is None:
            return AgentExecuteResponse(
                session_id=session.id,
                plan=plan,
                next_action=None,
                requires_confirmation=False,
                status="completed",
                message="Plan created with no device-mutating action required.",
                prompt_injection_warnings=guard.warnings,
            )

        mobile_action = build_mobile_action(
            first_exec_step.action,
            platform=platform,
            target=first_exec_step.target,
            value=first_exec_step.value,
            instruction=instruction,
            model_requested_confirmation=first_exec_step.requires_confirmation,
        )

        # Duplicate-action prevention
        fingerprint = self._action_fingerprint(session.id, mobile_action)
        seen = self._recent_action_hashes.setdefault(session.id, set())
        if fingerprint in seen:
            return AgentExecuteResponse(
                session_id=session.id,
                plan=plan,
                next_action=None,
                requires_confirmation=False,
                status="blocked",
                message="Skipped duplicate action that is already pending or executed in this session.",
                prompt_injection_warnings=guard.warnings,
            )
        seen.add(fingerprint)

        # Block arbitrary UI automation on iOS honestly
        if platform == "ios" and not mobile_action.platform_support.get("ios", False):
            log_row = ActionLogModel(
                id=mobile_action.id,
                session_id=session.id,
                user_id=user_id,
                action_type=mobile_action.type,
                target=mobile_action.target,
                payload_json=mobile_action.payload,
                platform=platform,
                requires_confirmation=False,
                confirmation_reason=mobile_action.confirmation_reason,
                status="unsupported",
                verified=False,
                result_message=mobile_action.platform_support.get("iosNote"),
                completed_at=datetime.now(UTC),
            )
            db.add(log_row)
            await db.commit()
            return AgentExecuteResponse(
                session_id=session.id,
                plan=plan,
                next_action=mobile_action,
                requires_confirmation=False,
                status="blocked",
                message=str(mobile_action.platform_support.get("iosNote")),
                prompt_injection_warnings=guard.warnings,
            )

        # Persist action log awaiting confirmation or execution
        initial_status = (
            "awaiting_confirmation" if mobile_action.requires_confirmation else "executing"
        )
        first_exec_step.status = (
            "awaiting_confirmation" if mobile_action.requires_confirmation else "running"
        )
        log_row = ActionLogModel(
            id=mobile_action.id,
            session_id=session.id,
            user_id=user_id,
            action_type=mobile_action.type,
            target=mobile_action.target,
            payload_json=mobile_action.payload,
            platform=platform,
            requires_confirmation=mobile_action.requires_confirmation,
            confirmation_reason=mobile_action.confirmation_reason,
            status=initial_status,
        )
        db.add(log_row)
        await db.commit()

        if mobile_action.requires_confirmation:
            await record_audit_event(
                db,
                "action_confirmation_requested",
                user_id=user_id,
                session_id=session.id,
                severity="info",
                details={
                    "action_id": mobile_action.id,
                    "action_type": mobile_action.type,
                    "reason": mobile_action.confirmation_reason,
                },
            )

        return AgentExecuteResponse(
            session_id=session.id,
            plan=plan,
            next_action=mobile_action,
            requires_confirmation=mobile_action.requires_confirmation,
            status=initial_status,  # type: ignore[arg-type]
            message=(
                mobile_action.confirmation_reason
                if mobile_action.requires_confirmation
                else f"Ready to execute '{mobile_action.type}' on {platform}."
            )
            or "Action prepared.",
            prompt_injection_warnings=guard.warnings,
        )

    async def confirm_and_verify(
        self,
        db: AsyncSession,
        session: SessionModel,
        *,
        user_id: str,
        action_id: str,
        approved: bool,
        platform: str,
        client_result: ActionExecutionResult | None = None,
    ) -> AgentConfirmResponse:
        result = await db.execute(
            select(ActionLogModel).where(
                ActionLogModel.id == action_id,
                ActionLogModel.session_id == session.id,
                ActionLogModel.user_id == user_id,
            )
        )
        action_row = result.scalar_one_or_none()
        if action_row is None:
            raise LookupError(f"Action '{action_id}' not found for session '{session.id}'")

        if not approved:
            action_row.status = "rejected"
            action_row.verified = False
            action_row.result_message = "Action rejected by user."
            action_row.completed_at = datetime.now(UTC)
            await db.commit()
            await record_audit_event(
                db,
                "action_rejected",
                user_id=user_id,
                session_id=session.id,
                details={"action_id": action_id, "action_type": action_row.action_type},
            )
            return AgentConfirmResponse(
                session_id=session.id,
                action_id=action_id,
                status="rejected",
                verified=False,
                message="Action cancelled as requested.",
            )

        if client_result is None:
            action_row.status = "approved"
            await db.commit()
            await record_audit_event(
                db,
                "action_approved",
                user_id=user_id,
                session_id=session.id,
                details={"action_id": action_id, "action_type": action_row.action_type},
            )
            return AgentConfirmResponse(
                session_id=session.id,
                action_id=action_id,
                status="approved",
                verified=False,
                message="Action approved. Proceed on device and report post-action state.",
            )

        # Verify outcome
        verified, note = verify_action_outcome(client_result, expected_platform=platform)
        if client_result.unsupported_on_platform:
            action_row.status = "unsupported"
            response_status = "unsupported"
        elif verified:
            action_row.status = "verified"
            response_status = "verified"
        else:
            action_row.status = "failed"
            response_status = "failed"

        action_row.verified = verified
        action_row.result_message = note
        action_row.completed_at = datetime.now(UTC)
        await db.commit()

        await record_audit_event(
            db,
            f"action_{response_status}",
            user_id=user_id,
            session_id=session.id,
            details={"action_id": action_id, "verified": verified, "note": note},
        )
        return AgentConfirmResponse(
            session_id=session.id,
            action_id=action_id,
            status=response_status,  # type: ignore[arg-type]
            verified=verified,
            message=note,
        )

    def clear_session(self, session_id: str) -> None:
        self._recent_action_hashes.pop(session_id, None)


def handle_provider_error(exc: ProviderUnavailableError) -> str:
    return str(exc)
