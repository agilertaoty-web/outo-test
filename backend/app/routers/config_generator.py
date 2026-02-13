"""API路由 - 配置生成接口"""
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import PlainTextResponse
from app.schemas import (
    ChangeTicketCreateRequest,
    ChangeTicketTransitionRequest,
    ConfigRequest,
    PairBundleRequest,
    PairBundleStepCompleteRequest,
    PairBundleStepRetryRequest,
    PairBundleTicketCreateRequest,
    RoutePublishScenario,
    RoutePublishValidationRequest,
)
from app.generator import generate_config
from app.pair_bundle import build_pair_bundle_plan
from app.validator import validate_config_request
from app.validation_engine import build_required_commands, evaluate_route_publish
from app.ticket_store import create_ticket, get_ticket, list_tickets, merge_ticket_metadata, transition_ticket
from app.change_ticket import utc_now_iso

router = APIRouter(tags=["配置生成"])


@router.post("/generate")
def api_generate(req: ConfigRequest):
    """生成路由器配置脚本"""
    errors = validate_config_request(req.model_dump())
    if errors:
        raise HTTPException(status_code=422, detail={"validation_errors": errors})

    result = generate_config(req)
    return result


@router.get("/device-models")
def api_device_models():
    """获取支持的设备型号列表"""
    return {
        "models": [
            {"value": "NE40E-X3", "label": "NE40E-X3"},
            {"value": "NE40E-X8", "label": "NE40E-X8"},
            {"value": "NE40E-X16", "label": "NE40E-X16"},
            {"value": "NE8000-X8", "label": "NE8000-X8"},
        ]
    }


@router.get("/scenes")
def api_scenes():
    """获取支持的场景类型"""
    return {
        "scenes": [
            {"value": "device_init", "label": "设备开局"},
            {"value": "expand", "label": "扩容/新增业务"},
            {"value": "cutover", "label": "业务割接"},
            {"value": "link_expand", "label": "链路扩容"},
            {"value": "inspection", "label": "设备巡检"},
            {"value": "route_publish", "label": "路由发布（专用场景）"},
        ]
    }


@router.get("/templates/info")
def api_template_info():
    """获取模板层级说明"""
    return {
        "layers": [
            {"id": "basic", "name": "Layer 1 - 基础配置", "desc": "设备管理、AAA、NTP、SNMP"},
            {"id": "interface", "name": "Layer 2 - 接口配置", "desc": "物理口、Eth-Trunk、Loopback、子接口"},
            {"id": "protocol", "name": "Layer 3 - 协议配置", "desc": "ISIS、BGP、MPLS/SR"},
            {"id": "service", "name": "Layer 4 - 业务配置", "desc": "L3VPN、L2VPN"},
            {"id": "route_policy", "name": "路由策略", "desc": "Route-Policy、IP-Prefix、Community"},
            {"id": "route_publish", "name": "路由发布", "desc": "路由引入/发布"},
            {"id": "qos", "name": "QoS策略", "desc": "流分类、流量监管、队列调度"},
            {"id": "link_expand", "name": "链路扩容", "desc": "新增链路、Trunk扩容、带宽升级"},
            {"id": "inspection", "name": "设备巡检", "desc": "巡检脚本生成"},
            {"id": "route_publish_scenario", "name": "路由发布专用", "desc": "5G APN、IP前缀列表、BGP发布等专用场景"},
        ]
    }


@router.post("/precheck/commands")
def api_precheck_commands(scenario: RoutePublishScenario):
    """生成路由发布预检命令清单"""
    return {
        "phase": "precheck",
        "required_commands": build_required_commands(scenario, "precheck"),
    }


@router.post("/postcheck/commands")
def api_postcheck_commands(scenario: RoutePublishScenario):
    """生成路由发布后检命令清单"""
    return {
        "phase": "postcheck",
        "required_commands": build_required_commands(scenario, "postcheck"),
    }


@router.post("/precheck/evaluate")
def api_precheck_evaluate(req: RoutePublishValidationRequest):
    """评估路由发布预检结果（支持配置日志+命令回传）"""
    result = evaluate_route_publish(
        phase="precheck",
        scenario=req.route_publish_scenario,
        evidence_raw=req.evidence_text,
        config_log=req.config_log_text,
        collect_time_override=req.collect_time,
        hints=req.static_check_hints,
    )
    return result


@router.post("/postcheck/evaluate")
def api_postcheck_evaluate(req: RoutePublishValidationRequest):
    """评估路由发布后检结果（支持配置日志+命令回传）"""
    result = evaluate_route_publish(
        phase="postcheck",
        scenario=req.route_publish_scenario,
        evidence_raw=req.evidence_text,
        config_log=req.config_log_text,
        collect_time_override=req.collect_time,
        hints=req.static_check_hints,
    )
    return result


@router.post("/change-tickets")
def api_create_change_ticket(req: ChangeTicketCreateRequest):
    """创建变更工单"""
    return create_ticket(scene=req.scene, payload=req.payload)


@router.get("/change-tickets")
def api_list_change_tickets(
    scene: str = Query(default="", description="按场景过滤"),
    state: str = Query(default="", description="按状态过滤"),
    limit: int = Query(default=50, ge=1, le=500),
):
    """查询变更工单列表"""
    items = list_tickets(scene=scene, state=state, limit=limit)
    return {
        "items": items,
        "count": len(items),
    }


@router.get("/change-tickets/{ticket_id}")
def api_get_change_ticket(ticket_id: int):
    """查询变更工单"""
    ticket = get_ticket(ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="工单不存在")
    return ticket


@router.post("/change-tickets/{ticket_id}/transition")
def api_transition_change_ticket(ticket_id: int, req: ChangeTicketTransitionRequest):
    """推进变更工单状态"""
    try:
        return transition_ticket(ticket_id=ticket_id, action=req.action, meta=req.meta)
    except KeyError:
        raise HTTPException(status_code=404, detail="工单不存在")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/change-tickets/{ticket_id}/evidence")
def api_get_change_ticket_evidence(ticket_id: int):
    """查询工单前后检证据留档"""
    ticket = get_ticket(ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="工单不存在")
    return {
        "id": ticket["id"],
        "state": ticket["state"],
        "precheck_evidence": ticket.get("precheck_evidence"),
        "postcheck_evidence": ticket.get("postcheck_evidence"),
        "updated_at": ticket["updated_at"],
    }


@router.get("/change-tickets/{ticket_id}/evidence/download")
def api_download_change_ticket_evidence(ticket_id: int, phase: str = Query(default="precheck")):
    """下载工单证据文本"""
    ticket = get_ticket(ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="工单不存在")
    if phase not in {"precheck", "postcheck"}:
        raise HTTPException(status_code=400, detail="phase 仅支持 precheck 或 postcheck")

    evidence = ticket.get(f"{phase}_evidence") or {}
    lines = [
        f"TICKET_ID: {ticket['id']}",
        f"SCENE: {ticket['scene']}",
        f"STATE: {ticket['state']}",
        f"PHASE: {phase}",
        f"UPDATED_AT: {ticket['updated_at']}",
        "",
        "=== REQUIRED_COMMANDS ===",
    ]
    for cmd in evidence.get("required_commands") or []:
        lines.append(cmd)
    lines.extend(
        [
            "",
            "=== COLLECT_TIME ===",
            evidence.get("collect_time", ""),
            "",
            "=== EVIDENCE_TEXT ===",
            evidence.get("evidence_text", ""),
            "",
            "=== CONFIG_LOG_TEXT ===",
            evidence.get("config_log_text", ""),
        ]
    )
    body = "\n".join(lines).strip() + "\n"
    filename = f"ticket_{ticket_id}_{phase}_evidence.txt"
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return PlainTextResponse(content=body, headers=headers)


@router.post("/pair-bundles/plan")
def api_plan_pair_bundle(req: PairBundleRequest):
    """生成成对设备任务包（脚本+命令+执行顺序）"""
    return build_pair_bundle_plan(req)


def _progress_view(ticket: dict) -> dict:
    plan = (ticket.get("payload") or {}).get("pair_bundle_plan") or {}
    runbook = plan.get("runbook") or []
    metadata = ticket.get("metadata") or {}
    step_results = metadata.get("pair_step_results") or {}

    merged_steps = []
    all_pass = True
    blocked = False
    next_step = None
    for step in runbook:
        key = str(step["step"])
        result = step_results.get(key)
        if result:
            status = "PASS" if result.get("outcome") == "PASS" else "FAIL"
            if status != "PASS":
                blocked = True
                all_pass = False
        else:
            status = "PENDING"
            all_pass = False
            if next_step is None and not blocked:
                next_step = step["step"]
        merged_steps.append(
            {
                **step,
                "status": status,
                "notes": result.get("notes", "") if result else "",
                "updated_at": result.get("updated_at", "") if result else "",
            }
        )
    return {
        "bundle_id": plan.get("bundle_id"),
        "bundle_name": plan.get("bundle_name"),
        "execution_order": plan.get("execution_order"),
        "stop_on_failure": plan.get("stop_on_failure"),
        "summary": plan.get("summary", {}),
        "steps": merged_steps,
        "next_step": next_step,
        "blocked": blocked,
        "all_pass": all_pass,
    }


def _advance_pair_ticket_state(ticket: dict, step_action: str, outcome: str, complete: bool) -> dict:
    state = ticket["state"]
    if outcome == "FAIL" and step_action == "run_postcheck" and state == "executed":
        return transition_ticket(ticket["id"], "require_rollback")
    if outcome == "PASS":
        if step_action == "run_precheck" and state == "draft":
            ticket = transition_ticket(ticket["id"], "pass_precheck")
            state = ticket["state"]
        if step_action == "apply_change_script" and state == "precheck_pass":
            ticket = transition_ticket(ticket["id"], "generate_config")
            state = ticket["state"]
        if step_action == "apply_change_script" and state == "generated":
            ticket = transition_ticket(ticket["id"], "mark_executed")
            state = ticket["state"]
        if step_action == "run_postcheck" and complete and state == "executed":
            ticket = transition_ticket(ticket["id"], "pass_postcheck")
    return ticket


@router.post("/pair-bundles/tickets")
def api_create_pair_bundle_ticket(req: PairBundleTicketCreateRequest):
    """创建双机任务包工单"""
    plan = build_pair_bundle_plan(req.bundle_request)
    ticket = create_ticket(
        scene="pair_route_publish",
        payload={"pair_bundle_plan": plan},
    )
    meta = {
        "pair_bundle_id": plan.get("bundle_id"),
        "pair_step_results": {},
    }
    ticket = merge_ticket_metadata(ticket["id"], meta, last_action="pair_bundle_created")
    return {
        **ticket,
        "pair_progress": _progress_view(ticket),
    }


@router.get("/pair-bundles/tickets/{ticket_id}")
def api_get_pair_bundle_ticket(ticket_id: int):
    """查询双机任务包工单进度"""
    ticket = get_ticket(ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="工单不存在")
    if ticket.get("scene") != "pair_route_publish":
        raise HTTPException(status_code=400, detail="该工单不是双机任务包工单")
    return {
        **ticket,
        "pair_progress": _progress_view(ticket),
    }


@router.post("/pair-bundles/tickets/{ticket_id}/steps/{step_no}/complete")
def api_complete_pair_bundle_step(ticket_id: int, step_no: int, req: PairBundleStepCompleteRequest):
    """回填双机任务包步骤结果并推进状态"""
    ticket = get_ticket(ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="工单不存在")
    if ticket.get("scene") != "pair_route_publish":
        raise HTTPException(status_code=400, detail="该工单不是双机任务包工单")

    plan = (ticket.get("payload") or {}).get("pair_bundle_plan") or {}
    runbook = plan.get("runbook") or []
    target = next((item for item in runbook if item.get("step") == step_no), None)
    if target is None:
        raise HTTPException(status_code=404, detail=f"步骤不存在: {step_no}")

    progress = _progress_view(ticket)
    if progress["blocked"]:
        raise HTTPException(status_code=400, detail="当前任务包已阻塞，请处理失败步骤后再继续")
    if progress["next_step"] is not None and progress["next_step"] != step_no:
        raise HTTPException(status_code=400, detail=f"当前可执行步骤是 {progress['next_step']}，不允许越步提交")

    metadata = ticket.get("metadata") or {}
    step_results = metadata.get("pair_step_results") or {}
    key = str(step_no)
    if key in step_results:
        raise HTTPException(status_code=400, detail="该步骤已提交结果，不可重复提交")
    step_results[key] = {
        "outcome": req.outcome,
        "notes": req.notes,
        "updated_at": utc_now_iso(),
    }
    ticket = merge_ticket_metadata(
        ticket_id,
        {"pair_step_results": step_results},
        last_action=f"pair_step_{step_no}_{req.outcome.lower()}",
    )

    new_progress = _progress_view(ticket)
    ticket = _advance_pair_ticket_state(
        ticket=ticket,
        step_action=target.get("action", ""),
        outcome=req.outcome,
        complete=new_progress["all_pass"],
    )
    return {
        **ticket,
        "pair_progress": _progress_view(ticket),
    }


@router.post("/pair-bundles/tickets/{ticket_id}/steps/{step_no}/retry")
def api_retry_pair_bundle_step(ticket_id: int, step_no: int, req: PairBundleStepRetryRequest):
    """解锁并重试双机任务包失败步骤"""
    ticket = get_ticket(ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="工单不存在")
    if ticket.get("scene") != "pair_route_publish":
        raise HTTPException(status_code=400, detail="该工单不是双机任务包工单")

    plan = (ticket.get("payload") or {}).get("pair_bundle_plan") or {}
    runbook = plan.get("runbook") or []
    target = next((item for item in runbook if item.get("step") == step_no), None)
    if target is None:
        raise HTTPException(status_code=404, detail=f"步骤不存在: {step_no}")

    progress = _progress_view(ticket)
    if not progress["blocked"]:
        raise HTTPException(status_code=400, detail="当前任务包未阻塞，无需解锁")

    metadata = ticket.get("metadata") or {}
    step_results = metadata.get("pair_step_results") or {}
    key = str(step_no)
    step_result = step_results.get(key)
    if not step_result or step_result.get("outcome") != "FAIL":
        raise HTTPException(status_code=400, detail="仅支持重试失败步骤")

    step_results.pop(key, None)
    retry_audit = list(metadata.get("pair_retry_audit") or [])
    retry_audit.append(
        {
            "step": step_no,
            "device_name": target.get("device_name", ""),
            "action": target.get("action", ""),
            "reason": req.reason,
            "updated_at": utc_now_iso(),
        }
    )
    ticket = merge_ticket_metadata(
        ticket_id,
        {
            "pair_step_results": step_results,
            "pair_retry_audit": retry_audit,
        },
        last_action=f"pair_step_{step_no}_retry",
    )

    if ticket.get("state") == "rollback_required" and target.get("action") == "run_postcheck":
        ticket = transition_ticket(ticket["id"], "cancel_rollback")

    return {
        **ticket,
        "pair_progress": _progress_view(ticket),
    }
