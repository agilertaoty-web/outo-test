<template>
  <div>
    <!-- ISIS -->
    <h3 class="section-title">ISIS 协议</h3>
    <el-form :model="isis" label-width="160px">
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="进程号">
            <el-input-number v-model="isis.process_id" :min="1" :max="65535" controls-position="right" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="区域ID">
            <el-input v-model="isis.area_id" placeholder="49.0001" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="Level">
            <el-select v-model="isis.level">
              <el-option label="Level-1" value="level-1" />
              <el-option label="Level-2" value="level-2" />
              <el-option label="Level-1-2" value="level-1-2" />
            </el-select>
          </el-form-item>
        </el-col>
      </el-row>
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="Cost Style">
            <el-select v-model="isis.cost_style">
              <el-option label="Wide" value="wide" />
              <el-option label="Narrow" value="narrow" />
              <el-option label="Compatible" value="compatible" />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="BFD联动">
            <el-switch v-model="isis.bfd_enable" />
          </el-form-item>
        </el-col>
      </el-row>
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="认证方式">
            <el-select v-model="isis.auth_mode" clearable placeholder="无认证">
              <el-option label="MD5" value="md5" />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="8" v-if="isis.auth_mode">
          <el-form-item label="认证密码">
            <el-input v-model="isis.auth_password" type="password" show-password />
          </el-form-item>
        </el-col>
      </el-row>
      <el-row>
        <el-col :span="16">
          <el-form-item label="自动计算 NET">
            <el-tag type="info" size="large">{{ computedNet }}</el-tag>
          </el-form-item>
        </el-col>
      </el-row>
    </el-form>

    <!-- BGP -->
    <h3 class="section-title">BGP 协议</h3>
    <el-form :model="bgp" label-width="160px">
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="本地 AS 号" required>
            <el-input-number v-model="bgp.local_as" :min="1" :max="4294967295" controls-position="right" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="Router-ID">
            <el-input v-model="bgp.router_id" placeholder="默认取Loopback0 IP" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="Graceful Restart">
            <el-switch v-model="bgp.graceful_restart" />
          </el-form-item>
        </el-col>
      </el-row>
    </el-form>

    <h4 style="margin: 15px 0 10px; color: #606266;">BGP 邻居</h4>
    <el-table :data="bgp.neighbors" border size="small">
      <el-table-column label="邻居IP" min-width="140">
        <template #default="{ row }">
          <el-input v-model="row.neighbor_ip" placeholder="10.0.0.1" size="small" />
        </template>
      </el-table-column>
      <el-table-column label="远端AS" width="130">
        <template #default="{ row }">
          <el-input-number v-model="row.remote_as" :min="1" size="small" controls-position="right" />
        </template>
      </el-table-column>
      <el-table-column label="描述" min-width="130">
        <template #default="{ row }">
          <el-input v-model="row.description" placeholder="To-RR1" size="small" />
        </template>
      </el-table-column>
      <el-table-column label="更新源" width="130">
        <template #default="{ row }">
          <el-input v-model="row.source_interface" size="small" />
        </template>
      </el-table-column>
      <el-table-column label="地址族" min-width="200">
        <template #default="{ row }">
          <el-checkbox-group v-model="row.address_families" size="small">
            <el-checkbox value="ipv4-unicast" label="IPv4" />
            <el-checkbox value="vpnv4" label="VPNv4" />
            <el-checkbox value="vpnv6" label="VPNv6" />
            <el-checkbox value="evpn" label="EVPN" />
          </el-checkbox-group>
        </template>
      </el-table-column>
      <el-table-column label="BFD" width="60" align="center">
        <template #default="{ row }">
          <el-checkbox v-model="row.bfd_enable" />
        </template>
      </el-table-column>
      <el-table-column label="操作" width="80" align="center">
        <template #default="{ $index }">
          <el-button type="danger" link size="small" @click="bgp.neighbors.splice($index, 1)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-button type="primary" link @click="addNeighbor" class="add-btn">+ 添加邻居</el-button>

    <!-- MPLS -->
    <h3 class="section-title">MPLS / Segment Routing</h3>
    <el-form :model="mpls" label-width="160px">
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="MPLS">
            <el-switch v-model="mpls.enable" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="LDP">
            <el-switch v-model="mpls.ldp_enable" :disabled="!mpls.enable" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="MPLS TE">
            <el-switch v-model="mpls.te_enable" :disabled="!mpls.enable" />
          </el-form-item>
        </el-col>
      </el-row>
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="SR-MPLS">
            <el-switch v-model="mpls.sr_enable" :disabled="!mpls.enable" />
          </el-form-item>
        </el-col>
        <el-col :span="8" v-if="mpls.sr_enable">
          <el-form-item label="Prefix SID">
            <el-input-number v-model="mpls.sr_prefix_sid" :min="0" controls-position="right" />
          </el-form-item>
        </el-col>
      </el-row>
      <el-row :gutter="20" v-if="mpls.sr_enable">
        <el-col :span="8">
          <el-form-item label="SRGB Start">
            <el-input-number v-model="mpls.sr_global_block_start" :min="16000" controls-position="right" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="SRGB End">
            <el-input-number v-model="mpls.sr_global_block_end" :min="16000" controls-position="right" />
          </el-form-item>
        </el-col>
      </el-row>
    </el-form>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  isis: { type: Object, required: true },
  bgp: { type: Object, required: true },
  mpls: { type: Object, required: true },
  loopbacks: { type: Array, default: () => [] },
})
defineEmits(['update:isis', 'update:bgp', 'update:mpls'])

const computedNet = computed(() => {
  const lo0 = props.loopbacks.find(l => l.loopback_id === 0)
  if (!lo0 || !lo0.ip_address || !props.isis.area_id) return '请先配置 Loopback0 IP'
  const parts = lo0.ip_address.split('.')
  if (parts.length !== 4) return '无效的 Loopback0 IP'
  const digits = parts.map(p => p.padStart(3, '0')).join('')
  const sysId = digits.match(/.{4}/g).join('.')
  return `${props.isis.area_id}.${sysId}.00`
})

function addNeighbor() {
  props.bgp.neighbors.push({
    neighbor_ip: '', remote_as: props.bgp.local_as || 65000, description: '',
    source_interface: 'LoopBack0', address_families: ['ipv4-unicast', 'vpnv4'],
    bfd_enable: true, password: '',
  })
}
</script>

<style scoped>
.add-btn { margin-top: 10px; }
</style>
