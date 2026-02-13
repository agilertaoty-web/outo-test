"""成对设备任务包规划"""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from app.generator import generate_config
from app.schemas import PairBundleRequest
from app.validation_engine import build_required_commands


def _ordered_devices(req: PairBundleRequest):
    by_role = {d.role: d for d in req.devices}
    if req.execution_order == "secondary_first":
        return [by_role["secondary"], by_role["primary"]]
    return [by_role["primary"], by_role["secondary"]]


def build_pair_bundle_plan(req: PairBundleRequest) -> dict:
    ordered = _ordered_devices(req)
    device_items = []

    for device in ordered:
        config_result = generate_config(device.config_request)
        scenario = device.route_publish_scenario or device.config_request.route_publish_scenario
        precheck_commands = build_required_commands(scenario, "precheck") if scenario else []
        postcheck_commands = build_required_commands(scenario, "postcheck") if scenario else []

        device_items.append(
            {
                "device_name": device.device_name,
                "role": device.role,
                "precheck_commands": precheck_commands,
                "change_script": config_result["full_config"],
                "sections": config_result["sections"],
                "postcheck_commands": postcheck_commands,
            }
        )

    runbook = []
    step_idx = 1
    for item in device_items:
        runbook.append(
            {
                "step": step_idx,
                "device_name": item["device_name"],
                "role": item["role"],
                "action": "run_precheck",
                "gate": "PASS",
            }
        )
        step_idx += 1
        runbook.append(
            {
                "step": step_idx,
                "device_name": item["device_name"],
                "role": item["role"],
                "action": "apply_change_script",
                "gate": "completed",
            }
        )
        step_idx += 1
        runbook.append(
            {
                "step": step_idx,
                "device_name": item["device_name"],
                "role": item["role"],
                "action": "run_postcheck",
                "gate": "PASS",
            }
        )
        step_idx += 1

    return {
        "bundle_id": f"pair-{uuid4().hex[:12]}",
        "bundle_name": req.bundle_name,
        "scene": req.scene,
        "execution_order": req.execution_order,
        "stop_on_failure": req.stop_on_failure,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "devices": device_items,
        "runbook": runbook,
        "summary": {
            "device_count": len(device_items),
            "gates": ["precheck PASS", "postcheck PASS"],
            "policy": "任一步骤失败则停止后续步骤" if req.stop_on_failure else "失败后继续并人工决策",
        },
    }
