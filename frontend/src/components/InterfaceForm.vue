<template>
  <div>
    <!-- Loopback接口 -->
    <h3 class="section-title">Loopback 接口</h3>
    <el-table :data="loopbacks" border size="small">
      <el-table-column label="Loopback ID" width="120">
        <template #default="{ row }">
          <el-input-number v-model="row.loopback_id" :min="0" :max="255" size="small" controls-position="right" />
        </template>
      </el-table-column>
      <el-table-column label="IP 地址" min-width="160">
        <template #default="{ row }">
          <el-input v-model="row.ip_address" placeholder="10.0.0.3" size="small" />
        </template>
      </el-table-column>
      <el-table-column label="掩码" width="160">
        <template #default="{ row }">
          <el-input v-model="row.mask" placeholder="255.255.255.255" size="small" />
        </template>
      </el-table-column>
      <el-table-column label="描述" min-width="180">
        <template #default="{ row }">
          <el-input v-model="row.description" size="small" />
        </template>
      </el-table-column>
      <el-table-column label="ISIS" width="70" align="center">
        <template #default="{ row }">
          <el-checkbox v-model="row.isis_enable" />
        </template>
      </el-table-column>
      <el-table-column label="操作" width="80" align="center">
        <template #default="{ $index }">
          <el-button type="danger" link size="small" @click="removeLoopback($index)" :disabled="$index === 0">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-button type="primary" link @click="addLoopback" class="add-btn">+ 添加 Loopback</el-button>

    <!-- Eth-Trunk -->
    <h3 class="section-title">Eth-Trunk 聚合口</h3>
    <el-table :data="ethTrunks" border size="small">
      <el-table-column label="Trunk ID" width="100">
        <template #default="{ row }">
          <el-input-number v-model="row.trunk_id" :min="0" size="small" controls-position="right" />
        </template>
      </el-table-column>
      <el-table-column label="IP 地址" min-width="140">
        <template #default="{ row }">
          <el-input v-model="row.ip_address" placeholder="10.1.1.1" size="small" />
        </template>
      </el-table-column>
      <el-table-column label="掩码" width="150">
        <template #default="{ row }">
          <el-input v-model="row.mask" placeholder="255.255.255.252" size="small" />
        </template>
      </el-table-column>
      <el-table-column label="描述" min-width="150">
        <template #default="{ row }">
          <el-input v-model="row.description" placeholder="To-P1" size="small" />
        </template>
      </el-table-column>
      <el-table-column label="成员接口" min-width="200">
        <template #default="{ row }">
          <el-input v-model="memberInput[row.trunk_id]" placeholder="10GE1/0/0,10GE2/0/0" size="small"
            @change="parseMember(row)" />
        </template>
      </el-table-column>
      <el-table-column label="ISIS" width="60" align="center">
        <template #default="{ row }">
          <el-checkbox v-model="row.isis_enable" />
        </template>
      </el-table-column>
      <el-table-column label="BFD" width="60" align="center">
        <template #default="{ row }">
          <el-checkbox v-model="row.bfd_enable" />
        </template>
      </el-table-column>
      <el-table-column label="操作" width="80" align="center">
        <template #default="{ $index }">
          <el-button type="danger" link size="small" @click="removeTrunk($index)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-button type="primary" link @click="addTrunk" class="add-btn">+ 添加 Eth-Trunk</el-button>

    <!-- 物理接口 -->
    <h3 class="section-title">物理接口 / 子接口</h3>
    <el-table :data="interfaces" border size="small">
      <el-table-column label="接口名称" min-width="150">
        <template #default="{ row }">
          <el-input v-model="row.name" placeholder="10GE1/0/0" size="small" />
        </template>
      </el-table-column>
      <el-table-column label="IP 地址" min-width="140">
        <template #default="{ row }">
          <el-input v-model="row.ip_address" placeholder="可选" size="small" />
        </template>
      </el-table-column>
      <el-table-column label="掩码" width="150">
        <template #default="{ row }">
          <el-input v-model="row.mask" size="small" />
        </template>
      </el-table-column>
      <el-table-column label="描述" min-width="140">
        <template #default="{ row }">
          <el-input v-model="row.description" size="small" />
        </template>
      </el-table-column>
      <el-table-column label="Eth-Trunk" width="100">
        <template #default="{ row }">
          <el-input-number v-model="row.eth_trunk" :min="0" size="small" controls-position="right" placeholder="-" />
        </template>
      </el-table-column>
      <el-table-column label="VLAN" width="100">
        <template #default="{ row }">
          <el-input-number v-model="row.vlan_id" :min="1" :max="4094" size="small" controls-position="right" />
        </template>
      </el-table-column>
      <el-table-column label="操作" width="80" align="center">
        <template #default="{ $index }">
          <el-button type="danger" link size="small" @click="removeInterface($index)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-button type="primary" link @click="addInterface" class="add-btn">+ 添加接口</el-button>
  </div>
</template>

<script setup>
import { reactive } from 'vue'

const props = defineProps({
  interfaces: { type: Array, default: () => [] },
  ethTrunks: { type: Array, default: () => [] },
  loopbacks: { type: Array, default: () => [] },
})
const emit = defineEmits(['update:interfaces', 'update:ethTrunks', 'update:loopbacks'])

const memberInput = reactive({})

function addLoopback() {
  const next = props.loopbacks.length > 0 ? Math.max(...props.loopbacks.map(l => l.loopback_id)) + 1 : 0
  props.loopbacks.push({ loopback_id: next, ip_address: '', mask: '255.255.255.255', description: '', isis_enable: true })
}
function removeLoopback(idx) {
  props.loopbacks.splice(idx, 1)
}

function addTrunk() {
  const next = props.ethTrunks.length > 0 ? Math.max(...props.ethTrunks.map(t => t.trunk_id)) + 1 : 1
  props.ethTrunks.push({
    trunk_id: next, ip_address: '', mask: '255.255.255.252', description: '', mode: 'lacp-static',
    member_interfaces: [], isis_enable: true, isis_cost: 10, bfd_enable: true,
    bfd_min_tx: 100, bfd_min_rx: 100, bfd_multiplier: 3,
  })
}
function removeTrunk(idx) {
  props.ethTrunks.splice(idx, 1)
}

function addInterface() {
  props.interfaces.push({
    name: '', ip_address: '', mask: '', description: '', eth_trunk: null,
    vlan_type: '', vlan_id: null, shutdown: false, mtu: 0, bandwidth: 0,
  })
}
function removeInterface(idx) {
  props.interfaces.splice(idx, 1)
}

function parseMember(row) {
  const raw = memberInput[row.trunk_id] || ''
  row.member_interfaces = raw.split(',').map(s => s.trim()).filter(Boolean)
}
</script>

<style scoped>
.add-btn { margin-top: 10px; }
</style>
