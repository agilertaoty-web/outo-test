from app.generator import generate_config
from app.schemas import ConfigRequest


def _request_with_scenario(scenario: dict) -> ConfigRequest:
    return ConfigRequest(
        scene="route_publish",
        basic={
            "hostname": "PE1",
            "device_model": "NE40E-X8",
            "management_ip": "127.0.0.1",
            "management_gateway": "127.0.0.1",
            "ntp_server1": "127.0.0.1",
            "local_user": "admin",
            "local_password": "x",
        },
        loopbacks=[{"loopback_id": 0, "ip_address": "127.0.0.1", "mask": "255.255.255.255"}],
        route_publish_scenario=scenario,
    )


def test_route_publish_existing_prefix_only():
    req = _request_with_scenario(
        {
            "device_name": "PE1",
            "prefix_list_name": "HBYD-5G-V4",
            "prefix_entries": [{"index": 1100, "ip": "211.137.62.235", "mask": 32}],
            "prefix_list_state": "existing",
            "enable_ip_prefix": True,
        }
    )
    script = generate_config(req)["full_config"]
    assert "ip ip-prefix HBYD-5G-V4 index 1100 permit 211.137.62.235 32" in script
    assert "route-policy RP_HBYD-5G-V4" not in script
    assert "import-route" not in script


def test_route_publish_guided_new_static_with_peer_binding():
    req = _request_with_scenario(
        {
            "device_name": "PE1",
            "prefix_list_name": "HBYD-5G-V4",
            "prefix_entries": [{"index": 1100, "ip": "211.137.62.235", "mask": 32}],
            "prefix_list_state": "new",
            "route_source": "static",
            "bgp_policy_status": "unlinked",
            "bgp_neighbor_ip": "10.0.0.1",
            "bgp_as_number": 65000,
        }
    )
    script = generate_config(req)["full_config"]
    assert "route-policy RP_HBYD-5G-V4 permit node 10" in script
    assert "import-route static route-policy RP_HBYD-5G-V4" in script
    assert "peer 10.0.0.1 route-policy RP_HBYD-5G-V4 export" in script


def test_route_publish_guided_network_publish():
    req = _request_with_scenario(
        {
            "device_name": "PE1",
            "prefix_list_name": "HBYD-5G-V4",
            "prefix_entries": [{"index": 1100, "ip": "211.137.62.235", "mask": 32}],
            "prefix_list_state": "new",
            "route_source": "network",
            "bgp_as_number": 65000,
        }
    )
    script = generate_config(req)["full_config"]
    assert "network 211.137.62.235 255.255.255.255" in script
    assert "import-route" not in script
