<template>
  <div class="tour-staff-management">
    <!-- Header -->
    <div class="management-header">
      <div class="header-left">
        <h1>Tour Staff Management</h1>
        <p>Manage tour managers and assistants</p>
      </div>
    </div>

    <!-- Stats Cards -->
    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon blue"><i class="fas fa-users"></i></div>
        <div class="stat-info">
          <h3>{{ stats.total || 0 }}</h3>
          <p>Total Staff</p>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon green"><i class="fas fa-user-check"></i></div>
        <div class="stat-info">
          <h3>{{ stats.active || 0 }}</h3>
          <p>Active</p>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon orange"><i class="fas fa-user-clock"></i></div>
        <div class="stat-info">
          <h3>{{ stats.inactive || 0 }}</h3>
          <p>Inactive</p>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon purple"><i class="fas fa-user-tie"></i></div>
        <div class="stat-info">
          <h3>{{ stats.managers || 0 }}</h3>
          <p>Managers</p>
        </div>
      </div>
    </div>

    <!-- Search and Filter -->
    <div class="search-section">
      <div class="search-box">
        <i class="fas fa-search"></i>
        <input 
          type="text" 
          v-model="searchQuery" 
          placeholder="Search staff by name or email..."
          @input="handleSearch"
        >
      </div>
      <div class="filter-options">
        <select v-model="statusFilter" @change="loadStaff" class="filter-select">
          <option value="all">All Staff</option>
          <option value="active">Active Only</option>
          <option value="inactive">Inactive Only</option>
        </select>
      </div>
    </div>

    <!-- Loading -->
    <div v-if="loading" class="loading-state">
      <div class="spinner"></div>
      <p>Loading staff...</p>
    </div>

    <!-- Staff Table -->
    <div v-else class="table-container">
      <table class="data-table">
        <thead>
          <tr>
            <th>Name</th>
            <th>Email</th>
            <th>Role</th>
            <th>Status</th>
            <th>Joined</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          <!--   Use 'staff' not 'staffList' -->
          <tr v-for="member in staff" :key="member.id">
            <td>{{ member.full_name }}</td>
            <td>{{ member.email }}</td>
            <td>
              <span :class="['role-badge', member.role === 'tour_manager' ? 'role-manager' : 'role-assistant']">
                {{ member.role === 'tour_manager' ? 'Tour Manager' : 'Tour Assistant' }}
              </span>
            </td>
            <td>
              <span :class="['status-badge', member.is_active ? 'active' : 'inactive']">
                {{ member.is_active ? 'Active' : 'Inactive' }}
              </span>
            </td>
            <td>{{ formatDate(member.created_at) }}</td>
            <td>
              <div class="action-buttons">
                <button 
                  v-if="member.is_active && canManageStaff" 
                  @click="toggleStaffStatus(member)" 
                  class="action-btn suspend" 
                  title="Suspend"
                >
                  <i class="fas fa-ban"></i>
                </button>
                <button 
                  v-if="!member.is_active && canManageStaff" 
                  @click="toggleStaffStatus(member)" 
                  class="action-btn activate" 
                  title="Activate"
                >
                  <i class="fas fa-play-circle"></i>
                </button>
              </div>
            </td>
          </tr>
          <tr v-if="staff.length === 0">
            <td colspan="6" class="empty-row">No tour staff found</td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Pagination -->
    <div class="pagination" v-if="pagination.total_pages > 1">
      <button @click="prevPage" :disabled="pagination.current_page === 1" class="page-btn">
        Previous
      </button>
      <span class="page-info">Page {{ pagination.current_page }} of {{ pagination.total_pages }}</span>
      <button @click="nextPage" :disabled="!pagination.has_next" class="page-btn">
        Next
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import api from '@/services/api'
import permissionService from '@/services/permissionService'
import { toast } from 'vue3-toastify'

// State
const staff = ref([])  //   Use 'staff' not 'staffList'
const loading = ref(false)
const searchQuery = ref('')
const statusFilter = ref('all')

const stats = ref({
  total: 0,
  active: 0,
  inactive: 0,
  managers: 0,
  assistants: 0
})

const pagination = ref({
  current_page: 1,
  total_pages: 1,
  total_items: 0,
  has_next: false,
  has_prev: false
})

// Check permissions
const canManageStaff = computed(() => {
  return permissionService.canUpdate('tour-staff')
})

// Load staff members
const loadStaff = async () => {
  loading.value = true
  try {
    const response = await api.get('/admin/tour/staff', {
      params: {
        page: pagination.value.current_page,
        per_page: 20,
        search: searchQuery.value || '',
        status: statusFilter.value || 'all'
      }
    })
    staff.value = response.data.data || []
    pagination.value = response.data.pagination || {
      current_page: 1,
      total_pages: 1,
      total_items: 0,
      has_next: false,
      has_prev: false
    }
  } catch (error) {
    console.error('Error loading staff:', error)
    toast.error('Failed to load tour staff')
  } finally {
    loading.value = false
  }
}

// Load stats
const loadStats = async () => {
  try {
    const response = await api.get('/admin/tour/staff/stats')
    stats.value = response.data || {
      total: 0,
      active: 0,
      inactive: 0,
      managers: 0,
      assistants: 0
    }
  } catch (error) {
    console.error('Error loading stats:', error)
  }
}

// Toggle staff status
const toggleStaffStatus = async (member) => {
  if (!canManageStaff.value) {
    toast.error('You do not have permission to manage tour staff')
    return
  }
  
  const action = member.is_active ? 'suspend' : 'activate'
  const confirmMsg = member.is_active 
    ? `Are you sure you want to suspend ${member.full_name}?`
    : `Are you sure you want to activate ${member.full_name}?`
  
  if (!confirm(confirmMsg)) return
  
  try {
    await api.post(`/admin/tour/staff/${member.id}/suspend`, {
      is_active: !member.is_active,
      reason: member.is_active ? 'Suspended by manager' : 'Activated by manager'
    })
    toast.success(`${member.full_name} ${member.is_active ? 'suspended' : 'activated'} successfully`)
    await loadStaff()
    await loadStats()
  } catch (error) {
    toast.error(error.response?.data?.error || 'Action failed')
  }
}

// Pagination
const prevPage = () => {
  if (pagination.value.current_page > 1) {
    pagination.value.current_page--
    loadStaff()
  }
}

const nextPage = () => {
  if (pagination.value.has_next) {
    pagination.value.current_page++
    loadStaff()
  }
}

// Search handler with debounce
let searchTimeout = null
const handleSearch = () => {
  clearTimeout(searchTimeout)
  searchTimeout = setTimeout(() => {
    pagination.value.current_page = 1
    loadStaff()
  }, 300)
}

// Format date
const formatDate = (dateString) => {
  if (!dateString) return 'Never'
  try {
    return new Date(dateString).toLocaleDateString('en-US', { 
      year: 'numeric', 
      month: 'short', 
      day: 'numeric' 
    })
  } catch {
    return 'Invalid date'
  }
}

// Lifecycle
onMounted(() => {
  loadStats()
  loadStaff()
})
</script>

<style scoped>
/* Add your styles here */
.tour-staff-management {
  padding: 0;
}

.management-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1.5rem;
}

.header-left h1 {
  font-size: 1.5rem;
  font-weight: 600;
  color: #1e3a8a;
  margin: 0 0 0.25rem;
}

.header-left p {
  font-size: 0.85rem;
  color: #6b7280;
  margin: 0;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.stat-card {
  background: white;
  border-radius: 12px;
  padding: 1rem;
  display: flex;
  align-items: center;
  gap: 1rem;
  border: 1px solid #e5e7eb;
}

.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.stat-icon.blue { background: #e0e7ff; color: #1e3a8a; }
.stat-icon.green { background: #d1fae5; color: #065f46; }
.stat-icon.orange { background: #fed7aa; color: #9a3412; }
.stat-icon.purple { background: #ede9fe; color: #5b21b6; }

.stat-icon i { font-size: 1.25rem; }

.stat-info h3 {
  font-size: 1.5rem;
  font-weight: 700;
  margin: 0;
  color: #1e3a8a;
}

.stat-info p {
  font-size: 0.75rem;
  margin: 0;
  color: #6b7280;
}

.search-section {
  display: flex;
  gap: 1rem;
  margin-bottom: 1.5rem;
  flex-wrap: wrap;
}

.search-box {
  flex: 1;
  position: relative;
  min-width: 200px;
}

.search-box i {
  position: absolute;
  left: 12px;
  top: 50%;
  transform: translateY(-50%);
  color: #9ca3af;
}

.search-box input {
  width: 100%;
  padding: 0.6rem 0.75rem 0.6rem 2.25rem;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  font-size: 0.85rem;
}

.filter-select {
  padding: 0.6rem 0.75rem;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  font-size: 0.85rem;
  background: white;
  cursor: pointer;
}

.table-container {
  background: white;
  border-radius: 12px;
  border: 1px solid #e5e7eb;
  overflow: hidden;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
}

.data-table thead {
  background: #f8fafc;
}

.data-table th {
  text-align: left;
  padding: 0.75rem 1rem;
  font-size: 0.75rem;
  font-weight: 600;
  color: #6b7280;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  border-bottom: 1px solid #e5e7eb;
}

.data-table td {
  padding: 0.75rem 1rem;
  border-bottom: 1px solid #f1f5f9;
}

.role-badge {
  display: inline-block;
  padding: 0.25rem 0.6rem;
  border-radius: 12px;
  font-size: 0.7rem;
  font-weight: 600;
}

.role-manager { background: #8b5cf6; color: white; }
.role-assistant { background: #06b6d4; color: white; }

.status-badge {
  display: inline-block;
  padding: 0.25rem 0.6rem;
  border-radius: 12px;
  font-size: 0.7rem;
  font-weight: 500;
}

.status-badge.active { background: #d1fae5; color: #065f46; }
.status-badge.inactive { background: #fee2e2; color: #991b1b; }

.action-buttons {
  display: flex;
  gap: 0.25rem;
}

.action-btn {
  background: none;
  border: none;
  cursor: pointer;
  padding: 0.35rem;
  border-radius: 6px;
  transition: all 0.2s;
  font-size: 0.9rem;
}

.action-btn:hover {
  background: #f1f5f9;
  transform: scale(1.1);
}

.action-btn.suspend { color: #f59e0b; }
.action-btn.activate { color: #10b981; }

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
  animation: spin 1s linear infinite;
  margin: 0 auto 1rem;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 1rem;
  margin-top: 1.5rem;
}

.page-btn {
  background: white;
  border: 1px solid #e5e7eb;
  padding: 0.5rem 1rem;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.page-btn:hover:not(:disabled) {
  background: #f8fafc;
  border-color: #1e3a8a;
}

.page-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.page-info {
  font-size: 0.85rem;
  color: #4b5563;
}

.empty-row {
  text-align: center;
  padding: 2rem;
  color: #6b7280;
}

@media (max-width: 768px) {
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  
  .search-section {
    flex-direction: column;
  }
  
  .table-container {
    overflow-x: auto;
  }
}
</style>