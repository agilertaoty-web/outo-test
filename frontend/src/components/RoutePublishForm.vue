<template>
  <div class="route-publish-container">
    <el-alert type="success" :closable="false" style="margin-bottom: 20px;">
      <template #title>
        <strong>路由发布专用场景</strong> - 简化配置流程，只生成必要的配置和验证脚本
      </template>
      适用于：5G APN路由发布、IP前缀列表添加、BGP路由发布等场景
    </el-alert>

    <!-- 基本信息 -->
    <h3 class="section-title">基本信息</h3>
    <el-form :model="formData" label-width="160px">
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="设备名称" required>
            <el-input v-model="formData.device_name" placeholder="HBWH-PC-CMNET-RT03-JYH-NE5000E" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="设备型号">
            <el-select v-model="formData.device_model">
              <el-option label="NE40E-X3" value="NE40E-X3" />
              <el-option label="NE40E-X8" value="NE40E-X8" />
              <el-option label="NE40E-X16" value="NE40E-X16" />
              <el-option label="NE5000E" value="NE5000E" />
              <el-option label="NE8000-X8" value="NE8000-X8" />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="BGP本地AS号">
            <el-input-number v-model="formData.bgp_as_number" :min="1" :max="4294967295" style="width: 100%;" />
          </el-form-item>
        </el-col>
      </el-row>
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="BGP邻居IP(可选)">
            <el-input v-model="formData.bgp_neighbor_ip" placeholder="用于策略关联探测，如 10.0.0.1" />
          </el-form-item>
        </el-col>
      </el-row>
    </el-form>

    <h3 class="section-title">智能引导问题</h3>
    <el-alert
      v-if="!precheckResult?.smart_recommendation"
      type="info"
      :closable="false"
      style="margin-bottom: 12px;"
      title="请先完成预检，系统将自动给出引导答案；后续可手工覆盖。"
    />
    <el-form :model="formData" label-width="160px">
      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="Q1 前缀列表状态">
            <el-radio-group v-model="formData.prefix_list_state" :disabled="!precheckResult?.smart_recommendation">
              <el-radio label="existing">已有前缀列表，仅添加条目</el-radio>
              <el-radio label="new">需要新建前缀列表</el-radio>
            </el-radio-group>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="Q2 路由来源" v-if="formData.prefix_list_state === 'new'">
            <el-select v-model="formData.route_source" :disabled="!precheckResult?.smart_recommendation">
              <el-option label="静态路由引入" value="static" />
              <el-option label="直连路由引入" value="direct" />
              <el-option label="ISIS路由引入" value="isis" />
              <el-option label="OSPF路由引入" value="ospf" />
              <el-option label="本地精确宣告（network）" value="network" />
            </el-select>
          </el-form-item>
        </el-col>
      </el-row>
      <el-row :gutter="20" v-if="formData.prefix_list_state === 'new'">
        <el-col :span="12">
          <el-form-item label="Q3 BGP策略关联" v-if="formData.route_source !== 'network'">
            <el-radio-group v-model="formData.bgp_policy_status" :disabled="!precheckResult?.smart_recommendation">
              <el-radio label="linked">邻居已关联策略</el-radio>
              <el-radio label="unlinked">邻居未关联策略</el-radio>
              <el-radio label="unknown">不确定（先探测）</el-radio>
            </el-radio-group>
          </el-form-item>
        </el-col>
        <el-col :span="12" style="display:flex; align-items:center;">
          <el-button @click="applyGuidedDefaults" :disabled="!precheckResult?.smart_recommendation">按引导自动选择配置模块</el-button>
        </el-col>
      </el-row>
    </el-form>

    <!-- 案例信息（可选，用于保存到案例库） -->
    <h3 class="section-title">案例信息（可选）</h3>
    <el-form :model="formData" label-width="160px">
      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="案例名称">
            <el-input v-model="formData.case_name" placeholder="如：5G双域APN路由发布" />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="工单号">
            <el-input v-model="formData.ticket_number" placeholder="如：信息AI政企专网申请〔2025〕22号" />
          </el-form-item>
        </el-col>
      </el-row>
      <el-row>
        <el-col :span="24">
          <el-form-item label="案例描述">
            <el-input v-model="formData.case_description" type="textarea" :rows="2"
              placeholder="简要描述配置目的和业务背景" />
          </el-form-item>
        </el-col>
      </el-row>
    </el-form>

    <!-- IP前缀列表配置 -->
    <h3 class="section-title">IP前缀列表配置</h3>
    <el-form :model="formData" label-width="160px">
      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="前缀列表名称" required>
            <el-input v-model="formData.prefix_list_name" placeholder="如：HBYD-5G-V4" />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="IPv6前缀列表名称(可选)">
            <el-input v-model="formData.prefix_list_name_v6" placeholder="如：HBYD-5G-V6（未填默认沿用IPv4名称）" />
          </el-form-item>
        </el-col>
      </el-row>
      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="VPN实例名称(可选)">
            <el-input v-model="formData.vpn_instance_name" placeholder="如：VPN_5G（用于反查前缀列表）" />
          </el-form-item>
        </el-col>
      </el-row>
    </el-form>

    <el-card style="margin-bottom: 12px;">
      <template #header>前缀列表名称查询方法（未给前缀名时）</template>
      <ol class="cmd-list">
        <li><code>display current-configuration | include {{ firstPrefixIp || '<业务IP>' }}</code></li>
        <li><code>display current-configuration | include ip ip-prefix</code></li>
        <li v-if="formData.prefix_list_name_v6 || hasIpv6Entry"><code>display current-configuration | include ip ipv6-prefix</code></li>
        <li><code>display current-configuration | begin bgp</code></li>
        <li v-if="formData.vpn_instance_name"><code>display current-configuration | begin ipv4-family vpn-instance {{ formData.vpn_instance_name }}</code></li>
      </ol>
      <div class="upload-tip">也可直接上传配置文件，系统会自动给出候选前缀列表名称。</div>
    </el-card>

    <h4 style="margin: 15px 0 10px; color: #606266;">前缀条目</h4>
    <el-table :data="formData.prefix_entries" border size="small">
      <el-table-column label="索引号" width="100">
        <template #default="{ row }">
          <el-input-number v-model="row.index" :min="0" :max="65535" size="small" controls-position="right" />
        </template>
      </el-table-column>
      <el-table-column label="IP地址" min-width="160">
        <template #default="{ row }">
          <el-input v-model="row.ip" placeholder="211.137.62.235" size="small" />
        </template>
      </el-table-column>
      <el-table-column label="掩码长度" width="120">
        <template #default="{ row }">
          <el-input-number v-model="row.mask" :min="0" :max="32" size="small" controls-position="right" />
        </template>
      </el-table-column>
      <el-table-column label="描述" min-width="200">
        <template #default="{ row }">
          <el-input v-model="row.description" placeholder="如：金银湖WHUPF009BHW Loopback地址" size="small" />
        </template>
      </el-table-column>
      <el-table-column label="操作" width="80" align="center">
        <template #default="{ $index }">
          <el-button type="danger" link size="small" @click="removeEntry($index)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-button type="primary" link @click="addEntry" class="add-btn">+ 添加前缀条目</el-button>
    <div class="validation-actions" style="margin-bottom: 12px;">
      <el-button size="small" @click="applyRecommendedIndexes">按探测结果自动分配索引</el-button>
      <span class="upload-tip">索引可先留 0，预检后按现网以 10 为步长自动递增分配。</span>
    </div>

    <h3 class="section-title">配置模块选择</h3>
    <el-alert
      v-if="!precheckResult?.smart_recommendation"
      type="warning"
      :closable="false"
      style="margin-bottom: 12px;"
      title="建议先预检并生成探测结论，再设置配置模块。"
    />
    <el-form :model="formData" label-width="200px">
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="IP前缀条目">
            <el-switch v-model="formData.enable_ip_prefix" :disabled="!precheckResult?.smart_recommendation" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="路由策略(route-policy)">
            <el-switch v-model="formData.enable_route_policy" :disabled="!precheckResult?.smart_recommendation" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="路由引入(import-route)">
            <el-switch v-model="formData.enable_import_route" :disabled="!precheckResult?.smart_recommendation" />
          </el-form-item>
        </el-col>
      </el-row>
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="邻居策略绑定(peer)">
            <el-switch v-model="formData.enable_peer_route_policy" :disabled="!precheckResult?.smart_recommendation" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="Network精确发布">
            <el-switch v-model="formData.enable_network_publish" :disabled="!precheckResult?.smart_recommendation" />
          </el-form-item>
        </el-col>
      </el-row>
    </el-form>

    <el-card v-if="formData.enable_route_policy" style="margin-bottom: 12px;">
      <template #header>路由策略模块</template>
      <el-form :model="formData" label-width="180px">
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="策略名称">
              <el-input v-model="formData.route_policy_name" placeholder="如 RP_5G_EXPORT" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="Node序号">
              <el-input-number v-model="formData.route_policy_node" :min="1" :max="65535" style="width: 100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="匹配模式">
              <el-select v-model="formData.route_policy_mode">
                <el-option label="permit" value="permit" />
                <el-option label="deny" value="deny" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <el-card v-if="formData.enable_import_route" style="margin-bottom: 12px;">
      <template #header>路由引入模块（import-route）</template>
      <el-form :model="formData" label-width="180px">
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="引入协议">
              <el-select v-model="formData.import_protocol">
                <el-option label="static" value="static" />
                <el-option label="direct" value="direct" />
                <el-option label="isis" value="isis" />
                <el-option label="ospf" value="ospf" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="地址族">
              <el-select v-model="formData.import_address_family">
                <el-option label="ipv4-unicast" value="ipv4-unicast" />
                <el-option label="vpnv4" value="vpnv4" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="VPN实例(可选)">
              <el-input v-model="formData.import_vpn_instance" placeholder="如 VPN_5G" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="进程号(可选)">
              <el-input-number v-model="formData.import_process_id" :min="0" :max="65535" style="width: 100%;" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <el-card v-if="formData.enable_peer_route_policy" style="margin-bottom: 12px;">
      <template #header>BGP邻居策略绑定模块</template>
      <el-form :model="formData" label-width="180px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="邻居IP" required>
              <el-input v-model="formData.bgp_neighbor_ip" placeholder="如 10.0.0.1" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="方向">
              <el-select v-model="formData.bgp_policy_direction">
                <el-option label="export" value="export" />
                <el-option label="import" value="import" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <el-card v-if="formData.enable_network_publish" style="margin-bottom: 12px;">
      <template #header>Network精确发布模块</template>
      <el-form :model="formData" label-width="180px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="VPN实例(可选)">
              <el-input v-model="formData.network_vpn_instance" placeholder="如 VPN_5G" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <el-alert type="info" :closable="false" title="network 发布网段自动取自“前缀条目”，无需重复填写。" />
    </el-card>

    <!-- 验证选项 -->
    <h3 class="section-title">验证选项</h3>
    <el-form :model="formData" label-width="200px">
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="配置前检查路由冲突">
            <el-switch v-model="formData.check_route_conflict" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="配置后验证BGP发布">
            <el-switch v-model="formData.check_bgp_publish" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="配置后检查告警">
            <el-switch v-model="formData.check_alarm" />
          </el-form-item>
        </el-col>
      </el-row>
      <el-row>
        <el-col :span="8">
          <el-form-item label="生成回退脚本">
            <el-switch v-model="formData.generate_rollback" />
          </el-form-item>
        </el-col>
      </el-row>
    </el-form>

    <h3 class="section-title">校验中心（建议流程：预检 -> 创建工单 -> 生成脚本）</h3>
    <el-alert
      v-if="ticket"
      :title="`工单 #${ticket.id} | 当前状态: ${ticket.state}`"
      type="info"
      :closable="false"
      style="margin-bottom: 12px;"
    />
    <div class="validation-actions" style="margin-bottom: 16px;">
      <el-button @click="createTicket" :loading="ticketCreating">创建工单（预检后）</el-button>
      <el-button @click="refreshTicket" :disabled="!ticketId" :loading="ticketRefreshing">刷新工单状态</el-button>
      <el-button @click="markExecuted" :disabled="!canMarkExecuted" :loading="ticketTransitioning">标记已执行</el-button>
      <el-button @click="markRolledBack" :disabled="!canMarkRolledBack" :loading="ticketTransitioning">标记已回滚</el-button>
    </div>

    <el-tabs type="border-card">
      <el-tab-pane label="事前校验">
        <div class="validation-actions">
          <el-button @click="loadPrecheckCommands">生成预检命令清单</el-button>
          <el-button type="primary" @click="runPrecheck" :loading="prechecking">执行预检评估</el-button>
        </div>

        <el-alert
          v-if="precheckResult"
          :title="`预检结果: ${precheckResult.overall_status} | 决策: ${precheckResult.decision}`"
          :type="precheckResult.overall_status === 'PASS' ? 'success' : 'warning'"
          :closable="false"
          style="margin-bottom: 12px;"
        />

        <el-card v-if="precheckResult?.smart_recommendation" style="margin-bottom: 12px;">
          <template #header>
            探测结论（自动建议）
          </template>
          <p>推断前缀列表：{{ precheckResult.smart_recommendation.inferred_prefix_list_name || '未唯一识别' }}</p>
          <p v-if="precheckResult.smart_recommendation.prefix_list_candidates?.length">
            候选前缀列表：{{ precheckResult.smart_recommendation.prefix_list_candidates.join(', ') }}
          </p>
          <p>前缀列表状态：{{ precheckResult.smart_recommendation.prefix_list_state }}</p>
          <p>路由来源：{{ precheckResult.smart_recommendation.route_source }}</p>
          <p>BGP策略关联：{{ precheckResult.smart_recommendation.bgp_policy_status }}</p>
          <p>现网索引：{{ (precheckResult.smart_recommendation.existing_indices || []).join(', ') || '无' }}</p>
          <p>建议新索引起点：{{ precheckResult.smart_recommendation.suggested_next_index }}</p>
          <p>建议：{{ precheckResult.smart_recommendation.summary }}</p>
          <el-button size="small" type="primary" @click="applyRecommendation(precheckResult.smart_recommendation)">
            一键应用建议到模块开关
          </el-button>
          <el-button size="small" @click="applyRecommendedIndexes" style="margin-left: 8px;">
            一键分配前缀索引
          </el-button>
        </el-card>

        <el-form label-width="180px">
          <el-form-item label="预检命令清单">
            <div class="cmd-box">
              <div v-if="precheckCommands.length === 0" class="cmd-empty">点击“生成预检命令清单”后显示</div>
              <ol v-else class="cmd-list">
                <li v-for="cmd in precheckCommands" :key="cmd"><code>{{ cmd }}</code></li>
              </ol>
            </div>
          </el-form-item>
          <el-form-item label="命令回传文本(选填)">
            <div class="upload-bar">
              <el-button size="small" @click="triggerPreEvidenceFile">导入命令回传文件</el-button>
              <span class="upload-tip">支持 .txt/.log/.md</span>
              <input
                ref="preEvidenceFileInput"
                type="file"
                accept=".txt,.log,.md,text/plain"
                class="hidden-file-input"
                @change="onPreEvidenceFileChange"
              />
            </div>
            <el-input v-model="precheckInput.evidence_text" type="textarea" :rows="8"
              placeholder="粘贴设备执行结果，格式: === CMD: ... === ... === END ===" />
          </el-form-item>
          <el-form-item label="配置/日志文本(可选)">
            <div class="upload-bar">
              <el-button size="small" @click="triggerPreConfigFile">导入配置/日志文件</el-button>
              <span class="upload-tip">支持 .txt/.log/.cfg/.md</span>
              <input
                ref="preConfigFileInput"
                type="file"
                accept=".txt,.log,.cfg,.md,text/plain"
                class="hidden-file-input"
                @change="onPreConfigFileChange"
              />
            </div>
            <el-input v-model="precheckInput.config_log_text" type="textarea" :rows="6"
              placeholder="例如 display current-configuration 导出文本" />
          </el-form-item>
          <el-form-item label="采集时间覆盖(可选)">
            <el-input v-model="precheckInput.collect_time" placeholder="2026-02-12 21:30:00 +08:00" />
          </el-form-item>
          <el-form-item label="策略名称(逗号分隔)">
            <el-input v-model="precheckInput.policy_names" placeholder="RP_5G_EXPORT,RP_5G_IMPORT" />
          </el-form-item>
          <el-form-item label="RD列表(逗号分隔)">
            <el-input v-model="precheckInput.rd_values" placeholder="65000:100,65000:200" />
          </el-form-item>
          <el-form-item label="RT列表(逗号分隔)">
            <el-input v-model="precheckInput.rt_values" placeholder="65000:100,65000:200" />
          </el-form-item>
          <el-form-item label="接口占用检查(逗号分隔)">
            <el-input v-model="precheckInput.interface_names" placeholder="GE3/0/0.100,GE3/0/0.200" />
          </el-form-item>
        </el-form>

        <el-table v-if="precheckResult?.items?.length" :data="precheckResult.items" border size="small">
          <el-table-column prop="check_id" label="检查项" min-width="180" />
          <el-table-column prop="status" label="状态" width="100" />
          <el-table-column prop="reason" label="原因" min-width="300" />
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="事后校验">
        <div class="validation-actions">
          <el-button @click="loadPostcheckCommands">生成后检命令清单</el-button>
          <el-button type="primary" @click="runPostcheck" :loading="postchecking">执行后检评估</el-button>
        </div>

        <el-alert
          v-if="postcheckResult"
          :title="`后检结果: ${postcheckResult.overall_status} | 决策: ${postcheckResult.decision}`"
          :type="postcheckResult.overall_status === 'PASS' ? 'success' : 'warning'"
          :closable="false"
          style="margin-bottom: 12px;"
        />

        <div class="cmd-box">
          <div v-if="postcheckCommands.length === 0" class="cmd-empty">点击“生成后检命令清单”后显示</div>
          <ol v-else class="cmd-list">
            <li v-for="cmd in postcheckCommands" :key="cmd"><code>{{ cmd }}</code></li>
          </ol>
        </div>

        <el-form label-width="180px" style="margin-top: 12px;">
          <el-form-item label="后检命令回传文本(选填)">
            <div class="upload-bar">
              <el-button size="small" @click="triggerPostEvidenceFile">导入后检回传文件</el-button>
              <span class="upload-tip">支持 .txt/.log/.md</span>
              <input
                ref="postEvidenceFileInput"
                type="file"
                accept=".txt,.log,.md,text/plain"
                class="hidden-file-input"
                @change="onPostEvidenceFileChange"
              />
            </div>
            <el-input v-model="postcheckInput.evidence_text" type="textarea" :rows="8"
              placeholder="粘贴发布后设备查询结果，格式: === CMD: ... === ... === END ===" />
          </el-form-item>
          <el-form-item label="发布后配置/日志文本(可选)">
            <div class="upload-bar">
              <el-button size="small" @click="triggerPostConfigFile">导入发布后配置文件</el-button>
              <span class="upload-tip">支持 .txt/.log/.cfg/.md</span>
              <input
                ref="postConfigFileInput"
                type="file"
                accept=".txt,.log,.cfg,.md,text/plain"
                class="hidden-file-input"
                @change="onPostConfigFileChange"
              />
            </div>
            <el-input v-model="postcheckInput.config_log_text" type="textarea" :rows="6"
              placeholder="例如发布后 display current-configuration 导出文本" />
          </el-form-item>
          <el-form-item label="采集时间覆盖(可选)">
            <el-input v-model="postcheckInput.collect_time" placeholder="2026-02-12 22:30:00 +08:00" />
          </el-form-item>
        </el-form>

        <el-table v-if="postcheckResult?.items?.length" :data="postcheckResult.items" border size="small" style="margin-top: 12px;">
          <el-table-column prop="check_id" label="检查项" min-width="180" />
          <el-table-column prop="status" label="状态" width="100" />
          <el-table-column prop="reason" label="原因" min-width="300" />
        </el-table>
      </el-tab-pane>
    </el-tabs>

    <h3 class="section-title">双机任务包（主备）</h3>
    <el-form label-width="180px">
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="主设备">
            <el-input :model-value="formData.device_name" disabled />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="备设备名称" required>
            <el-input v-model="pairBundleInput.secondary_device_name" placeholder="如 CORE-B" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="备设备型号">
            <el-select v-model="pairBundleInput.secondary_device_model">
              <el-option label="NE40E-X3" value="NE40E-X3" />
              <el-option label="NE40E-X8" value="NE40E-X8" />
              <el-option label="NE40E-X16" value="NE40E-X16" />
              <el-option label="NE5000E" value="NE5000E" />
              <el-option label="NE8000-X8" value="NE8000-X8" />
            </el-select>
          </el-form-item>
        </el-col>
      </el-row>
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="执行顺序">
            <el-select v-model="pairBundleInput.execution_order">
              <el-option label="先备后主" value="secondary_first" />
              <el-option label="先主后备" value="primary_first" />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="失败即停止">
            <el-switch v-model="pairBundleInput.stop_on_failure" />
          </el-form-item>
        </el-col>
        <el-col :span="8" style="display:flex; align-items:center;">
          <el-button type="primary" @click="buildPairBundle" :loading="pairBundleLoading">
            生成双机任务包
          </el-button>
        </el-col>
      </el-row>
    </el-form>

    <el-card v-if="pairBundleResult" style="margin-bottom: 16px;">
      <template #header>
        <div class="bundle-header">
          <span>双机任务包 #{{ pairBundleResult.bundle_id }}（{{ pairBundleResult.execution_order === 'secondary_first' ? '先备后主' : '先主后备' }}）</span>
          <el-button size="small" type="primary" @click="downloadPairBundleFiles">下载任务包文件</el-button>
        </div>
      </template>
      <el-table :data="pairBundleResult.runbook" border size="small">
        <el-table-column prop="step" label="步骤" width="80" />
        <el-table-column prop="device_name" label="设备" min-width="160" />
        <el-table-column prop="role" label="角色" width="100" />
        <el-table-column prop="action" label="动作" min-width="180" />
        <el-table-column prop="gate" label="门禁" width="140" />
      </el-table>
      <div style="margin-top: 12px;">
        <el-collapse>
          <el-collapse-item
            v-for="item in pairBundleResult.devices"
            :key="item.device_name"
            :title="`${item.device_name} (${item.role}) 脚本与命令摘要`"
          >
            <p><strong>预检命令数:</strong> {{ item.precheck_commands?.length || 0 }}</p>
            <p><strong>后检命令数:</strong> {{ item.postcheck_commands?.length || 0 }}</p>
            <el-input
              type="textarea"
              :rows="8"
              :model-value="item.change_script"
              readonly
            />
          </el-collapse-item>
        </el-collapse>
      </div>
    </el-card>

    <el-card v-if="pairBundleResult || pairTicket" style="margin-bottom: 16px;">
      <template #header>
        <div class="bundle-header">
          <span>双机工单执行台{{ pairTicketId ? ` #${pairTicketId}` : '' }}</span>
          <div class="pair-ticket-actions">
            <el-button size="small" type="primary" @click="createPairTicket" :loading="pairTicketCreating">创建双机工单</el-button>
            <el-button size="small" @click="refreshPairTicket" :disabled="!pairTicketId" :loading="pairTicketRefreshing">刷新进度</el-button>
          </div>
        </div>
      </template>

      <el-alert
        v-if="pairTicket"
        :title="`工单状态: ${formatState(pairTicket.state)} | 下一步: ${pairProgress?.next_step || '无'}`"
        :type="pairProgress?.blocked ? 'error' : (pairProgress?.all_pass ? 'success' : 'info')"
        :closable="false"
        style="margin-bottom: 12px;"
      />

      <el-table v-if="pairProgress?.steps?.length" :data="pairProgress.steps" border size="small">
        <el-table-column prop="step" label="步骤" width="80" />
        <el-table-column prop="device_name" label="设备" min-width="140" />
        <el-table-column prop="role" label="角色" width="100" />
        <el-table-column label="动作" min-width="150">
          <template #default="{ row }">
            {{ formatPairAction(row.action) }}
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            {{ formatPairStepStatus(row.status) }}
          </template>
        </el-table-column>
        <el-table-column prop="notes" label="备注" min-width="220" />
      </el-table>

      <el-form v-if="pairTicket" label-width="150px" style="margin-top: 12px;">
        <el-form-item label="步骤备注/失败原因">
          <el-input
            v-model="pairStepNotes"
            type="textarea"
            :rows="3"
            placeholder="PASS 可选填，FAIL 建议说明失败原因/回滚动作"
          />
        </el-form-item>
        <el-form-item label="回填下一步">
          <el-button type="success" @click="submitPairStep('PASS')" :disabled="!canSubmitPairPass" :loading="pairStepSubmitting">PASS</el-button>
          <el-button type="danger" @click="submitPairStep('FAIL')" :disabled="!canSubmitPairFail" :loading="pairStepSubmitting">FAIL</el-button>
          <el-button type="warning" @click="retryFailedPairStep" :disabled="!canRetryPairStep" :loading="pairStepSubmitting">解锁重试失败步骤</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <h3 class="section-title">工单列表（审计）</h3>
    <div class="validation-actions">
      <el-select v-model="ticketFilterScene" placeholder="工单类型" style="width: 180px;" @change="loadTicketList">
        <el-option label="单机路由发布" value="route_publish" />
        <el-option label="双机任务包" value="pair_route_publish" />
        <el-option label="全部类型" value="" />
      </el-select>
      <el-select v-model="ticketFilterState" placeholder="全部状态" style="width: 180px;" @change="loadTicketList">
        <el-option label="全部状态" value="" />
        <el-option label="草稿" value="draft" />
        <el-option label="预检通过" value="precheck_pass" />
        <el-option label="已生成脚本" value="generated" />
        <el-option label="已执行" value="executed" />
        <el-option label="后检通过" value="postcheck_pass" />
        <el-option label="需回滚" value="rollback_required" />
        <el-option label="已回滚" value="rolled_back" />
      </el-select>
      <el-button @click="loadTicketList" :loading="ticketListLoading">刷新工单列表</el-button>
    </div>
    <el-table :data="ticketList" border size="small" v-loading="ticketListLoading">
      <el-table-column prop="id" label="工单ID" width="90" />
      <el-table-column label="类型" width="130">
        <template #default="{ row }">
          {{ formatScene(row.scene) }}
        </template>
      </el-table-column>
      <el-table-column label="状态" width="150">
        <template #default="{ row }">
          {{ formatState(row.state) }}
        </template>
      </el-table-column>
      <el-table-column label="设备名" min-width="180">
        <template #default="{ row }">
          {{ row.scene === 'pair_route_publish'
            ? (row.payload?.pair_bundle_plan?.devices || []).map(item => item.device_name).join(' / ')
            : (row.payload?.device_name || '-') }}
        </template>
      </el-table-column>
      <el-table-column prop="updated_at" label="更新时间" min-width="220" />
      <el-table-column label="操作" min-width="260">
        <template #default="{ row }">
          <template v-if="row.scene === 'pair_route_publish'">
            <el-button link type="primary" @click="openPairTicketFromList(row.id)">查看双机进度</el-button>
          </template>
          <template v-else>
            <el-button link type="primary" @click="viewEvidence(row.id)">查看证据</el-button>
            <el-button link type="success" @click="downloadEvidence(row.id, 'precheck')">下载前检</el-button>
            <el-button link type="warning" @click="downloadEvidence(row.id, 'postcheck')">下载后检</el-button>
          </template>
        </template>
      </el-table-column>
    </el-table>

    <el-card v-if="selectedEvidence" style="margin-top: 12px;">
      <template #header>
        工单 #{{ selectedEvidence.id }} 证据摘要
      </template>
      <div class="evidence-summary">
        <p><strong>状态:</strong> {{ selectedEvidence.state }}</p>
        <p><strong>前检证据:</strong> {{ selectedEvidence.precheck_evidence ? '有' : '无' }}</p>
        <p><strong>后检证据:</strong> {{ selectedEvidence.postcheck_evidence ? '有' : '无' }}</p>
        <p><strong>更新时间:</strong> {{ selectedEvidence.updated_at }}</p>
      </div>
    </el-card>

    <!-- 生成按钮 -->
    <div class="action-bar">
      <el-button size="large" @click="emit('back')">
        返回主向导
      </el-button>
      <el-button type="primary" size="large" @click="handleGenerate" :loading="generating">
        生成路由发布配置脚本
      </el-button>
      <el-button size="large" @click="loadFromCase" v-if="false">
        从案例库加载
      </el-button>
      <el-button size="large" @click="saveToCase" v-if="false">
        保存到案例库
      </el-button>
    </div>

    <!-- 配置预览 -->
    <div v-if="result" style="margin-top: 30px;">
      <h3 class="section-title">生成结果</h3>
      <div class="toolbar">
        <div class="toolbar-right">
          <el-button type="primary" size="small" @click="copyConfig">复制到剪贴板</el-button>
          <el-button type="success" size="small" @click="downloadConfig">下载配置文件</el-button>
        </div>
      </div>
      <div class="config-preview">
        <pre><code>{{ result.full_config }}</code></pre>
      </div>
      <div class="config-stats">
        <el-tag type="info">总行数: {{ lineCount }}</el-tag>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import {
  completePairBundleStep,
  createChangeTicket,
  createPairBundleTicket,
  evaluatePostcheck,
  evaluatePrecheck,
  generateConfig,
  getChangeTicket,
  getChangeTicketEvidence,
  getPairBundleTicket,
  getPostcheckCommands,
  getPrecheckCommands,
  listChangeTickets,
  planPairBundle,
  retryPairBundleStep,
  transitionChangeTicket,
} from '../api/index.js'

const emit = defineEmits(['back'])

const generating = ref(false)
const prechecking = ref(false)
const postchecking = ref(false)
const result = ref(null)
const precheckResult = ref(null)
const postcheckResult = ref(null)
const precheckCommands = ref([])
const postcheckCommands = ref([])
const preEvidenceFileInput = ref(null)
const preConfigFileInput = ref(null)
const postEvidenceFileInput = ref(null)
const postConfigFileInput = ref(null)
const ticket = ref(null)
const ticketId = ref(null)
const ticketCreating = ref(false)
const ticketRefreshing = ref(false)
const ticketTransitioning = ref(false)
const ticketList = ref([])
const ticketListLoading = ref(false)
const ticketFilterScene = ref('route_publish')
const ticketFilterState = ref('')
const selectedEvidence = ref(null)
const pairBundleLoading = ref(false)
const pairBundleResult = ref(null)
const pairTicket = ref(null)
const pairTicketId = ref(null)
const pairTicketCreating = ref(false)
const pairTicketRefreshing = ref(false)
const pairStepSubmitting = ref(false)
const pairStepNotes = ref('')

const formData = reactive({
  // 基本信息
  device_name: '',
  device_model: 'NE40E-X8',
  scenario_type: 'ip_prefix_add',
  bgp_as_number: 65000,
  // 智能引导
  prefix_list_state: 'existing',
  route_source: 'static',
  bgp_policy_status: 'unknown',
  // 案例信息
  case_name: '',
  case_description: '',
  ticket_number: '',
  // IP前缀列表
  prefix_list_name: '',
  prefix_list_name_v6: '',
  vpn_instance_name: '',
  prefix_entries: [
    { index: 0, ip: '', mask: 32, description: '' }
  ],
  // 验证选项
  check_route_conflict: true,
  check_bgp_publish: true,
  check_alarm: true,
  generate_rollback: true,
  // 模块开关
  enable_ip_prefix: true,
  enable_route_policy: false,
  enable_import_route: false,
  enable_peer_route_policy: false,
  enable_network_publish: false,
  // 模块参数
  route_policy_name: '',
  route_policy_node: 10,
  route_policy_mode: 'permit',
  import_protocol: 'static',
  import_process_id: 0,
  import_vpn_instance: '',
  import_address_family: 'ipv4-unicast',
  bgp_neighbor_ip: '',
  bgp_policy_direction: 'export',
  network_vpn_instance: '',
})

const precheckInput = reactive({
  evidence_text: '',
  config_log_text: '',
  collect_time: '',
  policy_names: '',
  rd_values: '',
  rt_values: '',
  interface_names: '',
})

const postcheckInput = reactive({
  evidence_text: '',
  config_log_text: '',
  collect_time: '',
})

const pairBundleInput = reactive({
  secondary_device_name: '',
  secondary_device_model: 'NE40E-X8',
  execution_order: 'secondary_first',
  stop_on_failure: true,
})

const lineCount = computed(() => {
  if (!result.value) return 0
  return result.value.full_config.split('\n').length
})
const firstPrefixIp = computed(() => formData.prefix_entries?.[0]?.ip || '')
const hasIpv6Entry = computed(() =>
  (formData.prefix_entries || []).some((entry) => String(entry.ip || '').includes(':'))
)

const canMarkExecuted = computed(() => ticket.value?.state === 'generated')
const canMarkRolledBack = computed(() => ticket.value?.state === 'rollback_required')
const pairProgress = computed(() => pairTicket.value?.pair_progress || null)
const canSubmitPairPass = computed(() => Boolean(pairTicketId.value && pairProgress.value?.next_step && !pairProgress.value?.blocked))
const canSubmitPairFail = computed(() => Boolean(pairTicketId.value && pairProgress.value?.next_step && !pairProgress.value?.blocked))
const failedPairStepNo = computed(() => {
  const steps = pairProgress.value?.steps || []
  const failed = steps.find((item) => item.status === 'FAIL')
  return failed ? failed.step : null
})
const canRetryPairStep = computed(() => Boolean(pairTicketId.value && pairProgress.value?.blocked && failedPairStepNo.value))

const stateLabelMap = {
  draft: '草稿',
  precheck_pass: '预检通过',
  generated: '已生成脚本',
  executed: '已执行',
  postcheck_pass: '后检通过',
  rollback_required: '需回滚',
  rolled_back: '已回滚',
}

const pairActionLabelMap = {
  run_precheck: '执行预检',
  apply_change_script: '执行变更脚本',
  run_postcheck: '执行后检',
}

const pairStepStatusLabelMap = {
  PENDING: '待执行',
  PASS: '通过',
  FAIL: '失败',
}

function formatState(state) {
  return stateLabelMap[state] || state || '-'
}

function formatScene(scene) {
  if (scene === 'route_publish') return '单机路由发布'
  if (scene === 'pair_route_publish') return '双机任务包'
  return scene || '-'
}

function formatPairAction(action) {
  return pairActionLabelMap[action] || action || '-'
}

function formatPairStepStatus(status) {
  return pairStepStatusLabelMap[status] || status || '-'
}

function addEntry() {
  formData.prefix_entries.push({
    index: 0,
    ip: '',
    mask: 32,
    description: ''
  })
}

function removeEntry(idx) {
  formData.prefix_entries.splice(idx, 1)
}

function splitCsv(value) {
  return (value || '').split(',').map(s => s.trim()).filter(Boolean)
}

function triggerPreEvidenceFile() {
  preEvidenceFileInput.value?.click()
}

function triggerPreConfigFile() {
  preConfigFileInput.value?.click()
}

function triggerPostEvidenceFile() {
  postEvidenceFileInput.value?.click()
}

function triggerPostConfigFile() {
  postConfigFileInput.value?.click()
}

function readFileAsText(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result || ''))
    reader.onerror = () => reject(new Error('文件读取失败'))
    reader.readAsText(file, 'utf-8')
  })
}

async function onPreEvidenceFileChange(event) {
  const file = event.target.files?.[0]
  if (!file) return
  try {
    precheckInput.evidence_text = await readFileAsText(file)
    ElMessage.success(`已导入命令回传文件: ${file.name}`)
  } catch (err) {
    ElMessage.error('导入命令回传文件失败')
  } finally {
    event.target.value = ''
  }
}

async function onPreConfigFileChange(event) {
  const file = event.target.files?.[0]
  if (!file) return
  try {
    precheckInput.config_log_text = await readFileAsText(file)
    ElMessage.success(`已导入配置/日志文件: ${file.name}`)
  } catch (err) {
    ElMessage.error('导入配置/日志文件失败')
  } finally {
    event.target.value = ''
  }
}

async function onPostEvidenceFileChange(event) {
  const file = event.target.files?.[0]
  if (!file) return
  try {
    postcheckInput.evidence_text = await readFileAsText(file)
    ElMessage.success(`已导入后检回传文件: ${file.name}`)
  } catch (err) {
    ElMessage.error('导入后检回传文件失败')
  } finally {
    event.target.value = ''
  }
}

async function onPostConfigFileChange(event) {
  const file = event.target.files?.[0]
  if (!file) return
  try {
    postcheckInput.config_log_text = await readFileAsText(file)
    ElMessage.success(`已导入发布后配置文件: ${file.name}`)
  } catch (err) {
    ElMessage.error('导入发布后配置文件失败')
  } finally {
    event.target.value = ''
  }
}

function routeSourceToScenarioType(routeSource) {
  if (routeSource === 'network') return 'bgp_publish'
  if (routeSource === 'static' || routeSource === 'direct' || routeSource === 'isis' || routeSource === 'ospf') {
    return 'route_import'
  }
  return 'ip_prefix_add'
}

function suggestRoutePolicyName(prefixName) {
  if (!prefixName) return ''
  return `RP_${prefixName}`
}

function applyRecommendedIndexes(silent = false) {
  const rec = precheckResult.value?.smart_recommendation || {}
  const step = Number(rec.index_step) > 0 ? Number(rec.index_step) : 10
  let cursor = Number(rec.suggested_next_index) > 0 ? Number(rec.suggested_next_index) : 1100
  const isValidIndex = (idx) => Number.isInteger(idx) && idx > 0 && idx % step === 0
  const used = new Set(
    formData.prefix_entries
      .map((entry) => Number(entry.index))
      .filter((index) => isValidIndex(index))
  )

  for (const entry of formData.prefix_entries) {
    const idx = Number(entry.index)
    if (isValidIndex(idx)) continue
    while (used.has(cursor)) {
      cursor += step
    }
    entry.index = cursor
    used.add(cursor)
    cursor += step
  }
  if (!silent) {
    ElMessage.success('已按探测结果自动分配索引')
  }
}

function ensurePrefixIndexes() {
  const hasInvalid = formData.prefix_entries.some((entry) => {
    const idx = Number(entry.index)
    return !Number.isInteger(idx) || idx <= 0 || idx % 10 !== 0
  })
  if (!hasInvalid) return true
  if (precheckResult.value?.smart_recommendation) {
    applyRecommendedIndexes()
    const stillInvalid = formData.prefix_entries.some((entry) => {
      const idx = Number(entry.index)
      return !Number.isInteger(idx) || idx <= 0 || idx % 10 !== 0
    })
    if (!stillInvalid) return true
  }
  ElMessage.warning('前缀索引号必须为10的倍数，请先预检后自动分配或手工按10步长填写')
  return false
}

function applyGuidedDefaults() {
  formData.enable_ip_prefix = true
  if (formData.prefix_list_state === 'existing') {
    formData.enable_route_policy = false
    formData.enable_import_route = false
    formData.enable_peer_route_policy = false
    formData.enable_network_publish = false
    formData.scenario_type = 'ip_prefix_add'
    return
  }

  formData.enable_route_policy = true
  if (formData.route_source === 'network') {
    formData.enable_import_route = false
    formData.enable_network_publish = true
    formData.enable_peer_route_policy = false
  } else {
    formData.enable_import_route = true
    formData.enable_network_publish = false
    formData.enable_peer_route_policy = formData.bgp_policy_status === 'unlinked'
    formData.import_protocol = formData.route_source
  }
  formData.scenario_type = routeSourceToScenarioType(formData.route_source)
  if (!formData.route_policy_name && formData.prefix_list_name) {
    formData.route_policy_name = suggestRoutePolicyName(formData.prefix_list_name)
  }
}

function applyRecommendation(rec) {
  if (!rec) return
  if (!formData.prefix_list_name && rec.inferred_prefix_list_name) {
    formData.prefix_list_name = rec.inferred_prefix_list_name
  }
  if (rec.prefix_list_state && rec.prefix_list_state !== 'unknown') {
    formData.prefix_list_state = rec.prefix_list_state
  }
  if (rec.route_source && rec.route_source !== 'unknown') {
    formData.route_source = rec.route_source
  }
  if (rec.bgp_policy_status && rec.bgp_policy_status !== 'unknown') {
    formData.bgp_policy_status = rec.bgp_policy_status
  }
  const modules = rec.recommended_modules || {}
  formData.enable_ip_prefix = modules.enable_ip_prefix !== false
  formData.enable_route_policy = Boolean(modules.enable_route_policy)
  formData.enable_import_route = Boolean(modules.enable_import_route)
  formData.enable_peer_route_policy = Boolean(modules.enable_peer_route_policy)
  formData.enable_network_publish = Boolean(modules.enable_network_publish)
  formData.scenario_type = routeSourceToScenarioType(formData.route_source)
  applyRecommendedIndexes(true)
  ElMessage.success('已应用智能建议，请确认后生成脚本')
}

watch(
  () => formData.prefix_list_name,
  (value) => {
    if (value && !formData.route_policy_name) {
      formData.route_policy_name = suggestRoutePolicyName(value)
    }
  }
)

watch(
  () => [formData.prefix_list_state, formData.route_source, formData.bgp_policy_status],
  () => {
    if (formData.prefix_list_state === 'new' && !formData.route_policy_name && formData.prefix_list_name) {
      formData.route_policy_name = suggestRoutePolicyName(formData.prefix_list_name)
    }
  }
)

function buildScenarioPayload() {
  const scenarioType = formData.prefix_list_state === 'existing'
    ? 'ip_prefix_add'
    : routeSourceToScenarioType(formData.route_source)
  return {
    scenario_type: scenarioType,
    device_name: formData.device_name,
    device_model: formData.device_model,
    prefix_list_state: formData.prefix_list_state,
    route_source: formData.route_source,
    bgp_policy_status: formData.bgp_policy_status,
    prefix_list_name: formData.prefix_list_name,
    prefix_list_name_v6: formData.prefix_list_name_v6,
    vpn_instance_name: formData.vpn_instance_name,
    prefix_entries: formData.prefix_entries,
    enable_ip_prefix: formData.enable_ip_prefix,
    enable_route_policy: formData.enable_route_policy,
    enable_import_route: formData.enable_import_route,
    enable_peer_route_policy: formData.enable_peer_route_policy,
    enable_network_publish: formData.enable_network_publish,
    route_policy_name: formData.route_policy_name,
    route_policy_node: formData.route_policy_node,
    route_policy_mode: formData.route_policy_mode,
    import_protocol: formData.import_protocol,
    import_process_id: formData.import_process_id,
    import_vpn_instance: formData.import_vpn_instance,
    import_address_family: formData.import_address_family,
    bgp_neighbor_ip: formData.bgp_neighbor_ip,
    bgp_policy_direction: formData.bgp_policy_direction,
    network_vpn_instance: formData.network_vpn_instance,
    bgp_as_number: formData.bgp_as_number,
    check_route_conflict: formData.check_route_conflict,
    check_bgp_publish: formData.check_bgp_publish,
    check_alarm: formData.check_alarm,
    generate_rollback: formData.generate_rollback,
    case_name: formData.case_name,
    case_description: formData.case_description,
    ticket_number: formData.ticket_number,
  }
}

function buildScenarioPayloadForDevice(deviceName, deviceModel) {
  const payload = buildScenarioPayload()
  payload.device_name = deviceName
  payload.device_model = deviceModel
  return payload
}

function sanitizeFilename(name) {
  return String(name || 'bundle').replace(/[\\/:*?"<>|]/g, '_')
}

function downloadTextFile(filename, content) {
  const blob = new Blob([content], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

function buildConfigRequestForDevice(deviceName, deviceModel) {
  return {
    scene: 'route_publish',
    basic: {
      hostname: deviceName,
      device_model: deviceModel,
      management_ip: '127.0.0.1',
      management_gateway: '127.0.0.1',
      ntp_server1: '127.0.0.1',
      local_user: 'admin',
      local_password: '',
    },
    loopbacks: [{ loopback_id: 0, ip_address: '127.0.0.1', mask: '255.255.255.255', isis_enable: false }],
    route_publish_scenario: buildScenarioPayloadForDevice(deviceName, deviceModel),
  }
}

function buildPairBundlePayload() {
  return {
    bundle_name: `${formData.device_name}-${pairBundleInput.secondary_device_name}-bundle`,
    scene: 'route_publish',
    execution_order: pairBundleInput.execution_order,
    stop_on_failure: pairBundleInput.stop_on_failure,
    devices: [
      {
        device_name: formData.device_name,
        role: 'primary',
        config_request: buildConfigRequestForDevice(formData.device_name, formData.device_model),
        route_publish_scenario: buildScenarioPayloadForDevice(formData.device_name, formData.device_model),
      },
      {
        device_name: pairBundleInput.secondary_device_name,
        role: 'secondary',
        config_request: buildConfigRequestForDevice(
          pairBundleInput.secondary_device_name,
          pairBundleInput.secondary_device_model
        ),
        route_publish_scenario: buildScenarioPayloadForDevice(
          pairBundleInput.secondary_device_name,
          pairBundleInput.secondary_device_model
        ),
      },
    ],
  }
}

function buildValidationPayload(phase) {
  const input = phase === 'precheck' ? precheckInput : postcheckInput
  return {
    route_publish_scenario: buildScenarioPayload(),
    evidence_text: input.evidence_text,
    config_log_text: input.config_log_text,
    collect_time: input.collect_time,
    static_check_hints: {
      policy_names: splitCsv(precheckInput.policy_names),
      rd_values: splitCsv(precheckInput.rd_values),
      rt_values: splitCsv(precheckInput.rt_values),
      interface_names: splitCsv(precheckInput.interface_names),
    },
  }
}

function buildEvidenceArchive(phase) {
  const input = phase === 'precheck' ? precheckInput : postcheckInput
  return {
    phase,
    required_commands: phase === 'precheck' ? precheckCommands.value : postcheckCommands.value,
    evidence_text: input.evidence_text,
    config_log_text: input.config_log_text,
    collect_time: input.collect_time,
    static_check_hints: phase === 'precheck' ? {
      policy_names: splitCsv(precheckInput.policy_names),
      rd_values: splitCsv(precheckInput.rd_values),
      rt_values: splitCsv(precheckInput.rt_values),
      interface_names: splitCsv(precheckInput.interface_names),
    } : null,
  }
}

async function createTicket() {
  if (!formData.device_name || (!formData.prefix_list_name && !formData.prefix_list_name_v6) || formData.prefix_entries.length === 0) {
    ElMessage.warning('请先完善设备名、前缀列表和前缀条目后再创建工单')
    return
  }
  if (!ensurePrefixIndexes()) return
  ticketCreating.value = true
  try {
    const res = await createChangeTicket({
      scene: 'route_publish',
      payload: buildScenarioPayload(),
    })
    ticket.value = res.data
    ticketId.value = res.data.id
    ElMessage.success(`工单创建成功: #${res.data.id}`)

    if (precheckResult.value?.overall_status === 'PASS' && precheckInput.evidence_text.trim()) {
      const moved = await transitionTicket('pass_precheck', {
        precheck_result: precheckResult.value,
        precheck_evidence: buildEvidenceArchive('precheck'),
      })
      if (moved) ElMessage.success('已继承预检结果，工单状态进入 precheck_pass')
    }
  } catch (err) {
    ElMessage.error('创建工单失败: ' + (err.message || '未知错误'))
  } finally {
    ticketCreating.value = false
  }
}

async function refreshTicket() {
  if (!ticketId.value) return
  ticketRefreshing.value = true
  try {
    const res = await getChangeTicket(ticketId.value)
    ticket.value = res.data
  } catch (err) {
    ElMessage.error('获取工单失败: ' + (err.message || '未知错误'))
  } finally {
    ticketRefreshing.value = false
  }
}

async function loadTicketList() {
  ticketListLoading.value = true
  try {
    const res = await listChangeTickets({
      scene: ticketFilterScene.value,
      state: ticketFilterState.value,
      limit: 50,
    })
    ticketList.value = res.data.items || []
  } catch (err) {
    ElMessage.error('获取工单列表失败: ' + (err.message || '未知错误'))
  } finally {
    ticketListLoading.value = false
  }
}

async function openPairTicketFromList(ticketIdValue) {
  pairTicketRefreshing.value = true
  try {
    const res = await getPairBundleTicket(ticketIdValue)
    pairTicket.value = res.data
    pairTicketId.value = res.data.id
    ElMessage.success(`已加载双机工单 #${res.data.id}`)
  } catch (err) {
    ElMessage.error('加载双机工单失败: ' + (err.response?.data?.detail || err.message || '未知错误'))
  } finally {
    pairTicketRefreshing.value = false
  }
}

async function transitionTicket(action, meta = {}) {
  if (!ticketId.value) {
    ElMessage.warning('请先创建工单')
    return null
  }
  ticketTransitioning.value = true
  try {
    const res = await transitionChangeTicket(ticketId.value, { action, meta })
    ticket.value = res.data
    return res.data
  } catch (err) {
    const detail = err.response?.data?.detail
    ElMessage.error('工单状态流转失败: ' + (detail || err.message || '未知错误'))
    return null
  } finally {
    ticketTransitioning.value = false
  }
}

async function loadPrecheckCommands() {
  try {
    const res = await getPrecheckCommands(buildScenarioPayload())
    precheckCommands.value = res.data.required_commands || []
  } catch (err) {
    ElMessage.error('获取预检命令失败: ' + (err.message || '未知错误'))
  }
}

async function loadPostcheckCommands() {
  try {
    const res = await getPostcheckCommands(buildScenarioPayload())
    postcheckCommands.value = res.data.required_commands || []
  } catch (err) {
    ElMessage.error('获取后检命令失败: ' + (err.message || '未知错误'))
  }
}

async function runPrecheck() {
  if (!precheckInput.evidence_text.trim() && !precheckInput.config_log_text.trim()) {
    ElMessage.warning('请至少提供命令回传文本或配置/日志文本其中一项')
    return
  }
  prechecking.value = true
  try {
    const res = await evaluatePrecheck(buildValidationPayload('precheck'))
    precheckResult.value = res.data
    if (res.data.overall_status === 'PASS') {
      if (ticketId.value) {
        const moved = await transitionTicket('pass_precheck', {
          precheck_result: res.data,
          precheck_evidence: buildEvidenceArchive('precheck'),
        })
        if (moved) ElMessage.success('预检通过，工单已进入 precheck_pass')
      } else {
        ElMessage.success('预检通过，请创建工单后继续生成脚本')
      }
    } else {
      ElMessage.warning(`预检未通过: ${res.data.overall_status}`)
    }
  } catch (err) {
    ElMessage.error('预检评估失败: ' + (err.message || '未知错误'))
  } finally {
    prechecking.value = false
  }
}

async function runPostcheck() {
  if (!ticketId.value) {
    ElMessage.warning('请先创建工单')
    return
  }
  if (!postcheckInput.evidence_text.trim() && !postcheckInput.config_log_text.trim()) {
    ElMessage.warning('请至少提供后检命令回传文本或发布后配置文本其中一项')
    return
  }
  postchecking.value = true
  try {
    const res = await evaluatePostcheck(buildValidationPayload('postcheck'))
    postcheckResult.value = res.data
    if (res.data.decision === 'rollback_required') {
      await transitionTicket('require_rollback', {
        postcheck_result: res.data,
        postcheck_evidence: buildEvidenceArchive('postcheck'),
      })
      ElMessage.error('后检判定需回滚，请执行回滚脚本')
    } else if (res.data.overall_status === 'PASS') {
      await transitionTicket('pass_postcheck', {
        postcheck_result: res.data,
        postcheck_evidence: buildEvidenceArchive('postcheck'),
      })
      ElMessage.success('后检通过，可关闭变更')
    } else {
      ElMessage.warning(`后检状态: ${res.data.overall_status}`)
    }
  } catch (err) {
    ElMessage.error('后检评估失败: ' + (err.message || '未知错误'))
  } finally {
    postchecking.value = false
  }
}

async function handleGenerate() {
  if (!ticketId.value) {
    ElMessage.warning('请先创建工单')
    return
  }
  // 验证必填项
  if (!formData.device_name) {
    ElMessage.warning('请填写设备名称')
    return
  }
  if (!formData.prefix_list_name && !formData.prefix_list_name_v6) {
    ElMessage.warning('请填写前缀列表名称')
    return
  }
  if (formData.prefix_entries.length === 0 || !formData.prefix_entries[0].ip) {
    ElMessage.warning('请至少添加一个前缀条目')
    return
  }
  if (!ensurePrefixIndexes()) return
  if (ticket.value?.state !== 'precheck_pass') {
    ElMessage.warning('工单未通过预检，请先完成预检并进入 precheck_pass')
    return
  }

  generating.value = true
  try {
    const requestData = buildConfigRequestForDevice(formData.device_name, formData.device_model)

    const res = await generateConfig(requestData)
    result.value = res.data
    await transitionTicket('generate_config')
    ElMessage.success('配置脚本生成成功')
    if (postcheckCommands.value.length === 0) {
      await loadPostcheckCommands()
    }
  } catch (err) {
    const detail = err.response?.data?.detail
    if (detail?.validation_errors) {
      ElMessage.error('参数校验失败: ' + detail.validation_errors.join('; '))
    } else {
      ElMessage.error('生成失败: ' + (err.message || '未知错误'))
    }
  } finally {
    generating.value = false
  }
}

async function buildPairBundle() {
  if (!formData.device_name) {
    ElMessage.warning('请先填写主设备名称')
    return
  }
  if (!pairBundleInput.secondary_device_name) {
    ElMessage.warning('请先填写备设备名称')
    return
  }
  if (pairBundleInput.secondary_device_name === formData.device_name) {
    ElMessage.warning('主设备与备设备名称不能相同')
    return
  }
  if ((!formData.prefix_list_name && !formData.prefix_list_name_v6) || formData.prefix_entries.length === 0) {
    ElMessage.warning('请先完善前缀列表信息')
    return
  }

  pairBundleLoading.value = true
  try {
    const payload = buildPairBundlePayload()
    const res = await planPairBundle(payload)
    pairBundleResult.value = res.data
    ElMessage.success('双机任务包已生成')
  } catch (err) {
    ElMessage.error('生成双机任务包失败: ' + (err.response?.data?.detail || err.message || '未知错误'))
  } finally {
    pairBundleLoading.value = false
  }
}

async function createPairTicket() {
  if (!formData.device_name || !pairBundleInput.secondary_device_name) {
    ElMessage.warning('请先填写主备设备信息')
    return
  }
  if ((!formData.prefix_list_name && !formData.prefix_list_name_v6) || formData.prefix_entries.length === 0) {
    ElMessage.warning('请先完善前缀列表信息')
    return
  }
  pairTicketCreating.value = true
  try {
    const res = await createPairBundleTicket({
      bundle_request: buildPairBundlePayload(),
    })
    pairTicket.value = res.data
    pairTicketId.value = res.data.id
    ElMessage.success(`双机工单创建成功: #${res.data.id}`)
  } catch (err) {
    ElMessage.error('创建双机工单失败: ' + (err.response?.data?.detail || err.message || '未知错误'))
  } finally {
    pairTicketCreating.value = false
  }
}

async function refreshPairTicket() {
  if (!pairTicketId.value) {
    ElMessage.warning('请先创建双机工单')
    return
  }
  pairTicketRefreshing.value = true
  try {
    const res = await getPairBundleTicket(pairTicketId.value)
    pairTicket.value = res.data
  } catch (err) {
    ElMessage.error('获取双机工单失败: ' + (err.response?.data?.detail || err.message || '未知错误'))
  } finally {
    pairTicketRefreshing.value = false
  }
}

async function submitPairStep(outcome) {
  if (!pairTicketId.value) {
    ElMessage.warning('请先创建双机工单')
    return
  }
  const nextStep = pairProgress.value?.next_step
  if (!nextStep) {
    if (pairProgress.value?.all_pass) {
      ElMessage.success('双机任务包已全部完成')
    } else {
      ElMessage.warning('当前没有可提交步骤')
    }
    return
  }
  if (pairProgress.value?.blocked) {
    ElMessage.error('当前任务包已阻塞，请先处理失败步骤')
    return
  }
  if (outcome === 'FAIL' && !pairStepNotes.value.trim()) {
    ElMessage.warning('提交失败结果时请填写失败原因')
    return
  }
  pairStepSubmitting.value = true
  try {
    const res = await completePairBundleStep(pairTicketId.value, nextStep, {
      outcome,
      notes: pairStepNotes.value,
    })
    pairTicket.value = res.data
    if (outcome === 'PASS') {
      pairStepNotes.value = ''
      ElMessage.success(`步骤 ${nextStep} 已回填通过`)
    } else {
      ElMessage.error(`步骤 ${nextStep} 已回填失败，任务包已阻塞`)
    }
  } catch (err) {
    ElMessage.error('步骤回填失败: ' + (err.response?.data?.detail || err.message || '未知错误'))
  } finally {
    pairStepSubmitting.value = false
  }
}

async function retryFailedPairStep() {
  if (!pairTicketId.value) {
    ElMessage.warning('请先创建双机工单')
    return
  }
  if (!failedPairStepNo.value) {
    ElMessage.warning('当前没有失败步骤可重试')
    return
  }
  if (!pairStepNotes.value.trim()) {
    ElMessage.warning('请填写解锁重试原因')
    return
  }
  pairStepSubmitting.value = true
  try {
    const res = await retryPairBundleStep(pairTicketId.value, failedPairStepNo.value, {
      reason: pairStepNotes.value,
    })
    pairTicket.value = res.data
    ElMessage.success(`步骤 ${failedPairStepNo.value} 已解锁，可重新执行`)
  } catch (err) {
    ElMessage.error('解锁重试失败: ' + (err.response?.data?.detail || err.message || '未知错误'))
  } finally {
    pairStepSubmitting.value = false
  }
}

function downloadPairBundleFiles() {
  if (!pairBundleResult.value) {
    ElMessage.warning('请先生成双机任务包')
    return
  }
  const bundle = pairBundleResult.value
  const prefix = sanitizeFilename(bundle.bundle_name || bundle.bundle_id || 'pair_bundle')

  const runbookText = (bundle.runbook || [])
    .map((step) => `${step.step}. [${step.device_name}/${step.role}] ${step.action} | gate=${step.gate}`)
    .join('\n')
  downloadTextFile(`${prefix}_runbook.txt`, runbookText + '\n')
  downloadTextFile(`${prefix}_bundle.json`, JSON.stringify(bundle, null, 2))

  for (const device of bundle.devices || []) {
    const devicePrefix = sanitizeFilename(`${prefix}_${device.device_name}_${device.role}`)
    downloadTextFile(`${devicePrefix}_change_script.txt`, `${device.change_script || ''}\n`)
    downloadTextFile(`${devicePrefix}_precheck_commands.txt`, `${(device.precheck_commands || []).join('\n')}\n`)
    downloadTextFile(`${devicePrefix}_postcheck_commands.txt`, `${(device.postcheck_commands || []).join('\n')}\n`)
  }

  ElMessage.success('双机任务包文件已开始下载')
}

async function markExecuted() {
  const moved = await transitionTicket('mark_executed')
  if (moved) ElMessage.success('工单状态已更新为 executed')
}

async function markRolledBack() {
  const moved = await transitionTicket('mark_rolled_back')
  if (moved) ElMessage.success('工单状态已更新为 rolled_back')
}

function downloadEvidence(ticketIdValue, phase) {
  const url = `/api/change-tickets/${ticketIdValue}/evidence/download?phase=${phase}`
  window.open(url, '_blank')
}

async function viewEvidence(ticketIdValue) {
  try {
    const res = await getChangeTicketEvidence(ticketIdValue)
    selectedEvidence.value = res.data
  } catch (err) {
    ElMessage.error('获取证据详情失败: ' + (err.message || '未知错误'))
  }
}

onMounted(() => {
  loadTicketList()
})

async function copyConfig() {
  try {
    await navigator.clipboard.writeText(result.value.full_config)
    ElMessage.success('已复制到剪贴板')
  } catch {
    const ta = document.createElement('textarea')
    ta.value = result.value.full_config
    document.body.appendChild(ta)
    ta.select()
    document.execCommand('copy')
    document.body.removeChild(ta)
    ElMessage.success('已复制到剪贴板')
  }
}

function downloadConfig() {
  const filename = `${formData.device_name}_路由发布_${new Date().toISOString().slice(0,10)}.txt`
  const blob = new Blob([result.value.full_config], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
  ElMessage.success('文件下载中...')
}

function loadFromCase() {
  ElMessage.info('案例库功能开发中...')
}

function saveToCase() {
  ElMessage.info('案例库功能开发中...')
}
</script>

<style scoped>
.route-publish-container {
  padding: 20px;
}
.section-title {
  font-size: 16px;
  font-weight: bold;
  color: #303133;
  margin: 20px 0 15px;
  padding-left: 10px;
  border-left: 3px solid #409eff;
}
.add-btn {
  margin-top: 10px;
}
.action-bar {
  text-align: center;
  margin: 30px 0;
  padding: 20px;
  background: #f5f7fa;
  border-radius: 8px;
}
.validation-actions {
  margin-bottom: 12px;
  display: flex;
  gap: 8px;
}
.cmd-box {
  width: 100%;
  border: 1px solid #dcdfe6;
  border-radius: 6px;
  padding: 10px;
  background: #fafafa;
}
.cmd-empty {
  color: #909399;
}
.cmd-list {
  margin: 0;
  padding-left: 18px;
}
.upload-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}
.upload-tip {
  color: #909399;
  font-size: 12px;
}
.hidden-file-input {
  display: none;
}
.bundle-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}
.pair-ticket-actions {
  display: flex;
  gap: 8px;
}
.evidence-summary p {
  margin: 6px 0;
}
.toolbar {
  display: flex;
  justify-content: flex-end;
  margin-bottom: 15px;
}
.toolbar-right {
  display: flex;
  gap: 8px;
}
.config-preview {
  background: #1e1e1e;
  color: #d4d4d4;
  border-radius: 6px;
  padding: 20px;
  overflow: auto;
  max-height: 600px;
  font-family: 'Consolas', 'Courier New', monospace;
  font-size: 13px;
  line-height: 1.6;
}
.config-preview pre {
  margin: 0;
  white-space: pre;
}
.config-stats {
  margin-top: 10px;
  text-align: right;
}
</style>
