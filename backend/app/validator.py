"""参数校验器 - IP地址、子网、RT/RD格式校验"""
import ipaddress
import re
from typing import Union


def validate_ip(ip: str) -> tuple[bool, str]:
    """校验IP地址格式（支持IPv4和IPv6）"""
    try:
        ipaddress.ip_address(ip)
        return True, ""
    except ValueError:
        return False, f"无效的IP地址: {ip}"


def validate_ipv6(ip: str) -> tuple[bool, str]:
    """校验IPv6地址格式"""
    try:
        ip_obj = ipaddress.ip_address(ip)
        if ip_obj.version == 6:
            return True, ""
        return False, f"不是有效的IPv6地址: {ip}"
    except ValueError:
        return False, f"无效的IPv6地址: {ip}"


def detect_ip_version(ip: str) -> str:
    """检测IP地址版本"""
    try:
        ip_obj = ipaddress.ip_address(ip)
        return "ipv6" if ip_obj.version == 6 else "ipv4"
    except ValueError:
        return "unknown"


def validate_mask(mask: str) -> tuple[bool, str]:
    """校验子网掩码（支持点分十进制和CIDR）"""
    if mask.startswith("/"):
        try:
            prefix = int(mask[1:])
            if 0 <= prefix <= 32:
                return True, ""
            return False, f"无效的前缀长度: {mask}"
        except ValueError:
            return False, f"无效的掩码格式: {mask}"
    # 点分十进制掩码
    try:
        parts = mask.split(".")
        if len(parts) != 4:
            return False, f"无效的掩码: {mask}"
        binary = "".join(f"{int(p):08b}" for p in parts)
        if re.match(r"^1*0*$", binary):
            return True, ""
        return False, f"无效的掩码: {mask}"
    except (ValueError, AttributeError):
        return False, f"无效的掩码格式: {mask}"


def validate_rd(rd: str) -> tuple[bool, str]:
    """校验RD格式 (ASN:NN 或 IP:NN)"""
    if re.match(r"^\d+:\d+$", rd):
        return True, ""
    if re.match(r"^\d+\.\d+\.\d+\.\d+:\d+$", rd):
        ip_part = rd.split(":")[0]
        ok, msg = validate_ip(ip_part)
        if ok:
            return True, ""
        return False, f"RD中IP部分无效: {rd}"
    return False, f"无效的RD格式: {rd}，应为 ASN:NN 或 IP:NN"


def validate_rt(rt: str) -> tuple[bool, str]:
    """校验RT格式"""
    return validate_rd(rt)  # RT和RD格式相同


def mask_to_dotted(mask: Union[str, int]) -> str:
    """将CIDR掩码转换为点分十进制"""
    text = str(mask).strip()
    if text.isdigit():
        text = f"/{text}"
    if not text.startswith("/"):
        return text
    prefix = int(text[1:])
    bits = "1" * prefix + "0" * (32 - prefix)
    return ".".join(str(int(bits[i:i + 8], 2)) for i in range(0, 32, 8))


def mask_to_prefix(mask: str) -> int:
    """将点分十进制掩码转换为前缀长度"""
    if mask.startswith("/"):
        return int(mask[1:])
    parts = mask.split(".")
    binary = "".join(f"{int(p):08b}" for p in parts)
    return binary.count("1")


def mask_to_wildcard(mask: str) -> str:
    """将掩码转换为反掩码"""
    dotted = mask_to_dotted(mask)
    parts = dotted.split(".")
    return ".".join(str(255 - int(p)) for p in parts)


def ip_to_isis_net(area_id: str, ip: str) -> str:
    """根据ISIS区域ID和Loopback0 IP生成NET地址

    例如: area_id=49.0001, ip=10.0.0.3
    -> 49.0001.0100.0000.0003.00
    """
    parts = ip.split(".")
    # 将IP转为12位数字（每个octet补齐为3位）
    ip_digits = "".join(f"{int(p):03d}" for p in parts)
    # 每4位分组，用.分隔
    system_id = ".".join(ip_digits[i:i + 4] for i in range(0, 12, 4))
    return f"{area_id}.{system_id}.00"


def validate_config_request(data: dict) -> list[str]:
    """校验完整配置请求，返回错误列表"""
    errors = []

    # 基础参数校验
    basic = data.get("basic", {})
    for field in ["management_ip", "management_gateway", "ntp_server1"]:
        val = basic.get(field, "")
        if val:
            ok, msg = validate_ip(val)
            if not ok:
                errors.append(msg)

    # 接口IP校验
    used_ips = set()
    for iface in data.get("interfaces", []):
        ip = iface.get("ip_address", "")
        if ip:
            ok, msg = validate_ip(ip)
            if not ok:
                errors.append(f"接口 {iface['name']}: {msg}")
            elif ip in used_ips:
                errors.append(f"IP地址冲突: {ip} 在多个接口上使用")
            else:
                used_ips.add(ip)

    for lo in data.get("loopbacks", []):
        ip = lo.get("ip_address", "")
        if ip:
            ok, msg = validate_ip(ip)
            if not ok:
                errors.append(f"Loopback{lo['loopback_id']}: {msg}")

    for trunk in data.get("eth_trunks", []):
        ip = trunk.get("ip_address", "")
        if ip:
            ok, msg = validate_ip(ip)
            if not ok:
                errors.append(f"Eth-Trunk{trunk['trunk_id']}: {msg}")

    # VPN RD/RT校验
    for vpn in data.get("vpn_instances", []):
        for field in ["rd", "rt_export", "rt_import"]:
            val = vpn.get(field, "")
            if val:
                ok, msg = validate_rd(val)
                if not ok:
                    errors.append(f"VPN {vpn.get('vpn_name', 'unknown')}: {msg}")

    # 路由策略前缀格式校验，避免模板 split('/') 抛错
    route_policy = data.get("route_policy") or {}
    for pfx in route_policy.get("ip_prefix_lists", []):
        network = pfx.get("network", "")
        if network:
            try:
                ipaddress.ip_network(network, strict=False)
            except ValueError:
                errors.append(f"IP前缀列表 {pfx.get('name', 'unknown')} 网络格式无效: {network}")

    # 路由发布专用场景校验
    if data.get("scene") == "route_publish":
        scenario = data.get("route_publish_scenario") or {}
        prefix_list_name = scenario.get("prefix_list_name", "")
        prefix_list_name_v6 = scenario.get("prefix_list_name_v6", "")
        entries = scenario.get("prefix_entries", [])
        enable_ip_prefix = scenario.get("enable_ip_prefix", True)
        enable_peer_route_policy = scenario.get("enable_peer_route_policy", False)
        enable_network_publish = scenario.get("enable_network_publish", False)
        bgp_neighbor_ip = scenario.get("bgp_neighbor_ip", "")

        has_ipv4 = any(detect_ip_version((entry or {}).get("ip", "")) == "ipv4" for entry in entries)
        has_ipv6 = any(detect_ip_version((entry or {}).get("ip", "")) == "ipv6" for entry in entries)

        if enable_ip_prefix and has_ipv4 and not prefix_list_name:
            errors.append("启用IPv4前缀列表模块时，必须填写 prefix_list_name")
        if enable_ip_prefix and has_ipv6 and not (prefix_list_name_v6 or prefix_list_name):
            errors.append("启用IPv6前缀列表模块时，必须填写 prefix_list_name_v6 或 prefix_list_name")
        if (enable_ip_prefix or enable_network_publish) and not entries:
            errors.append("启用IP前缀或Network发布模块时，至少需要一个 prefix_entries 条目")
        if enable_peer_route_policy and not bgp_neighbor_ip:
            errors.append("启用BGP邻居策略模块时，必须填写 bgp_neighbor_ip")
        if bgp_neighbor_ip:
            ok, msg = validate_ip(bgp_neighbor_ip)
            if not ok:
                errors.append(f"BGP邻居IP无效: {msg}")

        for idx, entry in enumerate(entries, start=1):
            if enable_ip_prefix:
                try:
                    index_int = int(entry.get("index", 0))
                    if index_int <= 0:
                        errors.append(f"prefix_entries[{idx}] index 必须大于0（可先预检后自动分配）")
                    elif index_int % 10 != 0:
                        errors.append(f"prefix_entries[{idx}] index 必须按10的步长递增（10的倍数）")
                except (TypeError, ValueError):
                    errors.append(f"prefix_entries[{idx}] index 无效: {entry.get('index')}")

            # IP地址校验（支持IPv4和IPv6）
            ip = entry.get("ip", "")
            ok, msg = validate_ip(ip)
            if not ok:
                errors.append(f"prefix_entries[{idx}] IP 无效: {msg}")

            # 掩码校验（根据IP版本确定范围）
            mask = entry.get("mask")
            ip_version = detect_ip_version(ip)
            max_mask = 128 if ip_version == "ipv6" else 32
            try:
                mask_int = int(mask)
                if not 0 <= mask_int <= max_mask:
                    errors.append(f"prefix_entries[{idx}] mask 超出范围（{ip_version}应为0-{max_mask}）: {mask}")
            except (TypeError, ValueError):
                errors.append(f"prefix_entries[{idx}] mask 无效: {mask}")

            # greater_equal/less_equal 范围校验
            greater_equal = entry.get("greater_equal")
            less_equal = entry.get("less_equal")
            if greater_equal is not None or less_equal is not None:
                try:
                    ge = int(greater_equal) if greater_equal is not None else mask_int
                    le = int(less_equal) if less_equal is not None else max_mask
                    if not (mask_int <= ge <= le <= max_mask):
                        errors.append(f"prefix_entries[{idx}] 掩码范围无效: mask={mask_int}, ge={ge}, le={le}")
                except (TypeError, ValueError):
                    errors.append(f"prefix_entries[{idx}] greater_equal/less_equal 格式错误")

        # ACL规则校验
        if scenario.get("enable_acl", False):
            acl_rules = scenario.get("acl_rules", [])
            if not acl_rules:
                errors.append("启用ACL模块时，至少需要一个 acl_rules 条目")
            for idx, acl in enumerate(acl_rules, start=1):
                acl_number = acl.get("acl_number")
                if not acl_number:
                    errors.append(f"acl_rules[{idx}] 缺少 acl_number")
                elif not (2000 <= acl_number <= 4999):
                    errors.append(f"acl_rules[{idx}] acl_number 应在2000-4999范围内: {acl_number}")

                source_ip = acl.get("source_ip", "")
                if source_ip:
                    ok, msg = validate_ip(source_ip)
                    if not ok:
                        errors.append(f"acl_rules[{idx}] 源IP无效: {msg}")

    return errors
