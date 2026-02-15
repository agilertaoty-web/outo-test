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

ROUTE_SOURCE_KEYWORDS = {
    "static": [" static", "protocol: static", " protocol static"],
    "direct": [" direct", "protocol: direct", " protocol direct"],
    "isis": [" isis", "protocol: isis", " protocol isis"],
    "ospf": [" ospf", "protocol: ospf", " protocol ospf"],
}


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
    prefix_output_v4: str,
    prefix_output_v6: str,
    config_log: str,
) -> tuple[CheckStatus, str]:
    material_v4 = "\n".join([prefix_output_v4 or "", config_log or ""]).strip()
    material_v6 = "\n".join([prefix_output_v6 or "", config_log or ""]).strip()

    has_v4 = any(entry.ip_version == "ipv4" for entry in scenario.prefix_entries)
    has_v6 = any(entry.ip_version == "ipv6" for entry in scenario.prefix_entries)

    if has_v4 and not scenario.prefix_list_name:
        return "UNKNOWN", "未提供 IPv4 前缀列表名称，无法执行该检查"
    if has_v6 and not (scenario.prefix_list_name_v6 or scenario.prefix_list_name):
        return "UNKNOWN", "未提供 IPv6 前缀列表名称，无法执行该检查"

    if has_v4 and not material_v4:
        return "UNKNOWN", "缺少 IPv4 prefix-list 现网信息"
    if has_v6 and not material_v6:
        return "UNKNOWN", "缺少 IPv6 prefix-list 现网信息"

    existing_v4: dict[int, tuple[str, int]] = {}
    existing_v6: dict[int, tuple[str, int]] = {}

    if has_v4 and scenario.prefix_list_name:
        name_v4 = re.escape(scenario.prefix_list_name)
        pattern_v4 = re.compile(
            rf"ip\s+ip-prefix\s+{name_v4}\s+index\s+(\d+)\s+\w+\s+([0-9.]+)\s+(\d+)",
            re.I,
        )
        for m in pattern_v4.finditer(material_v4):
            existing_v4[int(m.group(1))] = (m.group(2), int(m.group(3)))

    if has_v6:
        list_name_v6 = scenario.prefix_list_name_v6 or scenario.prefix_list_name
        name_v6 = re.escape(list_name_v6)
        pattern_v6 = re.compile(
            rf"ip\s+ipv6-prefix\s+{name_v6}\s+index\s+(\d+)\s+\w+\s+([0-9a-fA-F:]+)\s+(\d+)",
            re.I,
        )
        for m in pattern_v6.finditer(material_v6):
            existing_v6[int(m.group(1))] = (m.group(2), int(m.group(3)))

    for entry in scenario.prefix_entries:
        if entry.ip_version == "ipv6":
            old = existing_v6.get(entry.index)
        else:
            old = existing_v4.get(entry.index)
        if old and old != (entry.ip, entry.mask):
            return "FAIL", f"index {entry.index} 已存在且前缀不一致: 现网 {old[0]}/{old[1]}"
    return "PASS", "未发现前缀冲突"


def _evaluate_prefix_applied(
    scenario: RoutePublishScenario,
    prefix_output_v4: str,
    prefix_output_v6: str,
    config_log: str,
) -> tuple[CheckStatus, str]:
    material_v4 = "\n".join([prefix_output_v4 or "", config_log or ""]).strip()
    material_v6 = "\n".join([prefix_output_v6 or "", config_log or ""]).strip()

    has_v4 = any(entry.ip_version == "ipv4" for entry in scenario.prefix_entries)
    has_v6 = any(entry.ip_version == "ipv6" for entry in scenario.prefix_entries)

    if has_v4 and not scenario.prefix_list_name:
        return "UNKNOWN", "未提供 IPv4 前缀列表名称，无法执行该检查"
    if has_v6 and not (scenario.prefix_list_name_v6 or scenario.prefix_list_name):
        return "UNKNOWN", "未提供 IPv6 前缀列表名称，无法执行该检查"

    if has_v4 and not material_v4:
        return "UNKNOWN", "缺少 IPv4 prefix-list 配置输出"
    if has_v6 and not material_v6:
        return "UNKNOWN", "缺少 IPv6 prefix-list 配置输出"

    for entry in scenario.prefix_entries:
        if entry.ip_version == "ipv6":
            list_name_v6 = scenario.prefix_list_name_v6 or scenario.prefix_list_name
            expected = re.compile(
                rf"ip\s+ipv6-prefix\s+{re.escape(list_name_v6)}\s+index\s+{entry.index}\s+\w+\s+{re.escape(entry.ip)}\s+{entry.mask}\b",
                re.I,
            )
            if not expected.search(material_v6):
                return "FAIL", f"未找到 IPv6 条目 index {entry.index} {entry.ip}/{entry.mask}"
        else:
            expected = re.compile(
                rf"ip\s+ip-prefix\s+{re.escape(scenario.prefix_list_name)}\s+index\s+{entry.index}\s+\w+\s+{re.escape(entry.ip)}\s+{entry.mask}\b",
                re.I,
            )
            if not expected.search(material_v4):
                return "FAIL", f"未找到 IPv4 条目 index {entry.index} {entry.ip}/{entry.mask}"
    return "PASS", "所有前缀条目已生效"


def _evaluate_route_conflict(
    scenario: RoutePublishScenario,
    route_outputs_v4: dict[str, str],
    route_outputs_v6: dict[str, str],
) -> tuple[CheckStatus, str]:
    for entry in scenario.prefix_entries:
        if entry.ip_version == "ipv6":
            output = route_outputs_v6.get(entry.ip, "")
            if not output:
                return "UNKNOWN", f"缺少命令输出: display ipv6 routing-table {entry.ip}"
        else:
            output = route_outputs_v4.get(entry.ip, "")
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


def _extract_prefix_indices(prefix_name: str, material: str) -> list[int]:
    if not prefix_name or not material:
        return []
    name = re.escape(prefix_name)
    pattern = re.compile(
        rf"ip\s+ip-prefix\s+{name}\s+index\s+(\d+)\s+\w+\s+[0-9.]+\s+\d+",
        re.I,
    )
    indices = {int(m.group(1)) for m in pattern.finditer(material)}
    return sorted(indices)


def _discover_prefix_list_candidates(scenario: RoutePublishScenario, config_log: str) -> list[str]:
    if not config_log.strip():
        return []
    pattern = re.compile(
        r"ip\s+ip-prefix\s+(\S+)\s+index\s+(\d+)\s+\w+\s+([0-9.]+)\s+(\d+)",
        re.I,
    )
    candidates: set[str] = set()
    expected = {(entry.ip, int(entry.mask)) for entry in scenario.prefix_entries}
    for match in pattern.finditer(config_log):
        name = match.group(1)
        ip = match.group(3)
        mask = int(match.group(4))
        if not expected or (ip, mask) in expected:
            candidates.add(name)
    return sorted(candidates)


def _infer_prefix_list_state(scenario: RoutePublishScenario, prefix_output: str, config_log: str) -> str:
    material = "\n".join([prefix_output or "", config_log or ""]).strip()
    if not material:
        return "unknown"
    if re.search(rf"\bip\s+ip-prefix\s+{re.escape(scenario.prefix_list_name)}\b", material, re.I):
        return "existing"
    if re.search(r"(no ip-prefix found|not configured|not found|does not exist|未找到)", material, re.I):
        return "new"
    return "unknown"


def _infer_route_source(route_output: str, fallback: str) -> str:
    if not route_output:
        return fallback
    text = route_output.lower()
    for source, keys in ROUTE_SOURCE_KEYWORDS.items():
        if any(key in text for key in keys):
            return source
    if _contains_any(route_output, NO_ROUTE_KEYWORDS):
        return "network"
    return fallback


def _infer_bgp_policy_status(peer_output: str) -> str:
    if not peer_output:
        return "unknown"
    # 兼容 "Export route-policy:" 为空和存在值两种输出
    export_match = re.search(r"export\s+route-policy\s*:[ \t]*([^\r\n]*)", peer_output, re.I)
    import_match = re.search(r"import\s+route-policy\s*:[ \t]*([^\r\n]*)", peer_output, re.I)
    for match in (export_match, import_match):
        if match:
            value = match.group(1).strip()
            if value:
                return "linked"
    if export_match or import_match:
        return "unlinked"
    if re.search(r"\broute-policy\b", peer_output, re.I):
        return "linked"
    return "unknown"


def _build_smart_recommendation(
    scenario: RoutePublishScenario,
    commands: dict[str, str],
    config_log: str,
) -> dict:
    prefix_candidates = _discover_prefix_list_candidates(scenario, config_log)
    inferred_prefix_name = scenario.prefix_list_name
    if not inferred_prefix_name and len(prefix_candidates) == 1:
        inferred_prefix_name = prefix_candidates[0]

    prefix_output = ""
    if inferred_prefix_name:
        prefix_output = _find_command_output(commands, f"display ip ip-prefix {inferred_prefix_name}")

    if inferred_prefix_name:
        scenario_for_state = scenario.model_copy(update={"prefix_list_name": inferred_prefix_name})
        prefix_state = _infer_prefix_list_state(scenario_for_state, prefix_output, config_log)
    else:
        prefix_state = "existing" if prefix_candidates else "unknown"

    first_ip = scenario.prefix_entries[0].ip if scenario.prefix_entries else ""
    route_output = _find_command_output(commands, f"display ip routing-table {first_ip}") if first_ip else ""
    route_source = _infer_route_source(route_output, scenario.route_source or "static")

    peer_output = ""
    if scenario.bgp_neighbor_ip:
        peer_output = _find_command_output(commands, f"display bgp peer {scenario.bgp_neighbor_ip} verbose")
    if not peer_output:
        peer_output = _find_command_output(commands, "display bgp peer")
    bgp_policy_status = _infer_bgp_policy_status(peer_output)

    modules = {
        "enable_ip_prefix": True,
        "enable_route_policy": prefix_state == "new",
        "enable_import_route": prefix_state == "new" and route_source in {"static", "direct", "isis", "ospf"},
        "enable_peer_route_policy": prefix_state == "new" and bgp_policy_status == "unlinked",
        "enable_network_publish": route_source == "network",
    }

    actions: list[str] = []
    if modules["enable_ip_prefix"]:
        actions.append("添加IP前缀条目")
    if modules["enable_route_policy"]:
        actions.append("新建/更新Route-Policy")
    if modules["enable_import_route"]:
        actions.append(f"配置import-route {route_source}")
    if modules["enable_peer_route_policy"]:
        actions.append("为BGP邻居补齐route-policy绑定")
    if modules["enable_network_publish"]:
        actions.append("使用network精确发布")

    if not actions:
        actions.append("仅执行检查，无需新增配置")

    material = "\n".join([prefix_output or "", config_log or ""]).strip()
    existing_indices = _extract_prefix_indices(inferred_prefix_name, material) if inferred_prefix_name else []
    if existing_indices:
        suggested_next_index = max(existing_indices) + 10
    else:
        suggested_next_index = 1100

    return {
        "inferred_prefix_list_name": inferred_prefix_name,
        "prefix_list_candidates": prefix_candidates,
        "prefix_list_state": prefix_state,
        "route_source": route_source,
        "bgp_policy_status": bgp_policy_status,
        "recommended_modules": modules,
        "existing_indices": existing_indices,
        "index_step": 10,
        "suggested_next_index": suggested_next_index,
        "summary": "、".join(actions),
    }


def build_required_commands(scenario: RoutePublishScenario, phase: Literal["precheck", "postcheck"]) -> list[str]:
    has_ipv6 = any(entry.ip_version == "ipv6" for entry in scenario.prefix_entries)
    prefix_name_v6 = scenario.prefix_list_name_v6 or scenario.prefix_list_name
    base = [
        "display clock",
        "display alarm active",
        "display bgp peer",
        "display current-configuration | include ip ip-prefix",
    ]
    if has_ipv6:
        base.append("display current-configuration | include ip ipv6-prefix")
    if scenario.prefix_list_name:
        base.append(f"display ip ip-prefix {scenario.prefix_list_name}")
    if has_ipv6 and prefix_name_v6:
        base.append(f"display ip ipv6-prefix {prefix_name_v6}")
    if scenario.vpn_instance_name:
        base.append(f"display current-configuration | begin ipv4-family vpn-instance {scenario.vpn_instance_name}")
    if scenario.bgp_neighbor_ip:
        base.append(f"display bgp peer {scenario.bgp_neighbor_ip} verbose")
    if phase == "precheck":
        for entry in scenario.prefix_entries:
            if entry.ip_version == "ipv6":
                base.append(f"display ipv6 routing-table {entry.ip} {entry.mask} lon")
            else:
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

    if phase == "precheck":
        prefix_output_v4 = _find_command_output(parsed.commands, f"display ip ip-prefix {scenario.prefix_list_name}")
        prefix_name_v6 = scenario.prefix_list_name_v6 or scenario.prefix_list_name
        prefix_output_v6 = ""
        if prefix_name_v6:
            prefix_output_v6 = _find_command_output(parsed.commands, f"display ip ipv6-prefix {prefix_name_v6}")
        p_status, p_reason = _evaluate_prefix_conflict(scenario, prefix_output_v4, prefix_output_v6, config_log)
        results.append(
            {
                "check_id": "prefix_list_conflict",
                "status": p_status,
                "evidence_command": f"display ip ip-prefix {scenario.prefix_list_name}",
                "reason": p_reason,
            }
        )
        route_outputs_v4 = _get_per_ip_outputs(parsed.commands, "display ip routing-table ")
        route_outputs_v6 = _get_per_ip_outputs(parsed.commands, "display ipv6 routing-table ")
        r_status, r_reason = _evaluate_route_conflict(scenario, route_outputs_v4, route_outputs_v6)
        results.append(
            {
                "check_id": "route_conflict",
                "status": r_status,
                "evidence_command": "display ip routing-table <IP>",
                "reason": r_reason,
            }
        )
    else:
        prefix_output_v4 = _find_command_output(parsed.commands, f"display ip ip-prefix {scenario.prefix_list_name}")
        prefix_name_v6 = scenario.prefix_list_name_v6 or scenario.prefix_list_name
        prefix_output_v6 = ""
        if prefix_name_v6:
            prefix_output_v6 = _find_command_output(parsed.commands, f"display ip ipv6-prefix {prefix_name_v6}")
        p_status, p_reason = _evaluate_prefix_applied(scenario, prefix_output_v4, prefix_output_v6, config_log)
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

    smart_recommendation = _build_smart_recommendation(
        scenario=scenario,
        commands=parsed.commands,
        config_log=config_log,
    )

    return {
        "overall_status": overall,
        "decision": decision,
        "required_commands": build_required_commands(scenario, phase),
        "device": parsed.device,
        "collect_time": collect_time.isoformat() if collect_time else "",
        "items": results,
        "smart_recommendation": smart_recommendation,
    }
