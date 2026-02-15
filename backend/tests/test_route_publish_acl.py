from app.generator import generate_config
from app.schemas import ConfigRequest, BasicParams, RoutePublishScenario, RoutePublishPrefixEntry, AclRule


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


def test_route_publish_acl_and_rollback():
    req = _base_req()
    req.route_publish_scenario = RoutePublishScenario(
        device_name="R1",
        prefix_list_name="HBYD-5G-V4",
        prefix_entries=[RoutePublishPrefixEntry(index=1100, ip="10.0.0.0", mask=24)],
        enable_acl=True,
        acl_rules=[
            AclRule(
                acl_number=2404,
                rule_id=10,
                source_ip="10.1.1.1",
                source_wildcard="0.0.0.0",
            )
        ],
    )
    text = generate_config(req)["full_config"]
    assert "acl 2404" in text
    assert "rule 10 permit source 10.1.1.1 0.0.0.0" in text
    assert "undo rule 10" in text
