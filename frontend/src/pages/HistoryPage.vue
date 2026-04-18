<template>
  <div class="page">
    <section class="hero glass-card">
      <h1 class="hero__title">转换历史中枢</h1>
      <p class="hero__subtitle">追踪每一次文档转换任务，快速下载成功结果，或对失败任务发起重试。</p>
    </section>

    <el-card class="card glass-card">
      <template #header>
        <div class="title">筛选与检索</div>
      </template>

      <div class="filters">
        <el-select v-model="status" class="filters__item" placeholder="状态（全部）" clearable>
          <el-option label="成功" value="success" />
          <el-option label="失败" value="fail" />
        </el-select>

        <el-select v-model="format" class="filters__item" placeholder="格式（全部）" clearable>
          <el-option label="PDF" value="pdf" />
          <el-option label="EPUB" value="epub" />
        </el-select>

        <el-input
          v-model="keyword"
          class="filters__search"
          placeholder="关键词（回车搜索）"
          clearable
          @keyup.enter="load(1)"
        />
      </div>
    </el-card>

    <el-card class="card card--table glass-card" v-loading="loading">
      <el-table class="table" :data="records">
        <el-table-column prop="file_name" label="文件名" min-width="320" />
        <el-table-column prop="file_format" label="格式" width="90" />
        <el-table-column prop="convert_time" label="转换时间" min-width="200">
          <template #default="{ row }">{{ row.convert_time || '-' }}</template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="110">
          <template #default="{ row }">
            <el-tag
              :type="row.status === 'success' ? 'success' : row.status === 'fail' ? 'danger' : 'warning'"
              effect="dark"
            >
              {{ row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" min-width="220">
          <template #default="{ row }">
            <div class="ops">
              <el-button class="btn cyber-button" size="small" type="primary" :disabled="row.status !== 'success' || !row.download_url" @click="download(row)">
                下载
              </el-button>
              <el-button class="btn cyber-button" size="small" :disabled="row.status !== 'fail'" @click="retry(row)">重试</el-button>
              <el-button class="btn" size="small" :disabled="!selectedIds.size" v-if="false">批量删除</el-button>
              <el-button class="btn cyber-button" size="small" type="danger" @click="remove(row)">删除</el-button>
            </div>
            <div v-if="row.error_msg" class="err">{{ row.error_msg }}</div>
            <div v-if="row.error_msg" class="retry-advice">
              <el-tag
                size="small"
                :type="row.error_category === 'user_fixable' ? 'warning' : 'danger'"
                effect="dark"
              >
                {{ row.error_category === 'user_fixable' ? '用户可修复' : '系统问题' }}
              </el-tag>
              <span class="hint retry-advice__text">
                {{ row.retry_advice || '建议稍后重试；若问题持续，请联系管理员排查。' }}
              </span>
            </div>
          </template>
        </el-table-column>
      </el-table>

      <div class="bottom">
        <el-button v-if="selectedIds.size > 0" class="btn cyber-button" type="danger" @click="removeSelected">批量删除</el-button>
        <el-pagination
          class="pager"
          background
          layout="prev, pager, next"
          :total="total"
          :page-size="pageSize"
          :current-page="page"
          @current-change="load"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '../lib/api'

type RecordRow = any

const status = ref<string | undefined>()
const format = ref<string | undefined>()
const keyword = ref('')

const loading = ref(false)
const records = ref<RecordRow[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const selectedIds = ref(new Set<string>())

async function load(p = page.value) {
  loading.value = true
  try {
    page.value = p
    const resp = await api.get('/api/v1/history', {
      params: {
        status: status.value || undefined,
        format: format.value || undefined,
        keyword: keyword.value || undefined,
        page: page.value,
        page_size: pageSize.value,
      },
    })
    const d = resp.data?.data
    records.value = d.records
    total.value = d.total
  } catch (e: any) {
    ElMessage.error(e?.message ? `操作失败：${e.message}` : '网络异常，请重试')
  } finally {
    loading.value = false
  }
}

function download(row: any) {
  const base = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '')
  const url = row.download_url?.startsWith('http') ? row.download_url : `${base}${row.download_url}`
  window.open(url, '_blank')
}

async function retry(row: any) {
  try {
    // 历史页仅提供“重新转换”的快捷入口：如果有 parse_file_path 则直接 convert，否则提示去上传页重新上传
    if (!row.parse_file_path) {
      ElMessage.warning('缺少解析文件路径，请回到上传页重新上传并转换')
      return
    }
    await api.post('/api/v1/convert', { parse_file_path: row.parse_file_path, file_id: row.file_id, custom_params: {} })
    ElMessage.success('已触发重试，请稍后刷新查看状态')
  } catch (e: any) {
    ElMessage.error(e?.message ? `操作失败：${e.message}` : '网络异常，请重试')
  }
}

async function remove(row: any) {
  await ElMessageBox.confirm('是否删除该记录？', '提示', { type: 'warning' })
  try {
    await api.delete(`/api/v1/history/${row.file_id}`)
    ElMessage.success('已删除')
    load()
  } catch (e: any) {
    ElMessage.error(e?.message ? `操作失败：${e.message}` : '网络异常，请重试')
  }
}

async function removeSelected() {
  await ElMessageBox.confirm('是否删除选中记录？', '提示', { type: 'warning' })
  try {
    const ids = Array.from(selectedIds.value)
    await Promise.all(ids.map((id) => api.delete(`/api/v1/history/${id}`)))
    selectedIds.value = new Set()
    ElMessage.success('已删除')
    load(1)
  } catch (e: any) {
    ElMessage.error(e?.message ? `操作失败：${e.message}` : '网络异常，请重试')
  }
}

onMounted(() => load(1))
</script>

<style scoped>
.hero {
  margin-bottom: var(--sp-3);
  padding: var(--sp-3);
  background: linear-gradient(120deg, rgba(20, 36, 62, 0.88), rgba(16, 27, 49, 0.72));
}
.hero__title {
  margin: 0;
  font-size: 28px;
}
.hero__subtitle {
  margin: 10px 0 0;
  color: var(--c-text-secondary);
}
.card {
  background: rgba(11, 22, 42, 0.9);
}
.card--table {
  margin-top: var(--sp-2);
}
.filters {
  display: flex;
  gap: var(--sp-1);
  align-items: center;
  flex-wrap: wrap;
}
.filters__item {
  width: 160px;
}
.filters__search {
  width: 320px;
}
.ops {
  display: flex;
  align-items: center;
  gap: var(--sp-1);
  flex-wrap: wrap;
}
.bottom {
  margin-top: var(--sp-2);
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--sp-1);
}
.pager {
  margin-left: auto;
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
.btn {
  border-radius: var(--radius-sm);
}

.card--table :deep(.el-table),
.card--table :deep(.el-table__expanded-cell) {
  background: transparent;
}
.card--table :deep(.el-table tr),
.card--table :deep(.el-table th.el-table__cell),
.card--table :deep(.el-table td.el-table__cell) {
  background: transparent;
}
.card--table :deep(.el-table th.el-table__cell) {
  color: #bed3ea;
  font-weight: 600;
}

@media (max-width: 768px) {
  .hero {
    padding: var(--sp-2);
  }
  .hero__title {
    font-size: 22px;
  }
  .filters__search {
    width: 100%;
  }
  .bottom {
    flex-direction: column;
    align-items: stretch;
  }
  .pager {
    margin-left: 0;
  }
}
</style>

