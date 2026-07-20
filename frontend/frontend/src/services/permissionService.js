// frontend/src/services/permissionService.js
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

  // ============================================================
  // ROLE COMPONENT DEFINITIONS - Single Source of Truth
  // ============================================================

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

  // ============================================================
  // COMPONENT METADATA - With Detailed Sections
  // ============================================================

  static COMPONENT_METADATA = {
    //  MAIN SECTION
    'overview': { label: 'Overview', icon: 'fas fa-home', section: 'Main' },
    'products': { label: 'Products', icon: 'fas fa-box', section: 'Main' },
    'outlets': { label: 'Outlets', icon: 'fas fa-store', section: 'Main' },
    'contacts': { label: 'Contacts', icon: 'fas fa-address-book', section: 'Main' },
    
    //  CONTENT SECTION
    'blog': { label: 'Blog', icon: 'fas fa-blog', section: 'Content' },
    'newsletter': { label: 'Newsletter', icon: 'fas fa-envelope', section: 'Content' },
    'jobs': { label: 'Jobs', icon: 'fas fa-briefcase', section: 'Content' },
    
    //  ANALYTICS SECTION
    'statistics': { label: 'Statistics', icon: 'fas fa-chart-bar', section: 'Analytics' },
    'tour-reports': { label: 'Tour Reports', icon: 'fas fa-file-alt', section: 'Analytics' },
    'partner-analytics': { label: 'Partner Analytics', icon: 'fas fa-chart-line', section: 'Analytics' },
    
    //  ADMIN SECTION
    'users': { label: 'Users', icon: 'fas fa-users', section: 'Admin' },
    'permissions': { label: 'Permissions', icon: 'fas fa-lock', section: 'Admin' },
    'roles': { label: 'Roles', icon: 'fas fa-user-tag', section: 'Admin' },
    'components': { label: 'Components', icon: 'fas fa-cubes', section: 'Admin' },
    'activities': { label: 'Activities', icon: 'fas fa-activity', section: 'Admin' },
    
    //  TOUR SECTION
    'tours': { label: 'Tour Bookings', icon: 'fas fa-map-marked-alt', section: 'Tour' },
    'tour-packages': { label: 'Tour Packages', icon: 'fas fa-boxes', section: 'Tour' },
    'tour-calendar': { label: 'Tour Calendar', icon: 'fas fa-calendar-alt', section: 'Tour' },
    'tour-payments': { label: 'Tour Payments', icon: 'fas fa-credit-card', section: 'Tour' },
    'tour-staff': { label: 'Tour Staff', icon: 'fas fa-user-tie', section: 'Tour' },
    'tour-staff': { label: 'Tour Staff', icon: 'fas fa-user-tie', section: 'Tour' },  
    
    //  PARTNERS SECTION
    'partners': { label: 'Partners', icon: 'fas fa-handshake', section: 'Partners' },
    'partner-links': { label: 'Referral Links', icon: 'fas fa-link', section: 'Partners' },
    
    //  SETTINGS SECTION
    'profile': { label: 'Profile', icon: 'fas fa-user-cog', section: 'Settings' },
  }

  // ============================================================
  // COMPONENT PATH MAP
  // ============================================================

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

  // ============================================================
  // COMPONENT ACTION MAP
  // ============================================================

  static COMPONENT_ACTIONS = {
    'overview': ['read'],
    'products': ['create', 'read', 'update', 'delete'],
    'blog': ['create', 'read', 'update', 'delete'],
    'jobs': ['create', 'read', 'update', 'delete'],
    'outlets': ['create', 'read', 'update', 'delete'],
    'statistics': ['read'],
    'contacts': ['read', 'update', 'delete'],
    'newsletter': ['create', 'read', 'update', 'delete'],
    'users': ['create', 'read', 'update', 'delete'],
    'permissions': ['read', 'update'],
    'roles': ['create', 'read', 'update', 'delete'],
    'components': ['create', 'read', 'update', 'delete'],
    'tours': ['create', 'read', 'update', 'delete'],
    'tour-packages': ['create', 'read', 'update', 'delete'],
    'tour-calendar': ['read', 'update'],
    'tour-payments': ['read', 'update'],
    'tour-reports': ['read'],
    'tour-staff': ['read', 'update'],
    'bookings': ['create', 'read', 'update', 'delete', 'approve', 'reject'],
    'tour_settings': ['read', 'update'],
    'partners': ['create', 'read', 'update', 'delete'],
    'partner-links': ['create', 'read', 'update', 'delete'],
    'partner-analytics': ['read'],
    'profile': ['read', 'update'],
    'activities': ['read'],
  }

  // ============================================================
  // SECTION ORDER - Controls display order in sidebar
  // ============================================================

  static SECTION_ORDER = [
    'Main',
    'Content',
    'Analytics',
    'Tour',
    'Partners',
    'Admin',
    'Settings'
  ]

  // ============================================================
  // INITIALIZATION
  // ============================================================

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

  // ============================================================
  // PERMISSION LOADING
  // ============================================================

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
        
        try {
          const response = await api.get('/admin/permissions/me')
          
          if (response.status === 200 && response.data) {
            this.permissions = response.data.permissions || {}
            
            // If components are returned from API, use them
            if (response.data.components && response.data.components.length > 0) {
              this.dashboardComponents = response.data.components.map(c => ({
                key: c.key || c,
                label: c.label || this.getComponentLabel(c.key || c),
                icon: c.icon || this.getComponentIcon(c.key || c),
                section: c.section || this.getComponentSection(c.key || c),
                path: c.path || this.getComponentPath(c.key || c)
              }))
            } else {
              // Otherwise use role-based components
              this.dashboardComponents = this.getDashboardComponents()
            }
            
            this.useDefaults = false
          }
        } catch (apiError) {
          console.warn('Failed to load permissions from API, using defaults:', apiError.message)
          this.useDefaults = true
          this.permissions = {}
          this.dashboardComponents = this.getDashboardComponents()
        }
        
        this.roleName = this.getRoleDisplayName(this.userRole)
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

  // ============================================================
  // COMPONENT RETRIEVAL
  // ============================================================

  getDashboardComponents() {
    const role = this.userRole || 'user'
    const roleComponents = PermissionService.ROLE_COMPONENTS[role] || []
    const metadata = PermissionService.COMPONENT_METADATA
    const paths = PermissionService.COMPONENT_PATHS
    
    const components = roleComponents
      .filter(key => metadata[key])
      .map(key => ({
        key: key,
        label: metadata[key].label,
        icon: metadata[key].icon,
        section: metadata[key].section,
        path: paths[key] || `/admin/${key}`
      }))
    
    // Sort by section order
    return this.sortComponentsBySection(components)
  }

  getDefaultComponentsForRole(role) {
    const roleComponents = PermissionService.ROLE_COMPONENTS[role] || []
    const metadata = PermissionService.COMPONENT_METADATA
    const paths = PermissionService.COMPONENT_PATHS
    
    const components = roleComponents
      .filter(key => metadata[key])
      .map(key => ({
        key: key,
        label: metadata[key].label,
        icon: metadata[key].icon,
        section: metadata[key].section,
        path: paths[key] || `/admin/${key}`
      }))
    
    return this.sortComponentsBySection(components)
  }

  getDashboardSections() {
    const components = this.dashboardComponents
    const sections = {}
    
    components.forEach(comp => {
      const section = comp.section || 'Main'
      if (!sections[section]) sections[section] = []
      sections[section].push(comp)
    })
    
    // Return sections in the defined order
    const orderedSections = {}
    PermissionService.SECTION_ORDER.forEach(sectionName => {
      if (sections[sectionName]) {
        orderedSections[sectionName] = sections[sectionName]
      }
    })
    
    // Add any remaining sections not in the order list
    Object.keys(sections).forEach(sectionName => {
      if (!orderedSections[sectionName]) {
        orderedSections[sectionName] = sections[sectionName]
      }
    })
    
    return orderedSections
  }

  sortComponentsBySection(components) {
    const sectionOrder = PermissionService.SECTION_ORDER
    return components.sort((a, b) => {
      const indexA = sectionOrder.indexOf(a.section)
      const indexB = sectionOrder.indexOf(b.section)
      if (indexA === -1 && indexB === -1) return 0
      if (indexA === -1) return 1
      if (indexB === -1) return -1
      return indexA - indexB
    })
  }

  // ============================================================
  // COMPONENT HELPERS
  // ============================================================

  getComponentLabel(key) {
    return PermissionService.COMPONENT_METADATA[key]?.label || key.charAt(0).toUpperCase() + key.slice(1).replace('-', ' ')
  }

  getComponentIcon(key) {
    return PermissionService.COMPONENT_METADATA[key]?.icon || 'fas fa-cube'
  }

  getComponentSection(key) {
    return PermissionService.COMPONENT_METADATA[key]?.section || 'Main'
  }

  getComponentPath(key) {
    return PermissionService.COMPONENT_PATHS[key] || `/admin/${key}`
  }

  getComponentActions(componentKey) {
    return PermissionService.COMPONENT_ACTIONS[componentKey] || ['read']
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

  // ============================================================
  // PERMISSION CHECKS
  // ============================================================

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
    
    const allowedActions = this.getComponentActions(resource)
    return allowedActions.includes(action)
  }

  canView(resource) {
    return this.can(resource, 'read')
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

  canViewComponent(componentKey) {
    if (this.userRole === 'super_admin') {
      return true
    }
    return this.dashboardComponents.some(c => c.key === componentKey)
  }

  // ============================================================
  // GETTERS
  // ============================================================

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

  // ============================================================
  // UTILITY HELPERS
  // ============================================================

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

  // ============================================================
  // CLEAR / RESET
  // ============================================================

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