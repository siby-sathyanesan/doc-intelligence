<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  approveJoinRequest,
  listJoinRequests,
  rejectJoinRequest,
  type JoinRequest,
} from '@/api/organisations'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { ApiError, type PaginationMeta } from '@/lib/api'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const loading = ref(true)
const formError = ref('')
const requests = ref<JoinRequest[]>([])
const pagination = ref<PaginationMeta | null>(null)
const actingUuid = ref<string | null>(null)

const page = computed(() => {
  const p = Number(route.query.page)
  return Number.isFinite(p) && p >= 1 ? p : 1
})

async function load() {
  const token = auth.token
  if (!token) return
  loading.value = true
  formError.value = ''
  try {
    const result = await listJoinRequests(token, {
      page: page.value,
      per_page: 10,
      status: 'pending',
    })
    requests.value = result.items
    pagination.value = result.pagination
  } catch (err) {
    formError.value = err instanceof ApiError ? err.message : 'Failed to load join requests'
    requests.value = []
    pagination.value = null
  } finally {
    loading.value = false
  }
}

function goToPage(next: number) {
  router.push({ name: 'join-requests', query: { page: String(next) } })
}

async function onApprove(requestUuid: string) {
  const token = auth.token
  if (!token) return
  actingUuid.value = requestUuid
  formError.value = ''
  try {
    await approveJoinRequest(token, requestUuid)
    await load()
  } catch (err) {
    formError.value = err instanceof ApiError ? err.message : 'Failed to approve'
  } finally {
    actingUuid.value = null
  }
}

async function onReject(requestUuid: string) {
  const token = auth.token
  if (!token) return
  actingUuid.value = requestUuid
  formError.value = ''
  try {
    await rejectJoinRequest(token, requestUuid)
    await load()
  } catch (err) {
    formError.value = err instanceof ApiError ? err.message : 'Failed to reject'
  } finally {
    actingUuid.value = null
  }
}

onMounted(async () => {
  if (auth.isAuthenticated() && !auth.user) {
    await auth.loadUser()
  }
  await load()
})

watch(page, () => {
  void load()
})
</script>

<template>
  <div class="mx-auto w-full max-w-3xl space-y-6">
    <div>
      <h1 class="text-2xl font-semibold tracking-tight">Join requests</h1>
      <p class="text-muted-foreground text-sm">Pending requests to join organisations.</p>
    </div>

    <p v-if="loading" class="text-muted-foreground text-sm">Loading…</p>
    <p v-if="formError" class="text-destructive text-sm">{{ formError }}</p>

    <Card class="border-border shadow-sm">
      <CardHeader>
        <CardTitle>Pending</CardTitle>
        <CardDescription>Approve to add the user as a member of the organisation.</CardDescription>
      </CardHeader>
      <CardContent class="space-y-4">
        <p v-if="!loading && !requests.length" class="text-muted-foreground text-sm">
          No pending join requests.
        </p>
        <ul v-else class="divide-border divide-y rounded-md border">
          <li
            v-for="row in requests"
            :key="row.uuid"
            class="flex flex-wrap items-center justify-between gap-3 px-4 py-3"
          >
            <div class="min-w-0">
              <p class="font-medium">{{ row.user_email }}</p>
              <p class="text-muted-foreground text-sm">{{ row.organisation_name }}</p>
            </div>
            <div class="flex shrink-0 gap-2">
              <Button
                type="button"
                size="sm"
                :disabled="actingUuid === row.uuid"
                @click="onApprove(row.uuid)"
              >
                Approve
              </Button>
              <Button
                type="button"
                variant="outline"
                size="sm"
                :disabled="actingUuid === row.uuid"
                @click="onReject(row.uuid)"
              >
                Reject
              </Button>
            </div>
          </li>
        </ul>
        <div
          v-if="pagination && pagination.total_pages > 1"
          class="flex items-center justify-between gap-4 text-sm"
        >
          <span class="text-muted-foreground">
            Page {{ pagination.current_page }} of {{ pagination.total_pages }}
          </span>
          <div class="flex gap-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              :disabled="pagination.current_page <= 1 || loading"
              @click="goToPage(pagination.current_page - 1)"
            >
              Previous
            </Button>
            <Button
              type="button"
              variant="outline"
              size="sm"
              :disabled="pagination.current_page >= pagination.total_pages || loading"
              @click="goToPage(pagination.current_page + 1)"
            >
              Next
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  </div>
</template>