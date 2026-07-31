import api from './api'
import authService from './auth'

class PermissionService {
  constructor() {
    this.permissions = null
    this.userRole = null
    this.dashboardComponents = []
    this.roleName = null
    this.loaded = false
    this.loadingPromise = null
    this.initialized = false
    this.useDefaults = false
  }

   
  // ROLE COMPONENT DEFINITIONS
   

  static ROLE_COMPONENTS = {
    'super_admin': [
      'overview',
      'products',
      'blog',
      'jobs',
      'outlets',
      'statistics',
      'contacts',
      'newsletter',
      'users',
      'permissions',
      'roles',
      'tours',
      'tour-packages',
      'tour-calendar',
      'tour-payments',
      'tour-reports',
      'tour-staff',
      'partners',
      'profile',
      'activities'
    ],
    'admin': [
      'overview',
      'products',
      'blog',
      'jobs',
      'outlets',
      'statistics',
      'contacts',
      'newsletter',
      'users',
      'tours',
      'tour-packages',
      'tour-calendar',
      'tour-payments',
      'tour-reports',
      'tour-staff',
      'partners',
      'profile',
      'activities'
    ],
    'tour_manager': [
      'overview',
      'tours',
      'tour-packages',
      'tour-calendar',
      'tour-payments',
      'tour-reports',
      'tour-staff',
      'profile'
    ],
    'tour_assistant': [
      'overview',
      'tours',
      'tour-calendar',
      'tour-payments',
      'profile'
    ],
    'partner': [
      'overview',
      'partner-links',
      'partner-analytics',
      'profile'
    ],
    'user': [
      'overview',
      'profile'
    ]
  }

   
  // COMPONENT METADATA
   

  static COMPONENT_METADATA = {
    'overview': { label: 'Dashboard', icon: 'fas fa-chart-pie', section: 'Main' },
    'products': { label: 'Products', icon: 'fas fa-box', section: 'Main' },
    'blog': { label: 'Blog Posts', icon: 'fas fa-newspaper', section: 'Main' },
    'jobs': { label: 'Job Management', icon: 'fas fa-briefcase', section: 'Main' },
    'outlets': { label: 'Outlet Locations', icon: 'fas fa-store', section: 'Main' },
    'statistics': { label: 'Statistics', icon: 'fas fa-chart-line', section: 'Main' },
    'contacts': { label: 'Contact Messages', icon: 'fas fa-envelope', section: 'Main' },
    'newsletter': { label: 'Newsletter', icon: 'fas fa-mail-bulk', section: 'Main' },
    'users': { label: 'User Management', icon: 'fas fa-users', section: 'Administration' },
    'permissions': { label: 'Permissions', icon: 'fas fa-shield-alt', section: 'Administration' },
    'roles': { label: 'Roles', icon: 'fas fa-user-tag', section: 'Administration' },
    'components': { label: 'Components', icon: 'fas fa-cubes', section: 'Administration' },
    'tours': { label: 'Tour Bookings', icon: 'fas fa-calendar-check', section: 'Tour Management' },
    'tour-packages': { label: 'Tour Packages', icon: 'fas fa-map', section: 'Tour Management' },
    'tour-calendar': { label: 'Tour Calendar', icon: 'fas fa-calendar-day', section: 'Tour Management' },
    'tour-payments': { label: 'Tour Payments', icon: 'fas fa-credit-card', section: 'Tour Management' },
    'tour-reports': { label: 'Tour Reports', icon: 'fas fa-chart-bar', section: 'Tour Management' },
    'tour-staff': { label: 'Tour Staff', icon: 'fas fa-user-cog', section: 'Tour Management' },
    'partners': { label: 'Partners', icon: 'fas fa-handshake', section: 'Partners' },
    'partner-links': { label: 'Referral Links', icon: 'fas fa-link', section: 'Partners' },
    'partner-analytics': { label: 'Partner Analytics', icon: 'fas fa-chart-line', section: 'Partners' },
    'profile': { label: 'My Profile', icon: 'fas fa-user', section: 'Settings' },
    'activities': { label: 'Activities', icon: 'fas fa-history', section: 'Settings' },
  }

   
  // COMPONENT PATH MAP
   

  static COMPONENT_PATHS = {
    'overview': '/admin/dashboard',
    'products': '/admin/products',
    'blog': '/admin/blog',
    'jobs': '/admin/jobs',
    'outlets': '/admin/outlets',
    'statistics': '/admin/statistics',
    'contacts': '/admin/contacts',
    'newsletter': '/admin/newsletter',
    'users': '/admin/users',
    'permissions': '/admin/permissions',
    'roles': '/admin/roles',
    'components': '/admin/components',
    'tours': '/admin/tours',
    'tour-packages': '/admin/tour/packages',
    'tour-calendar': '/admin/tour/calendar',
    'tour-payments': '/admin/tour/payments',
    'tour-reports': '/admin/tour/reports',
    'tour-staff': '/admin/tour/staff',
    'partners': '/admin/partners',
    'partner-links': '/partner/links',
    'partner-analytics': '/partner/analytics',
    'profile': '/admin/profile',
    'activities': '/admin/activities'
  }

   
  // INITIALIZATION
   

  async init() {
    if (this.initialized) return this
    
    if (authService.isAuthenticated()) {
      await this.loadPermissions()
    } else {
      this.loaded = true
      this.userRole = 'guest'
      this.dashboardComponents = this.getDefaultComponentsForRole('user')
    }
    
    this.initialized = true
    return this
  }

   
  // PERMISSION LOADING - FIXED
   

  async loadPermissions() {
    if (!authService.isAuthenticated()) {
      this.loaded = true
      return false
    }

    if (this.loadingPromise) {
      return this.loadingPromise
    }

    if (this.loaded && this.permissions && !this.useDefaults) {
      return true
    }

    this.loadingPromise = (async () => {
      try {
        const user = authService.getUser()
        const userRole = user?.role || 'user'
        this.userRole = userRole
        
        //   Try to load from API
        try {
          const response = await api.get('admin/permissions/me')
          
          if (response.status === 200 && response.data) {
            const data = response.data
            
            //   Store permissions
            this.permissions = data.permissions || {}
            
            //   IMPORTANT: Parse components from the API response
            let components = []
            
            // Check different response formats
            if (Array.isArray(data.components)) {
              components = data.components
            } else if (Array.isArray(data.data)) {
              components = data.data
            } else if (data.components && Array.isArray(data.components.data)) {
              components = data.components.data
            }
            
            
            this.dashboardComponents = components.map(comp => ({
              key: comp.key || comp.name,
              label: comp.label || comp.name || 'Unknown',
              icon: comp.icon || this.getComponentIcon(comp.key || comp.name),
              section: comp.section || 'Main',
              path: this.getComponentPath(comp.key || comp.name),
              order: comp.order || 0
            }))
            
            
            this.roleName = this.getRoleDisplayName(data.role || userRole)
            this.useDefaults = false
            this.loaded = true
            
            return true
          }
        } catch (apiError) {
          console.warn('Failed to load permissions from API, using defaults:', apiError.message)
          this.useDefaults = true
          this.permissions = {}
        }
        
        if (this.useDefaults || !this.dashboardComponents.length) {
          this.dashboardComponents = this.getDefaultComponentsForRole(userRole)
          this.roleName = this.getRoleDisplayName(userRole)
          this.permissions = {}
          this.loaded = true
          return true
        }
        
        this.loaded = true
        return true
        
      } catch (error) {
        console.error('Error in loadPermissions:', error)
        const user = authService.getUser()
        const role = user?.role || 'user'
        this.userRole = role
        this.dashboardComponents = this.getDefaultComponentsForRole(role)
        this.roleName = this.getRoleDisplayName(role)
        this.permissions = {}
        this.useDefaults = true
        this.loaded = true
        return true
      } finally {
        this.loadingPromise = null
      }
    })()

    return this.loadingPromise
  }

   
  // COMPONENT RETRIEVAL
   

  getDashboardComponents() {
    // components loaded from API
    if (this.dashboardComponents && this.dashboardComponents.length > 0) {
      return this.dashboardComponents
    }
    
    // Fallback: components based on user's role
    const user = authService.getUser()
    const role = user?.role || 'user'
    return this.getDefaultComponentsForRole(role)
  }

  getDefaultComponentsForRole(role) {
    const roleComponents = PermissionService.ROLE_COMPONENTS[role] || []
    const metadata = PermissionService.COMPONENT_METADATA
    const paths = PermissionService.COMPONENT_PATHS
    
    return roleComponents
      .filter(key => metadata[key])
      .map(key => ({
        key: key,
        label: metadata[key].label,
        icon: metadata[key].icon,
        section: metadata[key].section,
        path: paths[key] || `/admin/${key}`
      }))
  }

  getComponentPath(key) {
    return PermissionService.COMPONENT_PATHS[key] || `/admin/${key}`
  }

  getComponentIcon(key) {
    const iconMap = {
      'overview': 'fas fa-home',
      'products': 'fas fa-box',
      'blog': 'fas fa-blog',
      'jobs': 'fas fa-briefcase',
      'outlets': 'fas fa-store',
      'statistics': 'fas fa-chart-bar',
      'contacts': 'fas fa-address-book',
      'newsletter': 'fas fa-envelope',
      'users': 'fas fa-users',
      'permissions': 'fas fa-lock',
      'roles': 'fas fa-user-tag',
      'components': 'fas fa-cubes',
      'tours': 'fas fa-map-marked-alt',
      'tour-packages': 'fas fa-boxes',
      'tour-calendar': 'fas fa-calendar-alt',
      'tour-payments': 'fas fa-credit-card',
      'tour-reports': 'fas fa-file-alt',
      'tour-staff': 'fas fa-user-tie',
      'bookings': 'fas fa-ticket-alt',
      'tour_settings': 'fas fa-cog',
      'partners': 'fas fa-handshake',
      'partner-links': 'fas fa-link',
      'partner-analytics': 'fas fa-chart-line',
      'profile': 'fas fa-user',
      'activities': 'fas fa-activity'
    }
    return iconMap[key] || 'fas fa-puzzle-piece'
  }

  getRoleDisplayName(role) {
    const names = {
      'super_admin': 'Super Admin',
      'admin': 'Admin',
      'tour_manager': 'Tour Manager',
      'tour_assistant': 'Tour Assistant',
      'partner': 'Partner',
      'user': 'User',
      'guest': 'Guest'
    }
    return names[role] || role.charAt(0).toUpperCase() + role.slice(1).replace('_', ' ')
  }

   
   

  can(resource, action = 'read') {
    if (!authService.isAuthenticated()) {
      return false
    }

    if (this.userRole === 'super_admin') {
      return true
    }
    
    const hasComponent = this.dashboardComponents.some(c => c.key === resource)
    if (!hasComponent) return false
    
    if (this.permissions && this.permissions[resource]) {
      return this.permissions[resource][action] === true
    }
    
    return true
  }

  canView(resource) {
    return this.can(resource, 'read')
  }

  canViewComponent(componentKey) {
    if (this.userRole === 'super_admin') {
      return true
    }
    return this.dashboardComponents.some(c => c.key === componentKey)
  }

    canCreate(resource) {
    return this.can(resource, 'create')
  }

  canUpdate(resource) {
    return this.can(resource, 'update')
  }

  canDelete(resource) {
    return this.can(resource, 'delete')
  }  canCreate(resource) {
    return this.can(resource, 'create')
  }

  canUpdate(resource) {
    return this.can(resource, 'update')
  }

  canDelete(resource) {
    return this.can(resource, 'delete')
  }



    canCreate(resource) {
    return this.can(resource, 'create')
  }

  canUpdate(resource) {
    return this.can(resource, 'update')
  }

  canDelete(resource) {
    return this.can(resource, 'delete')
  }



   
  // GETTERS
   

  getUserRole() {
    return this.userRole
  }

  getRoleName() {
    return this.roleName
  }

  getPermissions() {
    return this.permissions
  }

  isDashboardLoaded() {
    return this.loaded
  }

   
  // UTILITY HELPERS
   

  canViewProducts() { return this.canView('products') }
  canViewBlog() { return this.canView('blog') }
  canViewJobs() { return this.canView('jobs') }
  canViewOutlets() { return this.canView('outlets') }
  canViewUsers() { return this.canView('users') }
  canViewPartners() { return this.canView('partners') }
  canViewReferrals() { return this.canView('referrals') }
  canViewStatistics() { return this.canView('statistics') }
  canViewContacts() { return this.canView('contacts') }
  canViewNewsletter() { return this.canView('newsletter') }
  canViewTours() { return this.canView('tours') }
  canViewBookings() { return this.canView('bookings') }
  canViewRoles() { return this.canView('roles') }
  canViewPermissions() { return this.canView('permissions') }
  canViewActivities() { return this.canView('activities') }
  canViewProfile() { return this.canView('profile') }

   
  // CLEAR / RESET
   

  clear() {
    this.permissions = null
    this.userRole = null
    this.dashboardComponents = []
    this.roleName = null
    this.loaded = false
    this.loadingPromise = null
    this.initialized = false
    this.useDefaults = false
  }

  reset() {
    this.clear()
    return this.init()
  }
}

// Export singleton instance
const permissionService = new PermissionService()
export default permissionService