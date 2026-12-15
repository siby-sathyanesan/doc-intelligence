<script setup lang="ts">
import { onMounted, ref } from 'vue'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const loading = ref(true)

onMounted(async () => {
  if (auth.isAuthenticated() && !auth.user) {
    await auth.loadUser()
  }
  loading.value = false
})
</script>

<template>
  <div class="mx-auto w-full max-w-3xl space-y-6">
    <div>
      <h1 class="text-2xl font-semibold tracking-tight">Dashboard</h1>
      <p class="text-muted-foreground text-sm">Overview of your workspace and profile.</p>
    </div>
    <Card class="border-border shadow-sm">
      <CardHeader>
        <CardTitle>Your profile</CardTitle>
        <CardDescription>Account details from your signed-in session.</CardDescription>
      </CardHeader>
      <CardContent>
        <p v-if="loading" class="text-muted-foreground text-sm">Loading profile…</p>
        <dl v-else-if="auth.user" class="grid gap-2 text-sm">
          <div class="flex justify-between gap-4 border-b pb-2">
            <dt class="text-muted-foreground">Name</dt>
            <dd class="font-medium">{{ auth.user.full_name }}</dd>
          </div>
          <div class="flex justify-between gap-4 border-b pb-2">
            <dt class="text-muted-foreground">Email</dt>
            <dd class="font-medium">{{ auth.user.email }}</dd>
          </div>
          <div class="flex justify-between gap-4 border-b pb-2">
            <dt class="text-muted-foreground">Verified</dt>
            <dd class="font-medium">{{ auth.user.email_verified ? 'Yes' : 'No' }}</dd>
          </div>
          <div class="flex justify-between gap-4">
            <dt class="text-muted-foreground">Role</dt>
            <dd class="font-medium capitalize">{{ auth.user.role }}</dd>
          </div>
        </dl>
      </CardContent>
    </Card>
  </div>
</template>