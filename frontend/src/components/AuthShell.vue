<script setup lang="ts">
defineProps<{
  title: string
  description?: string
}>()
</script>

<template>
  <div class="bg-background grid min-h-svh lg:grid-cols-2">
    <div
      class="bg-muted text-foreground hidden flex-col justify-between p-10 lg:flex lg:p-14"
    >
      <div class="space-y-3">
        <p class="text-lg font-semibold tracking-tight">Doc Intelligence</p>
        <p class="text-muted-foreground max-w-sm text-sm leading-relaxed">
          Upload documents, extract structure, and search with context-aware intelligence.
        </p>
      </div>
      <p class="text-muted-foreground text-xs">Secure workspace access</p>
    </div>
    <div class="flex flex-col items-center justify-center gap-6 p-6 sm:p-10">
      <div class="w-full max-w-md space-y-6 lg:hidden">
        <p class="text-center text-lg font-semibold tracking-tight">Doc Intelligence</p>
      </div>
      <div class="w-full max-w-md space-y-2 text-center lg:text-left">
        <h1 class="text-2xl font-semibold tracking-tight">{{ title }}</h1>
        <p v-if="description" class="text-muted-foreground text-sm">{{ description }}</p>
      </div>
      <div class="w-full max-w-md">
        <slot />
      </div>
    </div>
  </div>
</template>