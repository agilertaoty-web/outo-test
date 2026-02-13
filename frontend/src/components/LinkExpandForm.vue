<template>
  <div>
    <el-form label-width="160px">
      <el-form-item label="扩容说明">
        <el-alert type="info" :closable="false">
          支持：新增链路、Eth-Trunk成员扩容、带宽升级
        </el-alert>
      </el-form-item>
    </el-form>

    <div v-for="(item, idx) in modelValue.items" :key="idx" class="expand-card">
      <div class="expand-header">
        <span>扩容项 #{{ idx + 1 }}</span>
        <el-button type="danger" link size="small" @click="removeItem(idx)">删除</el-button>
      </div>

      <el-form :model="item" label-width="160px" size="small">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="扩容类型">
              <el-select v-model="item.expand_type">
                <el-option label="新增链路" value="new_link" />
                <el-option label="Trunk成员扩容" value="trunk_member_add" />
                <el-option label="带宽升级" value="bandwidth_upgrade" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <!-- 新增链路 -->
        <div v-if="item.expand_type === 'new_link'">
          <h4 style="margin: 10px 0; color: #606266; font-size: 13px;">本端配置</h4>
          <el-row :gutter="20">
            <el-col :span="8">
              <el-form-item label="本端接口">
                <el-input v-model="item.local_interface" placeholder="10GE1/0/0" />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="本端IP">
                <el-input v-model="item.local_ip" placeholder="10.1.1.1" />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="掩码">
                <el-input v-model="item.local_mask" placeholder="255.255.255.252" />
              </el-form-item>
            </el-col>
          </el-row>

          <h4 style="margin: 10px 0; color: #606266; font-size: 13px;">对端信息</h4>
          <el-row :gutter="20">
            <el-col :span="8">
              <el-form-item label="对端设备名">
                <el-input v-model="item.remote_hostname" placeholder="PE2" />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="对端接口">
                <el-input v-model="item.remote_interface" placeholder="10GE1/0/1" />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="对端IP">
                <el-input v-model="item.remote_ip" placeholder="10.1.1.2" />
              </el-form-item>
            </el-col>
          </el-row>

          <el-row :gutter="20">
            <el-col :span="24">
              <el-form-item label="描述">
                <el-input v-model="item.description" placeholder="To-PE2-New-Link" />
              </el-form-item>
            </el-col>
          </el-row>
        </div>

        <!-- Trunk成员扩容 -->
        <div v-if="item.expand_type === 'trunk_member_add'">
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="Eth-Trunk ID">
                <el-select v-model="item.trunk_id" placeholder="选择已有Trunk">
                  <el-option v-for="trunk in ethTrunks" :key="trunk.trunk_id"
                    :label="`Eth-Trunk${trunk.trunk_id}`"
                    :value="trunk.trunk_id" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="新增成员接口">
                <el-input v-model="memberInput[idx]" placeholder="10GE3/0/0,10GE4/0/0"
                  @change="parseMember(item, idx)" />
              </el-form-item>
            </el-col>
          </el-row>
        </div>

        <!-- 带宽升级 -->
        <div v-if="item.expand_type === 'bandwidth_upgrade'">
          <el-row :gutter="20">
            <el-col :span="8">
              <el-form-item label="接口名">
                <el-input v-model="item.local_interface" placeholder="10GE1/0/0" />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="原带宽">
                <el-input v-model="item.old_bandwidth" placeholder="10GE" />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="新带宽">
                <el-input v-model="item.new_bandwidth" placeholder="100GE" />
              </el-form-item>
            </el-col>
          </el-row>
        </div>

        <!-- 协议联动 -->
        <h4 style="margin: 15px 0 10px; color: #606266; font-size: 13px;">协议联动</h4>
        <el-row :gutter="20">
          <el-col :span="6">
            <el-form-item label="ISIS">
              <el-switch v-model="item.isis_enable" />
            </el-form-item>
          </el-col>
          <el-col :span="6" v-if="item.isis_enable">
            <el-form-item label="ISIS Cost">
              <el-input-number v-model="item.isis_cost" :min="1" controls-position="right" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="MPLS LDP">
              <el-switch v-model="item.ldp_enable" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="BFD">
              <el-switch v-model="item.bfd_enable" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </div>

    <el-button type="primary" @click="addItem" style="margin-top: 15px;">+ 添加扩容项</el-button>

    <div v-if="modelValue.items.length === 0" class="empty-tip">
      暂无扩容配置，点击上方按钮添加
    </div>
  </div>
</template>

<script setup>
import { reactive } from 'vue'

const props = defineProps({
  modelValue: { type: Object, default: () => ({ items: [] }) },
  ethTrunks: { type: Array, default: () => [] },
})
const emit = defineEmits(['update:modelValue'])

const memberInput = reactive({})

function addItem() {
  props.modelValue.items.push({
    expand_type: 'new_link',
    local_interface: '',
    local_ip: '',
    local_mask: '255.255.255.252',
    remote_hostname: '',
    remote_interface: '',
    remote_ip: '',
    description: '',
    trunk_id: null,
    new_member_interfaces: [],
    old_bandwidth: '',
    new_bandwidth: '',
    isis_enable: true,
    isis_cost: 10,
    mpls_enable: true,
    ldp_enable: true,
    bfd_enable: true,
    bfd_min_tx: 100,
    bfd_min_rx: 100,
    bfd_multiplier: 3,
  })
}

function removeItem(idx) {
  props.modelValue.items.splice(idx, 1)
}

function parseMember(item, idx) {
  const raw = memberInput[idx] || ''
  item.new_member_interfaces = raw.split(',').map(s => s.trim()).filter(Boolean)
}
</script>

<style scoped>
.expand-card {
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  padding: 15px;
  margin-bottom: 15px;
  background: #fafafa;
}
.expand-header {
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
