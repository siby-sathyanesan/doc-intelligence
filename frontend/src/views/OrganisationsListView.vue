<script setup lang="ts">
import { PencilIcon, PlusIcon, Trash2Icon } from '@lucide/vue'
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import {
  createOrganisation,
  deleteOrganisation,
  listOrganisations,
  updateOrganisation,
  type Organisation,
} from '@/api/organisations'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from '@/components/ui/tooltip'
import { ApiError, type PaginationMeta } from '@/lib/api'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const loading = ref(true)
const organisations = ref<Organisation[]>([])
const pagination = ref<PaginationMeta | null>(null)
const formError = ref('')
const dialogOpen = ref(false)
const editingUuid = ref<string | null>(null)
const formName = ref('')
const submitting = ref(false)
const deletingUuid = ref<string | null>(null)

const isAdmin = computed(() => auth.user?.role === 'admin')
const dialogIsEdit = computed(() => editingUuid.value !== null)

const currentPage = computed(() => {
  const p = Number(route.query.page)
  return Number.isFinite(p) && p >= 1 ? p : 1
})

async function load() {
  const token = auth.token
  if (!token) return
  loading.value = true
  formError.value = ''
  try {
    const result = await listOrganisations(token, { page: currentPage.value, per_page: 10 })
    organisations.value = result.items
    pagination.value = result.pagination
  } catch (err) {
    formError.value = err instanceof ApiError ? err.message : 'Failed to load organisations'
    organisations.value = []
    pagination.value = null
  } finally {
    loading.value = false
  }
}

function goToPage(page: number) {
  router.push({ name: 'organisations', query: { page: String(page) } })
}

function openCreateDialog() {
  editingUuid.value = null
  formName.value = ''
  formError.value = ''
  dialogOpen.value = true
}

function openEditDialog(org: Organisation) {
  editingUuid.value = org.uuid
  formName.value = org.name
  formError.value = ''
  dialogOpen.value = true
}

function closeDialog() {
  dialogOpen.value = false
  editingUuid.value = null
  formName.value = ''
}

async function onSubmitDialog() {
  const token = auth.token
  const name = formName.value.trim()
  if (!token || !name) return
  submitting.value = true
  formError.value = ''
  try {
    if (editingUuid.value) {
      await updateOrganisation(token, editingUuid.value, { name })
      closeDialog()
      await load()
    } else {
      const org = await createOrganisation(token, { name })
      closeDialog()
      await router.push({ name: 'organisation-detail', params: { organisationUuid: org.uuid } })
    }
  } catch (err) {
    formError.value = err instanceof ApiError ? err.message : 'Failed to save organisation'
  } finally {
    submitting.value = false
  }
}

async function onDelete(org: Organisation) {
  const token = auth.token
  if (!token) return
  if (!window.confirm(`Delete “${org.name}”? This cannot be undone.`)) return
  deletingUuid.value = org.uuid
  formError.value = ''
  try {
    await deleteOrganisation(token, org.uuid)
    await load()
  } catch (err) {
    formError.value = err instanceof ApiError ? err.message : 'Failed to delete organisation'
  } finally {
    deletingUuid.value = null
  }
}

onMounted(async () => {
  if (auth.isAuthenticated() && !auth.user) {
    await auth.loadUser()
  }
  await load()
})

watch(currentPage, () => {
  void load()
})
</script>

<template>
  <div class="mx-auto w-full max-w-3xl space-y-6">
    <div class="flex flex-wrap items-start justify-between gap-4">
      <div>
        <h1 class="text-2xl font-semibold tracking-tight">Organisations</h1>
        <p class="text-muted-foreground text-sm">Browse workspace organisations and their tags.</p>
      </div>
      <Button v-if="isAdmin" type="button" @click="openCreateDialog">
        <PlusIcon />
        Create organisation
      </Button>
    </div>

    <Dialog v-model:open="dialogOpen" @update:open="(open) => !open && closeDialog()">
      <DialogContent class="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>{{ dialogIsEdit ? 'Edit organisation' : 'Create organisation' }}</DialogTitle>
          <DialogDescription>
            {{
              dialogIsEdit
                ? 'Update the organisation name. The URL slug updates automatically.'
                : 'Platform admins can add a new organisation.'
            }}
          </DialogDescription>
        </DialogHeader>
        <form class="space-y-4" @submit.prevent="onSubmitDialog">
          <p v-if="formError" class="text-destructive text-sm">{{ formError }}</p>
          <div class="space-y-2">
            <Label for="org_name">Name</Label>
            <Input
              id="org_name"
              v-model="formName"
              autocomplete="organization"
              maxlength="200"
            />
          </div>
          <DialogFooter class="-mx-4 -mb-4 border-t-0 bg-transparent p-0 sm:flex-row sm:justify-end">
            <Button type="button" variant="outline" @click="closeDialog">Cancel</Button>
            <Button type="submit" :disabled="submitting || !formName.trim()">
              {{
                submitting
                  ? dialogIsEdit
                    ? 'Saving…'
                    : 'Creating…'
                  : dialogIsEdit
                    ? 'Save changes'
                    : 'Create organisation'
              }}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>

    <Card class="border-border shadow-sm">
      <CardHeader>
        <CardTitle>All organisations</CardTitle>
        <CardDescription>Select a row to manage or view tags.</CardDescription>
      </CardHeader>
      <CardContent class="space-y-4">
        <p v-if="formError && !dialogOpen" class="text-destructive text-sm">{{ formError }}</p>
        <p v-if="loading" class="text-muted-foreground text-sm">Loading…</p>
        <p v-else-if="!organisations.length" class="text-muted-foreground text-sm">
          No organisations yet.
        </p>
        <ul v-else class="divide-border divide-y rounded-md border">
          <li
            v-for="org in organisations"
            :key="org.uuid"
            class="flex items-center gap-2"
          >
            <RouterLink
              :to="{
                name: 'organisation-detail',
                params: { organisationUuid: org.uuid },
              }"
              class="hover:bg-muted/50 min-w-0 flex-1 px-4 py-3 transition-colors"
            >
              <p class="font-medium">{{ org.name }}</p>
              <p class="text-muted-foreground text-xs">{{ org.slug }}</p>
            </RouterLink>
            <div
              v-if="isAdmin"
              class="flex shrink-0 gap-1 pr-2"
            >
              <Tooltip>
                <TooltipTrigger as-child>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon-sm"
                    aria-label="Edit"
                    @click="openEditDialog(org)"
                  >
                    <PencilIcon />
                  </Button>
                </TooltipTrigger>
                <TooltipContent>Edit</TooltipContent>
              </Tooltip>
              <Tooltip>
                <TooltipTrigger as-child>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon-sm"
                    class="text-destructive hover:text-destructive"
                    aria-label="Delete"
                    :disabled="deletingUuid === org.uuid"
                    @click="onDelete(org)"
                  >
                    <Trash2Icon />
                  </Button>
                </TooltipTrigger>
                <TooltipContent>Delete</TooltipContent>
              </Tooltip>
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