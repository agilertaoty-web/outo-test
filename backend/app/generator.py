"""配置生成器 - Jinja2模板渲染"""
import os
from typing import Union
from jinja2 import Environment, FileSystemLoader
from app.schemas import ConfigRequest
from app.validator import ip_to_isis_net, mask_to_dotted, mask_to_wildcard, mask_to_prefix

TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "templates", "ne40e")


def _normalize_route_publish_scenario(scenario: dict) -> dict:
    """根据智能引导问题补齐路由发布模块开关与默认字段"""
    if not scenario:
        return scenario

    prefix_state = scenario.get("prefix_list_state", "existing")
    route_source = scenario.get("route_source", "static")
    bgp_policy_status = scenario.get("bgp_policy_status", "unknown")

    # 若用户未显式勾选模块，则依据引导问题自动推导
    explicit_switch_set = any(
        bool(scenario.get(key))
        for key in (
            "enable_route_policy",
            "enable_import_route",
            "enable_peer_route_policy",
            "enable_network_publish",
        )
    )
    if not explicit_switch_set and prefix_state == "new":
        scenario["enable_route_policy"] = True
        if route_source in {"static", "direct", "isis", "ospf"}:
            scenario["enable_import_route"] = True
        if route_source == "network":
            scenario["enable_network_publish"] = True
        if bgp_policy_status == "unlinked":
            scenario["enable_peer_route_policy"] = True

    prefix_name = scenario.get("prefix_list_name", "").strip()
    if not scenario.get("route_policy_name") and prefix_name:
        scenario["route_policy_name"] = f"RP_{prefix_name}"

    if not scenario.get("import_protocol"):
        scenario["import_protocol"] = "static"
    if route_source in {"static", "direct", "isis", "ospf"}:
        scenario["import_protocol"] = route_source

    return scenario


def _build_env() -> Environment:
    env = Environment(
        loader=FileSystemLoader(TEMPLATE_DIR),
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    env.filters["to_dotted"] = mask_to_dotted
    env.filters["to_wildcard"] = mask_to_wildcard
    env.filters["to_prefix"] = mask_to_prefix
    env.globals["isis_net"] = ip_to_isis_net
    return env


def _prepare_context(req: ConfigRequest) -> dict:
    """准备模板渲染上下文，包括自动计算参数"""
    ctx = req.model_dump()

    # 找到Loopback0的IP作为Router-ID
    lo0_ip = ""
    for lo in req.loopbacks:
        if lo.loopback_id == 0:
            lo0_ip = lo.ip_address
            break
    ctx["router_id"] = lo0_ip

    # 自动计算ISIS NET
    if req.isis:
        ctx["isis_net"] = ip_to_isis_net(req.isis.area_id, lo0_ip) if lo0_ip else ""

    # BGP router-id默认取Loopback0
    if req.bgp and not req.bgp.router_id:
        ctx["bgp_router_id"] = lo0_ip
    elif req.bgp:
        ctx["bgp_router_id"] = req.bgp.router_id

    # MPLS LDP transport-address默认取Loopback0
    if req.mpls and not req.mpls.ldp_transport_address:
        ctx["mpls_transport"] = lo0_ip
    elif req.mpls:
        ctx["mpls_transport"] = req.mpls.ldp_transport_address

    if req.scene == "route_publish" and req.route_publish_scenario:
        ctx["route_publish_scenario"] = _normalize_route_publish_scenario(ctx.get("route_publish_scenario") or {})

    return ctx


def generate_config(req: Union[ConfigRequest, dict]) -> dict:
    """生成完整配置脚本

    返回:
        {
            "full_config": "完整配置文本",
            "sections": {
                "basic": "基础配置部分",
                "interface": "接口配置部分",
                "protocol": "协议配置部分",
                "service": "业务配置部分",
            }
        }
    """
    if isinstance(req, dict):
        req = ConfigRequest(**req)
    env = _build_env()
    ctx = _prepare_context(req)

    sections = {}

    # 路由发布场景：只生成路由发布配置
    if req.scene == "route_publish" and req.route_publish_scenario:
        template = env.get_template("route_publish_scenario.j2")
        sections["route_publish_scenario"] = template.render(**ctx)
        full_config = sections["route_publish_scenario"]
        return {"full_config": full_config, "config": full_config, "sections": sections}

    # 巡检场景：只生成巡检脚本
    if req.scene == "inspection" and req.inspection:
        template = env.get_template("inspection.j2")
        sections["inspection"] = template.render(**ctx)
        full_config = sections["inspection"]
        return {"full_config": full_config, "config": full_config, "sections": sections}

    # 链路扩容场景：只生成扩容配置
    if req.scene == "link_expand" and req.link_expand and req.link_expand.items:
        template = env.get_template("link_expand.j2")
        sections["link_expand"] = template.render(**ctx)
        full_config = sections["link_expand"]
        return {"full_config": full_config, "config": full_config, "sections": sections}

    # 常规场景：分层生成
    template_map = {
        "basic": "layer1_basic.j2",
        "interface": "layer2_interface.j2",
        "protocol": "layer3_protocol.j2",
    }

    if req.vpn_instances:
        template_map["service"] = "layer4_service.j2"

    if req.route_policy and (req.route_policy.route_policies or req.route_policy.ip_prefix_lists or req.route_policy.community_filters):
        template_map["route_policy"] = "route_policy.j2"

    if req.route_publish and req.route_publish.publishes:
        template_map["route_publish"] = "route_publish.j2"

    if req.qos and req.qos.enable:
        template_map["qos"] = "qos.j2"

    for section_name, tpl_file in template_map.items():
        tpl_path = os.path.join(TEMPLATE_DIR, tpl_file)
        if os.path.exists(tpl_path):
            template = env.get_template(tpl_file)
            sections[section_name] = template.render(**ctx)

    full_config = "\n".join(sections.values())

    return {
        "full_config": full_config,
        "config": full_config,
        "sections": sections,
    }
