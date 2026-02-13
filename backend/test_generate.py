"""测试配置生成API"""
import json
import sys

from app.schemas import ConfigRequest
from app.generator import generate_config

test_data = {
    "scene": "device_init",
    "basic": {
        "hostname": "NE40E-JN-PE3",
        "device_model": "NE40E-X8",
        "vrp_version": "V800R023",
        "management_ip": "10.10.1.1",
        "management_mask": "255.255.255.0",
        "management_gateway": "10.10.1.254",
        "ntp_server1": "10.0.0.100",
        "ntp_server2": "10.0.0.101",
        "snmp_community": "public@123",
        "snmp_trap_host": "10.0.0.200",
        "local_user": "admin",
        "local_password": "huawei@123",
    },
    "loopbacks": [
        {"loopback_id": 0, "ip_address": "10.0.0.3", "mask": "255.255.255.255",
         "description": "Router-ID / LSR-ID", "isis_enable": True}
    ],
    "eth_trunks": [
        {"trunk_id": 1, "ip_address": "10.1.1.1", "mask": "255.255.255.252",
         "description": "To-P1", "mode": "lacp-static",
         "member_interfaces": ["10GE1/0/0", "10GE2/0/0"],
         "isis_enable": True, "isis_cost": 10,
         "bfd_enable": True, "bfd_min_tx": 100, "bfd_min_rx": 100, "bfd_multiplier": 3},
        {"trunk_id": 2, "ip_address": "10.1.2.1", "mask": "255.255.255.252",
         "description": "To-P2", "mode": "lacp-static",
         "member_interfaces": ["10GE1/0/1", "10GE2/0/1"],
         "isis_enable": True, "isis_cost": 10,
         "bfd_enable": True, "bfd_min_tx": 100, "bfd_min_rx": 100, "bfd_multiplier": 3},
    ],
    "interfaces": [
        {"name": "10GE1/0/0", "description": "To-P1-Member1", "eth_trunk": 1, "shutdown": False},
        {"name": "10GE2/0/0", "description": "To-P1-Member2", "eth_trunk": 1, "shutdown": False},
        {"name": "10GE1/0/1", "description": "To-P2-Member1", "eth_trunk": 2, "shutdown": False},
        {"name": "10GE2/0/1", "description": "To-P2-Member2", "eth_trunk": 2, "shutdown": False},
    ],
    "isis": {
        "process_id": 1,
        "area_id": "49.0001",
        "level": "level-2",
        "cost_style": "wide",
        "bfd_enable": True,
    },
    "bgp": {
        "local_as": 65000,
        "router_id": "",
        "neighbors": [
            {"neighbor_ip": "10.0.0.1", "remote_as": 65000, "description": "To-RR1",
             "source_interface": "LoopBack0", "address_families": ["ipv4-unicast", "vpnv4"],
             "bfd_enable": True},
            {"neighbor_ip": "10.0.0.2", "remote_as": 65000, "description": "To-RR2",
             "source_interface": "LoopBack0", "address_families": ["ipv4-unicast", "vpnv4"],
             "bfd_enable": True},
        ],
        "graceful_restart": True,
    },
    "mpls": {
        "enable": True,
        "ldp_enable": True,
        "ldp_transport_address": "",
        "sr_enable": False,
        "sr_prefix_sid": 0,
        "sr_global_block_start": 16000,
        "sr_global_block_end": 23999,
        "te_enable": False,
    },
    "vpn_instances": [
        {
            "vpn_name": "VPN_ZhengQi",
            "rd": "65000:100",
            "rt_export": "65000:100",
            "rt_import": "65000:100",
            "description": "政企专线VPN",
            "ipv4_family": True,
            "ipv6_family": False,
            "ce_interfaces": [
                {"name": "GE3/0/0.100", "ip": "192.168.1.1", "mask": "255.255.255.252", "vlan_id": 100}
            ],
        }
    ],
}

# 测试参数校验
from app.validator import validate_config_request, ip_to_isis_net
errors = validate_config_request(test_data)
if errors:
    print("=== 校验错误 ===")
    for e in errors:
        print(f"  - {e}")
    sys.exit(1)

print("=== 参数校验通过 ===\n")

# 测试ISIS NET计算
net = ip_to_isis_net("49.0001", "10.0.0.3")
print(f"ISIS NET自动计算: 49.0001 + 10.0.0.3 => {net}\n")

# 测试配置生成
req = ConfigRequest(**test_data)
result = generate_config(req)

print(f"=== 生成成功 | 总行数: {len(result['full_config'].splitlines())} ===")
print(f"=== 包含模块: {', '.join(result['sections'].keys())} ===\n")
print("=" * 70)
print(result["full_config"])
print("=" * 70)
