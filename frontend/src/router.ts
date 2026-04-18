import { createRouter, createWebHistory } from 'vue-router'

import BookUpload from './pages/BookUpload.vue'
import HistoryPage from './pages/HistoryPage.vue'
import HelpCenter from './pages/HelpCenter.vue'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: BookUpload },
    { path: '/history-page', component: HistoryPage },
    { path: '/help-center', component: HelpCenter },
  ],
})

