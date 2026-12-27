"""Pure verdict logic for trusted-runtime relay observations."""

from typing import Any


def is_success(status: Any) -> bool:
    """Return whether status is an integer HTTP 2xx status."""
    return (
        isinstance(status, int)
        and not isinstance(status, bool)
        and 200 <= status <= 299
    )


def is_blocked(status: Any) -> bool:
    """Return whether status is an integer HTTP 401 or 403 status."""
    return (
        isinstance(status, int)
        and not isinstance(status, bool)
        and status in (401, 403)
    )


def _valid_status(status: Any) -> bool:
    return (
        status is None
        or (
            isinstance(status, int)
            and not isinstance(status, bool)
            and 100 <= status <= 599
        )
    )


def _result(verdict: str, exit_code: int, next_step: str, reason: str) -> dict:
    return {
        "verdict": verdict,
        "exit_code": exit_code,
        "next_step": next_step,
        "reasons": [reason],
    }


def evaluate(obs: dict) -> dict:
    """Evaluate probe observations and return a deterministic verdict."""
    if not isinstance(obs, dict):
        return _result(
            "invalid_observation",
            2,
            "fix_observation",
            "Observation must be a JSON object.",
        )

    direct = obs.get("direct_probe_status")
    relay = obs.get("relay_probe_status")
    deducted = obs.get("gift_quota_deducted_on_relay")

    if not _valid_status(direct) or not _valid_status(relay):
        return _result(
            "invalid_observation",
            2,
            "fix_observation",
            "Probe statuses must be null or integer HTTP statuses from 100 to 599.",
        )

    if is_success(direct):
        return _result(
            "direct_allowed",
            0,
            "call_directly_no_relay_needed",
            "The direct probe succeeded.",
        )

    if is_blocked(direct) and is_success(relay):
        if deducted is True:
            return _result(
                "relay_required_working",
                0,
                "keep_relay_path",
                "Direct access was blocked; the relay succeeded and deducted gift quota.",
            )
        if deducted is False:
            return _result(
                "relay_works_no_gift_deduction",
                1,
                "check_quota_source_before_burning",
                "The relay succeeded, but gift quota was not deducted.",
            )
        return _result(
            "relay_works_deduction_unverified",
            1,
            "verify_deduction_with_one_probe",
            "The relay succeeded, but gift quota deduction is unverified.",
        )

    if is_blocked(direct) and relay is None:
        return _result(
            "direct_blocked_relay_untested",
            1,
            "probe_trusted_runtime_relay",
            "Direct access was blocked and the relay has not been tested.",
        )

    if is_blocked(direct) and is_blocked(relay):
        return _result(
            "relay_also_blocked",
            2,
            "stop_retrying_check_governance_rules",
            "Both direct access and the relay were blocked.",
        )

    if direct is None and is_success(relay):
        return _result(
            "relay_only_evidence",
            1,
            "probe_direct_once_to_confirm_governance",
            "The relay succeeded, but there is no direct-probe result.",
        )

    return _result(
        "inconclusive_transient",
        1,
        "retry_probe_later_do_not_conclude",
        "The observations do not establish a successful or blocked source path.",
    )
