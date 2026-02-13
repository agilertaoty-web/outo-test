<template>
  <div>
    <div v-if="!result && !loading" class="empty-tip">
      <p>所有参数已就绪，点击下方「生成配置脚本」按钮开始生成。</p>
      <p style="color: #909399; font-size: 13px; margin-top: 10px;">
        生成后可按模块查看、复制或下载完整配置文件。
      </p>
    </div>

    <div v-if="loading" class="loading-tip">
      <el-icon class="is-loading" :size="24"><Loading /></el-icon>
      <span>正在生成配置脚本...</span>
    </div>

    <div v-if="result">
      <!-- 操作栏 -->
      <div class="toolbar">
        <el-radio-group v-model="viewMode" size="small">
          <el-radio-button value="full">完整配置</el-radio-button>
          <el-radio-button value="basic">Layer1 基础</el-radio-button>
          <el-radio-button value="interface">Layer2 接口</el-radio-button>
          <el-radio-button value="protocol">Layer3 协议</el-radio-button>
          <el-radio-button value="service" v-if="result.sections.service">Layer4 业务</el-radio-button>
        </el-radio-group>
        <div class="toolbar-right">
          <el-button type="primary" size="small" @click="copyConfig">复制到剪贴板</el-button>
          <el-button type="success" size="small" @click="downloadConfig">下载 .cfg 文件</el-button>
        </div>
      </div>

      <!-- 配置预览 -->
      <div class="config-preview">
        <pre><code>{{ displayConfig }}</code></pre>
      </div>

      <div class="config-stats">
        <el-tag type="info">总行数: {{ lineCount }}</el-tag>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { Loading } from '@element-plus/icons-vue'

const props = defineProps({
  result: { type: Object, default: null },
  loading: { type: Boolean, default: false },
})

const viewMode = ref('full')

const displayConfig = computed(() => {
  if (!props.result) return ''
  if (viewMode.value === 'full') return props.result.full_config
  return props.result.sections[viewMode.value] || ''
})

const lineCount = computed(() => {
  if (!props.result) return 0
  return props.result.full_config.split('\n').length
})

async function copyConfig() {
  try {
    await navigator.clipboard.writeText(displayConfig.value)
    ElMessage.success('已复制到剪贴板')
  } catch {
    // 降级方案
    const ta = document.createElement('textarea')
    ta.value = displayConfig.value
    document.body.appendChild(ta)
    ta.select()
    document.execCommand('copy')
    document.body.removeChild(ta)
    ElMessage.success('已复制到剪贴板')
  }
}

function downloadConfig() {
  const blob = new Blob([props.result.full_config], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = 'config.cfg'
  a.click()
  URL.revokeObjectURL(url)
  ElMessage.success('文件下载中...')
}
</script>

<style scoped>
.empty-tip {
  text-align: center;
  padding: 60px 0;
  color: #606266;
}
.loading-tip {
  text-align: center;
  padding: 60px 0;
  color: #409eff;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  font-size: 16px;
}
.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
  flex-wrap: wrap;
  gap: 10px;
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
