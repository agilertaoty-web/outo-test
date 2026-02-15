"""数据模型定义 - 华为NE40E省干PE设备参数"""
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator
import ipaddress


class BasicParams(BaseModel):
    """基础管理参数"""
    hostname: str
    device_model: str = "NE40E-X8"
    vrp_version: str = "V800R023"
    management_ip: str
    management_mask: str = "255.255.255.0"
    management_gateway: str
    ntp_server1: str
    ntp_server2: str = ""
    snmp_community: str = ""
    snmp_trap_host: str = ""
    dns_server: str = ""
    domain_name: str = ""
    # AAA
    tacacs_server1: str = ""
    tacacs_server2: str = ""
    tacacs_key: str = ""
    local_user: str = "admin"
    local_password: str = ""

    @field_validator("management_ip", "management_gateway", "ntp_server1")
    @classmethod
    def validate_ip(cls, v: str) -> str:
        if v:
            ipaddress.ip_address(v)
        return v


class InterfaceItem(BaseModel):
    """接口参数"""
    name: str                          # 如 10GE1/0/0
    ip_address: str = ""               # 三层口才有
    mask: str = ""                     # 如 255.255.255.252 或 /30
    description: str = ""
    eth_trunk: Optional[int] = None    # 加入的Eth-Trunk编号
    vlan_type: str = ""                # dot1q / qinq / ""
    vlan_id: Optional[int] = None
    shutdown: bool = False
    mtu: int = 0                       # 0表示默认
    bandwidth: int = 0                 # 接口带宽 kbps，0表示默认

    @field_validator("ip_address")
    @classmethod
    def validate_ip(cls, v: str) -> str:
        if v:
            ipaddress.ip_address(v)
        return v


class EthTrunkItem(BaseModel):
    """Eth-Trunk聚合口"""
    trunk_id: int
    ip_address: str = ""
    mask: str = ""
    description: str = ""
    mode: str = "lacp-static"          # manual / lacp-static
    member_interfaces: list[str] = Field(default_factory=list)  # 成员口列表
    isis_enable: bool = True
    isis_cost: int = 10
    bfd_enable: bool = True
    bfd_min_tx: int = 100
    bfd_min_rx: int = 100
    bfd_multiplier: int = 3


class LoopbackItem(BaseModel):
    """Loopback接口"""
    loopback_id: int = 0
    ip_address: str
    mask: str = "255.255.255.255"
    description: str = ""
    isis_enable: bool = True


class IsisParams(BaseModel):
    """ISIS协议参数"""
    process_id: int = 1
    area_id: str = "49.0001"           # 如 49.0001
    level: str = "level-2"             # level-1 / level-2 / level-1-2
    cost_style: str = "wide"
    bfd_enable: bool = True
    # NET地址会根据area_id和loopback0的IP自动计算
    auth_mode: str = ""                # md5 / ""
    auth_password: str = ""


class BgpNeighbor(BaseModel):
    """BGP邻居"""
    neighbor_ip: str
    remote_as: int
    description: str = ""
    source_interface: str = "LoopBack0"
    address_families: list[str] = Field(default_factory=lambda: ["ipv4-unicast"])  # ipv4-unicast / vpnv4 / vpnv6 / evpn
    bfd_enable: bool = True
    password: str = ""


class BgpParams(BaseModel):
    """BGP协议参数"""
    local_as: int
    router_id: str = ""                # 默认取Loopback0的IP
    neighbors: list[BgpNeighbor] = Field(default_factory=list)
    confederation_id: int = 0
    graceful_restart: bool = True


class MplsParams(BaseModel):
    """MPLS参数"""
    enable: bool = True
    ldp_enable: bool = True
    ldp_transport_address: str = ""    # 默认取Loopback0
    sr_enable: bool = False
    sr_prefix_sid: int = 0             # SR前缀SID
    sr_global_block_start: int = 16000
    sr_global_block_end: int = 23999
    te_enable: bool = False


class VpnInstance(BaseModel):
    """L3VPN实例"""
    vpn_name: str
    rd: str                            # 如 65000:100
    rt_export: str                     # 如 65000:100
    rt_import: str                     # 如 65000:100
    description: str = ""
    ipv4_family: bool = True
    ipv6_family: bool = False
    ce_interfaces: list[dict] = Field(default_factory=list)     # [{name, ip, mask, vlan_id}]


class QosClassItem(BaseModel):
    """QoS流分类项"""
    class_name: str                     # 如 AF1, AF2, EF, BE
    match_dscp: str = ""                # 匹配DSCP值 如 ef / af11 / cs6
    match_vlan_8021p: int = -1          # 匹配802.1p优先级 0-7, -1不匹配
    queue: str = "wfq"                  # 队列类型 pq / wfq / lpq
    bandwidth_percent: int = 0          # 带宽百分比
    cir: int = 0                        # 承诺速率 kbps
    pir: int = 0                        # 峰值速率 kbps


class QosParams(BaseModel):
    """QoS策略参数"""
    enable: bool = True
    policy_name: str = "QOS_POLICY"
    # 上行策略（入方向）
    inbound_car_cir: int = 0            # 入方向限速CIR kbps, 0不限
    inbound_car_pir: int = 0
    # 下行策略
    outbound_car_cir: int = 0
    outbound_car_pir: int = 0
    # 流分类
    classes: list[QosClassItem] = Field(default_factory=list)
    # 应用接口
    apply_interfaces: list[str] = Field(default_factory=list)    # 应用QoS策略的接口列表
    # 预定义模板
    template: str = "custom"            # custom / province_backbone / metro


class RoutePolicyItem(BaseModel):
    """路由策略条目"""
    name: str                           # 策略名称
    node: int = 10                      # 节点号
    mode: str = "permit"                # permit / deny
    match_type: str = ""                # ip-prefix / community / tag / as-path
    match_value: str = ""               # 匹配值
    apply_action: str = ""              # 应用动作
    apply_value: str = ""               # 动作值（如community值、local-preference等）


class IpPrefixItem(BaseModel):
    """IP前缀列表条目"""
    name: str
    index: int = 10
    mode: str = "permit"
    network: str                         # 如 10.0.0.0/8
    greater_equal: int = 0
    less_equal: int = 0

    @field_validator("network")
    @classmethod
    def validate_network(cls, v: str) -> str:
        ipaddress.ip_network(v, strict=False)
        return v


class CommunityFilterItem(BaseModel):
    """Community过滤器"""
    name: str
    index: int = 10
    mode: str = "permit"
    community: str                       # 如 65000:100 或 no-export


class RoutePolicyParams(BaseModel):
    """路由策略参数"""
    route_policies: list[RoutePolicyItem] = Field(default_factory=list)
    ip_prefix_lists: list[IpPrefixItem] = Field(default_factory=list)
    community_filters: list[CommunityFilterItem] = Field(default_factory=list)


class RoutePublishItem(BaseModel):
    """路由发布条目"""
    vpn_instance: str = ""               # VPN实例名，空为公网
    protocol_from: str = "direct"        # 引入源协议: direct/static/ospf/isis/bgp
    protocol_to: str = "bgp"             # 引入目标协议
    process_id: int = 0                  # 协议进程号
    route_policy: str = ""               # 关联路由策略
    description: str = ""


class RoutePublishParams(BaseModel):
    """路由发布/引入参数"""
    publishes: list[RoutePublishItem] = Field(default_factory=list)


class LinkExpandItem(BaseModel):
    """链路扩容条目"""
    # 扩容类型
    expand_type: str = "new_link"        # new_link / bandwidth_upgrade / trunk_member_add
    # 新链路
    local_interface: str = ""            # 本端接口
    local_ip: str = ""
    local_mask: str = "255.255.255.252"
    remote_hostname: str = ""            # 对端设备名
    remote_interface: str = ""
    remote_ip: str = ""
    description: str = ""
    # Eth-Trunk 扩容
    trunk_id: Optional[int] = None       # 已有 Eth-Trunk 编号
    new_member_interfaces: list[str] = Field(default_factory=list)  # 新增成员口
    # 带宽升级
    old_bandwidth: str = ""              # 如 10GE
    new_bandwidth: str = ""              # 如 100GE
    # 协议联动
    isis_enable: bool = True
    isis_cost: int = 10
    mpls_enable: bool = True
    ldp_enable: bool = True
    bfd_enable: bool = True
    bfd_min_tx: int = 100
    bfd_min_rx: int = 100
    bfd_multiplier: int = 3


class LinkExpandParams(BaseModel):
    """链路扩容参数"""
    items: list[LinkExpandItem] = Field(default_factory=list)


class RoutePublishPrefixEntry(BaseModel):
    """路由发布场景中的前缀条目"""
    index: int
    ip: str
    mask: int
    ip_version: Literal["ipv4", "ipv6"] = "ipv4"  # 支持IPv4和IPv6
    greater_equal: Optional[int] = None           # 支持掩码范围匹配
    less_equal: Optional[int] = None
    description: str = ""

    @field_validator("ip")
    @classmethod
    def validate_ip(cls, v: str) -> str:
        ipaddress.ip_address(v)
        return v

    @field_validator("mask")
    @classmethod
    def validate_mask(cls, v: int, info) -> int:
        # 根据IP版本决定掩码范围
        ip_val = info.data.get("ip", "")
        try:
            ip_obj = ipaddress.ip_address(ip_val)
            max_mask = 128 if ip_obj.version == 6 else 32
        except:
            max_mask = 128  # 默认支持到IPv6

        if 0 <= v <= max_mask:
            return v
        raise ValueError(f"mask 必须在 0-{max_mask} 范围内")

    @model_validator(mode='after')
    def auto_detect_ip_version(self) -> 'RoutePublishPrefixEntry':
        """自动检测IP版本（在所有字段验证后执行）"""
        try:
            ip_obj = ipaddress.ip_address(self.ip)
            self.ip_version = "ipv6" if ip_obj.version == 6 else "ipv4"
        except:
            pass
        return self


class InspectionParams(BaseModel):
    """巡检脚本参数"""
    enable: bool = True
    # 巡检范围
    check_basic: bool = True             # 基础信息（版本/序列号/运行时间）
    check_interface: bool = True         # 接口状态
    check_isis: bool = True              # ISIS邻居
    check_bgp: bool = True               # BGP邻居
    check_mpls: bool = True              # MPLS LDP/LSP
    check_vpn: bool = True               # VPN实例路由
    check_qos: bool = True               # QoS统计
    check_alarm: bool = True             # 告警信息
    check_resource: bool = True          # CPU/内存/温度
    check_log: bool = True               # 日志


class AclRule(BaseModel):
    """ACL规则配置"""
    acl_number: int                        # ACL编号，如 2404
    rule_id: Optional[int] = None          # 规则ID（可选，自动分配）
    action: Literal["permit", "deny"] = "permit"
    source_ip: str                         # 源IP地址
    source_wildcard: str = "0.0.0.0"       # 源通配符掩码
    description: str = ""

    @field_validator("source_ip")
    @classmethod
    def validate_source_ip(cls, v: str) -> str:
        if v:
            ipaddress.ip_address(v)
        return v


class RoutePublishScenario(BaseModel):
    """路由发布专用场景参数"""
    scenario_type: str = "ip_prefix_add"  # ip_prefix_add / route_import / bgp_publish
    device_name: str                       # 设备名称
    device_model: str = "NE40E-X8"
    # 智能引导问题
    prefix_list_state: Literal["existing", "new"] = "existing"
    route_source: Literal["static", "direct", "isis", "ospf", "network"] = "static"
    bgp_policy_status: Literal["linked", "unlinked", "unknown"] = "unknown"
    # IP前缀列表配置
    prefix_list_name: str = ""             # 如 HBYD-5G-V4
    prefix_list_name_v6: str = ""          # IPv6前缀列表名称，如 HBYD-5G-V6
    vpn_instance_name: str = ""            # 仅用于前缀列表反查提示（可选）
    prefix_entries: list[RoutePublishPrefixEntry] = Field(default_factory=list)  # [{index, ip, mask, description}]
    # ACL配置
    acl_rules: list[AclRule] = Field(default_factory=list)  # ACL规则列表
    enable_acl: bool = False               # 是否生成ACL配置
    # 模块开关
    enable_ip_prefix: bool = True
    enable_route_policy: bool = False
    enable_import_route: bool = False
    enable_peer_route_policy: bool = False
    enable_network_publish: bool = False
    # 路由策略模块
    route_policy_name: str = ""
    route_policy_node: int = 10
    route_policy_mode: Literal["permit", "deny"] = "permit"
    # 路由引入模块
    import_protocol: Literal["static", "direct", "isis", "ospf"] = "static"
    import_process_id: int = 0
    import_vpn_instance: str = ""
    import_address_family: Literal["ipv4-unicast", "vpnv4"] = "ipv4-unicast"
    # BGP 邻居策略模块
    bgp_neighbor_ip: str = ""
    bgp_policy_direction: Literal["export", "import"] = "export"
    # network 精确发布模块
    network_vpn_instance: str = ""
    bgp_as_number: int = 65000
    # 验证选项
    check_route_conflict: bool = True      # 配置前检查路由冲突
    check_bgp_publish: bool = True         # 配置后验证BGP发布
    check_alarm: bool = True               # 配置后检查告警
    # 回退选项
    generate_rollback: bool = True         # 是否生成回退脚本
    # 案例信息（用于保存到案例库）
    case_name: str = ""                    # 案例名称，如"5G双域APN路由发布"
    case_description: str = ""             # 案例描述
    ticket_number: str = ""                # 工单号，如"信息AI政企专网申请〔2025〕22号"

    @field_validator("bgp_neighbor_ip")
    @classmethod
    def validate_bgp_neighbor_ip(cls, v: str) -> str:
        if v:
            ipaddress.ip_address(v)
        return v


class StaticCheckHints(BaseModel):
    """静态配置增强校验提示参数"""
    policy_names: list[str] = Field(default_factory=list)
    rd_values: list[str] = Field(default_factory=list)
    rt_values: list[str] = Field(default_factory=list)
    interface_names: list[str] = Field(default_factory=list)


class RoutePublishValidationRequest(BaseModel):
    """路由发布预检/后检请求"""
    route_publish_scenario: RoutePublishScenario
    evidence_text: str = ""
    config_log_text: str = ""
    collect_time: str = ""
    static_check_hints: Optional[StaticCheckHints] = None


class ChangeTicketCreateRequest(BaseModel):
    """创建变更工单请求"""
    scene: str = "route_publish"
    payload: dict = Field(default_factory=dict)


class ChangeTicketTransitionRequest(BaseModel):
    """变更工单状态流转请求"""
    action: str
    meta: dict = Field(default_factory=dict)


class ConfigRequest(BaseModel):
    """完整的配置请求"""
    # 场景类型
    scene: str = "device_init"         # device_init / expand / cutover / inspection / route_publish
    # 基础参数
    basic: BasicParams
    # 接口
    interfaces: list[InterfaceItem] = Field(default_factory=list)
    eth_trunks: list[EthTrunkItem] = Field(default_factory=list)
    loopbacks: list[LoopbackItem] = Field(default_factory=list)
    # 协议
    isis: Optional[IsisParams] = None
    bgp: Optional[BgpParams] = None
    mpls: Optional[MplsParams] = None
    # 业务
    vpn_instances: list[VpnInstance] = Field(default_factory=list)
    # 路由策略与QoS
    qos: Optional[QosParams] = None
    route_policy: Optional[RoutePolicyParams] = None
    route_publish: Optional[RoutePublishParams] = None
    # 链路扩容
    link_expand: Optional[LinkExpandParams] = None
    # 巡检
    inspection: Optional[InspectionParams] = None
    # 路由发布专用场景
    route_publish_scenario: Optional[RoutePublishScenario] = None
    # 生成选项
    include_qos: bool = False
    include_acl: bool = False


class PairDeviceRequest(BaseModel):
    """成对设备中的单设备输入"""
    device_name: str
    role: Literal["primary", "secondary"]
    config_request: ConfigRequest
    route_publish_scenario: Optional[RoutePublishScenario] = None


class PairBundleRequest(BaseModel):
    """成对设备任务包规划请求"""
    bundle_name: str
    scene: str = "route_publish"
    execution_order: Literal["secondary_first", "primary_first"] = "secondary_first"
    stop_on_failure: bool = True
    devices: list[PairDeviceRequest]

    @field_validator("devices")
    @classmethod
    def validate_devices(cls, v: list[PairDeviceRequest]) -> list[PairDeviceRequest]:
        if len(v) != 2:
            raise ValueError("devices 必须包含且仅包含 2 台设备")
        roles = {item.role for item in v}
        if roles != {"primary", "secondary"}:
            raise ValueError("devices 必须包含一个 primary 和一个 secondary")
        return v


class PairBundleTicketCreateRequest(BaseModel):
    """创建双机任务包工单请求"""
    bundle_request: PairBundleRequest


class PairBundleStepCompleteRequest(BaseModel):
    """双机任务包步骤回填"""
    outcome: Literal["PASS", "FAIL"]
    notes: str = ""


class PairBundleStepRetryRequest(BaseModel):
    """双机任务包失败步骤重试"""
    reason: str = ""
