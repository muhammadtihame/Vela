"""Post-action outcome verifier for the Observe-Plan-Act-Verify loop."""

from __future__ import annotations

from app.schemas.agent import ActionExecutionResult


def verify_action_outcome(
    result: ActionExecutionResult | None,
    expected_platform: str,
) -> tuple[bool, str]:
    """Verify whether a client-reported action actually succeeded."""
    if result is None:
        return False, "Awaiting device execution confirmation and post-action observation."
    if result.unsupported_on_platform:
        return (
            False,
            f"Action is not supported on {expected_platform}: {result.message}",
        )
    if not result.success:
        detail = result.error_code or "execution_failed"
        return False, f"Action failed ({detail}): {result.message}"
    if result.verified:
        return True, result.post_state_summary or "Action verified against updated screen state."
    return (
        False,
        "Action executed but post-action screen state has not yet been independently verified.",
    )
