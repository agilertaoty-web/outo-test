<template>
  <div>
    <el-alert type="info" :closable="false" style="margin-bottom: 20px;">
      巡检脚本将生成一系列 display 命令，用于快速检查设备状态
    </el-alert>

    <el-form :model="modelValue" label-width="180px">
      <h4 style="margin: 15px 0; color: #303133;">基础信息巡检</h4>
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="设备基本信息">
            <el-switch v-model="modelValue.check_basic" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="接口状态">
            <el-switch v-model="modelValue.check_interface" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="资源使用率">
            <el-switch v-model="modelValue.check_resource" />
          </el-form-item>
        </el-col>
      </el-row>

      <h4 style="margin: 15px 0; color: #303133;">协议状态巡检</h4>
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="ISIS 邻居">
            <el-switch v-model="modelValue.check_isis" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="BGP 邻居">
            <el-switch v-model="modelValue.check_bgp" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="MPLS/LDP">
            <el-switch v-model="modelValue.check_mpls" />
          </el-form-item>
        </el-col>
      </el-row>

      <h4 style="margin: 15px 0; color: #303133;">业务/策略巡检</h4>
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="VPN 实例路由">
            <el-switch v-model="modelValue.check_vpn" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="QoS 统计">
            <el-switch v-model="modelValue.check_qos" />
          </el-form-item>
        </el-col>
      </el-row>

      <h4 style="margin: 15px 0; color: #303133;">告警/日志巡检</h4>
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="告警信息">
            <el-switch v-model="modelValue.check_alarm" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="日志检查">
            <el-switch v-model="modelValue.check_log" />
          </el-form-item>
        </el-col>
      </el-row>
    </el-form>

    <el-divider />

    <div style="text-align: center; color: #909399; font-size: 13px;">
      生成的巡检脚本包含所选模块的 display 命令，可直接在设备上执行
    </div>
  </div>
</template>

<script setup>
defineProps({
  modelValue: { type: Object, required: true },
})
defineEmits(['update:modelValue'])
</script>

<style scoped>
h4 {
  border-left: 3px solid #409eff;
  padding-left: 10px;
}
</style>
