from app.generator import generate_config
from app.schemas import ConfigRequest, BasicParams, RoutePublishScenario, RoutePublishPrefixEntry
from app.validation_engine import build_required_commands


def _base_req():
    return ConfigRequest(
        scene="route_publish",
        basic=BasicParams(
            hostname="R1",
            management_ip="127.0.0.1",
            management_gateway="127.0.0.1",
            ntp_server1="127.0.0.1",
            local_user="admin",
            local_password="",
        ),
        loopbacks=[{"loopback_id": 0, "ip_address": "127.0.0.1", "mask": "255.255.255.255", "isis_enable": False}],
    )


def test_required_commands_include_ipv6_prefix_list():
    scenario = RoutePublishScenario(
        device_name="R1",
        prefix_list_name="HBYD-5G-V4",
        prefix_list_name_v6="HBYD-5G-V6",
        prefix_entries=[
            RoutePublishPrefixEntry(index=1100, ip="2409:8080::", mask=48),
        ],
    )
    cmds = build_required_commands(scenario, "precheck")
    assert "display ip ipv6-prefix HBYD-5G-V6" in cmds


def test_template_includes_ipv6_prefix_display_and_entry():
    req = _base_req()
    req.route_publish_scenario = RoutePublishScenario(
        device_name="R1",
        prefix_list_name="HBYD-5G-V4",
        prefix_list_name_v6="HBYD-5G-V6",
        prefix_entries=[
            RoutePublishPrefixEntry(index=1100, ip="10.0.0.0", mask=24),
            RoutePublishPrefixEntry(index=1110, ip="2409:8080::", mask=48),
        ],
    )
    text = generate_config(req)["full_config"]
    assert "ip ip-prefix HBYD-5G-V4 index 1100 permit 10.0.0.0 24" in text
    assert "ip ipv6-prefix HBYD-5G-V6 index 1110 permit 2409:8080:: 48" in text
    assert "display ip ipv6-prefix HBYD-5G-V6" in text
