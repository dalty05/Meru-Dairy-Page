<!-- frontend/src/layouts/AdminLayout.vue -->
<template>
  <div class="admin-layout">
    <!-- Sidebar -->
    <AdminSidebar 
      ref="sidebarRef"
      :components="userComponents" 
      :active-component="activeComponent"
      @navigate="handleNavigate"
      @toggle="handleSidebarToggle"
    />

    <!-- Main Content -->
    <div class="main-content" :class="{ 'sidebar-open': isMobileSidebarOpen }">
      <!-- Navbar -->
      <AdminNavbar 
        :user="user" 
        @toggle-sidebar="toggleSidebar"
      />

      <!-- ✅ Content with fade transition using slot props -->
      <div class="content-area">
        <router-view v-slot="{ Component }">
          <Transition name="fade" mode="out-in">
            <!-- Loading state -->
            <div v-if="isLoading" key="loading" class="content-loading">
              <div class="skeleton-grid">
                <div v-for="i in 4" :key="i" class="skeleton-card">
                  <div class="skeleton-line" style="width: 60%;"></div>
                  <div class="skeleton-line" style="width: 80%;"></div>
                  <div class="skeleton-line" style="width: 40%;"></div>
                </div>
              </div>
            </div>
            
            <!-- Actual content -->
            <component v-else :is="Component" key="content" />
          </Transition>
        </router-view>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import authService from '@/services/auth'
import permissionService from '@/services/permissionService'
import AdminSidebar from '@/components/admin/AdminSidebar.vue'
import AdminNavbar from '@/components/admin/AdminNavbar.vue'

const router = useRouter()
const route = useRoute()
const sidebarRef = ref(null)
const user = ref(null)
const userComponents = ref([])
const activeComponent = ref('overview')
const isMobileSidebarOpen = ref(false)
const isMobile = ref(window.innerWidth < 768)
const isLoading = ref(true)

// ========== LOAD USER COMPONENTS ==========
const loadUserComponents = async () => {
  try {
    isLoading.value = true
    
    await permissionService.init()
    
    const components = permissionService.getDashboardComponents()
    userComponents.value = components
    
    const userRole = permissionService.getUserRole()
    console.log('📋 Current User Role:', userRole)
    console.log('📦 Available Components:', components.map(c => c.key))
    
    if (components.length > 0) {
      const currentTab = route.query.tab
      const validTab = components.some(c => c.key === currentTab)
      
      if (!validTab || !currentTab) {
        activeComponent.value = components[0].key
        if (!currentTab || !validTab) {
          router.replace({
            path: '/admin/dashboard',
            query: { tab: components[0].key }
          })
        }
      } else {
        activeComponent.value = currentTab
      }
    }
  } catch (error) {
    console.error('Error loading components:', error)
    const userData = authService.getUser()
    const role = userData?.role || 'user'
    userComponents.value = permissionService.getDefaultComponentsForRole(role)
  } finally {
    // Small delay for smoother transition
    setTimeout(() => {
      isLoading.value = false
    }, 300)
  }
}

// ========== NAVIGATION ==========
const handleNavigate = (componentKey) => {
  activeComponent.value = componentKey
  router.push({
    path: '/admin/dashboard',
    query: { tab: componentKey }
  })
}

// ========== SIDEBAR TOGGLE ==========
const toggleSidebar = () => {
  if (isMobile.value) {
    if (sidebarRef.value) {
      sidebarRef.value.toggleMobile()
    }
  } else {
    if (sidebarRef.value) {
      sidebarRef.value.isCollapsed = !sidebarRef.value.isCollapsed
    }
  }
}

const handleSidebarToggle = (isOpen) => {
  isMobileSidebarOpen.value = isOpen
}

// ========== WINDOW RESIZE ==========
const handleResize = () => {
  const wasMobile = isMobile.value
  isMobile.value = window.innerWidth < 768
  
  if (wasMobile && !isMobile.value && isMobileSidebarOpen.value) {
    if (sidebarRef.value) {
      sidebarRef.value.closeMobile()
    }
  }
}

// ========== COMPONENT RELOAD ==========
const handleComponentReload = () => {
  if (authService.isAuthenticated()) {
    loadUserComponents()
  }
}

// ========== WATCH ROUTE CHANGES ==========
watch(() => route.query.tab, (tab) => {
  if (tab && userComponents.value.some(c => c.key === tab)) {
    activeComponent.value = tab
  }
})

watch(() => route.path, () => {
  const tab = route.query.tab
  if (tab && userComponents.value.some(c => c.key === tab)) {
    activeComponent.value = tab
  }
})

// ========== LIFECYCLE ==========
onMounted(() => {
  user.value = authService.getUser()
  loadUserComponents()
  window.addEventListener('resize', handleResize)
  window.addEventListener('storage', handleComponentReload)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  window.removeEventListener('storage', handleComponentReload)
})
</script>

<style scoped>
.admin-layout {
  display: flex;
  min-height: 100vh;
  background: #f8fafc;
}

.main-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  margin-left: 280px;
  transition: margin-left 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  min-height: 100vh;
}

.main-content.sidebar-open {
  margin-left: 0;
}

.content-area {
  flex: 1;
  padding: 24px;
  background: #f8fafc;
}

/* Fade Transition */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

/* Skeleton Loading */
.content-loading {
  animation: pulse 1.5s ease-in-out infinite;
}

.skeleton-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 1.5rem;
}

.skeleton-card {
  background: white;
  border-radius: 12px;
  padding: 1.5rem;
  height: 150px;
  border: 1px solid #e5e7eb;
}

.skeleton-line {
  height: 14px;
  background: #e2e8f0;
  border-radius: 6px;
  margin-bottom: 0.75rem;
}

.skeleton-line:last-child {
  margin-bottom: 0;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.6; }
}

@media (max-width: 768px) {
  .main-content {
    margin-left: 0 !important;
  }
  
  .content-area {
    padding: 16px;
  }
}
</style>