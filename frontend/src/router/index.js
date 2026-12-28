import { createRouter, createWebHistory } from 'vue-router'

import LoginView from '../views/LoginView.vue'
import RegisterView from '../views/RegisterView.vue'
import ResetPasswordView from '../views/ResetPasswordView.vue'
import HomeView from '../views/HomeView.vue'
import AddView from '../views/AddView.vue'
import StatsView from '../views/StatsView.vue'
import ProfileView from '../views/ProfileView.vue'
import ImportView from '../views/ImportView.vue'
import CoupleView from '../views/CoupleView.vue'

const router = createRouter({
  history: createWebHistory('/'),
  routes: [
    { path: '/login', name: 'login', component: LoginView, meta: { public: true } },
    { path: '/register', name: 'register', component: RegisterView, meta: { public: true } },
    { path: '/reset-password', name: 'reset-password', component: ResetPasswordView, meta: { public: true } },
    { path: '/', name: 'home', component: HomeView },
    { path: '/add', name: 'add', component: AddView },
    { path: '/stats', name: 'stats', component: StatsView },
    { path: '/import', name: 'import', component: ImportView },
    { path: '/couple', name: 'couple', component: CoupleView },
    { path: '/profile', name: 'profile', component: ProfileView },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach((to) => {
  const token = localStorage.getItem('ledger_token')
  if (!to.meta.public && !token) {
    return { name: 'login' }
  }
  if (
    (to.name === 'login' || to.name === 'register' || to.name === 'reset-password') &&
    token
  ) {
    return { name: 'home' }
  }
  return true
})

export default router
