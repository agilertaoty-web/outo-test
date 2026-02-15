from datetime import datetime, timezone

from app.schemas import RoutePublishScenario, StaticCheckHints
from app.validation_engine import build_required_commands, evaluate_route_publish, parse_command_blocks


def _scenario() -> RoutePublishScenario:
    return RoutePublishScenario(
        device_name="PE1",
        prefix_list_name="HBYD-5G-V4",
        bgp_neighbor_ip="10.0.0.1",
        prefix_entries=[
            {"index": 1100, "ip": "211.137.62.235", "mask": 32, "description": "test"},
        ],
    )


def test_parse_command_blocks_basic():
    raw = """=== DEVICE: PE1 ===
=== COLLECT_TIME: 2026-02-12 20:00:00 +0800 ===
=== CMD: display clock ===
2026-02-12 20:00:00 +08:00
=== END ===
=== CMD: display alarm active ===
No active alarm.
=== END ===
"""
    parsed = parse_command_blocks(raw)
    assert parsed.device == "PE1"
    assert parsed.collect_time_raw == "2026-02-12 20:00:00 +0800"
    assert "display alarm active" in parsed.commands


def test_build_required_commands_precheck():
    cmds = build_required_commands(_scenario(), "precheck")
    assert "display current-configuration | include ip ip-prefix" in cmds
    assert "display ip ip-prefix HBYD-5G-V4" in cmds
    assert "display ip routing-table 211.137.62.235" in cmds
    assert "display bgp peer 10.0.0.1 verbose" in cmds


def test_precheck_pass():
    raw = """=== DEVICE: PE1 ===
=== COLLECT_TIME: 2026-02-12 12:00:00 +0000 ===
=== CMD: display alarm active ===
No active alarm.
=== END ===
=== CMD: display bgp peer ===
Total Number of Peers : 2
Peers in Established state : 2
=== END ===
=== CMD: display ip ip-prefix HBYD-5G-V4 ===
Info: prefix-list not configured.
=== END ===
=== CMD: display ip routing-table 211.137.62.235 ===
Error: No matching route.
=== END ===
"""
    result = evaluate_route_publish(
        phase="precheck",
        scenario=_scenario(),
        evidence_raw=raw,
        config_log="",
        now=datetime(2026, 2, 12, 12, 30, tzinfo=timezone.utc),
    )
    assert result["overall_status"] == "PASS"
    assert result["decision"] == "allow_generate"


def test_precheck_stale():
    raw = """=== COLLECT_TIME: 2026-02-12 08:00:00 +0000 ===
=== CMD: display alarm active ===
No active alarm.
=== END ===
=== CMD: display bgp peer ===
Total Number of Peers : 1
Peers in Established state : 1
=== END ===
=== CMD: display ip ip-prefix HBYD-5G-V4 ===
Info: prefix-list not configured.
=== END ===
=== CMD: display ip routing-table 211.137.62.235 ===
Error: No matching route.
=== END ===
"""
    result = evaluate_route_publish(
        phase="precheck",
        scenario=_scenario(),
        evidence_raw=raw,
        now=datetime(2026, 2, 12, 11, 0, tzinfo=timezone.utc),
    )
    assert result["overall_status"] == "STALE"
    assert result["decision"] == "block_generate"


def test_postcheck_triggers_rollback():
    raw = """=== COLLECT_TIME: 2026-02-12 12:00:00 +0000 ===
=== CMD: display alarm active ===
No active alarm.
=== END ===
=== CMD: display bgp peer ===
Total Number of Peers : 2
Peers in Established state : 2
=== END ===
=== CMD: display ip ip-prefix HBYD-5G-V4 ===
ip ip-prefix HBYD-5G-V4 index 1100 permit 211.137.62.235 32
=== END ===
=== CMD: display bgp routing-table 211.137.62.235 ===
Error: No matching route.
=== END ===
"""
    result = evaluate_route_publish(
        phase="postcheck",
        scenario=_scenario(),
        evidence_raw=raw,
        now=datetime(2026, 2, 12, 12, 10, tzinfo=timezone.utc),
    )
    assert result["overall_status"] == "FAIL"
    assert result["decision"] == "rollback_required"


def test_static_check_hints_fail_on_missing_policy():
    raw = """=== COLLECT_TIME: 2026-02-12 12:00:00 +0000 ===
=== CMD: display alarm active ===
No active alarm.
=== END ===
=== CMD: display bgp peer ===
Total Number of Peers : 1
Peers in Established state : 1
=== END ===
=== CMD: display ip ip-prefix HBYD-5G-V4 ===
Info: prefix-list not configured.
=== END ===
=== CMD: display ip routing-table 211.137.62.235 ===
Error: No matching route.
=== END ===
"""
    result = evaluate_route_publish(
        phase="precheck",
        scenario=_scenario(),
        evidence_raw=raw,
        config_log="sysname PE1",
        hints=StaticCheckHints(policy_names=["RP_TEST"]),
        now=datetime(2026, 2, 12, 12, 10, tzinfo=timezone.utc),
    )
    statuses = {item["check_id"]: item["status"] for item in result["items"]}
    assert statuses["static_config_consistency"] == "FAIL"


def test_smart_recommendation_for_new_static_and_unlinked_peer():
    raw = """=== COLLECT_TIME: 2026-02-12 12:00:00 +0000 ===
=== CMD: display alarm active ===
No active alarm.
=== END ===
=== CMD: display bgp peer ===
Total Number of Peers : 1
Peers in Established state : 1
=== END ===
=== CMD: display ip ip-prefix HBYD-5G-V4 ===
Info: No ip-prefix found.
=== END ===
=== CMD: display ip routing-table 211.137.62.235 ===
Routing Table : Public
Destination/Mask   Protocol
211.137.62.235/32  Static
=== END ===
=== CMD: display bgp peer 10.0.0.1 verbose ===
Peer: 10.0.0.1 AS: 65000 State: Established
Export route-policy:
Import route-policy:
=== END ===
"""
    result = evaluate_route_publish(
        phase="precheck",
        scenario=_scenario(),
        evidence_raw=raw,
        now=datetime(2026, 2, 12, 12, 10, tzinfo=timezone.utc),
    )
    rec = result["smart_recommendation"]
    assert rec["prefix_list_state"] == "new"
    assert rec["route_source"] == "static"
    assert rec["bgp_policy_status"] == "unlinked"
    assert rec["recommended_modules"]["enable_route_policy"] is True
    assert rec["recommended_modules"]["enable_import_route"] is True
    assert rec["recommended_modules"]["enable_peer_route_policy"] is True
    assert rec["suggested_next_index"] == 1100


def test_smart_recommendation_extract_existing_indices():
    raw = """=== COLLECT_TIME: 2026-02-12 12:00:00 +0000 ===
=== CMD: display alarm active ===
No active alarm.
=== END ===
=== CMD: display bgp peer ===
Total Number of Peers : 1
Peers in Established state : 1
=== END ===
=== CMD: display ip ip-prefix HBYD-5G-V4 ===
ip ip-prefix HBYD-5G-V4 index 1100 permit 211.137.62.200 32
ip ip-prefix HBYD-5G-V4 index 1110 permit 211.137.62.201 32
=== END ===
=== CMD: display ip routing-table 211.137.62.235 ===
Routing Table : Public
Destination/Mask   Protocol
211.137.62.235/32  Static
=== END ===
"""
    result = evaluate_route_publish(
        phase="precheck",
        scenario=_scenario(),
        evidence_raw=raw,
        config_log="",
        now=datetime(2026, 2, 12, 12, 10, tzinfo=timezone.utc),
    )
    rec = result["smart_recommendation"]
    assert rec["existing_indices"] == [1100, 1110]
    assert rec["suggested_next_index"] == 1120


def test_smart_recommendation_infers_prefix_name_from_config_only():
    scenario = RoutePublishScenario(
        device_name="PE1",
        prefix_list_name="",
        prefix_entries=[
            {"index": 0, "ip": "211.137.62.235", "mask": 32, "description": "test"},
        ],
    )
    config_log = """
ip ip-prefix HBYD-5G-V4 index 1100 permit 211.137.62.235 32
ip ip-prefix HBYD-5G-V4 index 1110 permit 211.137.62.236 32
"""
    result = evaluate_route_publish(
        phase="precheck",
        scenario=scenario,
        evidence_raw="",
        config_log=config_log,
        now=datetime(2026, 2, 12, 12, 10, tzinfo=timezone.utc),
    )
    rec = result["smart_recommendation"]
    assert rec["inferred_prefix_list_name"] == "HBYD-5G-V4"


def test_ipv6_prefix_conflict_pass():
    scenario = RoutePublishScenario(
        device_name="PE1",
        prefix_list_name="HBYD-5G-V4",
        prefix_list_name_v6="HBYD-5G-V6",
        prefix_entries=[
            {"index": 1100, "ip": "2409:8080::", "mask": 48, "description": "v6"},
        ],
    )
    raw = """=== COLLECT_TIME: 2026-02-12 12:00:00 +0000 ===
=== CMD: display alarm active ===
No active alarm.
=== END ===
=== CMD: display bgp peer ===
Total Number of Peers : 1
Peers in Established state : 1
=== END ===
=== CMD: display ip ipv6-prefix HBYD-5G-V6 ===
ip ipv6-prefix HBYD-5G-V6 index 1100 permit 2409:8080:: 48
=== END ===
=== CMD: display ipv6 routing-table 2409:8080:: 48 lon ===
Error: No matching route.
=== END ===
"""
    result = evaluate_route_publish(
        phase="precheck",
        scenario=scenario,
        evidence_raw=raw,
        config_log="",
        now=datetime(2026, 2, 12, 12, 10, tzinfo=timezone.utc),
    )
    statuses = {item["check_id"]: item["status"] for item in result["items"]}
    assert statuses["prefix_list_conflict"] == "PASS"
