<script setup lang="ts">
import { computed, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import AuthShell from '@/components/AuthShell.vue'
import { getMe, login } from '@/api/auth'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { ApiError } from '@/lib/api'
import { normalizeEmail } from '@/lib/validate-auth'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const email = ref((route.query.email as string) ?? '')
const password = ref('')
const submitting = ref(false)
const formError = ref('')
const needsVerify = ref(false)
const verifyQuery = computed(() => {
  const mail = normalizeEmail(email.value)
  return mail ? { email: mail } : {}
})

async function onSubmit() {
  formError.value = ''
  needsVerify.value = false
  const mail = normalizeEmail(email.value)
  if (!mail || !password.value) {
    formError.value = 'Enter a valid email and password'
    return
  }
  submitting.value = true
  try {
    const tokens = await login({ email: mail, password: password.value })
    const me = await getMe(tokens.access_token)
    auth.setSession(tokens.access_token, me)
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/dashboard'
    await router.push(redirect)
  } catch (err) {
    if (err instanceof ApiError) {
      formError.value = err.message
      if (err.status === 403 && err.message.toLowerCase().includes('verified')) {
        needsVerify.value = true
      }
    } else {
      formError.value = 'Sign in failed'
    }
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <AuthShell title="Welcome back" description="Sign in to continue to your workspace.">
    <Card class="border-border shadow-sm">
      <CardHeader>
        <CardTitle>Sign in</CardTitle>
        <CardDescription>Use the email and password from registration.</CardDescription>
      </CardHeader>
      <form @submit.prevent="onSubmit">
        <CardContent class="space-y-4">
          <p v-if="formError" class="text-destructive text-sm">{{ formError }}</p>
          <p v-if="needsVerify" class="text-sm">
            Verify your email before signing in.
            <RouterLink
              class="text-primary font-medium hover:underline"
              :to="{ name: 'verify', query: verifyQuery }"
            >
              Go to verification
            </RouterLink>
          </p>
          <div class="space-y-2">
            <Label for="email">Email</Label>
            <Input id="email" v-model="email" type="email" autocomplete="email" />
          </div>
          <div class="space-y-2">
            <Label for="password">Password</Label>
            <Input id="password" v-model="password" type="password" autocomplete="current-password" />
          </div>
        </CardContent>
        <CardFooter class="flex flex-col gap-4 border-t pt-4">
          <Button type="submit" class="w-full" size="lg" :disabled="submitting">
            {{ submitting ? 'Signing in…' : 'Sign in' }}
          </Button>
          <p class="text-muted-foreground text-center text-sm">
            New here?
            <RouterLink class="text-primary font-medium hover:underline" to="/register">
              Create an account
            </RouterLink>
          </p>
        </CardFooter>
      </form>
    </Card>
  </AuthShell>
</template>