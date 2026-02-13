"""共享测试 fixtures"""
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    """FastAPI 测试客户端"""
    return TestClient(app)


@pytest.fixture
def basic_params():
    """基础管理参数"""
    return {
        "hostname": "NE40E-TEST-PE1",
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
    }


@pytest.fixture
def loopbacks():
    return [
        {
            "loopback_id": 0,
            "ip_address": "10.0.0.3",
            "mask": "255.255.255.255",
            "description": "Router-ID",
            "isis_enable": True,
        }
    ]


@pytest.fixture
def eth_trunks():
    return [
        {
            "trunk_id": 1,
            "ip_address": "10.1.1.1",
            "mask": "255.255.255.252",
            "description": "To-P1",
            "mode": "lacp-static",
            "member_interfaces": ["10GE1/0/0", "10GE2/0/0"],
            "isis_enable": True,
            "isis_cost": 10,
            "bfd_enable": True,
            "bfd_min_tx": 100,
            "bfd_min_rx": 100,
            "bfd_multiplier": 3,
        }
    ]


@pytest.fixture
def interfaces():
    return [
        {"name": "10GE1/0/0", "description": "To-P1-Member1", "eth_trunk": 1, "shutdown": False},
        {"name": "10GE2/0/0", "description": "To-P1-Member2", "eth_trunk": 1, "shutdown": False},
    ]


@pytest.fixture
def isis_params():
    return {
        "process_id": 1,
        "area_id": "49.0001",
        "level": "level-2",
        "cost_style": "wide",
        "bfd_enable": True,
    }


@pytest.fixture
def bgp_params():
    return {
        "local_as": 65000,
        "router_id": "",
        "neighbors": [
            {
                "neighbor_ip": "10.0.0.1",
                "remote_as": 65000,
                "description": "To-RR1",
                "source_interface": "LoopBack0",
                "address_families": ["ipv4-unicast", "vpnv4"],
                "bfd_enable": True,
            }
        ],
        "graceful_restart": True,
    }


@pytest.fixture
def mpls_params():
    return {
        "enable": True,
        "ldp_enable": True,
        "ldp_transport_address": "",
        "sr_enable": False,
        "sr_prefix_sid": 0,
        "sr_global_block_start": 16000,
        "sr_global_block_end": 23999,
        "te_enable": False,
    }


@pytest.fixture
def vpn_instances():
    return [
        {
            "vpn_name": "VPN_Test",
            "rd": "65000:100",
            "rt_export": "65000:100",
            "rt_import": "65000:100",
            "description": "测试VPN",
            "ipv4_family": True,
            "ipv6_family": False,
            "ce_interfaces": [
                {"name": "GE3/0/0.100", "ip": "192.168.1.1", "mask": "255.255.255.252", "vlan_id": 100}
            ],
        }
    ]


@pytest.fixture
def full_device_init_request(basic_params, loopbacks, eth_trunks, interfaces, isis_params, bgp_params, mpls_params, vpn_instances):
    """完整的设备开局请求"""
    return {
        "scene": "device_init",
        "basic": basic_params,
        "loopbacks": loopbacks,
        "eth_trunks": eth_trunks,
        "interfaces": interfaces,
        "isis": isis_params,
        "bgp": bgp_params,
        "mpls": mpls_params,
        "vpn_instances": vpn_instances,
    }
