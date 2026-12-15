import { createRouter, createWebHistory } from 'vue-router'
import AppShell from '@/components/AppShell.vue'
import DashboardView from '@/views/DashboardView.vue'
import JoinRequestsView from '@/views/JoinRequestsView.vue'
import DocumentDetailView from '@/views/DocumentDetailView.vue'
import DocumentsListView from '@/views/DocumentsListView.vue'
import OrganisationDetailView from '@/views/OrganisationDetailView.vue'
import OrganisationsListView from '@/views/OrganisationsListView.vue'
import LoginView from '@/views/LoginView.vue'
import RegisterView from '@/views/RegisterView.vue'
import VerifyEmailView from '@/views/VerifyEmailView.vue'
import NotFoundView from '@/views/NotFoundView.vue'
import { useAuthStore } from '@/stores/auth'

const guestNames = new Set(['login', 'register', 'verify'])

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      component: AppShell,
      meta: { requiresAuth: true },
      children: [
        { path: '', redirect: { name: 'dashboard' } },
        { path: 'dashboard', name: 'dashboard', component: DashboardView },
        { path: 'organisations', name: 'organisations', component: OrganisationsListView },
        {
          path: 'organisations/:organisationUuid',
          name: 'organisation-detail',
          component: OrganisationDetailView,
        },
        { path: 'join-requests', name: 'join-requests', component: JoinRequestsView },
        { path: 'documents', name: 'documents', component: DocumentsListView },
        {
          path: 'documents/:documentUuid',
          name: 'document-detail',
          component: DocumentDetailView,
        },
      ],
    },
    { path: '/login', name: 'login', component: LoginView },
    { path: '/register', name: 'register', component: RegisterView },
    { path: '/verify', name: 'verify', component: VerifyEmailView },
    { path: '/:pathMatch(.*)*', name: 'not-found', component: NotFoundView },
  ],
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  const name = to.name as string | undefined

  if (name && guestNames.has(name) && auth.isAuthenticated()) {
    return { name: 'dashboard' }
  }

  if (to.meta.requiresAuth && !auth.isAuthenticated()) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }

  if (to.meta.requiresAuth && auth.isAuthenticated() && !auth.user) {
    await auth.loadUser()
    if (!auth.isAuthenticated()) {
      return { name: 'login', query: { redirect: to.fullPath } }
    }
  }

  return true
})