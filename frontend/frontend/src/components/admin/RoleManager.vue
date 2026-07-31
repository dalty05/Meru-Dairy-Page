<template>
  <div class="role-manager">
    <!-- Loading State -->
    <div v-if="loading" class="loading-state">
      <div class="spinner"></div>
      <p>Loading roles...</p>
    </div>

    <!-- Content -->
    <template v-else>
      <!-- Header -->
      <div class="role-header">
        <div class="header-left">
          <h1><i class="fas fa-user-tag"></i> Role Management</h1>
          <p>Create and manage roles with fine-grained permissions</p>
        </div>
        <button @click="openCreateModal" class="btn-primary">
          <i class="fas fa-plus"></i> Create Role
        </button>
      </div>

      <!-- Stats -->
      <div class="stats-row">
        <div class="stat-box">
          <span class="stat-number">{{ roles?.length || 0 }}</span>
          <span class="stat-label">Total Roles</span>
        </div>
        <div class="stat-box">
          <span class="stat-number">{{ systemRoles }}</span>
          <span class="stat-label">System Roles</span>
        </div>
        <div class="stat-box">
          <span class="stat-number">{{ customRoles }}</span>
          <span class="stat-label">Custom Roles</span>
        </div>
      </div>

      <!-- Role List -->
      <div class="role-list">
        <div v-for="role in sortedRoles" :key="role.id" class="role-card">
          <div class="role-card-header">
            <div class="role-info">
              <h3>
                {{ role.name }}
                <span v-if="role.is_system" class="system-badge">System</span>
              </h3>
              <p>{{ role.description || 'No description' }}</p>
            </div>
            <div class="role-stats">
              <span class="user-count">
                <i class="fas fa-users"></i> {{ role.user_count || 0 }} users
              </span>
              <span class="component-count">
                <i class="fas fa-cubes"></i> {{ role.component_count || 0 }} components
              </span>
            </div>
          </div>

          <div class="role-card-body">
            <div class="assigned-components">
              <span class="label">Components:</span>
              <div class="component-tags">
                <span 
                  v-for="rc in getRoleComponents(role.id)" 
                  :key="rc.component_id"
                  class="component-tag"
                  @click="openComponentActions(role, rc)"
                >
                  <i :class="rc.component?.icon || 'fas fa-cube'"></i> 
                  {{ rc.component?.label || 'Unknown' }}
                  <span class="action-summary">
                    {{ getActionSummary(rc.effective_actions || rc.action_overrides) }}
                  </span>
                  <span class="edit-actions-hint">
                    <i class="fas fa-edit"></i>
                  </span>
                </span>
                <span v-if="!getRoleComponents(role.id) || getRoleComponents(role.id).length === 0" class="no-components">
                  No components assigned
                </span>
              </div>
            </div>
          </div>

          <div class="role-card-footer">
            <button @click="editRole(role)" class="btn-edit">
              <i class="fas fa-edit"></i> Edit
            </button>
            <button 
              v-if="!role.is_system" 
              @click="deleteRole(role.id)" 
              class="btn-delete"
            >
              <i class="fas fa-trash"></i> Delete
            </button>
            <button @click="assignUsers(role)" class="btn-users">
              <i class="fas fa-user-plus"></i> Assign Users
            </button>
          </div>
        </div>

        <div v-if="roles.length === 0" class="no-roles">
          <i class="fas fa-user-tag"></i>
          <h3>No Roles Created</h3>
          <p>Create your first role to start managing permissions</p>
          <button @click="openCreateModal" class="btn-primary">Create Role</button>
        </div>
      </div>
    </template>

    <!-- ============================================================
         CREATE/EDIT ROLE MODAL
         ============================================================ -->
    <div v-if="showModal" class="modal-overlay" @click.self="closeModal">
      <div class="modal-container large">
        <div class="modal-header">
          <h2>{{ editingRole ? 'Edit Role' : 'Create New Role' }}</h2>
          <button class="close-btn" @click="closeModal">&times;</button>
        </div>
        
        <div class="modal-body">
          <!-- Role Details -->
          <div class="form-section">
            <h4>Role Details</h4>
            <div class="form-row">
              <div class="form-group">
                <label>Role Name *</label>
                <input 
                  type="text" 
                  v-model="form.name" 
                  placeholder="e.g., Content Manager"
                  required
                >
              </div>
              <div class="form-group">
                <label>Description</label>
                <input 
                  type="text" 
                  v-model="form.description" 
                  placeholder="Brief description of this role"
                >
              </div>
            </div>
          </div>

          <!-- Component Assignment -->
          <div class="form-section component-assignment-section">
            <div class="component-card">
              <div class="component-card-header">
                <div class="card-header-left">
                  <i class="fas fa-cubes"></i>
                  <h4>Assign Components</h4>
                </div>
                <span class="component-count-badge">
                  {{ form.component_ids.length }} selected
                </span>
              </div>
              
              <p class="hint">Click a component to add it to this role, then configure its actions</p>
              
              <!-- Search & Filter -->
              <div class="component-toolbar">
                <div class="search-box">
                  <i class="fas fa-search"></i>
                  <input 
                    type="text" 
                    v-model="componentSearch" 
                    placeholder="Search components..."
                  >
                </div>
                <div class="toolbar-actions">
                  <button @click="selectAllComponents" class="btn-sm btn-outline">
                    <i class="fas fa-check-double"></i> Select All
                  </button>
                  <button @click="deselectAllComponents" class="btn-sm btn-outline">
                    <i class="fas fa-times"></i> Deselect All
                  </button>
                </div>
              </div>

              <!-- Component Grid -->
              <div class="modal-component-grid">
                <template v-for="comp in filteredComponents" :key="comp.id">
                  <div 
                    v-if="comp && comp.id"
                    class="modal-component-item"
                    :class="{ selected: isComponentSelected(comp.id) }"
                  >
                    <div class="modal-component-check" @click="toggleComponent(comp.id)">
                      <i 
                        class="fas" 
                        :class="isComponentSelected(comp.id) ? 'fa-check-square' : 'fa-square'"
                      ></i>
                    </div>
                    
                    <div class="modal-component-info" @click="toggleComponent(comp.id)">
                      <i :class="comp.icon || 'fas fa-puzzle-piece'"></i>
                      <span>{{ comp.label }}</span>
                      <small class="component-key">{{ comp.key }}</small>
                    </div>
                    
                    <!-- Action Toggles -->
                    <div v-if="isComponentSelected(comp.id)" class="modal-component-actions" @click.stop>
                      <div 
                        v-for="action in getAvailableActions(comp.key)" 
                        :key="action"
                        class="action-toggle"
                      >
                        <label class="toggle-label" @click.stop>
                          <span class="action-name">{{ action }}</span>
                          <div class="toggle-switch small">
                            <input 
                              type="checkbox" 
                              :checked="getActionOverride(comp.id, action)"
                              @change="toggleActionOverride(comp.id, action, $event.target.checked)"
                              @click.stop
                            >
                            <span class="toggle-slider"></span>
                          </div>
                        </label>
                      </div>
                    </div>
                  </div>
                </template>
              </div>
              
              <div v-if="filteredComponents.length === 0 && !loading" class="no-components">
                <i class="fas fa-cubes"></i>
                <p>No components available</p>
              </div>
            </div>
          </div>
        </div>

        <div class="modal-footer">
          <span v-if="editingRole" class="selected-count">
            {{ form.component_ids.length }} components selected
          </span>
          <button @click="closeModal" class="btn-cancel">Cancel</button>
          <button @click="saveRole" class="btn-primary" :disabled="saving">
            <i v-if="saving" class="fas fa-spinner fa-spin"></i>
            {{ saving ? 'Saving...' : (editingRole ? 'Update Role' : 'Create Role') }}
          </button>
        </div>
      </div>
    </div>

    <!-- ============================================================
         COMPONENT ACTIONS MODAL
         ============================================================ -->
    <div v-if="showActionsModal" class="modal-overlay" @click.self="closeActionsModal">
      <div class="modal-container medium">
        <div class="modal-header">
          <h2>
            <i :class="selectedActionComponent?.icon || 'fas fa-cube'"></i>
            {{ selectedActionComponent?.label }}
            <small>in {{ selectedActionRole?.name }}</small>
          </h2>
          <button class="close-btn" @click="closeActionsModal">&times;</button>
        </div>
        
        <div class="modal-body">
          <div class="actions-info">
            <p>Configure which actions this role can perform on this component.</p>
            <p class="hint">Uncheck actions to restrict access.</p>
          </div>

          <div class="actions-grid-detailed">
            <div 
              v-for="action in availableActions" 
              :key="action"
              class="action-item-detailed"
            >
              <div class="action-info">
                <span class="action-icon" :class="{ allowed: selectedActionOverrides[action] }">
                  <i :class="getActionIcon(action)"></i>
                </span>
                <div>
                  <div class="action-name-detailed">{{ action }}</div>
                  <div class="action-description">{{ getActionDescription(action) }}</div>
                </div>
              </div>
              <div class="action-toggle-detailed">
                <label class="toggle-label">
                  <span class="action-status" :class="{ allowed: selectedActionOverrides[action] }">
                    {{ selectedActionOverrides[action] ? 'Allowed' : 'Denied' }}
                  </span>
                  <div class="toggle-switch">
                    <input 
                      type="checkbox" 
                      v-model="selectedActionOverrides[action]"
                      @change="saveActionOverrides"
                    >
                    <span class="toggle-slider"></span>
                  </div>
                </label>
              </div>
            </div>
          </div>

          <div class="actions-presets">
            <span class="preset-label">Quick Presets:</span>
            <button @click="setActionsPreset('full')" class="preset-btn">Full Access</button>
            <button @click="setActionsPreset('readonly')" class="preset-btn">Read Only</button>
            <button @click="setActionsPreset('none')" class="preset-btn">No Access</button>
          </div>
        </div>

        <div class="modal-footer">
          <button @click="closeActionsModal" class="btn-cancel">Close</button>
          <button @click="saveActionOverrides" class="btn-primary" :disabled="savingActions">
            {{ savingActions ? 'Saving...' : 'Save Changes' }}
          </button>
        </div>
      </div>
    </div>

    <!-- ============================================================
         ASSIGN USERS MODAL
         ============================================================ -->
    <div v-if="showAssignModal" class="modal-overlay" @click.self="closeAssignModal">
      <div class="modal-container">
        <div class="modal-header">
          <h2>Assign Users to {{ selectedRole?.name }}</h2>
          <button class="close-btn" @click="closeAssignModal">&times;</button>
        </div>
        
        <div class="modal-body">
          <div class="search-box">
            <i class="fas fa-search"></i>
            <input 
              type="text" 
              v-model="userSearch" 
              placeholder="Search users..."
            >
          </div>
          
          <div class="user-list">
            <div 
              v-for="user in filteredUsers" 
              :key="user.id"
              class="user-item"
            >
              <label class="checkbox-label">
                <input 
                  type="checkbox" 
                  :value="user.id"
                  v-model="selectedUserIds"
                >
                <div class="user-info">
                  <span class="user-name">{{ user.full_name }}</span>
                  <span class="user-email">{{ user.email }}</span>
                  <span class="user-role-badge">{{ user.role }}</span>
                </div>
              </label>
            </div>
          </div>
        </div>

        <div class="modal-footer">
          <span class="selected-count">{{ selectedUserIds.length }} users selected</span>
          <button @click="closeAssignModal" class="btn-cancel">Cancel</button>
          <button @click="assignUsersToRole" class="btn-primary" :disabled="saving">
            <i v-if="saving" class="fas fa-spinner fa-spin"></i>
            {{ saving ? 'Assigning...' : 'Assign Users' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { toast } from 'vue3-toastify'
import api from '@/services/api'

 
// STATE
 

const roles = ref([])
const allComponents = ref([])
const roleComponents = ref({})
const loading = ref(true)
const saving = ref(false)
const savingActions = ref(false)

// Modals
const showModal = ref(false)
const showActionsModal = ref(false)
const showAssignModal = ref(false)
const editingRole = ref(null)
const selectedRole = ref(null)
const selectedActionRole = ref(null)
const selectedActionComponent = ref(null)
const selectedActionRC = ref(null)
const selectedUserIds = ref([])

// Form
const form = ref({
  name: '',
  description: '',
  component_ids: []
})

// Component actions
const componentActionOverrides = ref({})
const selectedActionOverrides = ref({})

// Search
const componentSearch = ref('')
const userSearch = ref('')
const users = ref([])

 
// COMPUTED
 

const sortedRoles = computed(() => {
  if (!roles.value || roles.value.length === 0) return []
  return [...roles.value].sort((a, b) => {
    if (a.is_system && !b.is_system) return -1
    if (!a.is_system && b.is_system) return 1
    return a.name.localeCompare(b.name)
  })
})

const systemRoles = computed(() => {
  if (!roles.value) return 0
  return roles.value.filter(r => r.is_system).length
})

const customRoles = computed(() => {
  if (!roles.value) return 0
  return roles.value.filter(r => !r.is_system).length
})

const filteredComponents = computed(() => {
  let components = allComponents.value || []
  
  if (!Array.isArray(components)) return []
  
  components = components.filter(comp => {
    if (!comp) return false
    if (comp.id === undefined || comp.id === null || comp.id === '') return false
    return true
  })
  
  if (componentSearch.value && componentSearch.value.trim()) {
    const search = componentSearch.value.toLowerCase().trim()
    components = components.filter(c => 
      (c.label && c.label.toLowerCase().includes(search)) || 
      (c.key && c.key.toLowerCase().includes(search))
    )
  }
  
  return components
})

const filteredUsers = computed(() => {
  if (!userSearch.value) return users.value
  const search = userSearch.value.toLowerCase()
  return users.value.filter(u => 
    u.full_name.toLowerCase().includes(search) || 
    u.email.toLowerCase().includes(search)
  )
})

const availableActions = computed(() => {
  if (!selectedActionComponent.value) return []
  return getAvailableActions(selectedActionComponent.value.key)
})

 
// METHODS - COMPONENT ACTIONS
 

const getAvailableActions = (componentKey) => {
  if (!componentKey) return ['read']
  
  const actionMap = {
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
  return actionMap[componentKey] || ['read']
}

const getActionSummary = (effectiveActions) => {
  if (!effectiveActions) return ''
  if (typeof effectiveActions !== 'object') return ''
  
  const enabled = Object.keys(effectiveActions).filter(k => effectiveActions[k] === true)
  if (enabled.length === 0) return '🚫'
  if (enabled.length === 1) return enabled[0]
  if (enabled.length === 2) return enabled.join(', ')
  return `${enabled.length} actions`
}

const getActionIcon = (action) => {
  const icons = {
    'create': 'fas fa-plus-circle',
    'read': 'fas fa-eye',
    'update': 'fas fa-edit',
    'delete': 'fas fa-trash-alt',
    'approve': 'fas fa-check-circle',
    'reject': 'fas fa-times-circle'
  }
  return icons[action] || 'fas fa-circle'
}

const getActionDescription = (action) => {
  const descriptions = {
    'create': 'Create new items',
    'read': 'View existing items',
    'update': 'Edit existing items',
    'delete': 'Remove items',
    'approve': 'Approve pending items',
    'reject': 'Reject pending items'
  }
  return descriptions[action] || action
}

const getRoleComponents = (roleId) => {
  if (!roleId) return []
  return roleComponents.value[roleId] || []
}

const getActionOverride = (componentId, action) => {
  if (!componentId) return false
  
  const id = String(componentId)
  
  if (!componentActionOverrides.value[id]) {
    const comp = allComponents.value.find(c => String(c.id) === id)
    if (comp) {
      const actions = getAvailableActions(comp.key)
      const overrides = {}
      for (const a of actions) {
        overrides[a] = true
      }
      componentActionOverrides.value[id] = { ...overrides }
    } else {
      componentActionOverrides.value[id] = {}
    }
  }
  
  return componentActionOverrides.value[id]?.[action] ?? false
}

const toggleActionOverride = (componentId, action, value) => {
  if (!componentId) return
  
  const id = String(componentId)
  
  if (!componentActionOverrides.value[id]) {
    const comp = allComponents.value.find(c => String(c.id) === id)
    if (comp) {
      const actions = getAvailableActions(comp.key)
      const overrides = {}
      for (const a of actions) {
        overrides[a] = true
      }
      componentActionOverrides.value[id] = { ...overrides }
    } else {
      componentActionOverrides.value[id] = {}
    }
  }
  
  if (componentActionOverrides.value[id]) {
    componentActionOverrides.value[id] = {
      ...componentActionOverrides.value[id],
      [action]: value
    }
  }
}

const isComponentSelected = (componentId) => {
  if (!componentId) return false
  const id = String(componentId)
  return form.value.component_ids.some(cid => String(cid) === id)
}

const toggleComponent = (componentId) => {
  if (!componentId) {
    console.warn('  Cannot toggle component: ID is null or undefined')
    return
  }
  
  const id = String(componentId)
  
  const comp = allComponents.value.find(c => String(c.id) === id)
  if (!comp) {
    console.warn('  Component with ID', id, 'not found')
    return
  }
  
  const index = form.value.component_ids.findIndex(cid => String(cid) === id)
  if (index > -1) {
    form.value.component_ids.splice(index, 1)
    delete componentActionOverrides.value[id]
  } else {
    form.value.component_ids.push(id)
    const actions = getAvailableActions(comp.key)
    const overrides = {}
    for (const a of actions) {
      overrides[a] = true
    }
    componentActionOverrides.value[id] = { ...overrides }
  }
}

const selectAllComponents = () => {
  form.value.component_ids = allComponents.value.map(c => String(c.id))
  for (const comp of allComponents.value) {
    const id = String(comp.id)
    const actions = getAvailableActions(comp.key)
    const overrides = {}
    for (const a of actions) {
      overrides[a] = true
    }
    componentActionOverrides.value[id] = { ...overrides }
  }
}

const deselectAllComponents = () => {
  form.value.component_ids = []
  componentActionOverrides.value = {}
}

 
// METHODS - LOAD DATA
 

const loadRoles = async () => {
  loading.value = true
  try {
    const response = await api.get('/admin/roles')
    roles.value = response.data || []
    for (const role of roles.value) {
      await loadRoleComponents(role.id)
    }
  } catch (error) {
    console.error('Error loading roles:', error)
    toast.error('Failed to load roles')
    roles.value = []
  } finally {
    loading.value = false
  }
}

const loadRoleComponents = async (roleId) => {
  try {
    const response = await api.get(`/admin/roles/${roleId}/components`)
    const components = response.data.components || []
    roleComponents.value[roleId] = components.filter(rc => rc && rc.component_id)
  } catch (error) {
    console.error(`Error loading components for role ${roleId}:`, error)
    roleComponents.value[roleId] = []
  }
}

const loadComponents = async () => {
  try {
    const response = await api.get('/admin/permissions/resources')

    let componentsData = []

    if (Array.isArray(response.data)) {
      componentsData = response.data
    } else if (response.data && Array.isArray(response.data.data)) {
      componentsData = response.data.data
    } else if (response.data && Array.isArray(response.data.components)) {
      componentsData = response.data.components
    } else {
      console.warn('  Unexpected components response structure:', response.data)
      componentsData = []
    }

    const validComponents = componentsData
      .filter(comp => comp && comp.id)
      .map((comp) => ({
        id: comp.id,
        key: comp.name || comp.key,
        label: comp.label || comp.name || 'Unknown',
        icon: comp.icon || getComponentIcon(comp.name || comp.key),
        actions: comp.actions || ['read']
      }))

    allComponents.value = validComponents
    
    if (validComponents.length === 0) {
      toast.warning('No components found. Please check your permissions configuration.')
    }
  } catch (error) {
    console.error('Error loading components:', error)
    toast.error('Failed to load components')
    allComponents.value = []
  }
}

const getComponentIcon = (componentName) => {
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
  return iconMap[componentName] || 'fas fa-puzzle-piece'
}

const loadUsers = async () => {
  try {
    const response = await api.get('/admin/users')
    users.value = response.data || []
  } catch (error) {
    console.error('Error loading users:', error)
    users.value = []
  }
}

 
// METHODS - ROLE CRUD
 

const openCreateModal = () => {
  if (allComponents.value.length === 0) {
    loadComponents()
  }
  
  editingRole.value = null
  form.value = { name: '', description: '', component_ids: [] }
  componentActionOverrides.value = {}
  showModal.value = true
}

const editRole = (role) => {
  if (!role || !role.id) {
    console.error('Invalid role')
    return
  }
  
  if (allComponents.value.length === 0) {
    loadComponents()
  }
  
  editingRole.value = role
  
  const freshOverrides = {}
  const componentIds = []
  const rcList = getRoleComponents(role.id)
  
  for (const rc of rcList) {
    if (!rc || !rc.component_id) continue
    
    const compId = String(rc.component_id)
    componentIds.push(compId)
    
    const overrides = rc.action_overrides || {}
    const comp = allComponents.value.find(c => String(c.id) === compId)
    if (comp) {
      const actions = getAvailableActions(comp.key)
      for (const action of actions) {
        if (!(action in overrides)) {
          overrides[action] = true
        }
      }
    }
    freshOverrides[compId] = { ...overrides }
  }
  
  form.value = {
    name: role.name,
    description: role.description || '',
    component_ids: componentIds
  }
  
  componentActionOverrides.value = freshOverrides
  
  showModal.value = true
}

const saveRole = async () => {
  if (!form.value.name) {
    toast.error('Role name is required')
    return
  }

  saving.value = true
  try {
    const data = {
      name: form.value.name,
      description: form.value.description,
      component_ids: form.value.component_ids
    }

    if (editingRole.value) {
      await api.put(`/admin/roles/${editingRole.value.id}`, data)
      
      //   Save action overrides using numeric component ID
      for (const compId of form.value.component_ids) {
        const overrides = componentActionOverrides.value[String(compId)] || {}
        if (Object.keys(overrides).length === 0) continue
        
        try {
          await api.put(`/admin/roles/${editingRole.value.id}/components/${compId}`, {
            action_overrides: overrides
          })
        } catch (err) {
          console.warn(`Failed to save overrides for component ${compId}:`, err)
        }
      }
      
      toast.success('Role updated successfully')
    } else {
      const response = await api.post('/admin/roles', data)
      toast.success('Role created successfully')
    }

    closeModal()
    //   Refresh all data
    await loadRoles()
    await loadComponents()
  } catch (error) {
    console.error('Error saving role:', error)
    toast.error(error.response?.data?.error || 'Failed to save role')
  } finally {
    saving.value = false
  }
}

const deleteRole = async (roleId) => {
  if (!confirm('Are you sure you want to delete this role? This action cannot be undone.')) {
    return
  }
  try {
    await api.delete(`/admin/roles/${roleId}`)
    toast.success('Role deleted successfully')
    //   Refresh all data
    await loadRoles()
    await loadComponents()
  } catch (error) {
    console.error('Error deleting role:', error)
    toast.error(error.response?.data?.error || 'Failed to delete role')
  }
}

 
// METHODS - COMPONENT ACTIONS MODAL
 

const openComponentActions = (role, roleComponent) => {
  if (!role || !role.id) {
    console.error('Invalid role')
    return
  }
  
  if (!roleComponent || !roleComponent.component_id) {
    console.error('Invalid roleComponent:', roleComponent)
    return
  }
  
  selectedActionRole.value = role
  selectedActionComponent.value = roleComponent.component
  selectedActionRC.value = roleComponent
  
  const existingOverrides = roleComponent.action_overrides || {}
  const freshOverrides = { ...existingOverrides }
  const actions = getAvailableActions(roleComponent.component?.key || '')
  
  for (const action of actions) {
    if (!(action in freshOverrides)) {
      freshOverrides[action] = true
    }
  }
  
  selectedActionOverrides.value = freshOverrides
  showActionsModal.value = true
}

const saveActionOverrides = async () => {
  if (!selectedActionRC.value || !selectedActionRole.value) {
    toast.error('Missing role or component data')
    return
  }
  
  if (!selectedActionRC.value.component_id) {
    toast.error('Invalid component ID')
    return
  }
  
  savingActions.value = true
  try {
    //   Use numeric component_id
    const componentId = selectedActionRC.value.component_id
    
    await api.put(
      `/admin/roles/${selectedActionRole.value.id}/components/${componentId}`,
      { action_overrides: selectedActionOverrides.value }
    )
    
    toast.success('Action permissions updated')
    
    const rcList = roleComponents.value[selectedActionRole.value.id]
    if (rcList) {
      const rc = rcList.find(r => r.component_id === componentId)
      if (rc) {
        rc.action_overrides = { ...selectedActionOverrides.value }
        rc.effective_actions = { ...selectedActionOverrides.value }
      }
    }
    closeActionsModal()
    //   Refresh roles to update component tags
    await loadRoles()
  } catch (error) {
    console.error('Error saving action overrides:', error)
    toast.error(error.response?.data?.error || 'Failed to update action permissions')
  } finally {
    savingActions.value = false
  }
}

const setActionsPreset = (preset) => {
  const actions = getAvailableActions(selectedActionComponent.value?.key || '')
  const freshOverrides = {}
  
  if (preset === 'full') {
    for (const action of actions) {
      freshOverrides[action] = true
    }
  } else if (preset === 'readonly') {
    for (const action of actions) {
      freshOverrides[action] = (action === 'read')
    }
  } else if (preset === 'none') {
    for (const action of actions) {
      freshOverrides[action] = false
    }
  }
  
  selectedActionOverrides.value = freshOverrides
}

const closeActionsModal = () => {
  showActionsModal.value = false
  selectedActionRole.value = null
  selectedActionComponent.value = null
  selectedActionRC.value = null
  selectedActionOverrides.value = {}
}

 
// METHODS - USER ASSIGNMENT
 

const assignUsers = (role) => {
  selectedRole.value = role
  selectedUserIds.value = []
  showAssignModal.value = true
}

const assignUsersToRole = async () => {
  if (selectedUserIds.value.length === 0) {
    toast.error('Please select at least one user')
    return
  }

  saving.value = true
  try {
    for (const userId of selectedUserIds.value) {
      await api.put(`/admin/users/${userId}`, { role_id: selectedRole.value.id })
    }
    toast.success(`${selectedUserIds.value.length} users assigned to ${selectedRole.value.name}`)
    closeAssignModal()
    //   Refresh all data
    await loadRoles()
    await loadUsers()
  } catch (error) {
    console.error('Error assigning users:', error)
    toast.error('Failed to assign users')
  } finally {
    saving.value = false
  }
}

 
// MODAL CONTROLS
 

const closeModal = () => {
  showModal.value = false
  editingRole.value = null
  form.value = { name: '', description: '', component_ids: [] }
  componentActionOverrides.value = {}
}

const closeAssignModal = () => {
  showAssignModal.value = false
  selectedRole.value = null
  selectedUserIds.value = []
}

 
// LIFECYCLE
 

onMounted(() => {
  loadRoles()
  loadComponents()
  loadUsers()
})
</script>




<style scoped>
/* ============================================================
   ROLE MANAGER STYLES
   ============================================================ */

.role-manager {
  padding: 0;
  max-width: 1400px;
  margin: 0 auto;
}

/* ========== HEADER ========== */
.role-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1.5rem;
  flex-wrap: wrap;
  gap: 1rem;
}

.role-header h1 {
  font-size: 1.5rem;
  font-weight: 600;
  color: #1e3a8a;
  margin: 0 0 0.25rem;
}

.role-header h1 i {
  margin-right: 0.5rem;
}

.role-header p {
  font-size: 0.85rem;
  color: #6b7280;
  margin: 0;
}

/* ========== STATS ========== */
.stats-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.stat-box {
  background: white;
  border-radius: 12px;
  padding: 1rem 1.5rem;
  display: flex;
  flex-direction: column;
  border: 1px solid #e5e7eb;
}

.stat-number {
  font-size: 1.75rem;
  font-weight: 700;
  color: #1e3a8a;
}

.stat-label {
  font-size: 0.85rem;
  color: #6b7280;
  margin-top: 0.25rem;
}

/* ========== ROLE CARDS ========== */
.role-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.role-card {
  background: white;
  border-radius: 12px;
  border: 1px solid #e5e7eb;
  overflow: hidden;
  transition: all 0.2s;
}

.role-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
}

.role-card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  padding: 1rem 1.5rem;
  background: #f8fafc;
  border-bottom: 1px solid #e5e7eb;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.role-info h3 {
  font-size: 1.1rem;
  font-weight: 600;
  color: #1a1a2e;
  margin: 0 0 0.25rem;
}

.role-info p {
  font-size: 0.85rem;
  color: #6b7280;
  margin: 0;
}

.system-badge {
  font-size: 0.65rem;
  font-weight: 600;
  padding: 0.15rem 0.5rem;
  border-radius: 12px;
  background: #e5e7eb;
  color: #6b7280;
  margin-left: 0.5rem;
}

.role-stats {
  display: flex;
  gap: 1rem;
  font-size: 0.8rem;
  color: #6b7280;
}

.role-stats i {
  margin-right: 0.25rem;
}

.role-card-body {
  padding: 1rem 1.5rem;
}

.assigned-components {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.assigned-components .label {
  font-size: 0.8rem;
  font-weight: 600;
  color: #6b7280;
  padding-top: 0.25rem;
}

.component-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.component-tag {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.25rem 0.6rem;
  background: #eff6ff;
  color: #1e40af;
  border-radius: 6px;
  font-size: 0.75rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  border: 1px solid transparent;
}

.component-tag:hover {
  background: #dbeafe;
  border-color: #93c5fd;
}

.component-tag .action-summary {
  font-size: 0.6rem;
  color: #6b7280;
  background: rgba(255, 255, 255, 0.5);
  padding: 0.05rem 0.3rem;
  border-radius: 3px;
}

.component-tag .edit-actions-hint {
  font-size: 0.6rem;
  color: #94a3b8;
  opacity: 0.6;
}

.component-tag:hover .edit-actions-hint {
  opacity: 1;
  color: #3b82f6;
}

.no-components {
  font-size: 0.85rem;
  color: #94a3b8;
}

.role-card-footer {
  display: flex;
  gap: 0.5rem;
  padding: 0.75rem 1.5rem;
  border-top: 1px solid #e5e7eb;
  background: #fafbfc;
}

.role-card-footer button {
  padding: 0.4rem 0.8rem;
  border: none;
  border-radius: 6px;
  font-size: 0.8rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}

.btn-edit {
  background: #eff6ff;
  color: #1e40af;
}

.btn-edit:hover {
  background: #dbeafe;
}

.btn-delete {
  background: #fef2f2;
  color: #dc2626;
}

.btn-delete:hover {
  background: #fee2e2;
}

.btn-users {
  background: #f5f3ff;
  color: #7c3aed;
}

.btn-users:hover {
  background: #ede9fe;
}

/* ========== BUTTONS ========== */
.btn-primary {
  background: #1e3a8a;
  color: white;
  border: none;
  padding: 0.6rem 1.2rem;
  border-radius: 8px;
  cursor: pointer;
  font-weight: 500;
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  transition: all 0.2s;
}

.btn-primary:hover:not(:disabled) {
  background: #1a2d6e;
  transform: translateY(-1px);
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn-cancel {
  background: #f3f4f6;
  color: #374151;
  border: none;
  border-radius: 8px;
  padding: 0.6rem 1.2rem;
  font-weight: 500;
  cursor: pointer;
  transition: 0.2s;
}

.btn-cancel:hover {
  background: #e5e7eb;
}

.btn-sm {
  padding: 0.3rem 0.6rem;
  font-size: 0.75rem;
  border-radius: 4px;
}

.btn-outline {
  background: transparent;
  border: 1px solid #d1d5db;
  color: #4b5563;
}

.btn-outline:hover {
  background: #f3f4f6;
}

/* ========== LOADING ========== */
.loading-state {
  text-align: center;
  padding: 3rem;
}

.spinner {
  width: 40px;
  height: 40px;
  border: 4px solid #e5e7eb;
  border-top-color: #1e3a8a;
  border-radius: 50%;
  margin: 0 auto 1rem;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* ========== NO ROLES ========== */
.no-roles {
  text-align: center;
  padding: 3rem;
  color: #6b7280;
}

.no-roles i {
  font-size: 2.5rem;
  color: #d1d5db;
  margin-bottom: 0.5rem;
}

.no-roles h3 {
  color: #1a1a2e;
  margin: 0.5rem 0;
}

/* ========== MODALS ========== */
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.65);
  backdrop-filter: blur(4px);
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 1rem;
  z-index: 9999;
  animation: fadeIn 0.2s ease;
}

.modal-container {
  width: 100%;
  background: #fff;
  border-radius: 20px;
  overflow: hidden;
  box-shadow: 0 25px 50px rgba(0,0,0,0.25);
  animation: modalPop 0.25s ease;
  max-height: 95vh;
  display: flex;
  flex-direction: column;
}

.modal-container.large { max-width: 900px; }
.modal-container.medium { max-width: 650px; }
.modal-container.small { max-width: 500px; }

.modal-header {
  padding: 1.25rem 1.5rem;
  border-bottom: 1px solid #e5e7eb;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: linear-gradient(135deg, #1e3a8a, #2563eb);
  color: white;
  flex-shrink: 0;
}

.modal-header h2 {
  margin: 0;
  color: white;
  font-size: 1.15rem;
  font-weight: 600;
}

.modal-header h2 small {
  font-size: 0.8rem;
  font-weight: 400;
  opacity: 0.8;
  margin-left: 0.5rem;
}

.modal-header h2 i {
  margin-right: 0.5rem;
}

.modal-body {
  padding: 1.5rem;
  overflow-y: auto;
  flex: 1;
}

.modal-footer {
  padding: 1rem 1.5rem;
  border-top: 1px solid #e5e7eb;
  display: flex;
  justify-content: flex-end;
  align-items: center;
  gap: 0.75rem;
  flex-shrink: 0;
  flex-wrap: wrap;
}

.close-btn {
  width: 38px;
  height: 38px;
  border-radius: 50%;
  border: none;
  background: rgba(255,255,255,0.15);
  color: white;
  cursor: pointer;
  font-size: 1.3rem;
  transition: 0.2s;
}

.close-btn:hover {
  background: rgba(255,255,255,0.25);
}

.selected-count {
  font-size: 0.85rem;
  color: #6b7280;
  margin-right: auto;
}

/* ========== FORM SECTIONS ========== */
.form-section {
  margin-bottom: 1.5rem;
}

.form-section h4 {
  font-size: 1rem;
  font-weight: 600;
  color: #1a1a2e;
  margin: 0 0 0.75rem;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
}

.form-group {
  margin-bottom: 0.75rem;
}

.form-group label {
  display: block;
  font-size: 0.85rem;
  font-weight: 600;
  color: #374151;
  margin-bottom: 0.25rem;
}

.form-group input,
.form-group select,
.form-group textarea {
  width: 100%;
  border: 1px solid #d1d5db;
  border-radius: 8px;
  padding: 0.6rem 0.8rem;
  transition: 0.2s;
  font-size: 0.9rem;
}

.form-group input:focus,
.form-group select:focus,
.form-group textarea:focus {
  outline: none;
  border-color: #2563eb;
  box-shadow: 0 0 0 3px rgba(37,99,235,0.12);
}

/* ========== COMPONENT ASSIGNMENT ========== */
.component-assignment-section {
  margin-top: 0.5rem;
}

.component-card {
  background: #f8fafc;
  border-radius: 12px;
  padding: 1.25rem;
  border: 1px solid #e5e7eb;
}

.component-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.5rem;
}

.card-header-left {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.card-header-left i {
  color: #1e3a8a;
}

.card-header-left h4 {
  margin: 0;
  font-size: 0.95rem;
  font-weight: 600;
  color: #1a1a2e;
}

.component-count-badge {
  font-size: 0.75rem;
  font-weight: 500;
  padding: 0.2rem 0.6rem;
  border-radius: 12px;
  background: #dbeafe;
  color: #1e40af;
}

.hint {
  font-size: 0.8rem;
  color: #6b7280;
  margin: 0 0 0.75rem;
}

.component-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 0.75rem;
  flex-wrap: wrap;
}

.component-toolbar .search-box {
  flex: 1;
  position: relative;
  min-width: 150px;
}

.component-toolbar .search-box i {
  position: absolute;
  left: 10px;
  top: 50%;
  transform: translateY(-50%);
  color: #9ca3af;
}

.component-toolbar .search-box input {
  width: 100%;
  padding: 0.4rem 0.6rem 0.4rem 2rem;
  border: 1px solid #d1d5db;
  border-radius: 6px;
  font-size: 0.8rem;
}

.toolbar-actions {
  display: flex;
  gap: 0.5rem;
}

/* ========== COMPONENT GRID ========== */
.modal-component-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 0.5rem;
  max-height: 250px;
  overflow-y: auto;
  padding-right: 0.25rem;
}

.modal-component-grid::-webkit-scrollbar {
  width: 6px;
}

.modal-component-grid::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 3px;
}

.modal-component-grid::-webkit-scrollbar-thumb {
  background: #cbd5e1;
  border-radius: 3px;
}

.modal-component-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.4rem 0.6rem;
  background: white;
  border-radius: 6px;
  border: 1px solid #e5e7eb;
  cursor: pointer;
  transition: all 0.2s;
  flex-wrap: wrap;
}

.modal-component-item:hover {
  border-color: #94a3b8;
}

.modal-component-item.selected {
  border-color: #1e3a8a;
  background: #eff6ff;
}

.modal-component-check {
  font-size: 1rem;
  color: #94a3b8;
  flex-shrink: 0;
}

.modal-component-item.selected .modal-component-check {
  color: #1e3a8a;
}

.modal-component-info {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  flex: 1;
  min-width: 0;
}

.modal-component-info i {
  font-size: 0.8rem;
  color: #6b7280;
  flex-shrink: 0;
}

.modal-component-info span {
  font-size: 0.8rem;
  font-weight: 500;
  color: #1a1a2e;
}

.modal-component-info .component-key {
  font-size: 0.6rem;
  color: #94a3b8;
  background: #f1f5f9;
  padding: 0.05rem 0.3rem;
  border-radius: 3px;
}

.modal-component-actions {
  display: flex;
  gap: 0.25rem;
  flex-wrap: wrap;
  width: 100%;
  margin-top: 0.25rem;
  padding-top: 0.25rem;
  border-top: 1px dashed #e5e7eb;
}

.action-toggle {
  display: flex;
  align-items: center;
}

.toggle-label {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  cursor: pointer;
  font-size: 0.7rem;
  color: #4b5563;
}

.toggle-label .action-name {
  text-transform: capitalize;
}

/* ========== TOGGLE SWITCH ========== */
.toggle-switch {
  position: relative;
  width: 30px;
  height: 16px;
  flex-shrink: 0;
}

.toggle-switch.small {
  width: 24px;
  height: 13px;
}

.toggle-switch input {
  opacity: 0;
  width: 0;
  height: 0;
}

.toggle-switch .toggle-slider {
  position: absolute;
  inset: 0;
  background: #d1d5db;
  border-radius: 16px;
  transition: all 0.3s;
}

.toggle-switch .toggle-slider::before {
  content: '';
  position: absolute;
  height: 12px;
  width: 12px;
  left: 2px;
  bottom: 2px;
  background: white;
  border-radius: 50%;
  transition: all 0.3s;
}

.toggle-switch.small .toggle-slider::before {
  height: 9px;
  width: 9px;
  left: 2px;
  bottom: 2px;
}

.toggle-switch input:checked + .toggle-slider {
  background: #1e3a8a;
}

.toggle-switch input:checked + .toggle-slider::before {
  transform: translateX(14px);
}

.toggle-switch.small input:checked + .toggle-slider::before {
  transform: translateX(11px);
}

/* ========== ACTIONS DETAILED ========== */
.actions-info {
  margin-bottom: 1rem;
}

.actions-info p {
  margin: 0.25rem 0;
  font-size: 0.9rem;
  color: #4b5563;
}

.actions-info .hint {
  font-size: 0.8rem;
  color: #6b7280;
}

.actions-grid-detailed {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  margin-bottom: 1rem;
}

.action-item-detailed {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.5rem 0.75rem;
  background: #f8fafc;
  border-radius: 8px;
  border: 1px solid #e5e7eb;
}

.action-info {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.action-icon {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #e5e7eb;
  color: #6b7280;
  font-size: 0.8rem;
}

.action-icon.allowed {
  background: #d1fae5;
  color: #16a34a;
}

.action-name-detailed {
  font-size: 0.85rem;
  font-weight: 500;
  color: #1a1a2e;
  text-transform: capitalize;
}

.action-description {
  font-size: 0.7rem;
  color: #6b7280;
}

.action-toggle-detailed {
  display: flex;
  align-items: center;
}

.action-status {
  font-size: 0.7rem;
  font-weight: 500;
  padding: 0.1rem 0.4rem;
  border-radius: 4px;
  margin-right: 0.5rem;
}

.action-status.allowed {
  background: #d1fae5;
  color: #16a34a;
}

.action-status:not(.allowed) {
  background: #fee2e2;
  color: #dc2626;
}

/* ========== ACTIONS PRESETS ========== */
.actions-presets {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
  padding-top: 0.5rem;
  border-top: 1px solid #e5e7eb;
}

.preset-label {
  font-size: 0.8rem;
  color: #6b7280;
  font-weight: 500;
}

.preset-btn {
  padding: 0.2rem 0.6rem;
  border: 1px solid #e5e7eb;
  border-radius: 4px;
  background: white;
  font-size: 0.7rem;
  color: #4b5563;
  cursor: pointer;
  transition: all 0.2s;
}

.preset-btn:hover {
  background: #f3f4f6;
  border-color: #94a3b8;
}

/* ========== USER ASSIGNMENT ========== */
.user-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  max-height: 300px;
  overflow-y: auto;
}

.user-item {
  padding: 0.5rem 0.75rem;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  transition: all 0.2s;
}

.user-item:hover {
  background: #f8fafc;
}

.checkbox-label {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  cursor: pointer;
  width: 100%;
}

.checkbox-label input[type="checkbox"] {
  width: 18px;
  height: 18px;
  cursor: pointer;
  flex-shrink: 0;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  flex-wrap: wrap;
  flex: 1;
}

.user-name {
  font-weight: 500;
  color: #1a1a2e;
  font-size: 0.9rem;
}

.user-email {
  font-size: 0.8rem;
  color: #6b7280;
}

.user-role-badge {
  font-size: 0.65rem;
  font-weight: 500;
  padding: 0.1rem 0.5rem;
  border-radius: 12px;
  background: #e5e7eb;
  color: #4b5563;
}

/* ========== ANIMATIONS ========== */
@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

@keyframes modalPop {
  from {
    opacity: 0;
    transform: translateY(15px) scale(0.98);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

/* ========== RESPONSIVE ========== */
@media (max-width: 1024px) {
  .stats-row {
    grid-template-columns: repeat(3, 1fr);
  }
  
  .form-row {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .role-header {
    flex-direction: column;
    align-items: flex-start;
  }
  
  .stats-row {
    grid-template-columns: 1fr 1fr;
  }
  
  .role-card-header {
    flex-direction: column;
  }
  
  .role-stats {
    width: 100%;
  }
  
  .modal-container.large,
  .modal-container.medium {
    max-width: 100%;
    margin: 0 0.5rem;
  }
  
  .modal-component-grid {
    grid-template-columns: 1fr;
    max-height: 200px;
  }
  
  .component-toolbar {
    flex-direction: column;
  }
  
  .component-toolbar .search-box {
    width: 100%;
  }
  
  .modal-footer {
    flex-direction: column;
  }
  
  .modal-footer .selected-count {
    margin-right: 0;
  }
  
  .action-item-detailed {
    flex-direction: column;
    align-items: flex-start;
    gap: 0.5rem;
  }
  
  .action-toggle-detailed {
    width: 100%;
    justify-content: space-between;
  }
}

@media (max-width: 480px) {
  .stats-row {
    grid-template-columns: 1fr;
  }
  
  .role-card-footer {
    flex-wrap: wrap;
  }
  
  .role-card-footer button {
    flex: 1;
    justify-content: center;
  }
}
</style>