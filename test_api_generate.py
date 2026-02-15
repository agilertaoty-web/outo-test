#!/usr/bin/env python3
"""API 测试脚本 - 验证江汉案例生成效果"""
import json
import requests

# 江汉案例配置
jianghan_config = {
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
            # IPv6 地址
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


def test_api():
    """测试 API 调用"""
    print("\n" + "=" * 80)
    print("江汉案例 - API 测试")
    print("=" * 80)

    try:
        response = requests.post(
            "http://localhost:8000/api/generate",
            json=jianghan_config,
            headers={"Content-Type": "application/json"},
            timeout=10,
        )

        if response.status_code == 200:
            result = response.json()
            config = result.get("config", "")

            print("\n✅ API 调用成功！\n")
            print("生成的配置脚本：")
            print("-" * 80)
            print(config)
            print("-" * 80)

            # 验证关键内容
            checks = {
                "IPv6 前缀列表": "ip ipv6-prefix HBYD-5G-V6" in config,
                "IPv6 掩码范围": "2409:894D:C6C0:: 43 greater-equal 43 less-equal 49"
                in config,
                "IPv4 前缀列表": "ip ip-prefix HBYD-5G-V4" in config,
                "IPv4 条目": "117.142.139.72 32" in config,
                "ACL 配置": "acl 2404" in config,
                "ACL 规则": "rule permit source 117.142.139.0 0.0.0.255" in config,
                "IPv6 回退脚本": "undo ip ipv6-prefix HBYD-5G-V6 index 740" in config,
                "IPv4 回退脚本": "undo ip ip-prefix HBYD-5G-V4 index 200" in config,
                "IPv6 路由核查": "display ipv6 routing-table 2409:894D:C6C0::" in config,
                "IPv4 路由核查": "display ip routing-table 117.142.139.72" in config,
            }

            print("\n验证结果：")
            all_passed = True
            for check_name, passed in checks.items():
                status = "✅" if passed else "❌"
                print(f"  {status} {check_name}")
                if not passed:
                    all_passed = False

            if all_passed:
                print("\n🎉 所有验证项通过！配置生成完全符合案例需求。")
            else:
                print("\n⚠️ 部分验证项未通过，请检查配置。")

        else:
            print(f"\n❌ API 调用失败！状态码: {response.status_code}")
            print(f"错误信息: {response.text}")

    except requests.exceptions.ConnectionError:
        print("\n❌ 无法连接到后端服务！")
        print("请先启动后端服务：")
        print("  cd backend")
        print("  uvicorn app.main:app --reload --host 0.0.0.0 --port 8000")
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")


if __name__ == "__main__":
    test_api()
