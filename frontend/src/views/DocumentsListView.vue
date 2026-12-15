<script setup lang="ts">
import { FileTextIcon, PlusIcon } from '@lucide/vue'
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import {
  completeDocument,
  getDocumentConstraints,
  listDocuments,
  presignDocument,
  uploadToPresignedUrl,
  type Document,
  type DocumentConstraints,
} from '@/api/documents'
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
import { ApiError, type PaginationMeta } from '@/lib/api'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const loading = ref(true)
const documents = ref<Document[]>([])
const pagination = ref<PaginationMeta | null>(null)
const formError = ref('')
const dialogOpen = ref(false)
const formName = ref('')
const selectedFile = ref<File | null>(null)
const constraints = ref<DocumentConstraints | null>(null)
const submitting = ref(false)
const uploadPercent = ref<number | null>(null)

const isMember = computed(() => auth.user?.role === 'member')
const canUpload = computed(
  () => isMember.value && Boolean(auth.user?.default_organisation_uuid),
)

const currentPage = computed(() => {
  const p = Number(route.query.page)
  return Number.isFinite(p) && p >= 1 ? p : 1
})

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function fileExtension(filename: string): string {
  const idx = filename.lastIndexOf('.')
  if (idx < 0) return ''
  return filename.slice(idx).toLowerCase()
}

function validateFile(file: File): string | null {
  const limits = constraints.value
  if (!limits) return 'Upload limits not loaded yet'
  if (file.size > limits.max_upload_bytes) {
    return `File is too large. Maximum size is ${formatBytes(limits.max_upload_bytes)}.`
  }
  const ext = fileExtension(file.name)
  if (!limits.allowed_extensions.includes(ext)) {
    return `File type not allowed. Supported: ${limits.allowed_extensions.join(', ')}`
  }
  return null
}

async function load() {
  const token = auth.token
  if (!token) return
  loading.value = true
  formError.value = ''
  try {
    const result = await listDocuments(token, { page: currentPage.value, per_page: 10 })
    documents.value = result.items
    pagination.value = result.pagination
  } catch (err) {
    formError.value = err instanceof ApiError ? err.message : 'Failed to load documents'
    documents.value = []
    pagination.value = null
  } finally {
    loading.value = false
  }
}

function goToPage(page: number) {
  router.push({ name: 'documents', query: { page: String(page) } })
}

async function openCreateDialog() {
  const token = auth.token
  formError.value = ''
  formName.value = ''
  selectedFile.value = null
  uploadPercent.value = null
  constraints.value = null
  dialogOpen.value = true
  if (!token) return
  try {
    constraints.value = await getDocumentConstraints(token)
  } catch (err) {
    formError.value =
      err instanceof ApiError ? err.message : 'Failed to load upload limits'
  }
}

function closeDialog() {
  if (submitting.value) return
  dialogOpen.value = false
  formName.value = ''
  selectedFile.value = null
  uploadPercent.value = null
}

function onFileChange(event: Event) {
  formError.value = ''
  const input = event.target as HTMLInputElement
  const file = input.files?.[0] ?? null
  selectedFile.value = file
  if (!file) return
  const message = validateFile(file)
  if (message) {
    formError.value = message
    selectedFile.value = null
    input.value = ''
  }
}

async function onSubmitDialog() {
  const token = auth.token
  const file = selectedFile.value
  const name = formName.value.trim()
  if (!token || !file || !name) return
  const clientError = validateFile(file)
  if (clientError) {
    formError.value = clientError
    return
  }
  submitting.value = true
  formError.value = ''
  uploadPercent.value = 0
  try {
    const presign = await presignDocument(token, {
      name,
      filename: file.name,
      content_type: file.type || 'application/octet-stream',
      size_bytes: file.size,
    })
    await uploadToPresignedUrl(
      presign.upload_url,
      file,
      presign.headers,
      (percent) => {
        uploadPercent.value = percent
      },
    )
    uploadPercent.value = 100
    await completeDocument(token, {
      document_uuid: presign.document_uuid,
      name,
      filename: file.name,
      content_type: file.type || 'application/octet-stream',
      size_bytes: file.size,
    })
    dialogOpen.value = false
    formName.value = ''
    selectedFile.value = null
    uploadPercent.value = null
    await load()
  } catch (err) {
    formError.value = err instanceof ApiError ? err.message : 'Failed to upload document'
    uploadPercent.value = null
  } finally {
    submitting.value = false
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
        <h1 class="text-2xl font-semibold tracking-tight">Documents</h1>
        <p class="text-muted-foreground text-sm">
          Files uploaded to your default organisation.
        </p>
      </div>
      <Button v-if="canUpload" type="button" @click="openCreateDialog">
        <PlusIcon />
        Add document
      </Button>
    </div>

    <Dialog v-model:open="dialogOpen" @update:open="(open) => !open && closeDialog()">
      <DialogContent class="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Add document</DialogTitle>
          <DialogDescription>
            Enter a display name and choose a file to upload.
          </DialogDescription>
        </DialogHeader>
        <form class="space-y-4" @submit.prevent="onSubmitDialog">
          <p v-if="formError" class="text-destructive text-sm">{{ formError }}</p>
          <div class="space-y-2">
            <Label for="doc_name">Name</Label>
            <Input
              id="doc_name"
              v-model="formName"
              maxlength="200"
              :disabled="submitting"
            />
          </div>
          <div class="space-y-2">
            <Label for="doc_file">File</Label>
            <Input
              id="doc_file"
              type="file"
              :disabled="submitting"
              @change="onFileChange"
            />
            <p
              v-if="constraints"
              class="text-muted-foreground text-xs"
            >
              Max {{ formatBytes(constraints.max_upload_bytes) }}.
              Types: {{ constraints.allowed_extensions.join(', ') }}
            </p>
          </div>
          <div v-if="uploadPercent !== null" class="space-y-1">
            <div
              class="bg-muted h-2 w-full overflow-hidden rounded-full"
              role="progressbar"
              :aria-valuenow="uploadPercent"
              aria-valuemin="0"
              aria-valuemax="100"
            >
              <div
                class="bg-primary h-full transition-all duration-150"
                :style="{ width: `${uploadPercent}%` }"
              />
            </div>
            <p class="text-muted-foreground text-xs">Uploading… {{ uploadPercent }}%</p>
          </div>
          <DialogFooter class="-mx-4 -mb-4 border-t-0 bg-transparent p-0 sm:flex-row sm:justify-end">
            <Button type="button" variant="outline" :disabled="submitting" @click="closeDialog">
              Cancel
            </Button>
            <Button
              type="submit"
              :disabled="submitting || !formName.trim() || !selectedFile"
            >
              {{ submitting ? 'Uploading…' : 'Upload' }}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>

    <Card class="border-border shadow-sm">
      <CardHeader>
        <CardTitle>All documents</CardTitle>
        <CardDescription>Open a document to view metadata and processing status.</CardDescription>
      </CardHeader>
      <CardContent class="space-y-4">
        <p v-if="formError && !dialogOpen" class="text-destructive text-sm">{{ formError }}</p>
        <p v-if="loading" class="text-muted-foreground text-sm">Loading…</p>
        <p v-else-if="!documents.length" class="text-muted-foreground text-sm">
          No documents yet.
        </p>
        <ul v-else class="divide-border divide-y rounded-md border">
          <li v-for="doc in documents" :key="doc.uuid">
            <RouterLink
              :to="{ name: 'document-detail', params: { documentUuid: doc.uuid } }"
              class="hover:bg-muted/50 flex items-center gap-3 px-4 py-3 transition-colors"
            >
              <FileTextIcon class="text-muted-foreground size-5 shrink-0" />
              <div class="min-w-0 flex-1">
                <p class="truncate font-medium">{{ doc.name }}</p>
                <p class="text-muted-foreground truncate text-xs">
                  {{ doc.filename }} · {{ formatBytes(doc.size_bytes) }} ·
                  {{ doc.status }}
                </p>
              </div>
            </RouterLink>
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