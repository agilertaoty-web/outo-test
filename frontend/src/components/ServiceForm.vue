<template>
  <div>
    <h3 class="section-title">L3VPN 实例</h3>
    <div v-for="(vpn, idx) in vpnInstances" :key="idx" class="vpn-card">
      <div class="vpn-header">
        <span>VPN #{{ idx + 1 }}</span>
        <el-button type="danger" link size="small" @click="vpnInstances.splice(idx, 1)">删除</el-button>
      </div>
      <el-form :model="vpn" label-width="140px" size="small">
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="VPN名称" required>
              <el-input v-model="vpn.vpn_name" placeholder="VPN_政企A" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="RD" required>
              <el-input v-model="vpn.rd" placeholder="65000:100" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="描述">
              <el-input v-model="vpn.description" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="RT Export">
              <el-input v-model="vpn.rt_export" placeholder="65000:100" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="RT Import">
              <el-input v-model="vpn.rt_import" placeholder="65000:100" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="地址族">
              <el-checkbox v-model="vpn.ipv4_family">IPv4</el-checkbox>
              <el-checkbox v-model="vpn.ipv6_family">IPv6</el-checkbox>
            </el-form-item>
          </el-col>
        </el-row>

        <h4 style="margin: 10px 0; color: #606266; font-size: 13px;">CE 接口</h4>
        <el-table :data="vpn.ce_interfaces" border size="small">
          <el-table-column label="接口名称" min-width="150">
            <template #default="{ row }">
              <el-input v-model="row.name" placeholder="GE3/0/0.100" size="small" />
            </template>
          </el-table-column>
          <el-table-column label="IP 地址" min-width="140">
            <template #default="{ row }">
              <el-input v-model="row.ip" placeholder="192.168.1.1" size="small" />
            </template>
          </el-table-column>
          <el-table-column label="掩码" width="150">
            <template #default="{ row }">
              <el-input v-model="row.mask" placeholder="255.255.255.252" size="small" />
            </template>
          </el-table-column>
          <el-table-column label="VLAN ID" width="100">
            <template #default="{ row }">
              <el-input-number v-model="row.vlan_id" :min="1" :max="4094" size="small" controls-position="right" />
            </template>
          </el-table-column>
          <el-table-column label="操作" width="80" align="center">
            <template #default="{ $index }">
              <el-button type="danger" link size="small" @click="vpn.ce_interfaces.splice($index, 1)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
        <el-button type="primary" link size="small" @click="addCe(vpn)" style="margin-top: 5px;">+ 添加CE接口</el-button>
      </el-form>
    </div>

    <el-button type="primary" @click="addVpn" style="margin-top: 15px;">+ 添加 VPN 实例</el-button>

    <div v-if="vpnInstances.length === 0" class="empty-tip">
      暂无 VPN 实例，点击上方按钮添加（可选，不配置 VPN 将跳过 Layer 4 业务模板）
    </div>
  </div>
</template>

<script setup>
const props = defineProps({
  vpnInstances: { type: Array, default: () => [] },
  bgpAs: { type: Number, default: 65000 },
})
defineEmits(['update:vpnInstances'])

function addVpn() {
  const as = props.bgpAs || 65000
  const idx = props.vpnInstances.length + 1
  props.vpnInstances.push({
    vpn_name: '',
    rd: `${as}:${idx * 100}`,
    rt_export: `${as}:${idx * 100}`,
    rt_import: `${as}:${idx * 100}`,
    description: '',
    ipv4_family: true,
    ipv6_family: false,
    ce_interfaces: [],
  })
}

function addCe(vpn) {
  vpn.ce_interfaces.push({ name: '', ip: '', mask: '255.255.255.252', vlan_id: null })
}
</script>

<style scoped>
.vpn-card {
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  padding: 15px;
  margin-bottom: 15px;
  background: #fafafa;
}
.vpn-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
  font-weight: bold;
  color: #409eff;
}
.empty-tip {
  text-align: center;
  color: #909399;
  padding: 40px 0;
}
</style>
