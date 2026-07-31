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
    <div class="main-content" :class="{ 'sidebar-collapsed': isSidebarCollapsed }">
      <!-- Navbar -->
      <AdminNavbar 
        :user="user" 
        @toggle-sidebar="toggleSidebar"
        :sidebar-collapsed="isSidebarCollapsed"
      />

      <!-- Content with fade transition -->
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
import { ref, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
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
const isSidebarCollapsed = ref(false)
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
      sidebarRef.value.toggleCollapse()
      // Update the collapsed state
      isSidebarCollapsed.value = sidebarRef.value.isCollapsed || sidebarRef.value.isAutoCollapsed
    }
  }
}

const handleSidebarToggle = (isOpen) => {
  if (typeof isOpen === 'boolean' && !isMobile.value) {
    isSidebarCollapsed.value = isOpen
  }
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
  
  // Update collapsed state on resize
  if (!isMobile.value && sidebarRef.value) {
    isSidebarCollapsed.value = sidebarRef.value.isCollapsed || sidebarRef.value.isAutoCollapsed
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
  
  //   Start session monitoring
  if (authService.isAuthenticated()) {
    sessionService.init()
  }
  
  // Set initial collapsed state
  nextTick(() => {
    if (sidebarRef.value) {
      isSidebarCollapsed.value = sidebarRef.value.isCollapsed || sidebarRef.value.isAutoCollapsed
    }
  })
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  window.removeEventListener('storage', handleComponentReload)
  //   Stop session monitoring
  sessionService.stop()
})
</script>

<style scoped>
.admin-layout {
  display: flex;
  min-height: 100vh;
  background: #f1f5f9;
  position: relative;
}

/* ========== MAIN CONTENT ========== */
.main-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  transition: margin-left 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  margin-left: 280px; /* Default sidebar width */
  width: calc(100% - 280px);
}

/*   When sidebar is collapsed, content expands */
.main-content.sidebar-collapsed {
  margin-left: 72px;
  width: calc(100% - 72px);
}

.content-area {
  flex: 1;
  padding: 24px 32px;
  max-width: 100%;
  transition: all 0.3s ease;
}

/* ========== FADE TRANSITIONS ========== */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

.content-loading {
  padding: 20px;
}

.skeleton-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 1.5rem;
}

.skeleton-card {
  background: #f1f5f9;
  border-radius: 12px;
  padding: 1.5rem;
  height: 150px;
  animation: pulse 1.5s ease-in-out infinite;
}

.skeleton-line {
  height: 12px;
  background: #e2e8f0;
  border-radius: 6px;
  margin-bottom: 0.75rem;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

/* ========== RESPONSIVE ========== */
@media (max-width: 768px) {
  .main-content {
    margin-left: 0;
    width: 100%;
  }
  
  .main-content.sidebar-collapsed {
    margin-left: 0;
    width: 100%;
  }
  
  .content-area {
    padding: 16px;
  }
}

/* Tablet: content adjusts when sidebar auto-collapses */
@media (min-width: 769px) and (max-width: 1024px) {
  .main-content {
    margin-left: 72px;
    width: calc(100% - 72px);
  }
  
  .main-content.sidebar-collapsed {
    margin-left: 72px;
    width: calc(100% - 72px);
  }
}
</style>