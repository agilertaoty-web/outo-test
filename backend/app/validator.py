"""参数校验器 - IP地址、子网、RT/RD格式校验"""
import ipaddress
import re


def validate_ip(ip: str) -> tuple[bool, str]:
    """校验IP地址格式"""
    try:
        ipaddress.ip_address(ip)
        return True, ""
    except ValueError:
        return False, f"无效的IP地址: {ip}"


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


def mask_to_dotted(mask: str) -> str:
    """将CIDR掩码转换为点分十进制"""
    if not mask.startswith("/"):
        return mask
    prefix = int(mask[1:])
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
        entries = scenario.get("prefix_entries", [])

        if not prefix_list_name:
            errors.append("路由发布专用场景缺少前缀列表名称 prefix_list_name")
        if not entries:
            errors.append("路由发布专用场景至少需要一个 prefix_entries 条目")

        for idx, entry in enumerate(entries, start=1):
            ip = entry.get("ip", "")
            ok, msg = validate_ip(ip)
            if not ok:
                errors.append(f"prefix_entries[{idx}] IP 无效: {msg}")
            mask = entry.get("mask")
            try:
                mask_int = int(mask)
                if not 0 <= mask_int <= 32:
                    errors.append(f"prefix_entries[{idx}] mask 超出范围: {mask}")
            except (TypeError, ValueError):
                errors.append(f"prefix_entries[{idx}] mask 无效: {mask}")

    return errors
