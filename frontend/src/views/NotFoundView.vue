<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import { Button } from '@/components/ui/button'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()

const homeTo = computed(() => (auth.isAuthenticated() ? '/dashboard' : '/login'))
const homeLabel = computed(() => (auth.isAuthenticated() ? 'Go to dashboard' : 'Go to sign in'))
</script>

<template>
  <div class="bg-background flex min-h-svh flex-col items-center justify-center gap-6 p-6 text-center">
    <div class="space-y-2">
      <p class="text-primary text-6xl font-semibold tracking-tight">404</p>
      <h1 class="text-2xl font-semibold tracking-tight">Page not found</h1>
      <p class="text-muted-foreground max-w-sm text-sm">
        The page you’re looking for doesn’t exist or may have been moved.
      </p>
    </div>
    <Button as-child>
      <RouterLink :to="homeTo">{{ homeLabel }}</RouterLink>
    </Button>
  </div>
</template>