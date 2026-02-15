# 数通承载网路由器脚本自动生成工具

> 华为 NE40E 省干/骨干网配置脚本自动化生成平台

## 📋 项目简介

本工具用于自动化生成华为 NE40E 系列路由器的配置脚本，支持多种场景：
- 🚀 **设备开局** - 全新设备初始化配置
- 📈 **扩容/新增业务** - 业务扩展配置
- 🔄 **业务割接** - 业务迁移配置
- 🔗 **链路扩容** - 新增链路、Trunk扩容、带宽升级
- 🔍 **设备巡检** - 自动生成巡检脚本

## ✨ 功能特性

### Layer 1 - 基础配置
- 设备管理（主机名、SNMP、NTP）
- AAA 认证（本地用户、TACACS）
- 日志与告警配置

### Layer 2 - 接口配置
- Loopback 接口
- Eth-Trunk 聚合口（LACP/手工）
- 物理接口（三层/二层）
- 子接口（dot1q/qinq）

### Layer 3 - 协议配置
- **ISIS** - 动态路由协议，支持 Level-1/Level-2，自动计算 NET 地址
- **BGP** - 支持 IPv4/VPNv4/VPNv6/EVPN 地址族
- **MPLS** - LDP/SR-MPLS/MPLS TE
- **BFD** - 快速故障检测联动

### Layer 4 - 业务配置
- **L3VPN** - VPN 实例、RD/RT、CE 接口
- **路由策略** - Route-Policy、IP-Prefix-List、Community-Filter
- **路由发布** - 协议间路由引入
- **QoS** - 流分类、流量监管、队列调度

### 特色功能
- ✅ **智能参数校验** - IP地址、掩码、RD/RT 格式自动校验
- ✅ **自动计算** - ISIS NET地址、Router-ID、LDP Transport-Address 自动推算
- ✅ **分层输出** - 按层级生成配置，便于审查和分段部署
- ✅ **一键下载** - 生成的配置可直接复制或下载为 .cfg 文件

## 🛠️ 技术栈

### 后端
- **FastAPI** - 高性能 Web 框架
- **Pydantic** - 数据校验和序列化
- **Jinja2** - 模板引擎
- **Python 3.10+**

### 前端
- **Vue 3** - 渐进式 JavaScript 框架
- **Element Plus** - Vue 3 UI 组件库
- **Vite** - 下一代前端构建工具
- **Axios** - HTTP 客户端

## 📦 安装与运行

> 首次克隆后请在本机重新安装依赖，不要直接复用他人机器生成的 `backend/venv` 或 `frontend/node_modules`。

### ✅ Win11 兼容性说明

本项目可以在 **Windows 11** 正常运行，建议使用：

- Python 3.10+（推荐 3.10/3.11）
- Node.js 18+（推荐 LTS）
- npm 9+

Windows 启动方式：

- 后端：双击 `backend/start.bat`
- 前后端一键启动：双击 `启动项目.bat`

说明：

- 启动脚本已改为 `python -m uvicorn`，降低 PATH 依赖问题。
- 若命令不可用，请确认 Python 和 Node.js 已安装并已加入系统环境变量。

### 1️⃣ 安装后端依赖

```bash
cd backend
pip install -r requirements.txt
```

### 2️⃣ 安装前端依赖

```bash
cd frontend
npm install
```

### 3️⃣ 启动后端服务

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

后端服务将运行在: `http://localhost:8000`

### 4️⃣ 启动前端服务

```bash
cd frontend
npm run dev
```

前端服务将运行在: `http://localhost:5173`

### 5️⃣ 访问应用

打开浏览器访问: **http://localhost:5173**

### 6️⃣ 一键启动（可选）

- Windows: 双击 `启动项目.bat`
- macOS/Linux:

```bash
chmod +x start_project.sh
./start_project.sh
```

## 📖 使用指南

### 配置流程（6步向导）

#### Step 0 - 场景选择与基础参数
1. 选择场景类型（设备开局/扩容/割接/链路扩容/巡检）
2. 填写设备信息（主机名、型号、VRP版本）
3. 配置管理网络（管理IP、网关）
4. 配置 NTP/SNMP
5. 配置 AAA 认证

#### Step 1 - 接口配置
1. **Loopback 接口** - 至少配置 Loopback0（用作 Router-ID）
2. **Eth-Trunk 聚合口** - 配置成员接口、ISIS、BFD
3. **物理接口** - 三层口配置 IP，二层口配置 VLAN

#### Step 2 - 协议配置
1. **ISIS** - 配置进程号、区域ID、Level（NET地址自动计算）
2. **BGP** - 配置本地AS、邻居、地址族
3. **MPLS** - 启用 LDP/SR-MPLS/TE

#### Step 3 - 业务配置
1. **L3VPN 实例** - 配置 VPN 名称、RD、RT、CE接口
2. 支持 IPv4/IPv6 地址族

#### Step 4 - 策略/QoS/扩容/巡检
- **QoS 策略** - 流分类、带宽保证、流量监管
- **路由策略** - Route-Policy、IP-Prefix、Community
- **路由发布** - 协议间路由引入
- **链路扩容** - 新增链路、Trunk扩容、带宽升级
- **巡检脚本** - 自动生成 display 命令

#### Step 5 - 生成预览
1. 点击"生成配置脚本"
2. 查看完整配置或按层级查看
3. 复制到剪贴板或下载 .cfg 文件

## 🎯 支持的设备型号

- NE40E-X3
- NE40E-X8
- NE40E-X16
- NE8000-X8

## 📂 项目结构

```
network-config-tool/
├── backend/                    # 后端服务
│   ├── app/
│   │   ├── main.py            # FastAPI 主应用
│   │   ├── schemas.py         # 数据模型（15+ Schema）
│   │   ├── validator.py       # 参数校验器
│   │   ├── generator.py       # 配置生成器
│   │   ├── routers/
│   │   │   └── config_generator.py  # API 路由
│   │   └── templates/ne40e/   # Jinja2 模板
│   │       ├── layer1_basic.j2
│   │       ├── layer2_interface.j2
│   │       ├── layer3_protocol.j2
│   │       ├── layer4_service.j2
│   │       ├── route_policy.j2
│   │       ├── route_publish.j2
│   │       ├── qos.j2
│   │       ├── link_expand.j2
│   │       └── inspection.j2
│   ├── tests/                 # 单元测试
│   └── requirements.txt       # Python 依赖
│
└── frontend/                   # 前端应用
    ├── src/
    │   ├── App.vue            # 主应用（6步向导）
    │   ├── main.js            # 入口文件
    │   ├── api/
    │   │   └── index.js       # API 封装
    │   └── components/
    │       ├── BasicForm.vue       # 基础配置表单
    │       ├── InterfaceForm.vue   # 接口配置表单
    │       ├── ProtocolForm.vue    # 协议配置表单
    │       ├── ServiceForm.vue     # 业务配置表单
    │       ├── AdvancedForm.vue    # 高级配置表单
    │       ├── LinkExpandForm.vue  # 链路扩容表单
    │       ├── InspectionForm.vue  # 巡检配置表单
    │       └── ConfigPreview.vue   # 配置预览
    ├── package.json
    └── vite.config.js
```

## 🔧 API 接口

### 生成配置
```
POST /api/generate
Content-Type: application/json

Body: ConfigRequest (详见 backend/app/schemas.py)
```

### 获取设备型号列表
```
GET /api/device-models
```

### 获取场景类型列表
```
GET /api/scenes
```

### 获取模板信息
```
GET /api/templates/info
```

### 预检命令清单（路由发布）
```
POST /api/precheck/commands
Body: RoutePublishScenario
```

### 后检命令清单（路由发布）
```
POST /api/postcheck/commands
Body: RoutePublishScenario
```

### 预检评估（支持配置日志 + 命令回传）
```
POST /api/precheck/evaluate
Body: RoutePublishValidationRequest
```
说明：`evidence_text` 与 `config_log_text` 至少提供一项；若仅上传配置文件，将执行静态判定并输出智能建议。

### 后检评估（支持配置日志 + 命令回传）
```
POST /api/postcheck/evaluate
Body: RoutePublishValidationRequest
```
说明：`evidence_text` 与 `config_log_text` 至少提供一项。

### 创建变更工单
```
POST /api/change-tickets
Body: ChangeTicketCreateRequest
```

### 查询变更工单
```
GET /api/change-tickets/{ticket_id}
```

### 工单列表（可按状态筛选）
```
GET /api/change-tickets?scene=route_publish&state=executed&limit=50
```

### 推进工单状态
```
POST /api/change-tickets/{ticket_id}/transition
Body: ChangeTicketTransitionRequest
```

### 查询工单证据留档
```
GET /api/change-tickets/{ticket_id}/evidence
```

### 下载工单证据文本
```
GET /api/change-tickets/{ticket_id}/evidence/download?phase=precheck
GET /api/change-tickets/{ticket_id}/evidence/download?phase=postcheck
```

### 成对设备任务包规划（双机）
```
POST /api/pair-bundles/plan
Body: PairBundleRequest
```

示例（先备后主）：
```json
{
  "bundle_name": "core-cutover-001",
  "scene": "route_publish",
  "execution_order": "secondary_first",
  "stop_on_failure": true,
  "devices": [
    {
      "device_name": "CORE-A",
      "role": "primary",
      "config_request": {
        "scene": "route_publish",
        "basic": {
          "hostname": "CORE-A",
          "device_model": "NE40E-X8",
          "management_ip": "127.0.0.1",
          "management_gateway": "127.0.0.1",
          "ntp_server1": "127.0.0.1",
          "local_user": "admin",
          "local_password": "x"
        },
        "loopbacks": [{"loopback_id": 0, "ip_address": "127.0.0.1", "mask": "255.255.255.255"}],
        "route_publish_scenario": {
          "device_name": "CORE-A",
          "prefix_list_name": "HBYD-5G-V4",
          "prefix_entries": [{"index": 1100, "ip": "211.137.62.235", "mask": 32}]
        }
      }
    },
    {
      "device_name": "CORE-B",
      "role": "secondary",
      "config_request": {
        "scene": "route_publish",
        "basic": {
          "hostname": "CORE-B",
          "device_model": "NE40E-X8",
          "management_ip": "127.0.0.1",
          "management_gateway": "127.0.0.1",
          "ntp_server1": "127.0.0.1",
          "local_user": "admin",
          "local_password": "x"
        },
        "loopbacks": [{"loopback_id": 0, "ip_address": "127.0.0.1", "mask": "255.255.255.255"}],
        "route_publish_scenario": {
          "device_name": "CORE-B",
          "prefix_list_name": "HBYD-5G-V4",
          "prefix_entries": [{"index": 1100, "ip": "211.137.62.235", "mask": 32}]
        }
      }
    }
  ]
}
```

### 创建双机任务包工单
```
POST /api/pair-bundles/tickets
Body:
{
  "bundle_request": PairBundleRequest
}
```

### 查询双机任务包工单
```
GET /api/pair-bundles/tickets/{ticket_id}
```

### 回填双机任务包步骤结果
```
POST /api/pair-bundles/tickets/{ticket_id}/steps/{step_no}/complete
Body:
{
  "outcome": "PASS|FAIL",
  "notes": "可选备注"
}
```

### 解锁并重试双机失败步骤
```
POST /api/pair-bundles/tickets/{ticket_id}/steps/{step_no}/retry
Body:
{
  "reason": "人工确认原因，例如已消除冲突告警"
}
```

## 🚀 近期迭代记录（生产化增强）

### 第 1 阶段：工程可运行性与跨平台

- 新增项目级 `.gitignore`，避免 `venv`/`node_modules` 污染仓库
- 新增 macOS/Linux 启动脚本：`start_project.sh`、`backend/start.sh`、`frontend/start.sh`
- Windows 启动脚本增强：改用 `python -m uvicorn`
- 文档补充一键启动与本机依赖重装说明

### 第 2 阶段：功能闭环与前后端一致性

- 前端补齐场景入口：链路扩容、设备巡检
- 路由发布专用模式新增返回主向导闭环
- 生成流程前置校验，减少无效提交

### 第 3 阶段：数据模型与校验强化

- 多处可变默认值切换为 `Field(default_factory=...)`
- 路由发布前缀条目从 `list[dict]` 升级为强类型模型
- 新增路由策略网络格式校验、路由发布场景专用校验
- 统一 120 分钟证据时效判定

### 第 4 阶段：预检/后检引擎（配置+回传双输入）

- 新增校验引擎：支持命令回传解析、状态判定、门禁决策
- 新增接口：
  - `/api/precheck/commands`
  - `/api/postcheck/commands`
  - `/api/precheck/evaluate`
  - `/api/postcheck/evaluate`
- 支持静态增强校验：策略、RD、RT、接口占用

### 第 5 阶段：工单状态机与门禁执行

- 新增工单状态机：`draft -> precheck_pass -> generated -> executed -> postcheck_pass`
- 回滚分支：`executed -> rollback_required -> rolled_back`
- 新增接口：
  - `/api/change-tickets`
  - `/api/change-tickets/{id}`
  - `/api/change-tickets/{id}/transition`

### 第 6 阶段：证据留档与审计能力

- 工单新增前检/后检证据留档字段
- 前端在预检/后检流转时自动归档证据文本、配置日志、采集时间、命令清单
- 新增证据查询与下载：
  - `/api/change-tickets/{id}/evidence`
  - `/api/change-tickets/{id}/evidence/download?phase=precheck|postcheck`
- 前端新增工单列表、状态筛选、证据查看与下载入口（状态已中文化显示）

### 第 7 阶段：双机任务包工单化与门禁推进

- 新增双机任务包工单接口：
  - `/api/pair-bundles/tickets`
  - `/api/pair-bundles/tickets/{id}`
  - `/api/pair-bundles/tickets/{id}/steps/{step_no}/complete`
- 工单内置 `pair_progress` 聚合视图，含步骤状态、下一可执行步骤、阻塞标记
- 步骤强制顺序执行，不允许越步提交
- 任一步骤失败后阻塞后续步骤，后检失败自动转入 `rollback_required`
- 前端 API 已补齐双机工单创建/查询/步骤回填封装，便于后续操作台接入

### 第 8 阶段：双机失败解锁与重试

- 新增失败步骤解锁接口：
  - `/api/pair-bundles/tickets/{id}/steps/{step_no}/retry`
- 仅允许对 `FAIL` 步骤执行重试，自动记录 `pair_retry_audit`
- 若失败步骤是后检且工单已到 `rollback_required`，解锁时自动回退到 `executed` 以支持再次后检
- 前端执行台新增“解锁重试失败步骤”按钮，要求填写重试原因

### 第 9 阶段：路由发布智能引导与模块化生成

- 路由发布场景新增“智能引导问题”：
  - 前缀列表状态（已有/新建）
  - 路由来源（static/direct/isis/ospf/network）
  - BGP策略关联（linked/unlinked/unknown）
- 新增“配置模块开关”与对应表单：
  - IP前缀条目
  - Route-Policy
  - Import-Route
  - Peer Route-Policy
  - Network 精确发布
- 后端模板支持按模块组合生成，避免 `scenario_type` 仅标签无行为差异
- 预检评估新增 `smart_recommendation`，可给出自动建议模块组合并在前端一键应用
- 预检命令增强：当提供 BGP 邻居时自动加入 `display bgp peer <IP> verbose`
- 优化执行顺序：支持“先预检再创建工单”，创建工单时可自动继承预检通过状态
- 前缀索引号支持预检后自动分配：根据现网/配置日志提取已有 index，给出 `suggested_next_index`
- 前缀索引规则收敛为生产规范：`index > 0` 且必须是 `10` 的倍数，自动分配按 10 步长累加
- 前缀列表名称反查增强：支持从配置文件自动识别 `prefix_list_candidates` 与 `inferred_prefix_list_name`

### 健康检查
```
GET /api/health
```

## 📝 配置示例

生成的配置示例片段：

```huawei
#==============================================================================
# Layer 1 - 基础管理配置
# 设备: NE40E-X8 | 主机名: NE40E-JN-PE3
#==============================================================================
#
sysname NE40E-JN-PE3
#
clock timezone BJ add 08:00:00
#
ntp-service unicast-server 10.0.0.100
#
interface LoopBack0
 description Router-ID / MPLS LSR-ID
 ip address 10.0.0.3 255.255.255.255
 isis enable 1
 isis circuit-type level-2
#
isis 1
 is-level level-2
 network-entity 49.0001.0100.0000.0003.00
 cost-style wide
#
bgp 65000
 router-id 10.0.0.3
 peer 10.0.0.1 as-number 65000
 peer 10.0.0.1 connect-interface LoopBack0
 peer 10.0.0.1 bfd enable
#
```

## ⚠️ 注意事项

1. **参数校验** - 系统会自动校验 IP 地址、子网掩码、RD/RT 格式
2. **Loopback0 必填** - 用于自动计算 Router-ID、ISIS NET、LDP Transport-Address
3. **RD/RT 格式** - 支持 `ASN:NN` (如 65000:100) 或 `IP:NN` (如 10.0.0.1:100)
4. **ISIS NET** - 根据区域ID和Loopback0 IP自动计算，无需手动填写
5. **生成前检查** - 建议在最终生成前仔细检查所有参数

## 🧪 测试

运行后端测试：

```bash
cd backend
python -m pytest tests/ -v
```

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

本项目仅供学习和内部使用。

## 🔗 相关链接

- [FastAPI 文档](https://fastapi.tiangolo.com/)
- [Vue 3 文档](https://vuejs.org/)
- [Element Plus 文档](https://element-plus.org/)
- [Jinja2 文档](https://jinja.palletsprojects.com/)
- [华为 NE40E 产品文档](https://support.huawei.com/)

## 📞 支持

如有问题或建议，请提交 Issue。

---

**开发完成时间**: 2026年2月
**版本**: v1.0.0
