<script setup lang="ts">
import { computed, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import AuthShell from '@/components/AuthShell.vue'
import { resendVerification, verifyEmail } from '@/api/auth'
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

const route = useRoute()
const router = useRouter()

const token = ref((route.query.token as string) ?? '')
const email = ref((route.query.email as string) ?? '')
const submitting = ref(false)
const resending = ref(false)
const formError = ref('')
const success = ref('')

const resendEmail = computed(() => normalizeEmail(email.value))

async function onVerify() {
  formError.value = ''
  success.value = ''
  if (!token.value.trim()) {
    formError.value = 'Paste the verification token from your email'
    return
  }
  submitting.value = true
  try {
    await verifyEmail(token.value.trim())
    success.value = 'Email verified. You can sign in now.'
    await router.push({ name: 'login', query: resendEmail.value ? { email: resendEmail.value } : {} })
  } catch (err) {
    formError.value = err instanceof ApiError ? err.message : 'Verification failed'
  } finally {
    submitting.value = false
  }
}

async function onResend() {
  formError.value = ''
  success.value = ''
  const mail = resendEmail.value
  if (!mail) {
    formError.value = 'Enter the email you registered with to resend'
    return
  }
  resending.value = true
  try {
    await resendVerification(mail)
    success.value = 'If that account is unverified, a new token was sent. Check Mailpit locally.'
  } catch (err) {
    formError.value = err instanceof ApiError ? err.message : 'Could not resend'
  } finally {
    resending.value = false
  }
}
</script>

<template>
  <AuthShell
    title="Verify your email"
    description="We sent a token to your inbox. In local dev, open Mailpit to copy it."
  >
    <Card class="border-border shadow-sm">
      <CardHeader>
        <CardTitle>Email verification</CardTitle>
        <CardDescription>
          Paste the token from the message body, or use a link that includes
          <code class="text-foreground">?token=</code>.
        </CardDescription>
      </CardHeader>
      <form @submit.prevent="onVerify">
        <CardContent class="space-y-4">
          <p v-if="formError" class="text-destructive text-sm">{{ formError }}</p>
          <p v-if="success" class="text-sm text-foreground">{{ success }}</p>
          <div class="space-y-2">
            <Label for="token">Verification token</Label>
            <Input id="token" v-model="token" autocomplete="one-time-code" />
          </div>
          <div class="space-y-2">
            <Label for="resend_email">Email (for resend)</Label>
            <Input id="resend_email" v-model="email" type="email" autocomplete="email" />
          </div>
        </CardContent>
        <CardFooter class="flex flex-col gap-3 border-t pt-4">
          <Button type="submit" class="w-full" size="lg" :disabled="submitting">
            {{ submitting ? 'Verifying…' : 'Verify email' }}
          </Button>
          <Button
            type="button"
            variant="outline"
            class="w-full"
            :disabled="resending"
            @click="onResend"
          >
            {{ resending ? 'Sending…' : 'Resend verification email' }}
          </Button>
          <p class="text-muted-foreground text-center text-sm">
            <RouterLink class="text-primary font-medium hover:underline" to="/login">
              Back to sign in
            </RouterLink>
          </p>
        </CardFooter>
      </form>
    </Card>
  </AuthShell>
</template>