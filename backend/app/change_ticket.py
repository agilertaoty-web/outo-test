"""变更工单状态机定义"""
from __future__ import annotations

from datetime import datetime, timezone

VALID_STATES = {
    "draft",
    "precheck_pass",
    "generated",
    "executed",
    "postcheck_pass",
    "rollback_required",
    "rolled_back",
}

ACTION_TO_TARGET = {
    "pass_precheck": "precheck_pass",
    "generate_config": "generated",
    "mark_executed": "executed",
    "pass_postcheck": "postcheck_pass",
    "require_rollback": "rollback_required",
    "cancel_rollback": "executed",
    "mark_rolled_back": "rolled_back",
}

ALLOWED_ACTIONS = {
    "draft": {"pass_precheck"},
    "precheck_pass": {"generate_config"},
    "generated": {"mark_executed"},
    "executed": {"pass_postcheck", "require_rollback"},
    "rollback_required": {"mark_rolled_back", "cancel_rollback"},
    "postcheck_pass": set(),
    "rolled_back": set(),
}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def next_state(current_state: str, action: str) -> str:
    if current_state not in VALID_STATES:
        raise ValueError(f"无效当前状态: {current_state}")
    if action not in ACTION_TO_TARGET:
        raise ValueError(f"无效动作: {action}")
    if action not in ALLOWED_ACTIONS[current_state]:
        raise ValueError(f"动作 {action} 不允许从状态 {current_state} 执行")
    return ACTION_TO_TARGET[action]
