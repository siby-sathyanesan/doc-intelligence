<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { getDocument, type Document } from '@/api/documents'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { ApiError } from '@/lib/api'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()

const loading = ref(true)
const error = ref('')
const document = ref<Document | null>(null)
let pollTimer: ReturnType<typeof setInterval> | null = null

const documentUuid = computed(() => route.params.documentUuid as string)

const isProcessing = computed(() => {
  const status = document.value?.status
  return status === 'pending' || status === 'processing'
})

const metadataEntries = computed(() => {
  const meta = document.value?.metadata
  if (!meta) return []
  return Object.entries(meta).map(([key, value]) => ({
    key,
    value: typeof value === 'object' ? JSON.stringify(value) : String(value),
  }))
})

function stopPolling() {
  if (pollTimer !== null) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

function startPollingIfNeeded() {
  stopPolling()
  if (!isProcessing.value) return
  pollTimer = setInterval(() => {
    void load({ quiet: true })
  }, 2000)
}

async function load(options: { quiet?: boolean } = {}) {
  const token = auth.token
  if (!token) return
  if (!options.quiet) {
    loading.value = true
    error.value = ''
  }
  try {
    document.value = await getDocument(token, documentUuid.value)
    startPollingIfNeeded()
  } catch (err) {
    if (!options.quiet) {
      error.value = err instanceof ApiError ? err.message : 'Failed to load document'
      document.value = null
    }
  } finally {
    if (!options.quiet) loading.value = false
  }
}

onMounted(async () => {
  if (auth.isAuthenticated() && !auth.user) {
    await auth.loadUser()
  }
  await load()
})

onUnmounted(() => {
  stopPolling()
})

watch(documentUuid, () => {
  void load()
})

watch(isProcessing, (active) => {
  if (!active) stopPolling()
})
</script>

<template>
  <div class="mx-auto w-full max-w-3xl space-y-6">
    <div>
      <h1 class="text-2xl font-semibold tracking-tight">
        {{ document?.name ?? 'Document' }}
      </h1>
      <p v-if="document" class="text-muted-foreground text-sm">
        {{ document.filename }} · {{ document.status }}
      </p>
    </div>

    <p v-if="error" class="text-destructive text-sm">{{ error }}</p>
    <p v-else-if="loading" class="text-muted-foreground text-sm">Loading…</p>

    <template v-else-if="document">
      <Card v-if="isProcessing" class="border-border shadow-sm">
        <CardHeader>
          <CardTitle>Metadata extraction</CardTitle>
          <CardDescription>
            Extracting metadata from your document. This page updates automatically.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <p class="text-sm capitalize">Status: {{ document.status }}</p>
        </CardContent>
      </Card>

      <Card v-else-if="document.status === 'failed'" class="border-border shadow-sm">
        <CardHeader>
          <CardTitle>Metadata extraction failed</CardTitle>
        </CardHeader>
        <CardContent>
          <p class="text-destructive text-sm">{{ document.error ?? 'Unknown error' }}</p>
        </CardContent>
      </Card>

      <Card v-else class="border-border shadow-sm">
        <CardHeader>
          <CardTitle>Metadata</CardTitle>
          <CardDescription v-if="document.summary">{{ document.summary }}</CardDescription>
        </CardHeader>
        <CardContent class="space-y-4">
          <p v-if="!metadataEntries.length" class="text-muted-foreground text-sm">
            No metadata fields available.
          </p>
          <dl v-else class="divide-border divide-y rounded-md border text-sm">
            <div
              v-for="entry in metadataEntries"
              :key="entry.key"
              class="grid gap-1 px-4 py-3 sm:grid-cols-3"
            >
              <dt class="text-muted-foreground font-medium">{{ entry.key }}</dt>
              <dd class="sm:col-span-2 break-words">{{ entry.value }}</dd>
            </div>
          </dl>
        </CardContent>
      </Card>

      <Button type="button" variant="outline" as-child>
        <RouterLink :to="{ name: 'documents' }">Back to documents</RouterLink>
      </Button>
    </template>
  </div>
</template>