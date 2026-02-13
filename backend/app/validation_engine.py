"""路由发布场景校验引擎（预检/后检）"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
import re
from typing import Literal

from app.schemas import RoutePublishScenario, StaticCheckHints

CheckStatus = Literal["PASS", "FAIL", "UNKNOWN", "STALE"]

NO_ROUTE_KEYWORDS = [
    "no matching route",
    "route not exist",
    "not found",
    "does not exist",
    "no route",
    "没有匹配",
    "未找到",
]

SEVERE_ALARM_KEYWORDS = [
    "critical",
    "major",
    "严重",
    "重要",
]


@dataclass
class ParsedEvidence:
    device: str
    collect_time_raw: str
    commands: dict[str, str]


def parse_command_blocks(raw_text: str) -> ParsedEvidence:
    """解析设备查询回传文本"""
    device = ""
    collect_time_raw = ""
    commands: dict[str, str] = {}

    if not raw_text:
        return ParsedEvidence(device="", collect_time_raw="", commands={})

    device_match = re.search(r"^===\s*DEVICE:\s*(.+?)\s*===$", raw_text, re.M)
    if device_match:
        device = device_match.group(1).strip()

    ts_match = re.search(r"^===\s*COLLECT_TIME:\s*(.+?)\s*===$", raw_text, re.M)
    if ts_match:
        collect_time_raw = ts_match.group(1).strip()

    pattern = re.compile(r"===\s*CMD:\s*(.+?)\s*===\n(.*?)\n===\s*END\s*===", re.S)
    for match in pattern.finditer(raw_text):
        cmd = match.group(1).strip()
        output = match.group(2).strip()
        commands[cmd] = output

    return ParsedEvidence(device=device, collect_time_raw=collect_time_raw, commands=commands)


def parse_collect_time(raw: str) -> datetime | None:
    if not raw:
        return None
    text = raw.strip()
    fmt_candidates = [
        "%Y-%m-%d %H:%M:%S %z",
        "%Y-%m-%d %H:%M:%S",
    ]
    for fmt in fmt_candidates:
        try:
            dt = datetime.strptime(text, fmt)
            if dt.tzinfo is None:
                return dt.replace(tzinfo=timezone.utc)
            return dt
        except ValueError:
            pass
    try:
        iso = datetime.fromisoformat(text)
        if iso.tzinfo is None:
            return iso.replace(tzinfo=timezone.utc)
        return iso
    except ValueError:
        return None


def _contains_any(text: str, patterns: list[str]) -> bool:
    lowered = text.lower()
    return any(p in lowered for p in patterns)


def _find_command_output(commands: dict[str, str], cmd_prefix: str) -> str:
    for key, value in commands.items():
        if key.startswith(cmd_prefix):
            return value
    return ""


def _get_per_ip_outputs(commands: dict[str, str], prefix: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for key, value in commands.items():
        if key.startswith(prefix):
            ip = key[len(prefix):].strip()
            if ip:
                result[ip] = value
    return result


def _evaluate_bgp_peer(output: str) -> CheckStatus:
    if not output:
        return "UNKNOWN"

    total = re.search(r"total\s+number\s+of\s+peers\s*[:：]\s*(\d+)", output, re.I)
    established = re.search(r"peers?\s+in\s+established\s+state\s*[:：]\s*(\d+)", output, re.I)
    if total and established:
        total_count = int(total.group(1))
        est_count = int(established.group(1))
        if total_count == 0:
            return "UNKNOWN"
        return "PASS" if est_count == total_count else "FAIL"

    if re.search(r"\b(idle|active|connect|opensent|openconfirm)\b", output, re.I):
        return "FAIL"
    if re.search(r"\bestablished\b", output, re.I):
        return "PASS"
    return "UNKNOWN"


def _evaluate_prefix_conflict(
    scenario: RoutePublishScenario,
    prefix_output: str,
    config_log: str,
) -> tuple[CheckStatus, str]:
    material = "\n".join([prefix_output or "", config_log or ""]).strip()
    if not material:
        return "UNKNOWN", "缺少 prefix-list 现网信息"

    name = re.escape(scenario.prefix_list_name)
    existing: dict[int, tuple[str, int]] = {}
    pattern = re.compile(
        rf"ip\s+ip-prefix\s+{name}\s+index\s+(\d+)\s+\w+\s+([0-9.]+)\s+(\d+)",
        re.I,
    )
    for m in pattern.finditer(material):
        existing[int(m.group(1))] = (m.group(2), int(m.group(3)))

    for entry in scenario.prefix_entries:
        old = existing.get(entry.index)
        if old and old != (entry.ip, entry.mask):
            return "FAIL", f"index {entry.index} 已存在且前缀不一致: 现网 {old[0]}/{old[1]}"
    return "PASS", "未发现前缀冲突"


def _evaluate_prefix_applied(scenario: RoutePublishScenario, prefix_output: str, config_log: str) -> tuple[CheckStatus, str]:
    material = "\n".join([prefix_output or "", config_log or ""]).strip()
    if not material:
        return "UNKNOWN", "缺少 prefix-list 配置输出"

    for entry in scenario.prefix_entries:
        expected = re.compile(
            rf"ip\s+ip-prefix\s+{re.escape(scenario.prefix_list_name)}\s+index\s+{entry.index}\s+\w+\s+{re.escape(entry.ip)}\s+{entry.mask}\b",
            re.I,
        )
        if not expected.search(material):
            return "FAIL", f"未找到条目 index {entry.index} {entry.ip}/{entry.mask}"
    return "PASS", "所有前缀条目已生效"


def _evaluate_route_conflict(scenario: RoutePublishScenario, route_outputs: dict[str, str]) -> tuple[CheckStatus, str]:
    for entry in scenario.prefix_entries:
        output = route_outputs.get(entry.ip, "")
        if not output:
            return "UNKNOWN", f"缺少命令输出: display ip routing-table {entry.ip}"
        if _contains_any(output, NO_ROUTE_KEYWORDS):
            continue
        if entry.ip in output:
            return "FAIL", f"{entry.ip} 在路由表已存在，疑似冲突"
        return "UNKNOWN", f"无法判定 {entry.ip} 的路由冲突状态"
    return "PASS", "未发现路由冲突"


def _evaluate_bgp_publish(scenario: RoutePublishScenario, bgp_outputs: dict[str, str]) -> tuple[CheckStatus, str]:
    for entry in scenario.prefix_entries:
        output = bgp_outputs.get(entry.ip, "")
        if not output:
            return "UNKNOWN", f"缺少命令输出: display bgp routing-table {entry.ip}"
        if _contains_any(output, NO_ROUTE_KEYWORDS):
            return "FAIL", f"{entry.ip} 未在 BGP 表中可见"
        if entry.ip not in output:
            return "UNKNOWN", f"无法确认 {entry.ip} 是否成功发布"
    return "PASS", "所有目标前缀在 BGP 表可见"


def _evaluate_static_checks(config_log: str, hints: StaticCheckHints | None) -> tuple[CheckStatus, str]:
    if not hints:
        return "PASS", "未提供静态增强校验项"
    if not config_log.strip():
        return "UNKNOWN", "未提供配置日志，无法做静态增强校验"

    for policy in hints.policy_names:
        if not re.search(rf"\broute-policy\s+{re.escape(policy)}\b", config_log, re.I):
            return "FAIL", f"策略不存在: {policy}"

    for rd in hints.rd_values:
        if not re.search(rf"\broute-distinguisher\s+{re.escape(rd)}\b", config_log, re.I):
            return "FAIL", f"RD 不存在: {rd}"

    for rt in hints.rt_values:
        if not re.search(rf"\bvpn-target\s+{re.escape(rt)}\b", config_log, re.I):
            return "FAIL", f"RT 不存在: {rt}"

    for iface in hints.interface_names:
        if re.search(rf"\binterface\s+{re.escape(iface)}\b", config_log, re.I):
            return "FAIL", f"接口已存在占用: {iface}"

    return "PASS", "静态增强校验通过"


def build_required_commands(scenario: RoutePublishScenario, phase: Literal["precheck", "postcheck"]) -> list[str]:
    base = [
        "display clock",
        "display alarm active",
        "display bgp peer",
        f"display ip ip-prefix {scenario.prefix_list_name}",
    ]
    if phase == "precheck":
        for entry in scenario.prefix_entries:
            base.append(f"display ip routing-table {entry.ip}")
    else:
        for entry in scenario.prefix_entries:
            base.append(f"display bgp routing-table {entry.ip}")
    return base


def evaluate_route_publish(
    phase: Literal["precheck", "postcheck"],
    scenario: RoutePublishScenario,
    evidence_raw: str,
    config_log: str = "",
    collect_time_override: str = "",
    hints: StaticCheckHints | None = None,
    now: datetime | None = None,
) -> dict:
    parsed = parse_command_blocks(evidence_raw)
    now_dt = now or datetime.now(timezone.utc)

    collect_time = parse_collect_time(collect_time_override or parsed.collect_time_raw)
    if collect_time is None:
        freshness_status: CheckStatus = "UNKNOWN"
        freshness_reason = "缺少可解析的 COLLECT_TIME"
    elif now_dt - collect_time.astimezone(timezone.utc) > timedelta(minutes=120):
        freshness_status = "STALE"
        freshness_reason = "证据超过120分钟，已失效"
    else:
        freshness_status = "PASS"
        freshness_reason = "证据在120分钟有效期内"

    results: list[dict] = [
        {
            "check_id": "clock_freshness",
            "status": freshness_status,
            "evidence_command": "meta.collect_time",
            "reason": freshness_reason,
        }
    ]

    alarm_output = _find_command_output(parsed.commands, "display alarm active")
    if not alarm_output:
        alarm_status: CheckStatus = "UNKNOWN"
        alarm_reason = "缺少 display alarm active 输出"
    elif _contains_any(alarm_output, SEVERE_ALARM_KEYWORDS):
        alarm_status = "FAIL"
        alarm_reason = "存在严重/重要活动告警"
    else:
        alarm_status = "PASS"
        alarm_reason = "未发现严重/重要活动告警"
    alarm_check_id = "alarm_active" if phase == "precheck" else "alarm_regression"
    results.append(
        {
            "check_id": alarm_check_id,
            "status": alarm_status,
            "evidence_command": "display alarm active",
            "reason": alarm_reason,
        }
    )

    bgp_peer_output = _find_command_output(parsed.commands, "display bgp peer")
    bgp_status = _evaluate_bgp_peer(bgp_peer_output)
    results.append(
        {
            "check_id": "bgp_peer_health" if phase == "precheck" else "bgp_peer_stability",
            "status": bgp_status,
            "evidence_command": "display bgp peer",
            "reason": "BGP邻居状态正常" if bgp_status == "PASS" else "BGP邻居状态异常或不可判定",
        }
    )

    prefix_output = _find_command_output(parsed.commands, f"display ip ip-prefix {scenario.prefix_list_name}")
    if phase == "precheck":
        p_status, p_reason = _evaluate_prefix_conflict(scenario, prefix_output, config_log)
        results.append(
            {
                "check_id": "prefix_list_conflict",
                "status": p_status,
                "evidence_command": f"display ip ip-prefix {scenario.prefix_list_name}",
                "reason": p_reason,
            }
        )
        route_outputs = _get_per_ip_outputs(parsed.commands, "display ip routing-table ")
        r_status, r_reason = _evaluate_route_conflict(scenario, route_outputs)
        results.append(
            {
                "check_id": "route_conflict",
                "status": r_status,
                "evidence_command": "display ip routing-table <IP>",
                "reason": r_reason,
            }
        )
    else:
        p_status, p_reason = _evaluate_prefix_applied(scenario, prefix_output, config_log)
        results.append(
            {
                "check_id": "prefix_list_applied",
                "status": p_status,
                "evidence_command": f"display ip ip-prefix {scenario.prefix_list_name}",
                "reason": p_reason,
            }
        )
        bgp_outputs = _get_per_ip_outputs(parsed.commands, "display bgp routing-table ")
        b_status, b_reason = _evaluate_bgp_publish(scenario, bgp_outputs)
        results.append(
            {
                "check_id": "bgp_publish_visible",
                "status": b_status,
                "evidence_command": "display bgp routing-table <IP>",
                "reason": b_reason,
            }
        )

    static_status, static_reason = _evaluate_static_checks(config_log, hints)
    results.append(
        {
            "check_id": "static_config_consistency",
            "status": static_status,
            "evidence_command": "config_log",
            "reason": static_reason,
        }
    )

    order = {"FAIL": 4, "STALE": 3, "UNKNOWN": 2, "PASS": 1}
    overall = "PASS"
    for item in results:
        if order[item["status"]] > order[overall]:
            overall = item["status"]

    if phase == "postcheck":
        ids = {item["check_id"]: item["status"] for item in results}
        if ids.get("bgp_publish_visible") == "FAIL" or ids.get("bgp_peer_stability") == "FAIL" or ids.get("alarm_regression") == "FAIL":
            decision = "rollback_required"
        elif overall == "PASS":
            decision = "allow_close_change"
        else:
            decision = "hold_for_manual_review"
    else:
        decision = "allow_generate" if overall == "PASS" else "block_generate"

    return {
        "overall_status": overall,
        "decision": decision,
        "required_commands": build_required_commands(scenario, phase),
        "device": parsed.device,
        "collect_time": collect_time.isoformat() if collect_time else "",
        "items": results,
    }
