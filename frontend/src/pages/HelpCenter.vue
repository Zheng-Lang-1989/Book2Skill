<template>
  <div class="page">
    <section class="hero glass-card">
      <h1 class="hero__title">帮助中心</h1>
      <p class="hero__subtitle">快速掌握上传、转换与下载流程，提升团队知识资产产出效率。</p>
    </section>

    <el-card class="card glass-card">
      <template #header>
        <div class="title">使用指南</div>
      </template>

      <div class="doc">
        <section class="section glass-card-mini">
          <div class="section__title">支持的文件格式</div>
          <div class="section__body">
            <ul>
              <li>PDF（≤100MB）</li>
              <li>EPUB（≤100MB）</li>
            </ul>
          </div>
        </section>

        <section class="section glass-card-mini">
          <div class="section__title">上传 / 转换流程</div>
          <div class="section__body">
            <ol>
              <li>上传书籍文件（拖拽或点击选择）</li>
              <li>转换为 Skill（系统自动解析并转换）</li>
              <li>下载（单文件或批量 ZIP）</li>
            </ol>
          </div>
        </section>

        <section class="section glass-card-mini">
          <div class="section__title">常见问题</div>
          <div class="section__body">
            <ul>
              <li>格式错误：提示“仅支持PDF/EPUB格式”时，请确认文件后缀。</li>
              <li>文件过大：提示“单个文件最大支持100MB”时，请更换文件或拆分后再上传。</li>
              <li>网络异常：提示“网络异常，请重试”时，请检查网络并重新操作。</li>
            </ul>
          </div>
        </section>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts"></script>

<style scoped>
.hero {
  margin-bottom: var(--sp-3);
  padding: var(--sp-3);
  background: linear-gradient(120deg, rgba(18, 35, 63, 0.9), rgba(16, 27, 49, 0.72));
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
.doc {
  line-height: 1.6;
  color: var(--c-text);
}
.section + .section {
  margin-top: var(--sp-3);
}
.glass-card-mini {
  border-radius: var(--radius-md);
  border: 1px solid var(--c-border);
  background: rgba(13, 25, 46, 0.78);
  padding: var(--sp-2);
}
.section__title {
  font-weight: var(--fw-bold);
  margin-bottom: var(--sp-1);
}
.section__body {
  color: var(--c-text-secondary);
  font-size: var(--fz-body);
}
ul,
ol {
  margin: 0;
  padding-left: 18px;
}

@media (max-width: 768px) {
  .hero {
    padding: var(--sp-2);
  }
  .hero__title {
    font-size: 22px;
  }
}
</style>

