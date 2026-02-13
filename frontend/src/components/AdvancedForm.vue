<template>
  <div>
    <!-- 根据场景显示不同的表单 -->
    <div v-if="scene === 'link_expand'">
      <h3 class="section-title">链路扩容配置</h3>
      <LinkExpandForm v-model="linkExpand" :ethTrunks="ethTrunks" />
    </div>

    <div v-else-if="scene === 'inspection'">
      <h3 class="section-title">设备巡检配置</h3>
      <InspectionForm v-model="inspection" />
    </div>

    <div v-else>
      <!-- 常规场景：显示 QoS、路由策略、路由发布 -->

      <!-- QoS 配置 -->
      <h3 class="section-title">QoS 策略（可选）</h3>
      <el-form label-width="160px">
        <el-form-item label="启用 QoS">
          <el-switch v-model="qosEnabled" />
        </el-form-item>
      </el-form>

      <div v-if="qosEnabled">
        <el-form :model="qos" label-width="160px">
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="策略名称">
                <el-input v-model="qos.policy_name" placeholder="QOS_POLICY" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="模板类型">
                <el-select v-model="qos.template">
                  <el-option label="自定义" value="custom" />
                  <el-option label="省干骨干网模板" value="province_backbone" />
                  <el-option label="城域网模板" value="metro" />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>

          <h4 style="margin: 15px 0 10px; color: #606266;">流分类配置</h4>
          <el-table :data="qos.classes" border size="small">
            <el-table-column label="类名" width="120">
              <template #default="{ row }">
                <el-input v-model="row.class_name" placeholder="AF1" size="small" />
              </template>
            </el-table-column>
            <el-table-column label="匹配 DSCP" width="130">
              <template #default="{ row }">
                <el-input v-model="row.match_dscp" placeholder="af11" size="small" />
              </template>
            </el-table-column>
            <el-table-column label="队列类型" width="130">
              <template #default="{ row }">
                <el-select v-model="row.queue" size="small">
                  <el-option label="WFQ" value="wfq" />
                  <el-option label="PQ" value="pq" />
                  <el-option label="LPQ" value="lpq" />
                </el-select>
              </template>
            </el-table-column>
            <el-table-column label="带宽百分比" width="130">
              <template #default="{ row }">
                <el-input-number v-model="row.bandwidth_percent" :min="0" :max="100" size="small" controls-position="right" />
              </template>
            </el-table-column>
            <el-table-column label="CIR (kbps)" width="130">
              <template #default="{ row }">
                <el-input-number v-model="row.cir" :min="0" size="small" controls-position="right" />
              </template>
            </el-table-column>
            <el-table-column label="操作" width="80" align="center">
              <template #default="{ $index }">
                <el-button type="danger" link size="small" @click="qos.classes.splice($index, 1)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
          <el-button type="primary" link @click="addQosClass" class="add-btn">+ 添加流分类</el-button>
        </el-form>
      </div>

      <!-- 路由策略 -->
      <h3 class="section-title">路由策略（可选）</h3>
      <el-form label-width="160px">
        <el-form-item label="启用路由策略">
          <el-switch v-model="routePolicyEnabled" />
        </el-form-item>
      </el-form>

      <div v-if="routePolicyEnabled">
        <el-tabs type="border-card">
          <el-tab-pane label="Route-Policy">
            <el-table :data="routePolicy.route_policies" border size="small">
              <el-table-column label="策略名称" min-width="150">
                <template #default="{ row }">
                  <el-input v-model="row.name" placeholder="POLICY_1" size="small" />
                </template>
              </el-table-column>
              <el-table-column label="节点号" width="100">
                <template #default="{ row }">
                  <el-input-number v-model="row.node" :min="1" :max="65535" size="small" controls-position="right" />
                </template>
              </el-table-column>
              <el-table-column label="模式" width="110">
                <template #default="{ row }">
                  <el-select v-model="row.mode" size="small">
                    <el-option label="Permit" value="permit" />
                    <el-option label="Deny" value="deny" />
                  </el-select>
                </template>
              </el-table-column>
              <el-table-column label="匹配类型" width="140">
                <template #default="{ row }">
                  <el-select v-model="row.match_type" size="small">
                    <el-option label="IP前缀" value="ip-prefix" />
                    <el-option label="Community" value="community" />
                    <el-option label="AS Path" value="as-path" />
                  </el-select>
                </template>
              </el-table-column>
              <el-table-column label="匹配值" min-width="150">
                <template #default="{ row }">
                  <el-input v-model="row.match_value" size="small" />
                </template>
              </el-table-column>
              <el-table-column label="操作" width="80" align="center">
                <template #default="{ $index }">
                  <el-button type="danger" link size="small" @click="routePolicy.route_policies.splice($index, 1)">删除</el-button>
                </template>
              </el-table-column>
            </el-table>
            <el-button type="primary" link @click="addRoutePolicy" class="add-btn">+ 添加策略</el-button>
          </el-tab-pane>

          <el-tab-pane label="IP Prefix List">
            <el-table :data="routePolicy.ip_prefix_lists" border size="small">
              <el-table-column label="名称" min-width="150">
                <template #default="{ row }">
                  <el-input v-model="row.name" placeholder="PREFIX_1" size="small" />
                </template>
              </el-table-column>
              <el-table-column label="索引" width="100">
                <template #default="{ row }">
                  <el-input-number v-model="row.index" :min="1" size="small" controls-position="right" />
                </template>
              </el-table-column>
              <el-table-column label="模式" width="110">
                <template #default="{ row }">
                  <el-select v-model="row.mode" size="small">
                    <el-option label="Permit" value="permit" />
                    <el-option label="Deny" value="deny" />
                  </el-select>
                </template>
              </el-table-column>
              <el-table-column label="网络" min-width="180">
                <template #default="{ row }">
                  <el-input v-model="row.network" placeholder="10.0.0.0/8" size="small" />
                </template>
              </el-table-column>
              <el-table-column label="操作" width="80" align="center">
                <template #default="{ $index }">
                  <el-button type="danger" link size="small" @click="routePolicy.ip_prefix_lists.splice($index, 1)">删除</el-button>
                </template>
              </el-table-column>
            </el-table>
            <el-button type="primary" link @click="addIpPrefix" class="add-btn">+ 添加前缀</el-button>
          </el-tab-pane>

          <el-tab-pane label="Community Filter">
            <el-table :data="routePolicy.community_filters" border size="small">
              <el-table-column label="名称" min-width="150">
                <template #default="{ row }">
                  <el-input v-model="row.name" placeholder="COMM_1" size="small" />
                </template>
              </el-table-column>
              <el-table-column label="索引" width="100">
                <template #default="{ row }">
                  <el-input-number v-model="row.index" :min="1" size="small" controls-position="right" />
                </template>
              </el-table-column>
              <el-table-column label="模式" width="110">
                <template #default="{ row }">
                  <el-select v-model="row.mode" size="small">
                    <el-option label="Permit" value="permit" />
                    <el-option label="Deny" value="deny" />
                  </el-select>
                </template>
              </el-table-column>
              <el-table-column label="Community" min-width="180">
                <template #default="{ row }">
                  <el-input v-model="row.community" placeholder="65000:100" size="small" />
                </template>
              </el-table-column>
              <el-table-column label="操作" width="80" align="center">
                <template #default="{ $index }">
                  <el-button type="danger" link size="small" @click="routePolicy.community_filters.splice($index, 1)">删除</el-button>
                </template>
              </el-table-column>
            </el-table>
            <el-button type="primary" link @click="addCommunityFilter" class="add-btn">+ 添加过滤器</el-button>
          </el-tab-pane>
        </el-tabs>
      </div>

      <!-- 路由发布 -->
      <h3 class="section-title">路由发布/引入（可选）</h3>
      <el-form label-width="160px">
        <el-form-item label="启用路由发布">
          <el-switch v-model="routePublishEnabled" />
        </el-form-item>
      </el-form>

      <div v-if="routePublishEnabled">
        <el-table :data="routePublish.publishes" border size="small">
          <el-table-column label="VPN实例" min-width="150">
            <template #default="{ row }">
              <el-select v-model="row.vpn_instance" size="small" clearable placeholder="公网">
                <el-option label="公网" value="" />
                <el-option v-for="vpn in vpnInstances" :key="vpn.vpn_name" :label="vpn.vpn_name" :value="vpn.vpn_name" />
              </el-select>
            </template>
          </el-table-column>
          <el-table-column label="源协议" width="130">
            <template #default="{ row }">
              <el-select v-model="row.protocol_from" size="small">
                <el-option label="Direct" value="direct" />
                <el-option label="Static" value="static" />
                <el-option label="OSPF" value="ospf" />
                <el-option label="ISIS" value="isis" />
                <el-option label="BGP" value="bgp" />
              </el-select>
            </template>
          </el-table-column>
          <el-table-column label="目标协议" width="130">
            <template #default="{ row }">
              <el-select v-model="row.protocol_to" size="small">
                <el-option label="BGP" value="bgp" />
                <el-option label="OSPF" value="ospf" />
                <el-option label="ISIS" value="isis" />
              </el-select>
            </template>
          </el-table-column>
          <el-table-column label="进程号" width="100">
            <template #default="{ row }">
              <el-input-number v-model="row.process_id" :min="0" size="small" controls-position="right" />
            </template>
          </el-table-column>
          <el-table-column label="路由策略" min-width="150">
            <template #default="{ row }">
              <el-input v-model="row.route_policy" placeholder="可选" size="small" />
            </template>
          </el-table-column>
          <el-table-column label="描述" min-width="150">
            <template #default="{ row }">
              <el-input v-model="row.description" size="small" />
            </template>
          </el-table-column>
          <el-table-column label="操作" width="80" align="center">
            <template #default="{ $index }">
              <el-button type="danger" link size="small" @click="routePublish.publishes.splice($index, 1)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
        <el-button type="primary" link @click="addRoutePublish" class="add-btn">+ 添加发布规则</el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import LinkExpandForm from './LinkExpandForm.vue'
import InspectionForm from './InspectionForm.vue'

const props = defineProps({
  qos: { type: Object, default: null },
  routePolicy: { type: Object, default: null },
  routePublish: { type: Object, default: null },
  linkExpand: { type: Object, default: null },
  inspection: { type: Object, default: null },
  scene: { type: String, default: 'device_init' },
  vpnInstances: { type: Array, default: () => [] },
  ethTrunks: { type: Array, default: () => [] },
})

const emit = defineEmits(['update:qos', 'update:routePolicy', 'update:routePublish', 'update:linkExpand', 'update:inspection'])

const qosEnabled = ref(!!props.qos)
const routePolicyEnabled = ref(!!props.routePolicy)
const routePublishEnabled = ref(!!props.routePublish)

const qos = ref(props.qos || {
  enable: true,
  policy_name: 'QOS_POLICY',
  template: 'custom',
  classes: [],
  apply_interfaces: [],
})

const routePolicy = ref(props.routePolicy || {
  route_policies: [],
  ip_prefix_lists: [],
  community_filters: [],
})

const routePublish = ref(props.routePublish || {
  publishes: [],
})

const linkExpand = ref(props.linkExpand || { items: [] })
const inspection = ref(props.inspection || {
  enable: true,
  check_basic: true,
  check_interface: true,
  check_isis: true,
  check_bgp: true,
  check_mpls: true,
  check_vpn: true,
  check_qos: true,
  check_alarm: true,
  check_resource: true,
  check_log: true,
})

watch(qosEnabled, (val) => {
  emit('update:qos', val ? qos.value : null)
})

watch(routePolicyEnabled, (val) => {
  emit('update:routePolicy', val ? routePolicy.value : null)
})

watch(routePublishEnabled, (val) => {
  emit('update:routePublish', val ? routePublish.value : null)
})

watch(qos, (val) => {
  if (qosEnabled.value) emit('update:qos', val)
}, { deep: true })

watch(routePolicy, (val) => {
  if (routePolicyEnabled.value) emit('update:routePolicy', val)
}, { deep: true })

watch(routePublish, (val) => {
  if (routePublishEnabled.value) emit('update:routePublish', val)
}, { deep: true })

watch(linkExpand, (val) => {
  emit('update:linkExpand', val)
}, { deep: true })

watch(inspection, (val) => {
  emit('update:inspection', val)
}, { deep: true })

function addQosClass() {
  qos.value.classes.push({
    class_name: '',
    match_dscp: '',
    match_vlan_8021p: -1,
    queue: 'wfq',
    bandwidth_percent: 0,
    cir: 0,
    pir: 0,
  })
}

function addRoutePolicy() {
  routePolicy.value.route_policies.push({
    name: '',
    node: 10,
    mode: 'permit',
    match_type: 'ip-prefix',
    match_value: '',
    apply_action: '',
    apply_value: '',
  })
}

function addIpPrefix() {
  routePolicy.value.ip_prefix_lists.push({
    name: '',
    index: 10,
    mode: 'permit',
    network: '',
    greater_equal: 0,
    less_equal: 0,
  })
}

function addCommunityFilter() {
  routePolicy.value.community_filters.push({
    name: '',
    index: 10,
    mode: 'permit',
    community: '',
  })
}

function addRoutePublish() {
  routePublish.value.publishes.push({
    vpn_instance: '',
    protocol_from: 'direct',
    protocol_to: 'bgp',
    process_id: 0,
    route_policy: '',
    description: '',
  })
}
</script>

<style scoped>
.add-btn { margin-top: 10px; }
</style>
