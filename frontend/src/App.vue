<template>
  <div class="app-container">
    <el-header class="app-header">
      <h1>数通承载网路由器脚本自动生成工具</h1>
      <span class="sub-title">华为 NE40E 省干/骨干网</span>
    </el-header>

    <el-main>
      <!-- 路由发布专用场景入口 -->
      <div v-if="showRoutePublishEntry" class="quick-entry">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>🚀 快速入口</span>
            </div>
          </template>
          <el-button type="primary" @click="enterRoutePublishMode" size="large">
            路由发布专用场景（简化模式）
          </el-button>
          <p style="margin-top: 10px; color: #909399; font-size: 13px;">
            适用于：5G APN路由发布、IP前缀列表添加等场景，只生成必要配置
          </p>
        </el-card>
      </div>

      <!-- 路由发布专用表单 -->
      <RoutePublishForm v-if="isRoutePublishMode" @back="exitRoutePublishMode" />

      <!-- 常规6步向导 -->
      <div v-if="!isRoutePublishMode">
      <el-steps :active="activeStep" finish-status="success" class="steps-bar">
        <el-step title="基础参数" />
        <el-step title="接口配置" />
        <el-step title="协议配置" />
        <el-step title="业务配置" />
        <el-step title="策略/QoS" />
        <el-step title="生成预览" />
      </el-steps>

      <div class="step-content">
        <!-- Step 0: 基础参数 -->
        <BasicForm v-if="activeStep === 0" v-model="formData.basic" v-model:scene="formData.scene" />

        <!-- Step 1: 接口配置 -->
        <InterfaceForm v-if="activeStep === 1"
          v-model:interfaces="formData.interfaces"
          v-model:ethTrunks="formData.eth_trunks"
          v-model:loopbacks="formData.loopbacks" />

        <!-- Step 2: 协议配置 -->
        <ProtocolForm v-if="activeStep === 2"
          v-model:isis="formData.isis"
          v-model:bgp="formData.bgp"
          v-model:mpls="formData.mpls"
          :loopbacks="formData.loopbacks" />

        <!-- Step 3: 业务配置 -->
        <ServiceForm v-if="activeStep === 3"
          v-model:vpnInstances="formData.vpn_instances"
          :bgpAs="formData.bgp?.local_as" />

        <!-- Step 4: 策略/QoS/扩容/巡检 -->
        <AdvancedForm v-if="activeStep === 4"
          v-model:qos="formData.qos"
          v-model:routePolicy="formData.route_policy"
          v-model:routePublish="formData.route_publish"
          v-model:linkExpand="formData.link_expand"
          v-model:inspection="formData.inspection"
          :scene="formData.scene"
          :vpnInstances="formData.vpn_instances"
          :ethTrunks="formData.eth_trunks" />

        <!-- Step 5: 生成预览 -->
        <ConfigPreview v-if="activeStep === 5"
          :result="generateResult"
          :loading="generating" />
      </div>

      <div class="step-actions">
        <el-button v-if="activeStep > 0" @click="activeStep--">上一步</el-button>
        <el-button v-if="activeStep < 5" type="primary" @click="nextStep">下一步</el-button>
        <el-button v-if="activeStep === 5" type="success" @click="doGenerate" :loading="generating">
          生成配置脚本
        </el-button>
      </div>
      </div>
    </el-main>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import { generateConfig } from './api/index.js'
import BasicForm from './components/BasicForm.vue'
import InterfaceForm from './components/InterfaceForm.vue'
import ProtocolForm from './components/ProtocolForm.vue'
import ServiceForm from './components/ServiceForm.vue'
import AdvancedForm from './components/AdvancedForm.vue'
import ConfigPreview from './components/ConfigPreview.vue'
import RoutePublishForm from './components/RoutePublishForm.vue'

const activeStep = ref(0)
const isRoutePublishMode = ref(false)
const showRoutePublishEntry = ref(true)
const generating = ref(false)
const generateResult = ref(null)

const formData = reactive({
  scene: 'device_init',
  basic: {
    hostname: '',
    device_model: 'NE40E-X8',
    vrp_version: 'V800R023',
    management_ip: '',
    management_mask: '255.255.255.0',
    management_gateway: '',
    ntp_server1: '',
    ntp_server2: '',
    snmp_community: '',
    snmp_trap_host: '',
    dns_server: '',
    domain_name: '',
    tacacs_server1: '',
    tacacs_server2: '',
    tacacs_key: '',
    local_user: 'admin',
    local_password: '',
  },
  interfaces: [],
  eth_trunks: [],
  loopbacks: [
    { loopback_id: 0, ip_address: '', mask: '255.255.255.255', description: 'Router-ID / MPLS LSR-ID', isis_enable: true }
  ],
  isis: {
    process_id: 1,
    area_id: '49.0001',
    level: 'level-2',
    cost_style: 'wide',
    bfd_enable: true,
    auth_mode: '',
    auth_password: '',
  },
  bgp: {
    local_as: 0,
    router_id: '',
    neighbors: [],
    confederation_id: 0,
    graceful_restart: true,
  },
  mpls: {
    enable: true,
    ldp_enable: true,
    ldp_transport_address: '',
    sr_enable: false,
    sr_prefix_sid: 0,
    sr_global_block_start: 16000,
    sr_global_block_end: 23999,
    te_enable: false,
  },
  vpn_instances: [],
  qos: null,
  route_policy: null,
  route_publish: null,
  link_expand: null,
  inspection: null,
  include_qos: false,
  include_acl: false,
})

function enterRoutePublishMode() {
  isRoutePublishMode.value = true
  showRoutePublishEntry.value = false
}

function exitRoutePublishMode() {
  isRoutePublishMode.value = false
  showRoutePublishEntry.value = true
}

function nextStep() {
  if (activeStep.value === 0) {
    if (!formData.basic.hostname) {
      ElMessage.warning('请填写设备名称')
      return
    }
    if (!formData.basic.local_password && formData.scene !== 'route_publish') {
      ElMessage.warning('请填写本地用户密码')
      return
    }
  }
  if (activeStep.value === 1) {
    if (formData.loopbacks.length === 0 || !formData.loopbacks[0].ip_address) {
      ElMessage.warning('请至少配置 Loopback0 的 IP 地址')
      return
    }
  }
  activeStep.value++
}

async function doGenerate() {
  generating.value = true
  try {
    const res = await generateConfig(formData)
    generateResult.value = res.data
    ElMessage.success('配置脚本生成成功')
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
</script>

<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: "Microsoft YaHei", "PingFang SC", sans-serif; background: #f0f2f5; }
.app-container { max-width: 1200px; margin: 0 auto; padding: 20px; }
.app-header { text-align: center; padding: 20px 0; }
.app-header h1 { font-size: 24px; color: #303133; }
.app-header .sub-title { font-size: 14px; color: #909399; }
.steps-bar { margin: 30px 0; }
.step-content { background: #fff; border-radius: 8px; padding: 30px; min-height: 400px; box-shadow: 0 2px 12px rgba(0,0,0,0.06); }
.step-actions { text-align: center; margin-top: 20px; }
.section-title { font-size: 16px; font-weight: bold; color: #303133; margin: 20px 0 15px; padding-left: 10px; border-left: 3px solid #409eff; }
.quick-entry { margin-bottom: 30px; }
.quick-entry .card-header { display: flex; align-items: center; font-weight: bold; }
.quick-entry .el-button { width: 100%; }
</style>
