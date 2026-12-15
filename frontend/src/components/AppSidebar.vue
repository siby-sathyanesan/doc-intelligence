<script setup lang="ts">
import { computed, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import {
  Building2Icon,
  FileTextIcon,
  LayoutDashboardIcon,
  LogOutIcon,
  UserPlusIcon,
} from '@lucide/vue'
import { setDefaultOrganisation } from '@/api/auth'
import { Button } from '@/components/ui/button'
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarRail,
} from '@/components/ui/sidebar'
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from '@/components/ui/tooltip'
import { ApiError } from '@/lib/api'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const orgSwitchError = ref('')

const dashboardActive = computed(() => route.name === 'dashboard')
const organisationsActive = computed(
  () => route.name === 'organisations' || route.name === 'organisation-detail',
)
const documentsActive = computed(
  () => route.name === 'documents' || route.name === 'document-detail',
)
const joinRequestsActive = computed(() => route.name === 'join-requests')
const isAdmin = computed(() => auth.user?.role === 'admin')
const isMember = computed(() => auth.user?.role === 'member')

const joinedOrganisations = computed(() => auth.user?.organisations ?? [])

const defaultOrganisation = computed(() => {
  const uuid = auth.user?.default_organisation_uuid
  if (!uuid) return null
  return joinedOrganisations.value.find((org) => org.uuid === uuid) ?? null
})

const defaultOrganisationName = computed(
  () => defaultOrganisation.value?.name ?? 'Workspace',
)

const truncatedDefaultName = computed(() => {
  const name = defaultOrganisationName.value
  if (name.length <= 13) return name
  return `${name.slice(0, 13)}...`
})

const showDefaultTooltip = computed(
  () => defaultOrganisation.value != null && defaultOrganisationName.value.length > 13,
)

const canSwitchDefault = computed(
  () => isMember.value && joinedOrganisations.value.length > 1,
)

async function onDefaultOrganisationChange(event: Event) {
  const token = auth.token
  const select = event.target as HTMLSelectElement
  const organisationUuid = select.value
  if (!token || !organisationUuid) return
  orgSwitchError.value = ''
  try {
    auth.user = await setDefaultOrganisation(token, organisationUuid)
  } catch (err) {
    orgSwitchError.value =
      err instanceof ApiError ? err.message : 'Failed to update default organisation'
    if (auth.user?.default_organisation_uuid) {
      select.value = auth.user.default_organisation_uuid
    }
  }
}

function logout() {
  auth.logout()
  router.push({ name: 'login' })
}
</script>

<template>
  <Sidebar collapsible="icon" variant="inset">
    <SidebarHeader>
      <SidebarMenu>
        <SidebarMenuItem>
          <SidebarMenuButton size="lg" class="pointer-events-none">
            <div
              class="bg-sidebar-primary text-sidebar-primary-foreground flex aspect-square size-8 items-center justify-center rounded-lg font-semibold"
            >
              DI
            </div>
            <div class="grid flex-1 text-left text-sm leading-tight">
              <span class="truncate font-semibold">Doc Intelligence</span>
              <Tooltip v-if="showDefaultTooltip">
                <TooltipTrigger as-child>
                  <span class="text-muted-foreground truncate text-xs">{{
                    truncatedDefaultName
                  }}</span>
                </TooltipTrigger>
                <TooltipContent side="bottom">
                  {{ defaultOrganisationName }}
                </TooltipContent>
              </Tooltip>
              <span
                v-else
                class="text-muted-foreground truncate text-xs"
                :title="defaultOrganisation ? defaultOrganisationName : undefined"
              >
                {{ isMember && defaultOrganisation ? truncatedDefaultName : 'Workspace' }}
              </span>
            </div>
          </SidebarMenuButton>
        </SidebarMenuItem>
        <SidebarMenuItem
          v-if="canSwitchDefault"
          class="group-data-[collapsible=icon]:hidden"
        >
          <label class="text-muted-foreground px-2 text-xs" for="default-org-select">
            Default organisation
          </label>
          <select
            id="default-org-select"
            class="border-input bg-background focus-visible:ring-ring mx-2 mt-1 w-[calc(100%-1rem)] rounded-md border px-2 py-1.5 text-sm focus-visible:ring-2 focus-visible:outline-none"
            :value="auth.user?.default_organisation_uuid ?? ''"
            @change="onDefaultOrganisationChange"
          >
            <option
              v-for="org in joinedOrganisations"
              :key="org.uuid"
              :value="org.uuid"
            >
              {{ org.name }}
            </option>
          </select>
          <p v-if="orgSwitchError" class="text-destructive mx-2 mt-1 text-xs">
            {{ orgSwitchError }}
          </p>
        </SidebarMenuItem>
      </SidebarMenu>
    </SidebarHeader>
    <SidebarContent>
      <SidebarGroup>
        <SidebarGroupLabel>Navigation</SidebarGroupLabel>
        <SidebarGroupContent>
          <SidebarMenu>
            <SidebarMenuItem>
              <SidebarMenuButton as-child :is-active="dashboardActive" tooltip="Dashboard">
                <RouterLink to="/dashboard">
                  <LayoutDashboardIcon />
                  <span>Dashboard</span>
                </RouterLink>
              </SidebarMenuButton>
            </SidebarMenuItem>
            <SidebarMenuItem>
              <SidebarMenuButton as-child :is-active="documentsActive" tooltip="Documents">
                <RouterLink to="/documents">
                  <FileTextIcon />
                  <span>Documents</span>
                </RouterLink>
              </SidebarMenuButton>
            </SidebarMenuItem>
            <SidebarMenuItem>
              <SidebarMenuButton
                as-child
                :is-active="organisationsActive"
                tooltip="Organisations"
              >
                <RouterLink to="/organisations">
                  <Building2Icon />
                  <span>Organisations</span>
                </RouterLink>
              </SidebarMenuButton>
            </SidebarMenuItem>
            <SidebarMenuItem v-if="isAdmin">
              <SidebarMenuButton
                as-child
                :is-active="joinRequestsActive"
                tooltip="Join requests"
              >
                <RouterLink to="/join-requests">
                  <UserPlusIcon />
                  <span>Join requests</span>
                </RouterLink>
              </SidebarMenuButton>
            </SidebarMenuItem>
          </SidebarMenu>
        </SidebarGroupContent>
      </SidebarGroup>
    </SidebarContent>
    <SidebarFooter>
      <div v-if="auth.user" class="space-y-3 px-2 py-1 group-data-[collapsible=icon]:hidden">
        <div class="min-w-0">
          <p class="truncate text-sm font-medium">{{ auth.user.full_name }}</p>
          <p class="text-muted-foreground truncate text-xs">{{ auth.user.email }}</p>
        </div>
        <Button type="button" variant="outline" size="sm" class="w-full" @click="logout">
          <LogOutIcon class="size-4" />
          Sign out
        </Button>
      </div>
    </SidebarFooter>
    <SidebarRail />
  </Sidebar>
</template>