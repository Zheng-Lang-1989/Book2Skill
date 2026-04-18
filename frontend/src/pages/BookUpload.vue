<template>
  <div class="page">
    <section class="hero glass-card">
      <div>
        <h1 class="hero__title">AI Book Conversion Hub</h1>
        <p class="hero__subtitle">上传文档、自动解析、生成 Skill 包。面向企业知识沉淀的高效转换工作台。</p>
      </div>
      <div class="hero__stats">
        <div class="stat-item">
          <div class="stat-item__label">总任务</div>
          <div class="stat-item__value">{{ files.length }}</div>
        </div>
        <div class="stat-item">
          <div class="stat-item__label">成功</div>
          <div class="stat-item__value stat-item__value--success">{{ successCount }}</div>
        </div>
        <div class="stat-item">
          <div class="stat-item__label">进行中</div>
          <div class="stat-item__value">{{ runningCount }}</div>
        </div>
        <div class="stat-item">
          <div class="stat-item__label">失败</div>
          <div class="stat-item__value stat-item__value--danger">{{ failedCount }}</div>
        </div>
      </div>
    </section>

    <div class="layout">
      <section class="upload-area">
        <div class="upload-area__inner">
          <el-card class="upload-card glass-card" v-loading="uploading">
            <el-upload
              class="upload"
              drag
              multiple
              :limit="10"
              :auto-upload="false"
              :show-file-list="false"
              accept=".pdf,.epub"
              :before-upload="beforePick"
              :on-change="onPick"
            >
              <div class="upload__icon" aria-hidden="true">⬡</div>
              <div class="upload__text">将 PDF / EPUB 拖拽到此区域</div>
              <div class="hint upload__hint">单文件 ≤100MB，批量 ≤10 个，上传后可一键批量转换</div>
            </el-upload>

            <div class="actions">
              <el-button class="btn cyber-button" type="primary" :disabled="picked.length === 0" :loading="uploading" @click="doUpload">
                上传
              </el-button>
              <el-button class="btn cyber-button" :disabled="files.length === 0" :loading="batching" @click="batchConvert">批量转换</el-button>
            </div>

            <div v-if="uploading" class="progress">
              <div class="hint">上传中：{{ uploadProgress }}%</div>
              <el-progress :percentage="uploadProgress" />
            </div>
          </el-card>
        </div>
      </section>

      <section class="table-area">
        <el-card class="table-card glass-card" v-loading="tableLoading">
          <template #header>
            <div class="table-head">
              <div class="title">任务矩阵</div>
              <div v-if="batching" class="hint">批量转换：已完成 {{ batchDone }}/{{ files.length }}</div>
            </div>
          </template>

          <el-table class="table" :data="files">
            <el-table-column prop="file_name" label="文件名" min-width="260" />
            <el-table-column label="大小" width="110">
              <template #default="{ row }">{{ formatBytes(row.file_size) }}</template>
            </el-table-column>
            <el-table-column prop="file_format" label="格式" width="90" />
            <el-table-column prop="upload_time" label="上传时间" min-width="200" />
            <el-table-column label="状态" width="120">
              <template #default="{ row }">
                <el-tag
                  :type="
                    row.status === 'success'
                      ? 'success'
                      : row.status === 'fail'
                      ? 'danger'
                      : row.status === 'converting' || row.status === 'parsing'
                      ? 'warning'
                      : 'info'
                  "
                  effect="dark"
                >
                  {{ row.status }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" min-width="320">
              <template #default="{ row }">
                <div class="row-actions">
                  <template v-if="row.status === 'parsing' || row.status === 'converting'">
                    <el-progress
                      class="row-progress"
                      :percentage="activeProgress(row)"
                      :status="row.status === 'fail' ? 'exception' : undefined"
                    />
                    <div class="hint">{{ stageText(row) }}</div>
                    <el-button class="btn cyber-button" size="small" @click="cancel(row)">取消转换</el-button>
                  </template>

                  <template v-else-if="row.status === 'success' && row.download_url">
                    <el-button class="btn cyber-button" size="small" type="primary" @click="download(row)">下载</el-button>
                  </template>

                  <template v-else>
                    <el-button class="btn cyber-button" size="small" type="primary" :loading="row._loading" @click="convertOne(row)">
                      立即转换
                    </el-button>
                  </template>
                </div>

                <div v-if="row.status === 'fail' && row.error_msg" class="err">{{ row.error_msg }}</div>
                <div v-if="row.status === 'fail' && row.error_msg" class="retry-advice">
                  <el-tag
                    size="small"
                    :type="row.error_category === 'user_fixable' ? 'warning' : 'danger'"
                    effect="dark"
                  >
                    {{ categoryText(row) }}
                  </el-tag>
                  <span class="hint retry-advice__text">{{ row.retry_advice || '请稍后重试，若持续失败请联系管理员。' }}</span>
                </div>
              </template>
            </el-table-column>
          </el-table>
        </el-card>

        <footer class="footer">
          <div class="hint">支持格式：PDF/EPUB ｜ 适配大文档批量处理</div>
          <div class="hint">转换流程：上传 → 解析 → Skill生成 → 下载</div>
          <div class="hint">限制：单文件最大 100MB，批量最多 10 个文件</div>
        </footer>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { api } from '../lib/api'

type FileRow = {
  file_id: string
  file_name: string
  file_format: string
  file_size: number
  upload_time: string
  status: 'pending' | 'parsing' | 'converting' | 'success' | 'fail' | 'cancelled'
  parse_progress: number
  convert_progress: number
  parse_file_path?: string | null
  skill_file_path?: string | null
  download_url?: string | null
  error_msg?: string | null
  error_category?: 'user_fixable' | 'system' | ''
  retry_advice?: string | null
  _loading?: boolean
}

const picked = ref<File[]>([])
const files = ref<FileRow[]>([])

const uploading = ref(false)
const uploadProgress = ref(0)
const batching = ref(false)
const batchDone = ref(0)
const tableLoading = ref(false)
const successCount = computed(() => files.value.filter((x) => x.status === 'success').length)
const failedCount = computed(() => files.value.filter((x) => x.status === 'fail').length)
const runningCount = computed(() => files.value.filter((x) => x.status === 'parsing' || x.status === 'converting').length)

const pollTimers = new Map<string, number>()

function beforePick(file: File) {
  const name = file.name.toLowerCase()
  const okType = name.endsWith('.pdf') || name.endsWith('.epub')
  if (!okType) {
    ElMessage.error('仅支持PDF/EPUB格式')
    return false
  }
  const max = 100 * 1024 * 1024
  if (file.size > max) {
    ElMessage.error('单个文件最大支持100MB')
    return false
  }
  if (picked.value.length >= 10) {
    ElMessage.error('批量最多支持10个文件')
    return false
  }
  return true
}

function onPick(f: any) {
  const raw = f?.raw as File | undefined
  if (!raw) return
  if (!beforePick(raw)) return
  picked.value.push(raw)
}

async function doUpload() {
  uploading.value = true
  uploadProgress.value = 0
  tableLoading.value = true
  try {
    const fd = new FormData()
    picked.value.forEach((f) => fd.append('files', f))
    const resp = await api.post('/api/v1/upload', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (evt) => {
        if (!evt.total) return
        uploadProgress.value = Math.min(100, Math.round((evt.loaded / evt.total) * 100))
      },
    })
    const list = (resp.data?.data || []) as any[]
    files.value = list.map(
      (x): FileRow => ({
        ...x,
        status: 'pending',
        parse_progress: 0,
        convert_progress: 0,
        parse_file_path: null,
        skill_file_path: null,
        download_url: null,
        error_msg: null,
        error_category: '',
        retry_advice: null,
      })
    )
    picked.value = []
    ElMessage.success('上传成功')
  } catch (e: any) {
    ElMessage.error(e?.message ? `操作失败：${e.message}` : '网络异常，请重试')
  } finally {
    uploading.value = false
    tableLoading.value = false
  }
}

async function convertOne(row: FileRow) {
  row._loading = true
  try {
    await startParse(row)
    await waitUntilParsed(row.file_id)
    await startConvert(row)
    await waitUntilConverted(row.file_id)
  } catch (e: any) {
    ElMessage.error(e?.message ? `操作失败：${e.message}` : '网络异常，请重试')
  } finally {
    row._loading = false
  }
}

async function startParse(row: FileRow) {
  await api.post('/api/v1/parse', { file_id: row.file_id })
  row.status = 'parsing'
  poll(row)
}

async function startConvert(row: FileRow) {
  if (!row.parse_file_path) throw new Error('解析文件不存在')
  await api.post('/api/v1/convert', { parse_file_path: row.parse_file_path, file_id: row.file_id, custom_params: {} })
  row.status = 'converting'
  poll(row)
}

async function cancel(row: FileRow) {
  try {
    await api.post('/api/v1/cancel', null, { params: { file_id: row.file_id } })
    row.status = 'cancelled'
    stopPoll(row.file_id)
    ElMessage.success('已取消')
  } catch (e: any) {
    ElMessage.error(e?.message ? `操作失败：${e.message}` : '网络异常，请重试')
  }
}

function download(row: FileRow) {
  const base = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '')
  const url = row.download_url?.startsWith('http') ? row.download_url : `${base}${row.download_url}`
  window.open(url, '_blank')
}

async function batchConvert() {
  batching.value = true
  batchDone.value = 0
  try {
    for (const r of files.value) {
      if (r.status === 'success') {
        batchDone.value += 1
        continue
      }
      await convertOne(r)
      if (r.status === 'success') batchDone.value += 1
    }
  } finally {
    batching.value = false
  }
}

function poll(row: FileRow) {
  stopPoll(row.file_id)
  const id = window.setInterval(async () => {
    try {
      const resp = await api.get('/api/v1/progress', { params: { file_id: row.file_id } })
      const d = resp.data?.data
      row.status = d.status
      row.parse_progress = d.parse_progress
      row.convert_progress = d.convert_progress
      row.parse_file_path = d.parse_file_path
      row.skill_file_path = d.skill_file_path
      row.download_url = d.download_url
      row.error_msg = d.error_msg
      row.error_category = d.error_category || ''
      row.retry_advice = d.retry_advice || ''
      if (row.status === 'success' || row.status === 'fail' || row.status === 'cancelled' || (row.status === 'pending' && row.parse_progress === 100)) {
        stopPoll(row.file_id)
      }
    } catch (e: any) {
      row.error_msg = e?.message || '网络异常，请重试'
      stopPoll(row.file_id)
    }
  }, 800)
  pollTimers.set(row.file_id, id)
}

function stopPoll(fileId: string) {
  const t = pollTimers.get(fileId)
  if (t) window.clearInterval(t)
  pollTimers.delete(fileId)
}

async function waitUntilParsed(fileId: string) {
  for (let i = 0; i < 240; i++) {
    const resp = await api.get('/api/v1/progress', { params: { file_id: fileId } })
    const d = resp.data?.data
    const row = files.value.find((x) => x.file_id === fileId)
    if (row) {
      row.status = d.status
      row.parse_progress = d.parse_progress
      row.parse_file_path = d.parse_file_path
      row.error_msg = d.error_msg
      row.error_category = d.error_category || ''
      row.retry_advice = d.retry_advice || ''
    }
    if (d.status === 'pending' && d.parse_progress === 100 && d.parse_file_path) return
    if (d.status === 'fail' || d.status === 'cancelled') throw new Error(d.error_msg || '操作失败')
    await sleep(500)
  }
  throw new Error('操作超时')
}

async function waitUntilConverted(fileId: string) {
  for (let i = 0; i < 360; i++) {
    const resp = await api.get('/api/v1/progress', { params: { file_id: fileId } })
    const d = resp.data?.data
    const row = files.value.find((x) => x.file_id === fileId)
    if (row) {
      row.status = d.status
      row.convert_progress = d.convert_progress
      row.skill_file_path = d.skill_file_path
      row.download_url = d.download_url
      row.error_msg = d.error_msg
      row.error_category = d.error_category || ''
      row.retry_advice = d.retry_advice || ''
    }
    if (d.status === 'success' && d.convert_progress === 100) return
    if (d.status === 'fail' || d.status === 'cancelled') throw new Error(d.error_msg || '操作失败')
    await sleep(500)
  }
  throw new Error('操作超时')
}

function sleep(ms: number) {
  return new Promise((r) => setTimeout(r, ms))
}

function activeProgress(row: FileRow) {
  return row.status === 'converting' || row.status === 'success' ? row.convert_progress : row.parse_progress
}

function stageText(row: FileRow) {
  if (row.status === 'parsing') return '解析中'
  if (row.status === 'converting') return '转换中'
  return ''
}

function categoryText(row: FileRow) {
  if (row.error_category === 'user_fixable') return '用户可修复'
  if (row.error_category === 'system') return '系统问题'
  return '未分类'
}

function formatBytes(n: number) {
  if (!n) return '-'
  const kb = 1024
  const mb = kb * 1024
  if (n >= mb) return `${(n / mb).toFixed(1)}MB`
  if (n >= kb) return `${(n / kb).toFixed(1)}KB`
  return `${n}B`
}

onBeforeUnmount(() => {
  for (const id of pollTimers.values()) window.clearInterval(id)
  pollTimers.clear()
})
</script>

<style scoped>
.hero {
  margin-bottom: var(--sp-3);
  padding: var(--sp-3);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-3);
  background: linear-gradient(120deg, rgba(18, 35, 63, 0.9), rgba(16, 27, 49, 0.75));
}
.hero__title {
  margin: 0;
  font-size: 30px;
  line-height: 1.15;
}
.hero__subtitle {
  margin: 10px 0 0;
  color: var(--c-text-secondary);
  max-width: 680px;
}
.hero__stats {
  display: grid;
  grid-template-columns: repeat(2, minmax(108px, 1fr));
  gap: 10px;
  min-width: 280px;
}
.stat-item {
  padding: 12px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--c-border);
  background: rgba(12, 24, 45, 0.76);
}
.stat-item__label {
  font-size: var(--fz-hint);
  color: var(--c-text-secondary);
}
.stat-item__value {
  margin-top: 4px;
  font-size: 24px;
  font-weight: var(--fw-bold);
}
.stat-item__value--success {
  color: var(--c-success);
}
.stat-item__value--danger {
  color: var(--c-danger);
}

.layout {
  display: grid;
  grid-template-rows: auto 1fr;
  gap: var(--sp-3);
}

.upload-area {
  min-height: 60vh;
  display: grid;
  place-items: center;
}
.upload-area__inner {
  width: 100%;
  display: grid;
  place-items: center;
}
.upload-card {
  width: min(var(--upload-card-w), 100%);
  background: rgba(11, 23, 43, 0.88);
}

.upload :deep(.el-upload-dragger) {
  padding: var(--sp-4) var(--sp-3);
  border: 1px dashed rgba(121, 154, 191, 0.42);
  border-radius: var(--radius-md);
  background: linear-gradient(180deg, rgba(20, 37, 66, 0.62), rgba(10, 20, 38, 0.7));
  transition: all 0.25s ease;
}
.upload :deep(.el-upload-dragger:hover) {
  border-color: var(--c-primary);
  box-shadow: inset 0 0 0 1px rgba(86, 204, 255, 0.2), 0 0 24px rgba(86, 204, 255, 0.18);
}
.upload :deep(.el-upload-dragger.is-dragover) {
  border-color: var(--c-primary);
}

.upload__icon {
  width: 56px;
  height: 56px;
  display: grid;
  place-items: center;
  font-size: 24px;
  margin: 0 auto var(--sp-2);
  border-radius: 14px;
  color: var(--c-primary);
  background: rgba(86, 204, 255, 0.13);
  box-shadow: 0 0 18px rgba(86, 204, 255, 0.22);
}
.upload__text {
  font-weight: var(--fw-bold);
  font-size: 16px;
}
.upload__hint {
  margin-top: var(--sp-1);
}

.actions {
  margin-top: var(--sp-2);
  display: flex;
  gap: var(--sp-1);
}
.progress {
  margin-top: var(--sp-2);
}

.table-card {
  background: rgba(10, 19, 36, 0.9);
}
.table-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--sp-2);
}
.row-actions {
  display: flex;
  align-items: center;
  gap: var(--sp-1);
  flex-wrap: wrap;
}
.row-progress {
  min-width: 180px;
}
.err {
  margin-top: var(--sp-1);
  color: var(--c-danger);
  font-size: var(--fz-hint);
}
.retry-advice {
  margin-top: 6px;
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.retry-advice__text {
  color: #f3d9df;
}

.footer {
  margin-top: var(--sp-2);
  padding: 0 var(--sp-1);
  display: grid;
  gap: 4px;
}

.btn {
  border-radius: var(--radius-sm);
}

.table-area :deep(.el-table),
.table-area :deep(.el-table__expanded-cell) {
  background: transparent;
}
.table-area :deep(.el-table tr),
.table-area :deep(.el-table th.el-table__cell),
.table-area :deep(.el-table td.el-table__cell) {
  background: transparent;
}
.table-area :deep(.el-table th.el-table__cell) {
  color: #bed3ea;
  font-weight: 600;
}
.table-area :deep(.el-progress__text) {
  color: var(--c-text);
}

@media (max-width: 768px) {
  .hero {
    padding: var(--sp-2);
    flex-direction: column;
    align-items: flex-start;
  }
  .hero__title {
    font-size: 24px;
  }
  .hero__stats {
    width: 100%;
    min-width: 0;
  }
  .page {
    padding: var(--sp-2) var(--sp-2);
  }
}
</style>

