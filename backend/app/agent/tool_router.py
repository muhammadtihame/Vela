"""Policy-enforcing tool router for Android vs iOS mobile actions."""

from __future__ import annotations

import re
import uuid
from typing import Any

from app.schemas.agent import MobileAction

HIGH_RISK_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("send_message", re.compile(r"\b(send|reply|message|email|tweet|post|dm)\b", re.IGNORECASE)),
    ("submit_application", re.compile(r"\b(submit|apply|confirm\s+application)\b", re.IGNORECASE)),
    ("payment_or_purchase", re.compile(r"\b(pay|purchase|buy|checkout|order|transfer|wire)\b", re.IGNORECASE)),
    ("delete_data", re.compile(r"\b(delete|remove|erase|trash|uninstall|clear\s+all)\b", re.IGNORECASE)),
    ("share_private_info", re.compile(r"\b(share|ssn|passport|bank|card|private|credential)\b", re.IGNORECASE)),
    ("security_settings", re.compile(r"\b(password|2fa|security|permission|biometric|admin)\b", re.IGNORECASE)),
]

ANDROID_ONLY_ACTIONS = {"tap", "long_press", "scroll", "type"}


def evaluate_confirmation_policy(
    action_type: str,
    target: str | None,
    value: str | None,
    instruction: str = "",
    model_requested: bool = False,
) -> tuple[bool, str | None]:
    """Server-side mandatory confirmation check. Never trusts the model alone."""
    if model_requested:
        return True, "Model marked this action as requiring explicit user confirmation."

    combined = " ".join(part for part in [action_type, target or "", value or "", instruction] if part)
    for reason_key, pattern in HIGH_RISK_PATTERNS:
        if pattern.search(combined):
            readable = reason_key.replace("_", " ")
            return True, f"Confirmation required for sensitive action ({readable})."

    if action_type == "type" and target and re.search(r"(email|phone|address|name|dob|ssn)", target, re.IGNORECASE):
        return True, "Confirmation required before sharing or entering personal profile information."

    return False, None


def build_mobile_action(
    action_type: str,
    *,
    platform: str,
    target: str | None = None,
    value: str | None = None,
    coordinates: dict[str, int] | None = None,
    scroll_direction: str | None = None,
    instruction: str = "",
    model_requested_confirmation: bool = False,
) -> MobileAction:
    normalized_type = _normalize_action_type(action_type)
    requires_confirm, reason = evaluate_confirmation_policy(
        normalized_type,
        target,
        value,
        instruction=instruction,
        model_requested=model_requested_confirmation,
    )

    payload: dict[str, Any] = {}
    if value is not None:
        payload["value"] = value
    if coordinates is not None:
        payload["coordinates"] = coordinates
    if normalized_type == "scroll":
        direction = scroll_direction or value
        if direction is not None:
            payload["direction"] = direction

    ios_supported = normalized_type not in ANDROID_ONLY_ACTIONS
    platform_support: dict[str, Any] = {
        "android": True,
        "ios": ios_supported,
    }
    if not ios_supported:
        platform_support["iosNote"] = (
            "iOS does not permit third-party apps to tap, scroll, or type inside other apps. "
            "Use App Intents, Shortcuts, or deep links instead."
        )

    if platform == "ios" and not ios_supported:
        requires_confirm = False
        reason = platform_support["iosNote"]

    return MobileAction(
        id=str(uuid.uuid4()),
        type=normalized_type,  # type: ignore[arg-type]
        target=target,
        payload=payload,
        requires_confirmation=requires_confirm,
        confirmation_reason=reason,
        platform_support=platform_support,
    )


def _normalize_action_type(raw: str) -> str:
    mapping = {
        "type_text": "type",
        "fill_personal_information": "type",
        "tap": "tap",
        "click": "tap",
        "long_press": "long_press",
        "scroll": "scroll",
        "navigate": "navigate",
        "open_url": "open_url",
    }
    try:
        return mapping[raw]
    except KeyError as exc:
        raise ValueError(f"Unsupported mobile action '{raw}'.") from exc
