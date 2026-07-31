import { createApp } from 'vue'
import App from './App.vue'
import router from './router'

import axios from 'axios'

import '@fortawesome/fontawesome-free/css/all.min.css'

import Vue3Toastify from 'vue3-toastify'
import 'vue3-toastify/dist/index.css'

import { initReferralTracking } from './utils/simple-tracking'
import permissionService from './services/permissionService'
import authService from './services/auth'
import sessionService from './services/sessionService' 

import AOS from 'aos'
import 'aos/dist/aos.css'

axios.defaults.withCredentials = true

 
// AXIOS INTERCEPTORS
 

// Request interceptor - add last activity header
axios.interceptors.request.use(
  config => {
    // Add a timestamp to track request time
    config.headers['X-Request-Time'] = Date.now()
    return config
  },
  error => Promise.reject(error)
)

// Response interceptor - handle 401 errors
axios.interceptors.response.use(
  response => response,
  error => {
    if (error.response && error.response.status === 401) {
      const errorData = error.response.data
      
      // Check if it's a session expiration
      if (errorData.code === 'SESSION_EXPIRED' || errorData.message?.includes('expired')) {
        // Clear all auth data
        localStorage.removeItem('user')
        localStorage.removeItem('token')
        permissionService.clear()
        sessionService.stop() //   
        
        if (!router.currentRoute.value.path.includes('/admin/login')) {
          router.push('/admin/login?expired=true')
        }
        return Promise.reject(error)
      }
      
      localStorage.removeItem('user')
      localStorage.removeItem('token')
      permissionService.clear()
      sessionService.stop() //  
      
      if (!router.currentRoute.value.path.includes('/admin/login')) {
        router.push('/admin/login')
      }
    }
    return Promise.reject(error)
  }
)

 
// APP INITIALIZATION
 

const app = createApp(App)

app.use(router)
app.use(Vue3Toastify, {
  autoClose: 3000,
  position: 'top-right',
  theme: 'light'
})

// Initialize AOS
AOS.init({
  duration: 800,
  once: true,
  offset: 100
})

// Initialize referral tracking
initReferralTracking()

 
// SESSION & AUTH CHECK
 

const user = JSON.parse(localStorage.getItem('user') || 'null')

if (user) {
  // Verify session with backend
  authService.checkAuth()
    .then((valid) => {
      if (!valid) {
        localStorage.removeItem('user')
        localStorage.removeItem('token')
        sessionService.stop() //   Stop session monitoring
        if (router.currentRoute.value.path.startsWith('/admin') || 
            router.currentRoute.value.path.startsWith('/partner') ||
            router.currentRoute.value.path.startsWith('/tour-manager')) {
          router.replace('/admin/login')
        }
      } else {
        sessionService.init()
      }
    })
    .catch(() => {
      localStorage.removeItem('user')
      localStorage.removeItem('token')
      sessionService.stop() //   Stop session monitoring
      if (router.currentRoute.value.path.startsWith('/admin') || 
          router.currentRoute.value.path.startsWith('/partner') ||
          router.currentRoute.value.path.startsWith('/tour-manager')) {
        router.replace('/admin/login')
      }
    })
} else {
  // No user in storage - check if on protected route
  if (window.location.pathname.startsWith('/admin') || 
      window.location.pathname.startsWith('/partner') ||
      window.location.pathname.startsWith('/tour-manager')) {
    router.replace('/admin/login')
  }
}

 
// ROUTE GUARD - SESSION MONITORING FOR PROTECTED ROUTES
 

router.beforeEach((to, from, next) => {
  // Check if route requires authentication
  if (to.meta.requiresAuth || to.path.startsWith('/admin') || 
      to.path.startsWith('/partner') || to.path.startsWith('/tour-manager')) {
    
    // Skip login page
    if (to.path === '/admin/login') {
      // If already authenticated, redirect to dashboard
      if (authService.isAuthenticated()) {
        const dashboard = authService.getRoleBasedDashboard()
        next(dashboard)
        return
      }
      next()
      return
    }
    
    // Check authentication
    if (!authService.isAuthenticated()) {
      // Try to verify with backend
      authService.checkAuth().then((valid) => {
        if (!valid) {
          sessionService.stop() //   Stop session monitoring
          next('/admin/login')
        } else {
          //   Start session monitoring
          sessionService.init()
          next()
        }
      }).catch(() => {
        sessionService.stop() //   Stop session monitoring
        next('/admin/login')
      })
      return
    }
    
    //   User is authenticated - ensure session monitoring is running
    if (!sessionService.active) {
      sessionService.init()
    }
  }
  
  next()
})

 
// WINDOW EVENTS - SESSION EXTENSION
 

//   Extend session when user interacts with the page
const extendSessionOnActivity = () => {
  if (authService.isAuthenticated() && sessionService.active) {
    // The sessionService already handles this via its activity listeners
    // This is just a fallback
  }
}

// Listen for visibility change (user returns to tab)
document.addEventListener('visibilitychange', () => {
  if (!document.hidden && authService.isAuthenticated()) {
    // User returned to the page - check session status
    sessionService.extendSession()
  }
})

// Listen for online/offline events
window.addEventListener('online', () => {
  if (authService.isAuthenticated()) {
    sessionService.extendSession()
  }
})

 
// MOUNT APP
 

app.mount('#app')

 
// EXPORTS
 

export { permissionService, authService, sessionService }