import pytest

from app.pair_bundle import build_pair_bundle_plan
from app.schemas import PairBundleRequest


def _device_payload(device_name: str):
    return {
        "device_name": device_name,
        "role": "primary" if device_name.endswith("A") else "secondary",
        "config_request": {
            "scene": "route_publish",
            "basic": {
                "hostname": device_name,
                "device_model": "NE40E-X8",
                "management_ip": "127.0.0.1",
                "management_gateway": "127.0.0.1",
                "ntp_server1": "127.0.0.1",
                "local_user": "admin",
                "local_password": "x",
            },
            "loopbacks": [{"loopback_id": 0, "ip_address": "127.0.0.1", "mask": "255.255.255.255"}],
            "route_publish_scenario": {
                "device_name": device_name,
                "prefix_list_name": "HBYD-5G-V4",
                "prefix_entries": [{"index": 1100, "ip": "211.137.62.235", "mask": 32}],
            },
        },
    }


def test_pair_bundle_secondary_first_order():
    req = PairBundleRequest(
        bundle_name="core-cutover-001",
        execution_order="secondary_first",
        devices=[
            _device_payload("CORE-A"),
            _device_payload("CORE-B"),
        ],
    )
    plan = build_pair_bundle_plan(req)
    assert plan["devices"][0]["role"] == "secondary"
    assert plan["devices"][1]["role"] == "primary"
    assert plan["runbook"][0]["action"] == "run_precheck"
    assert "display ip routing-table 211.137.62.235" in plan["devices"][0]["precheck_commands"]


def test_pair_bundle_requires_exact_roles():
    bad_payload = {
        "bundle_name": "bad",
        "devices": [
            _device_payload("CORE-A"),
            {**_device_payload("CORE-B"), "role": "primary"},
        ],
    }
    with pytest.raises(ValueError):
        PairBundleRequest(**bad_payload)
