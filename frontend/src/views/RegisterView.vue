<script setup lang="ts">
import { ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import AuthShell from '@/components/AuthShell.vue'
import { fieldMessage, register } from '@/api/auth'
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
import { normalizeEmail, validateFullName, validatePassword } from '@/lib/validate-auth'

const router = useRouter()

const fullName = ref('')
const email = ref('')
const password = ref('')
const submitting = ref(false)
const formError = ref('')
const fieldErrors = ref<Record<string, string>>({})

async function onSubmit() {
  formError.value = ''
  fieldErrors.value = {}

  const name = validateFullName(fullName.value)
  const mail = normalizeEmail(email.value)
  const pass = validatePassword(password.value)

  if (!name) fieldErrors.value.full_name = 'Name is required'
  if (!mail) fieldErrors.value.email = 'Enter a valid email'
  if (!pass) fieldErrors.value.password = 'Password must be 8–128 characters'
  if (!name || !mail || !pass) return

  submitting.value = true
  try {
    await register({ email: mail, password: pass, full_name: name })
    await router.push({ name: 'verify', query: { email: mail } })
  } catch (err) {
    if (err instanceof ApiError) {
      formError.value = err.message
      for (const key of ['email', 'password', 'full_name'] as const) {
        const msg = fieldMessage(err, key)
        if (msg) fieldErrors.value[key] = msg
      }
    } else {
      formError.value = 'Registration failed'
    }
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <AuthShell
    title="Create your account"
    description="Register to start uploading and analyzing documents."
  >
    <Card class="border-border shadow-sm">
      <CardHeader>
        <CardTitle>Sign up</CardTitle>
        <CardDescription>All fields are required.</CardDescription>
      </CardHeader>
      <form @submit.prevent="onSubmit">
        <CardContent class="space-y-4">
          <p v-if="formError" class="text-destructive text-sm">{{ formError }}</p>
          <div class="space-y-2">
            <Label for="full_name">Full name</Label>
            <Input
              id="full_name"
              v-model="fullName"
              autocomplete="name"
              :aria-invalid="Boolean(fieldErrors.full_name)"
            />
            <p v-if="fieldErrors.full_name" class="text-destructive text-xs">
              {{ fieldErrors.full_name }}
            </p>
          </div>
          <div class="space-y-2">
            <Label for="email">Email</Label>
            <Input
              id="email"
              v-model="email"
              type="email"
              autocomplete="email"
              :aria-invalid="Boolean(fieldErrors.email)"
            />
            <p v-if="fieldErrors.email" class="text-destructive text-xs">{{ fieldErrors.email }}</p>
          </div>
          <div class="space-y-2">
            <Label for="password">Password</Label>
            <Input
              id="password"
              v-model="password"
              type="password"
              autocomplete="new-password"
              :aria-invalid="Boolean(fieldErrors.password)"
            />
            <p v-if="fieldErrors.password" class="text-destructive text-xs">
              {{ fieldErrors.password }}
            </p>
          </div>
        </CardContent>
        <CardFooter class="flex flex-col gap-4 border-t pt-4">
          <Button type="submit" class="w-full" size="lg" :disabled="submitting">
            {{ submitting ? 'Creating account…' : 'Create account' }}
          </Button>
          <p class="text-muted-foreground text-center text-sm">
            Already have an account?
            <RouterLink class="text-primary font-medium hover:underline" to="/login">
              Sign in
            </RouterLink>
          </p>
        </CardFooter>
      </form>
    </Card>
  </AuthShell>
</template>