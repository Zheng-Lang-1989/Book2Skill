<template>
  <div class="app">
    <div class="bg-glow bg-glow--left"></div>
    <div class="bg-glow bg-glow--right"></div>
    <header class="topbar">
      <div class="topbar__inner container">
        <div class="brand">
          <span class="brand__dot"></span>
          <span class="brand__title">Book2Skill Quantum Console</span>
        </div>
        <nav class="nav">
          <router-link class="nav__item" to="/">控制台</router-link>
          <router-link class="nav__item" to="/history-page">历史记录</router-link>
          <router-link class="nav__item" to="/help-center">帮助中心</router-link>
        </nav>
      </div>
    </header>

    <main class="content">
      <div class="container">
        <router-view />
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
</script>

<style scoped>
.app {
  min-height: 100vh;
  position: relative;
  overflow: hidden;
}
.topbar {
  position: sticky;
  top: 0;
  z-index: 10;
  height: var(--header-h);
  background: rgba(6, 11, 24, 0.7);
  border-bottom: 1px solid var(--c-border);
  backdrop-filter: blur(12px);
}
.topbar__inner {
  height: var(--header-h);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 var(--sp-2);
}
.brand {
  display: flex;
  align-items: center;
  gap: 10px;
}
.brand__dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: linear-gradient(120deg, var(--c-primary), var(--c-accent));
  box-shadow: 0 0 18px var(--c-glow);
}
.brand__title {
  font-size: var(--fz-title);
  font-weight: var(--fw-bold);
  letter-spacing: 0.4px;
}
.nav {
  display: flex;
  align-items: center;
  gap: var(--sp-1);
}
.nav__item {
  color: var(--c-text-secondary);
  padding: 8px 14px;
  border-radius: 999px;
  border: 1px solid transparent;
  font-size: var(--fz-body);
  transition: all 0.25s ease;
}
.nav__item:hover,
.nav__item.router-link-exact-active {
  color: var(--c-primary);
  border-color: rgba(86, 204, 255, 0.35);
  background: rgba(25, 44, 79, 0.45);
  box-shadow: 0 0 18px rgba(86, 204, 255, 0.15);
}
.content {
  padding-top: var(--sp-3);
  position: relative;
  z-index: 2;
}
.bg-glow {
  position: fixed;
  pointer-events: none;
  z-index: 0;
  width: 540px;
  height: 540px;
  border-radius: 50%;
  filter: blur(72px);
  opacity: 0.35;
}
.bg-glow--left {
  left: -180px;
  top: -220px;
  background: rgba(86, 204, 255, 0.55);
}
.bg-glow--right {
  right: -220px;
  bottom: -260px;
  background: rgba(155, 123, 255, 0.55);
}

@media (max-width: 820px) {
  .topbar {
    height: auto;
  }
  .topbar__inner {
    min-height: var(--header-h);
    padding-top: 8px;
    padding-bottom: 8px;
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
  }
  .nav {
    width: 100%;
    overflow-x: auto;
  }
  .nav__item {
    white-space: nowrap;
  }
}

@media (max-width: 520px) {
  .brand__title {
    font-size: 16px;
  }
}
</style>

