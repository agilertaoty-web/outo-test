"""使用真实案例数据验证生成效果"""
from app.generator import generate_config


def test_jianghan_case():
    """江汉地市案例 - IPv6 + IPv4 + ACL"""
    config_request = {
        "scene": "route_publish",
        "basic": {
            "hostname": "JHAN-PC-MB1",
            "device_model": "NE40E-X8",
            "management_ip": "10.0.0.1",
            "management_gateway": "10.0.0.254",
            "ntp_server1": "10.0.0.100",
            "local_user": "admin",
            "local_password": "Admin@123",
        },
        "loopbacks": [
            {"loopback_id": 0, "ip_address": "10.0.0.1", "mask": "255.255.255.255"}
        ],
        "route_publish_scenario": {
            "device_name": "JHAN-PC-MB1",
            "prefix_list_name": "HBYD-5G-V4",
            "prefix_list_name_v6": "HBYD-5G-V6",
            "enable_ip_prefix": True,
            "enable_acl": True,
            "generate_rollback": True,
            "check_route_conflict": True,
            "prefix_entries": [
                # IPv6 地址（根据江汉案例）
                {
                    "index": 740,
                    "ip": "2409:894D:C6C0::",
                    "mask": 43,
                    "greater_equal": 43,
                    "less_equal": 49,
                },
                {
                    "index": 750,
                    "ip": "2409:894D:C700::",
                    "mask": 45,
                    "greater_equal": 45,
                    "less_equal": 49,
                },
                {
                    "index": 760,
                    "ip": "2409:894D:C710::",
                    "mask": 47,
                    "greater_equal": 47,
                    "less_equal": 49,
                },
                # IPv4 地址
                {"index": 200, "ip": "117.142.139.72", "mask": 32},
                {"index": 210, "ip": "117.142.139.73", "mask": 32},
                {"index": 220, "ip": "117.142.139.74", "mask": 32},
            ],
            "acl_rules": [
                {
                    "acl_number": 2404,
                    "action": "permit",
                    "source_ip": "117.142.139.0",
                    "source_wildcard": "0.0.0.255",
                }
            ],
        },
    }

    result = generate_config(config_request)
    config = result["config"]

    print("\n" + "=" * 80)
    print("江汉地市 UPF 对接配置生成结果")
    print("=" * 80)
    print(config)

    # 验证关键内容
    assert "ip ipv6-prefix HBYD-5G-V6" in config
    assert "2409:894D:C6C0:: 43 greater-equal 43 less-equal 49" in config
    assert "ip ip-prefix HBYD-5G-V4" in config
    assert "117.142.139.72 32" in config
    assert "acl 2404" in config
    assert "rule permit source 117.142.139.0 0.0.0.255" in config
    # 验证回退脚本
    assert "undo ip ipv6-prefix HBYD-5G-V6 index 740" in config
    assert "undo ip ip-prefix HBYD-5G-V4 index 200" in config
    # 验证路由核查命令
    assert "display ipv6 routing-table 2409:894D:C6C0::" in config
    assert "display ip routing-table 117.142.139.72" in config

    print("\n✅ 江汉案例生成成功！所有关键配置均包含。\n")


def test_xian_ning_case():
    """咸宁地市案例 - 大量 IPv6 条目"""
    config_request = {
        "scene": "route_publish",
        "basic": {
            "hostname": "XIAN-PC-MB1",
            "device_model": "NE40E-X8",
            "management_ip": "10.0.0.2",
            "management_gateway": "10.0.0.254",
            "ntp_server1": "10.0.0.100",
            "local_user": "admin",
            "local_password": "Admin@123",
        },
        "loopbacks": [
            {"loopback_id": 0, "ip_address": "10.0.0.2", "mask": "255.255.255.255"}
        ],
        "route_publish_scenario": {
            "device_name": "XIAN-PC-MB1",
            "prefix_list_name": "HBYD-5G-V4",
            "prefix_list_name_v6": "HBYD-5G-V6",
            "enable_ip_prefix": True,
            "enable_acl": True,
            "generate_rollback": True,
            "prefix_entries": [
                # 咸宁案例部分 IPv6 地址
                {
                    "index": 1260,
                    "ip": "2409:894D:A4AE::",
                    "mask": 48,
                    "greater_equal": 48,
                    "less_equal": 49,
                },
                {
                    "index": 1270,
                    "ip": "2409:894D:A4B0::",
                    "mask": 44,
                    "greater_equal": 44,
                    "less_equal": 49,
                },
                {
                    "index": 1280,
                    "ip": "2409:894D:A4D0::",
                    "mask": 46,
                    "greater_equal": 46,
                    "less_equal": 49,
                },
                # IPv4 地址
                {
                    "index": 250,
                    "ip": "117.142.139.84",
                    "mask": 30,
                    "greater_equal": 30,
                    "less_equal": 32,
                },
                {"index": 260, "ip": "117.142.139.88", "mask": 32},
                {"index": 270, "ip": "117.142.139.89", "mask": 32},
            ],
            "acl_rules": [
                {
                    "acl_number": 2404,
                    "action": "permit",
                    "source_ip": "117.142.139.0",
                    "source_wildcard": "0.0.0.255",
                }
            ],
        },
    }

    result = generate_config(config_request)
    config = result["config"]

    print("\n" + "=" * 80)
    print("咸宁地市 UPF 对接配置生成结果")
    print("=" * 80)
    print(config)

    # 验证
    assert "2409:894D:A4AE:: 48 greater-equal 48 less-equal 49" in config
    assert "117.142.139.84 30 greater-equal 30 less-equal 32" in config
    assert "undo ip ipv6-prefix HBYD-5G-V6 index 1260" in config

    print("\n✅ 咸宁案例生成成功！\n")


if __name__ == "__main__":
    test_jianghan_case()
    test_xian_ning_case()
    print("\n🎉 所有案例验证通过！")
