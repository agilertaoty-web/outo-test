<template>
  <div>
    <h3 class="section-title">场景选择</h3>
    <el-form label-width="140px">
      <el-form-item label="场景类型">
        <el-radio-group :model-value="scene" @update:model-value="$emit('update:scene', $event)">
          <el-radio value="device_init">设备开局</el-radio>
          <el-radio value="expand">扩容/新增业务</el-radio>
          <el-radio value="cutover">业务割接</el-radio>
          <el-radio value="link_expand">链路扩容</el-radio>
          <el-radio value="inspection">设备巡检</el-radio>
        </el-radio-group>
      </el-form-item>
    </el-form>

    <h3 class="section-title">设备信息</h3>
    <el-form :model="modelValue" label-width="140px">
      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="设备名称" required>
            <el-input v-model="modelValue.hostname" placeholder="如: NE40E-JN-PE3" />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="设备型号">
            <el-select v-model="modelValue.device_model">
              <el-option label="NE40E-X3" value="NE40E-X3" />
              <el-option label="NE40E-X8" value="NE40E-X8" />
              <el-option label="NE40E-X16" value="NE40E-X16" />
              <el-option label="NE8000-X8" value="NE8000-X8" />
            </el-select>
          </el-form-item>
        </el-col>
      </el-row>
      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="VRP版本">
            <el-input v-model="modelValue.vrp_version" placeholder="V800R023" />
          </el-form-item>
        </el-col>
      </el-row>
    </el-form>

    <h3 class="section-title">管理网络</h3>
    <el-form :model="modelValue" label-width="140px">
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="管理IP" required>
            <el-input v-model="modelValue.management_ip" placeholder="10.10.1.1" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="管理掩码">
            <el-input v-model="modelValue.management_mask" placeholder="255.255.255.0" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="管理网关" required>
            <el-input v-model="modelValue.management_gateway" placeholder="10.10.1.254" />
          </el-form-item>
        </el-col>
      </el-row>
    </el-form>

    <h3 class="section-title">NTP / SNMP</h3>
    <el-form :model="modelValue" label-width="140px">
      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="NTP服务器1" required>
            <el-input v-model="modelValue.ntp_server1" placeholder="10.0.0.100" />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="NTP服务器2">
            <el-input v-model="modelValue.ntp_server2" placeholder="可选" />
          </el-form-item>
        </el-col>
      </el-row>
      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="SNMP团体名">
            <el-input v-model="modelValue.snmp_community" />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="Trap主机">
            <el-input v-model="modelValue.snmp_trap_host" placeholder="可选" />
          </el-form-item>
        </el-col>
      </el-row>
    </el-form>

    <h3 class="section-title">AAA认证</h3>
    <el-form :model="modelValue" label-width="140px">
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="本地用户名">
            <el-input v-model="modelValue.local_user" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="本地密码">
            <el-input v-model="modelValue.local_password" type="password" show-password />
          </el-form-item>
        </el-col>
      </el-row>
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="TACACS服务器1">
            <el-input v-model="modelValue.tacacs_server1" placeholder="可选" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="TACACS服务器2">
            <el-input v-model="modelValue.tacacs_server2" placeholder="可选" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="TACACS密钥">
            <el-input v-model="modelValue.tacacs_key" type="password" show-password placeholder="可选" />
          </el-form-item>
        </el-col>
      </el-row>
    </el-form>
  </div>
</template>

<script setup>
defineProps({
  modelValue: { type: Object, required: true },
  scene: { type: String, default: 'device_init' },
})
defineEmits(['update:modelValue', 'update:scene'])
</script>
