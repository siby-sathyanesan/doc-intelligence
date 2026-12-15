<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import {
  createTag,
  deleteTag,
  getMyJoinStatus,
  getOrganisation,
  listTags,
  requestJoin,
  updateTag,
  type MyOrganisationJoinStatus,
  type Organisation,
  type Tag,
} from '@/api/organisations'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { ApiError, type PaginationMeta } from '@/lib/api'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const organisationUuid = computed(() => route.params.organisationUuid as string)
const isAdmin = computed(() => auth.user?.role === 'admin')
const joinStatus = ref<MyOrganisationJoinStatus | null>(null)
const requestingJoin = ref(false)

const isMember = computed(() => joinStatus.value?.membership_role != null)
const canRequestJoin = computed(
  () =>
    !isAdmin.value &&
    !isMember.value &&
    joinStatus.value?.request_status !== 'pending',
)
const joinStatusLabel = computed(() => {
  if (!joinStatus.value) return ''
  if (joinStatus.value.membership_role) {
    return `You are a ${joinStatus.value.membership_role} of this organisation.`
  }
  if (joinStatus.value.request_status === 'pending') {
    return 'Your join request is pending approval.'
  }
  if (joinStatus.value.request_status === 'rejected') {
    return 'Your previous join request was rejected.'
  }
  return 'You are not a member of this organisation.'
})
const canViewTags = computed(() => isAdmin.value || isMember.value)

const loading = ref(true)
const organisation = ref<Organisation | null>(null)
const tags = ref<Tag[]>([])
const pagination = ref<PaginationMeta | null>(null)
const formError = ref('')

const tagPage = computed(() => {
  const p = Number(route.query.page)
  return Number.isFinite(p) && p >= 1 ? p : 1
})

const newTagName = ref('')
const newTagDescription = ref('')
const creating = ref(false)

const editingUuid = ref<string | null>(null)
const editName = ref('')
const editDescription = ref('')
const saving = ref(false)
const deletingUuid = ref<string | null>(null)

async function loadOrganisation() {
  const token = auth.token
  if (!token) return
  organisation.value = await getOrganisation(token, organisationUuid.value)
}

async function loadJoinStatus() {
  const token = auth.token
  if (!token) return
  joinStatus.value = await getMyJoinStatus(token, organisationUuid.value)
}

async function loadTags() {
  const token = auth.token
  if (!token || !canViewTags.value) return
  const result = await listTags(token, organisationUuid.value, {
    page: tagPage.value,
    per_page: 10,
  })
  tags.value = result.items
  pagination.value = result.pagination
}

async function load() {
  const token = auth.token
  if (!token) return
  loading.value = true
  formError.value = ''
  try {
    await loadOrganisation()
    await loadJoinStatus()
    if (canViewTags.value) {
      await loadTags()
    } else {
      tags.value = []
      pagination.value = null
    }
  } catch (err) {
    formError.value = err instanceof ApiError ? err.message : 'Failed to load organisation'
    organisation.value = null
    joinStatus.value = null
    tags.value = []
    pagination.value = null
  } finally {
    loading.value = false
  }
}

function goToTagPage(page: number) {
  router.push({
    name: 'organisation-detail',
    params: { organisationUuid: organisationUuid.value },
    query: { page: String(page) },
  })
}

function startEdit(tag: Tag) {
  editingUuid.value = tag.uuid
  editName.value = tag.name
  editDescription.value = tag.description
}

function cancelEdit() {
  editingUuid.value = null
}

async function onCreateTag() {
  const token = auth.token
  const name = newTagName.value.trim()
  if (!token || !name) return
  creating.value = true
  formError.value = ''
  try {
    await createTag(token, organisationUuid.value, {
      name,
      description: newTagDescription.value.trim(),
    })
    newTagName.value = ''
    newTagDescription.value = ''
    await loadTags()
  } catch (err) {
    formError.value = err instanceof ApiError ? err.message : 'Failed to create tag'
  } finally {
    creating.value = false
  }
}

async function onSaveTag() {
  const token = auth.token
  const uuid = editingUuid.value
  const name = editName.value.trim()
  if (!token || !uuid || !name) return
  saving.value = true
  formError.value = ''
  try {
    await updateTag(token, uuid, {
      name,
      description: editDescription.value.trim(),
    })
    editingUuid.value = null
    await loadTags()
  } catch (err) {
    formError.value = err instanceof ApiError ? err.message : 'Failed to update tag'
  } finally {
    saving.value = false
  }
}

async function onRequestJoin() {
  const token = auth.token
  if (!token) return
  requestingJoin.value = true
  formError.value = ''
  try {
    await requestJoin(token, organisationUuid.value)
    await loadJoinStatus()
    await auth.loadUser()
  } catch (err) {
    formError.value = err instanceof ApiError ? err.message : 'Failed to request join'
  } finally {
    requestingJoin.value = false
  }
}

async function onDeleteTag(tagUuid: string) {
  const token = auth.token
  if (!token) return
  if (!window.confirm('Delete this tag?')) return
  deletingUuid.value = tagUuid
  formError.value = ''
  try {
    await deleteTag(token, tagUuid)
    if (editingUuid.value === tagUuid) {
      editingUuid.value = null
    }
    await loadTags()
  } catch (err) {
    formError.value = err instanceof ApiError ? err.message : 'Failed to delete tag'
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

watch([organisationUuid, tagPage], () => {
  void load()
})
</script>

<template>
  <div class="mx-auto w-full max-w-3xl space-y-6">
    <div class="flex items-center gap-2 text-sm">
      <RouterLink
        :to="{ name: 'organisations' }"
        class="text-muted-foreground hover:text-foreground"
      >
        ← Organisations
      </RouterLink>
    </div>

    <div>
      <h1 class="text-2xl font-semibold tracking-tight">
        {{ organisation?.name ?? 'Organisation' }}
      </h1>
      <p
        v-if="organisation"
        class="text-muted-foreground text-sm"
      >
        {{ organisation.slug }}
      </p>
    </div>

    <p
      v-if="loading"
      class="text-muted-foreground text-sm"
    >
      Loading…
    </p>
    <p
      v-if="formError"
      class="text-destructive text-sm"
    >
      {{ formError }}
    </p>

    <Card
      v-if="organisation && !loading && !isAdmin"
      class="border-border shadow-sm"
    >
      <CardHeader>
        <CardTitle>Membership</CardTitle>
        <CardDescription>{{ joinStatusLabel }}</CardDescription>
      </CardHeader>
      <CardContent v-if="canRequestJoin">
        <Button
          type="button"
          :disabled="requestingJoin"
          @click="onRequestJoin"
        >
          {{ requestingJoin ? 'Sending…' : 'Request to join' }}
        </Button>
      </CardContent>
    </Card>

    <Card
      v-if="organisation && isAdmin && !loading"
      class="border-border shadow-sm"
    >
      <CardHeader>
        <CardTitle>Add tag</CardTitle>
        <CardDescription>Tags group documents within this organisation.</CardDescription>
      </CardHeader>
      <form @submit.prevent="onCreateTag">
        <CardContent class="space-y-4">
          <div class="space-y-2">
            <Label for="tag_name">Name</Label>
            <Input
              id="tag_name"
              v-model="newTagName"
              maxlength="200"
            />
          </div>
          <div class="space-y-2">
            <Label for="tag_description">Description</Label>
            <Input
              id="tag_description"
              v-model="newTagDescription"
              maxlength="500"
            />
          </div>
          <Button
            type="submit"
            :disabled="creating || !newTagName.trim()"
          >
            {{ creating ? 'Adding…' : 'Add tag' }}
          </Button>
        </CardContent>
      </form>
    </Card>

    <Card
      v-if="organisation && canViewTags"
      class="border-border shadow-sm"
    >
      <CardHeader>
        <CardTitle>Tags</CardTitle>
        <CardDescription>
          {{ isAdmin ? 'Edit or remove tags for this organisation.' : 'View tags for this organisation.' }}
        </CardDescription>
      </CardHeader>
      <CardContent class="space-y-4">
        <p
          v-if="!loading && !tags.length"
          class="text-muted-foreground text-sm"
        >
          No tags yet.
        </p>
        <ul
          v-else
          class="divide-border divide-y rounded-md border"
        >
          <li
            v-for="tag in tags"
            :key="tag.uuid"
            class="px-4 py-3"
          >
            <template v-if="isAdmin && editingUuid === tag.uuid">
              <div class="space-y-3">
                <div class="space-y-2">
                  <Label :for="`edit_name_${tag.uuid}`">Name</Label>
                  <Input
                    :id="`edit_name_${tag.uuid}`"
                    v-model="editName"
                    maxlength="200"
                  />
                </div>
                <div class="space-y-2">
                  <Label :for="`edit_desc_${tag.uuid}`">Description</Label>
                  <Input
                    :id="`edit_desc_${tag.uuid}`"
                    v-model="editDescription"
                    maxlength="500"
                  />
                </div>
                <div class="flex flex-wrap gap-2">
                  <Button
                    type="button"
                    size="sm"
                    :disabled="saving"
                    @click="onSaveTag"
                  >
                    {{ saving ? 'Saving…' : 'Save' }}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    @click="cancelEdit"
                  >
                    Cancel
                  </Button>
                </div>
              </div>
            </template>
            <template v-else>
              <div class="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <p class="font-medium">{{ tag.name }}</p>
                  <p
                    v-if="tag.description"
                    class="text-muted-foreground text-sm"
                  >
                    {{ tag.description }}
                  </p>
                  <p class="text-muted-foreground text-xs">{{ tag.slug }}</p>
                </div>
                <div
                  v-if="isAdmin"
                  class="flex shrink-0 gap-2"
                >
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    @click="startEdit(tag)"
                  >
                    Edit
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    :disabled="deletingUuid === tag.uuid"
                    @click="onDeleteTag(tag.uuid)"
                  >
                    {{ deletingUuid === tag.uuid ? 'Deleting…' : 'Delete' }}
                  </Button>
                </div>
              </div>
            </template>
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
              @click="goToTagPage(pagination.current_page - 1)"
            >
              Previous
            </Button>
            <Button
              type="button"
              variant="outline"
              size="sm"
              :disabled="pagination.current_page >= pagination.total_pages || loading"
              @click="goToTagPage(pagination.current_page + 1)"
            >
              Next
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  </div>
</template>