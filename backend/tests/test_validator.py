"""validator 模块单元测试"""
import pytest

from app.validator import (
    validate_ip,
    validate_mask,
    validate_rd,
    validate_rt,
    mask_to_dotted,
    mask_to_prefix,
    mask_to_wildcard,
    ip_to_isis_net,
    validate_config_request,
)


# ==================== IP 地址校验 ====================

class TestValidateIp:
    def test_valid_ipv4(self):
        ok, msg = validate_ip("10.0.0.1")
        assert ok is True
        assert msg == ""

    def test_valid_ipv4_boundary(self):
        ok, _ = validate_ip("0.0.0.0")
        assert ok is True
        ok, _ = validate_ip("255.255.255.255")
        assert ok is True

    def test_invalid_ip_format(self):
        ok, msg = validate_ip("10.0.0.999")
        assert ok is False
        assert "无效" in msg

    def test_invalid_ip_string(self):
        ok, msg = validate_ip("not_an_ip")
        assert ok is False

    def test_invalid_ip_empty(self):
        ok, msg = validate_ip("")
        assert ok is False


# ==================== 子网掩码校验 ====================

class TestValidateMask:
    def test_valid_cidr(self):
        ok, _ = validate_mask("/24")
        assert ok is True

    def test_valid_cidr_boundaries(self):
        ok, _ = validate_mask("/0")
        assert ok is True
        ok, _ = validate_mask("/32")
        assert ok is True

    def test_invalid_cidr(self):
        ok, _ = validate_mask("/33")
        assert ok is False

    def test_valid_dotted_mask(self):
        ok, _ = validate_mask("255.255.255.0")
        assert ok is True

    def test_valid_dotted_mask_30(self):
        ok, _ = validate_mask("255.255.255.252")
        assert ok is True

    def test_invalid_dotted_mask(self):
        ok, _ = validate_mask("255.0.255.0")
        assert ok is False

    def test_invalid_mask_format(self):
        ok, _ = validate_mask("abc")
        assert ok is False


# ==================== RD/RT 校验 ====================

class TestValidateRdRt:
    def test_valid_rd_asn_format(self):
        ok, _ = validate_rd("65000:100")
        assert ok is True

    def test_valid_rd_ip_format(self):
        ok, _ = validate_rd("10.0.0.1:100")
        assert ok is True

    def test_invalid_rd_format(self):
        ok, msg = validate_rd("invalid")
        assert ok is False
        assert "无效" in msg

    def test_invalid_rd_bad_ip(self):
        ok, _ = validate_rd("999.0.0.1:100")
        assert ok is False

    def test_rt_same_as_rd(self):
        ok, _ = validate_rt("65000:200")
        assert ok is True


# ==================== 掩码转换 ====================

class TestMaskConversion:
    def test_cidr_to_dotted(self):
        assert mask_to_dotted("/24") == "255.255.255.0"

    def test_cidr_to_dotted_30(self):
        assert mask_to_dotted("/30") == "255.255.255.252"

    def test_cidr_to_dotted_32(self):
        assert mask_to_dotted("/32") == "255.255.255.255"

    def test_cidr_to_dotted_0(self):
        assert mask_to_dotted("/0") == "0.0.0.0"

    def test_dotted_passthrough(self):
        assert mask_to_dotted("255.255.255.0") == "255.255.255.0"

    def test_dotted_to_prefix(self):
        assert mask_to_prefix("255.255.255.0") == 24

    def test_dotted_to_prefix_32(self):
        assert mask_to_prefix("255.255.255.255") == 32

    def test_cidr_to_prefix(self):
        assert mask_to_prefix("/30") == 30

    def test_to_wildcard(self):
        assert mask_to_wildcard("255.255.255.0") == "0.0.0.255"

    def test_to_wildcard_cidr(self):
        assert mask_to_wildcard("/30") == "0.0.0.3"

    def test_to_wildcard_32(self):
        assert mask_to_wildcard("/32") == "0.0.0.0"


# ==================== ISIS NET 计算 ====================

class TestIsisNet:
    def test_basic_net(self):
        net = ip_to_isis_net("49.0001", "10.0.0.3")
        assert net == "49.0001.0100.0000.0003.00"

    def test_large_ip(self):
        net = ip_to_isis_net("49.0001", "192.168.100.1")
        assert net == "49.0001.1921.6810.0001.00"

    def test_different_area(self):
        net = ip_to_isis_net("49.0002", "10.0.0.1")
        assert net == "49.0002.0100.0000.0001.00"

    def test_max_octets(self):
        net = ip_to_isis_net("49.0001", "255.255.255.255")
        assert net == "49.0001.2552.5525.5255.00"


# ==================== 配置请求校验 ====================

class TestValidateConfigRequest:
    def test_valid_request(self, full_device_init_request):
        errors = validate_config_request(full_device_init_request)
        assert errors == []

    def test_invalid_management_ip(self, basic_params):
        basic_params["management_ip"] = "999.999.999.999"
        errors = validate_config_request({"basic": basic_params})
        assert len(errors) > 0

    def test_duplicate_interface_ip(self, basic_params):
        data = {
            "basic": basic_params,
            "interfaces": [
                {"name": "10GE1/0/0", "ip_address": "10.1.1.1"},
                {"name": "10GE1/0/1", "ip_address": "10.1.1.1"},
            ],
        }
        errors = validate_config_request(data)
        assert any("冲突" in e for e in errors)

    def test_invalid_interface_ip(self, basic_params):
        data = {
            "basic": basic_params,
            "interfaces": [{"name": "10GE1/0/0", "ip_address": "bad_ip"}],
        }
        errors = validate_config_request(data)
        assert len(errors) > 0

    def test_invalid_vpn_rd(self, basic_params):
        data = {
            "basic": basic_params,
            "vpn_instances": [
                {"vpn_name": "VPN1", "rd": "invalid", "rt_export": "65000:1", "rt_import": "65000:1"}
            ],
        }
        errors = validate_config_request(data)
        assert any("RD" in e or "无效" in e for e in errors)

    def test_empty_ips_no_errors(self, basic_params):
        data = {
            "basic": basic_params,
            "interfaces": [{"name": "10GE1/0/0", "ip_address": ""}],
        }
        errors = validate_config_request(data)
        assert errors == []

    def test_route_publish_index_must_be_positive(self, basic_params):
        data = {
            "scene": "route_publish",
            "basic": basic_params,
            "route_publish_scenario": {
                "device_name": "PE1",
                "prefix_list_name": "HBYD-5G-V4",
                "enable_ip_prefix": True,
                "prefix_entries": [{"index": 0, "ip": "211.137.62.235", "mask": 32}],
            },
        }
        errors = validate_config_request(data)
        assert any("index 必须大于0" in e for e in errors)

    def test_route_publish_index_must_be_multiple_of_10(self, basic_params):
        data = {
            "scene": "route_publish",
            "basic": basic_params,
            "route_publish_scenario": {
                "device_name": "PE1",
                "prefix_list_name": "HBYD-5G-V4",
                "enable_ip_prefix": True,
                "prefix_entries": [{"index": 1101, "ip": "211.137.62.235", "mask": 32}],
            },
        }
        errors = validate_config_request(data)
        assert any("index 必须按10的步长递增" in e for e in errors)

    def test_route_publish_ipv6_requires_prefix_list_name(self, basic_params):
        data = {
            "scene": "route_publish",
            "basic": basic_params,
            "route_publish_scenario": {
                "device_name": "PE1",
                "prefix_list_name": "",
                "prefix_list_name_v6": "",
                "enable_ip_prefix": True,
                "prefix_entries": [{"index": 1100, "ip": "2409:8080::", "mask": 48}],
            },
        }
        errors = validate_config_request(data)
        assert any("IPv6前缀列表模块" in e for e in errors)

    def test_route_publish_ipv6_allows_prefix_list_name_v6(self, basic_params):
        data = {
            "scene": "route_publish",
            "basic": basic_params,
            "route_publish_scenario": {
                "device_name": "PE1",
                "prefix_list_name": "",
                "prefix_list_name_v6": "HBYD-5G-V6",
                "enable_ip_prefix": True,
                "prefix_entries": [{"index": 1100, "ip": "2409:8080::", "mask": 48}],
            },
        }
        errors = validate_config_request(data)
        assert errors == []
