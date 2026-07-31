<template>
  <div id="app">
    <!--   Fade transition wrapper -->
    <Transition name="fade" mode="out-in">
      <!-- Loading state -->
      <div v-if="isLoading" key="loading" class="app-loading">
        <div class="loading-spinner"></div>
      </div>
      
      <!-- Main content -->
      <div v-else key="content" class="app-content">
        <Navbar v-show="!isAdminRoute" />
        <router-view />
        <Footer v-show="!isAdminRoute" />
      </div>
    </Transition>
  </div>
</template>

<script>
import { ref, computed, onMounted, watch, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Navbar from './components/Navbar.vue'
import Footer from './components/Footer.vue'

export default {
  name: 'App',
  components: {
    Navbar,
    Footer
  },
  setup() {
    const route = useRoute()
    const router = useRouter()
    const isLoading = ref(true)
    const isAdminRoute = ref(false)

    const checkAdminRoute = (path) => {
      const adminPrefixes = ['/admin', '/partner', '/tour-manager']
      return adminPrefixes.some(prefix => path.startsWith(prefix))
    }

    const updateAdminStatus = (path) => {
      isAdminRoute.value = checkAdminRoute(path)
    }

    watch(
      () => route.path,
      (newPath) => {
        updateAdminStatus(newPath)
      },
      { immediate: true }
    )

    onMounted(async () => {
      updateAdminStatus(route.path)
      await router.isReady()
      await nextTick()
      
      //   Small delay for smoother transition
      setTimeout(() => {
        isLoading.value = false
      }, 200)
    })

    return {
      isLoading,
      isAdminRoute
    }
  }
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  background: #f8fafc;
}

#app {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.app-content {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  flex: 1;
}

/*   Fade Transition */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.4s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

/* Loading state */
.app-loading {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: white;
  z-index: 9999;
}

.loading-spinner {
  width: 40px;
  height: 40px;
  border: 4px solid #e2e8f0;
  border-top-color: #2563eb;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}
</style>