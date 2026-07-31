<template>
  <div class="overview-dashboard">
    <!-- Page Header -->
    <div class="page-header">
      <div class="header-left">
        <h1>Dashboard Overview</h1>
        <p>Welcome back, {{ user?.full_name || 'Admin' }}! Here's what's happening today.</p>
      </div>
      <div class="header-right">
        <span class="date-display">{{ currentDate }}</span>
        <button @click="refreshData" class="btn-refresh" :disabled="loading">
          <i class="fas fa-sync-alt" :class="{ spinning: loading }"></i>
          Refresh
        </button>
      </div>
    </div>

    <!-- Stats Grid - Dynamic based on available components -->
    <div class="stats-grid">
      <div v-for="stat in availableStats" :key="stat.label" class="stat-card">
        <div class="stat-icon" :class="stat.color">
          <i :class="stat.icon"></i>
        </div>
        <div class="stat-info">
          <h3>{{ formatNumber(stat.value) }}</h3>
          <p>{{ stat.label }}</p>
          <span v-if="stat.change" class="stat-change" :class="stat.change > 0 ? 'positive' : 'negative'">
            <i :class="stat.change > 0 ? 'fas fa-arrow-up' : 'fas fa-arrow-down'"></i>
            {{ Math.abs(stat.change) }}%
          </span>
        </div>
      </div>
    </div>

    <!-- Charts Row - Only if tours component is available -->
    <div v-if="hasComponent('tours')" class="charts-row">
      <div class="chart-card">
        <div class="chart-header">
          <h3>Recent Bookings</h3>
          <span class="chart-period">Last 7 days</span>
        </div>
        <div class="chart-container">
          <canvas ref="bookingsChart"></canvas>
        </div>
      </div>
      <div class="chart-card">
        <div class="chart-header">
          <h3>Revenue Overview</h3>
          <span class="chart-period">Last 7 days</span>
        </div>
        <div class="chart-container">
          <canvas ref="revenueChart"></canvas>
        </div>
      </div>
    </div>

    <!-- Quick Actions - Dynamic based on available components -->
    <div class="quick-actions">
      <h3>Quick Actions</h3>
      <div class="actions-grid">
        <router-link 
          v-if="hasComponent('products')" 
          to="/admin/dashboard?tab=products" 
          class="action-card"
        >
          <i class="fas fa-plus-circle"></i>
          <span>Add Product</span>
        </router-link>
        <router-link 
          v-if="hasComponent('blog')" 
          to="/admin/dashboard?tab=blog" 
          class="action-card"
        >
          <i class="fas fa-pen-fancy"></i>
          <span>Write Blog</span>
        </router-link>
        <router-link 
          v-if="hasComponent('tours')" 
          to="/admin/dashboard?tab=tours" 
          class="action-card"
        >
          <i class="fas fa-calendar-plus"></i>
          <span>Create Tour</span>
        </router-link>
        <router-link 
          v-if="hasComponent('jobs')" 
          to="/admin/dashboard?tab=jobs" 
          class="action-card"
        >
          <i class="fas fa-briefcase"></i>
          <span>Post Job</span>
        </router-link>
        <router-link 
          v-if="hasComponent('partners')" 
          to="/admin/dashboard?tab=partners" 
          class="action-card"
        >
          <i class="fas fa-user-plus"></i>
          <span>Add Partner</span>
        </router-link>
        <router-link 
          v-if="hasComponent('newsletter')" 
          to="/admin/dashboard?tab=newsletter" 
          class="action-card"
        >
          <i class="fas fa-envelope"></i>
          <span>Send Newsletter</span>
        </router-link>
        <router-link 
          v-if="hasComponent('partner-links')" 
          to="/admin/dashboard?tab=partner-links" 
          class="action-card"
        >
          <i class="fas fa-link"></i>
          <span>Create Link</span>
        </router-link>
        <router-link 
          v-if="hasComponent('outlets')" 
          to="/admin/dashboard?tab=outlets" 
          class="action-card"
        >
          <i class="fas fa-store"></i>
          <span>Add Outlet</span>
        </router-link>
      </div>
    </div>

    <!-- Two Column Layout - Dynamic sections -->
    <div class="two-column">
      <!-- Upcoming Tours - Only if tours component is available -->
      <div v-if="hasComponent('tours')" class="upcoming-section">
        <div class="section-header">
          <h3><i class="fas fa-calendar-check"></i> Upcoming Tours</h3>
          <router-link to="/admin/dashboard?tab=tours" class="view-all">
            View All <i class="fas fa-arrow-right"></i>
          </router-link>
        </div>
        <div class="tour-list">
          <div v-for="tour in upcomingTours" :key="tour.id" class="tour-item">
            <div class="tour-date">
              <span class="day">{{ formatDay(tour.tour_date) }}</span>
              <span class="month">{{ formatMonth(tour.tour_date) }}</span>
            </div>
            <div class="tour-info">
              <p class="tour-customer">{{ tour.customer_name }}</p>
              <span class="tour-status" :class="tour.status">
                <i :class="getStatusIcon(tour.status)"></i>
                {{ formatStatus(tour.status) }}
              </span>
            </div>
            <div class="tour-people">
              <i class="fas fa-users"></i> {{ tour.people_count || 1 }}
            </div>
          </div>
          <div v-if="upcomingTours.length === 0" class="no-data">
            <i class="fas fa-calendar-plus"></i>
            <p>No upcoming tours</p>
          </div>
        </div>
      </div>

      <!-- Recent Jobs - Only if jobs component is available -->
      <div v-if="hasComponent('jobs')" class="jobs-section">
        <div class="section-header">
          <h3><i class="fas fa-briefcase"></i> Recent Jobs</h3>
          <router-link to="/admin/dashboard?tab=jobs" class="view-all">
            View All <i class="fas fa-arrow-right"></i>
          </router-link>
        </div>
        <div class="jobs-grid">
          <div v-for="job in recentJobs" :key="job.id" class="job-card">
            <div class="job-header">
              <h4>{{ job.title }}</h4>
              <span class="job-status" :class="job.is_active ? 'active' : 'inactive'">
                {{ job.is_active ? 'Active' : 'Closed' }}
              </span>
            </div>
            <p class="job-location">
              <i class="fas fa-map-marker-alt"></i> {{ job.location || 'Remote' }}
            </p>
            <div class="job-meta">
              <span><i class="fas fa-calendar-alt"></i> {{ formatDate(job.created_at) }}</span>
              <span><i class="fas fa-eye"></i> {{ job.views_count || 0 }} views</span>
              <span><i class="fas fa-users"></i> {{ job.applications_count || 0 }} applicants</span>
            </div>
          </div>
          <div v-if="recentJobs.length === 0" class="no-data">
            <i class="fas fa-briefcase"></i>
            <p>No recent jobs</p>
          </div>
        </div>
      </div>

      <!-- Recent Partners - Only if partners component is available -->
      <div v-if="hasComponent('partners')" class="partners-section">
        <div class="section-header">
          <h3><i class="fas fa-handshake"></i> Recent Partners</h3>
          <router-link to="/admin/dashboard?tab=partners" class="view-all">
            View All <i class="fas fa-arrow-right"></i>
          </router-link>
        </div>
        <div class="partners-grid">
          <div v-for="partner in recentPartners" :key="partner.id" class="partner-card">
            <div class="partner-avatar">
              <i class="fas fa-user-circle"></i>
            </div>
            <div class="partner-info">
              <h4>{{ partner.full_name }}</h4>
              <p class="partner-email">{{ partner.email }}</p>
              <span class="partner-status" :class="partner.is_active ? 'active' : 'inactive'">
                {{ partner.is_active ? 'Active' : 'Inactive' }}
              </span>
            </div>
          </div>
          <div v-if="recentPartners.length === 0" class="no-data">
            <i class="fas fa-handshake"></i>
            <p>No recent partners</p>
          </div>
        </div>
      </div>

      <!-- Partner Links - Only if partner-links component is available -->
      <div v-if="hasComponent('partner-links')" class="partner-links-section">
        <div class="section-header">
          <h3><i class="fas fa-link"></i> Top Referral Links</h3>
          <router-link to="/admin/dashboard?tab=partner-links" class="view-all">
            View All <i class="fas fa-arrow-right"></i>
          </router-link>
        </div>
        <div class="partner-links-grid">
          <div v-for="link in topReferralLinks" :key="link.id" class="link-card">
            <div class="link-info">
              <h4>{{ link.name }}</h4>
              <p class="link-code">
                <code>{{ link.link_code }}</code>
                <button @click="copyLinkCode(link.link_code)" class="copy-btn-small" title="Copy code">
                  <i class="fas fa-copy"></i>
                </button>
              </p>
              <span class="link-campaign" v-if="link.campaign_name">
                <i class="fas fa-tag"></i> {{ link.campaign_name }}
              </span>
            </div>
            <div class="link-stats">
              <span><i class="fas fa-mouse-pointer"></i> {{ link.total_clicks || 0 }}</span>
              <span><i class="fas fa-users"></i> {{ link.unique_clicks || 0 }}</span>
              <span><i class="fas fa-chart-line"></i> {{ link.conversions || 0 }}</span>
              <span class="conversion-rate">
                {{ link.conversion_rate || 0 }}%
              </span>
            </div>
          </div>
          <div v-if="topReferralLinks.length === 0" class="no-data">
            <i class="fas fa-link"></i>
            <p>No referral links yet</p>
            <router-link to="/admin/dashboard?tab=partner-links" class="btn-link-primary">
              Create Your First Link
            </router-link>
          </div>
        </div>
      </div>

      <!-- Recent Products - Only if products component is available -->
      <div v-if="hasComponent('products')" class="products-section">
        <div class="section-header">
          <h3><i class="fas fa-boxes"></i> Recent Products</h3>
          <router-link to="/admin/dashboard?tab=products" class="view-all">
            View All <i class="fas fa-arrow-right"></i>
          </router-link>
        </div>
        <div class="products-grid">
          <div v-for="product in recentProducts" :key="product.id" class="product-card">
            <div class="product-image">
              <img v-if="product.image_url" :src="product.image_url" :alt="product.name" @error="handleImageError">
              <div v-else class="product-placeholder"><i class="fas fa-box"></i></div>
            </div>
            <div class="product-info">
              <h4>{{ product.name }}</h4>
              <p class="product-category">{{ product.category || 'Uncategorized' }}</p>
            </div>
          </div>
          <div v-if="recentProducts.length === 0" class="no-data">
            <i class="fas fa-box-open"></i>
            <p>No recent products</p>
          </div>
        </div>
      </div>

      <!-- Recent Blog Posts - Only if blog component is available -->
      <div v-if="hasComponent('blog')" class="blog-section">
        <div class="section-header">
          <h3><i class="fas fa-newspaper"></i> Recent Blog Posts</h3>
          <router-link to="/admin/dashboard?tab=blog" class="view-all">
            View All <i class="fas fa-arrow-right"></i>
          </router-link>
        </div>
        <div class="blog-grid">
          <div v-for="post in recentBlogs" :key="post.id" class="blog-card">
            <div class="blog-image">
              <img v-if="post.featured_image" :src="post.featured_image" :alt="post.title" @error="handleImageError">
              <div v-else class="blog-placeholder"><i class="fas fa-newspaper"></i></div>
            </div>
            <div class="blog-info">
              <h4>{{ post.title }}</h4>
              <p class="blog-excerpt">{{ truncate(post.excerpt || post.content, 80) }}</p>
              <span class="blog-status" :class="post.status">{{ post.status }}</span>
            </div>
          </div>
          <div v-if="recentBlogs.length === 0" class="no-data">
            <i class="fas fa-edit"></i>
            <p>No recent blog posts</p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, nextTick } from 'vue'
import api from '@/services/api'
import authService from '@/services/auth'
import permissionService from '@/services/permissionService'
import { toast } from 'vue3-toastify'
import { Chart, registerables } from 'chart.js'

Chart.register(...registerables)

 
// STATE
 

const user = ref(null)
const loading = ref(false)
const userComponents = ref([])

// Stats data
const stats = ref({
  total_products: 0,
  total_jobs: 0,
  total_tours: 0,
  total_partners: 0,
  total_bookings: 0,
  total_revenue: 0,
  cleared_revenue: 0,
  pending_bookings: 0,
  confirmed_bookings: 0,
  completed_bookings: 0,
  commitment_pending: 0,
  cleared_bookings: 0,
  upcoming_tours: 0
})

const upcomingTours = ref([])
const recentJobs = ref([])
const recentPartners = ref([])
const recentProducts = ref([])
const recentBlogs = ref([])
const topReferralLinks = ref([])

// Chart data
const chartData = ref({
  bookingLabels: [],
  bookingData: [],
  revenueLabels: [],
  revenueData: []
})

// Chart refs
const bookingsChart = ref(null)
const revenueChart = ref(null)

let bookingsChartInstance = null
let revenueChartInstance = null

 
// COMPUTED
 

const currentDate = computed(() => {
  const now = new Date()
  return now.toLocaleDateString('en-KE', { 
    weekday: 'long', 
    year: 'numeric', 
    month: 'long', 
    day: 'numeric' 
  })
})

const hasComponent = (componentKey) => {
  return userComponents.value.some(c => c.key === componentKey)
}

// Dynamic stats based on available components
const availableStats = computed(() => {
  const statsList = []
  
  if (hasComponent('products')) {
    statsList.push({
      label: 'Total Products',
      value: stats.value.total_products,
      icon: 'fas fa-boxes',
      color: 'blue',
      change: 0
    })
  }
  
  if (hasComponent('jobs')) {
    statsList.push({
      label: 'Active Jobs',
      value: stats.value.total_jobs,
      icon: 'fas fa-briefcase',
      color: 'green',
      change: 0
    })
  }
  
  if (hasComponent('tours')) {
    statsList.push({
      label: 'Total Tours',
      value: stats.value.total_tours,
      icon: 'fas fa-calendar-check',
      color: 'orange',
      change: 0
    })
    statsList.push({
      label: 'Total Bookings',
      value: stats.value.total_bookings,
      icon: 'fas fa-ticket-alt',
      color: 'teal',
      change: 0
    })

    if (stats.value.cleared_revenue > 0) {
      statsList.push({
        label: 'Cleared Revenue',
        value: stats.value.cleared_revenue,
        icon: 'fas fa-check-circle',
        color: 'green',
        change: 0
      })
    }
    if (stats.value.pending_bookings > 0) {
      statsList.push({
        label: 'Pending Bookings',
        value: stats.value.pending_bookings,
        icon: 'fas fa-clock',
        color: 'orange',
        change: 0
      })
    }
    if (stats.value.upcoming_tours > 0) {
      statsList.push({
        label: 'Upcoming Tours',
        value: stats.value.upcoming_tours,
        icon: 'fas fa-calendar-day',
        color: 'purple',
        change: 0
      })
    }
  }
  
  if (hasComponent('partners')) {
    statsList.push({
      label: 'Total Partners',
      value: stats.value.total_partners,
      icon: 'fas fa-handshake',
      color: 'purple',
      change: 0
    })
  }
  
  return statsList
})

 
// METHODS
 

const loadUserComponents = async () => {
  try {
    await permissionService.loadPermissions()
    userComponents.value = permissionService.getDashboardComponents() || []
  } catch (error) {
    console.error('Error loading user components:', error)
    userComponents.value = []
  }
}

const loadOverview = async () => {
  loading.value = true
  try {
    const response = await api.get('/admin/dashboard/overview')
    const data = response.data
    
    stats.value = {
      total_products: data.total_products || 0,
      total_jobs: data.total_jobs || 0,
      total_tours: data.total_tours || 0,
      total_partners: data.total_partners || 0,
      total_bookings: data.total_bookings || 0,
      total_revenue: data.total_revenue || 0,
      cleared_revenue: data.cleared_revenue || 0,
      pending_bookings: data.pending_bookings || 0,
      confirmed_bookings: data.confirmed_bookings || 0,
      completed_bookings: data.completed_bookings || 0,
      commitment_pending: data.commitment_pending || 0,
      cleared_bookings: data.cleared_bookings || 0,
      upcoming_tours: data.upcoming_tours || 0
    }
    
    upcomingTours.value = data.upcoming_tours_list || []
    recentJobs.value = data.recent_jobs || []
    recentPartners.value = data.recent_partners || []
    recentProducts.value = data.recent_products || []
    recentBlogs.value = data.recent_blogs || []
    
    // Load top referral links if partner-links component is available
    if (hasComponent('partner-links')) {
      await loadTopReferralLinks()
    }
    
    // Load chart data if tours component is available
    if (hasComponent('tours')) {
      await loadChartData()
    }
    
    await nextTick()
    initCharts()
    
  } catch (error) {
    console.error('Error loading overview:', error)
    toast.error('Failed to load dashboard data')
  } finally {
    loading.value = false
  }
}

//   New: Load top referral links
const loadTopReferralLinks = async () => {
  try {
    const response = await api.get('/admin/referral/top-links', {
      params: { limit: 4, sort_by: 'clicks' }
    })
    topReferralLinks.value = response.data || []
  } catch (error) {
    console.warn('Error loading top referral links:', error)
    topReferralLinks.value = []
  }
}

const loadChartData = async () => {
  try {
    const bookingResponse = await api.get('/admin/tour/dashboard/booking-trend', {
      params: { days: 7 }
    })
    
    if (bookingResponse.data) {
      chartData.value.bookingLabels = bookingResponse.data.labels || []
      chartData.value.bookingData = bookingResponse.data.data || []
    }
    
    const revenueResponse = await api.get('/admin/tour/dashboard/revenue-trend', {
      params: { days: 7 }
    })
    
    if (revenueResponse.data) {
      chartData.value.revenueLabels = revenueResponse.data.labels || []
      chartData.value.revenueData = revenueResponse.data.data || []
    }
    
  } catch (error) {
    console.warn('Error loading chart data, using fallback:', error)
    const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    chartData.value.bookingLabels = days
    chartData.value.bookingData = [0, 0, 0, 0, 0, 0, 0]
    chartData.value.revenueLabels = days
    chartData.value.revenueData = [0, 0, 0, 0, 0, 0, 0]
  }
}

const initCharts = () => {
  if (!hasComponent('tours')) return
  
  const bookingLabels = chartData.value.bookingLabels.length > 0 
    ? chartData.value.bookingLabels 
    : ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    
  const bookingData = chartData.value.bookingData.length > 0 
    ? chartData.value.bookingData 
    : [0, 0, 0, 0, 0, 0, 0]
  
  // Bookings Chart
  if (bookingsChartInstance) {
    bookingsChartInstance.destroy()
  }
  
  if (bookingsChart.value) {
    const ctx = bookingsChart.value.getContext('2d')
    bookingsChartInstance = new Chart(ctx, {
      type: 'line',
      data: {
        labels: bookingLabels,
        datasets: [{
          label: 'Bookings',
          data: bookingData,
          borderColor: '#2563eb',
          backgroundColor: 'rgba(37, 99, 235, 0.1)',
          fill: true,
          tension: 0.4
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false }
        },
        scales: {
          y: {
            beginAtZero: true,
            grid: { color: 'rgba(0, 0, 0, 0.05)' }
          },
          x: {
            grid: { display: false }
          }
        }
      }
    })
  }

  // Revenue Chart
  const revenueLabels = chartData.value.revenueLabels.length > 0 
    ? chartData.value.revenueLabels 
    : ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    
  const revenueData = chartData.value.revenueData.length > 0 
    ? chartData.value.revenueData 
    : [0, 0, 0, 0, 0, 0, 0]
  
  if (revenueChartInstance) {
    revenueChartInstance.destroy()
  }
  
  if (revenueChart.value) {
    const ctx = revenueChart.value.getContext('2d')
    revenueChartInstance = new Chart(ctx, {
      type: 'bar',
      data: {
        labels: revenueLabels,
        datasets: [{
          label: 'Revenue (KES)',
          data: revenueData,
          backgroundColor: 'rgba(37, 99, 235, 0.7)',
          borderColor: '#2563eb',
          borderWidth: 2,
          borderRadius: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: function(context) {
                return 'KES ' + context.parsed.y.toLocaleString()
              }
            }
          }
        },
        scales: {
          y: {
            beginAtZero: true,
            grid: { color: 'rgba(0, 0, 0, 0.05)' },
            ticks: {
              callback: function(value) {
                return 'KES ' + value.toLocaleString()
              }
            }
          },
          x: {
            grid: { display: false }
          }
        }
      }
    })
  }
}

const refreshData = async () => {
  await loadOverview()
  toast.success('Dashboard refreshed')
}

//   Copy link code helper
const copyLinkCode = (code) => {
  navigator.clipboard.writeText(code).then(() => {
    toast.success('Link code copied to clipboard')
  }).catch(() => {
    const textArea = document.createElement('textarea')
    textArea.value = code
    document.body.appendChild(textArea)
    textArea.select()
    document.execCommand('copy')
    document.body.removeChild(textArea)
    toast.success('Link code copied to clipboard')
  })
}

const getStatusIcon = (status) => {
  const icons = {
    'pending': 'fas fa-clock',
    'confirmed': 'fas fa-check-circle',
    'completed': 'fas fa-check-double',
    'cancelled': 'fas fa-times-circle',
    'rejected': 'fas fa-ban',
    'commitment_pending': 'fas fa-hourglass-half',
    'cleared': 'fas fa-check-circle'
  }
  return icons[status] || 'fas fa-circle'
}

const formatStatus = (status) => {
  const map = {
    'pending': 'Pending',
    'confirmed': 'Confirmed',
    'commitment_pending': 'Commitment Pending',
    'cleared': 'Cleared',
    'completed': 'Completed',
    'cancelled': 'Cancelled',
    'rejected': 'Rejected'
  }
  return map[status] || status
}

const formatNumber = (num) => {
  if (!num) return '0'
  if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M'
  if (num >= 1000) return (num / 1000).toFixed(1) + 'K'
  return num.toString()
}

const formatDate = (dateStr) => {
  if (!dateStr) return 'N/A'
  const date = new Date(dateStr)
  return date.toLocaleDateString('en-KE', { month: 'short', day: 'numeric', year: 'numeric' })
}

const formatDay = (dateStr) => {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return date.getDate().toString().padStart(2, '0')
}

const formatMonth = (dateStr) => {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
  return months[date.getMonth()]
}

const truncate = (text, length) => {
  if (!text) return ''
  return text.length > length ? text.substring(0, length) + '...' : text
}

const handleImageError = (event) => {
  event.target.src = '/images/placeholder.png'
}

 
// LIFECYCLE
 

onMounted(async () => {
  user.value = authService.getUser()
  await loadUserComponents()
  await loadOverview()
})
</script>

<style scoped>

.partner-links-section {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
}

.partner-links-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 12px;
}

.link-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border: 1px solid #f1f5f9;
  border-radius: 8px;
  transition: all 0.2s;
  flex-wrap: wrap;
  gap: 12px;
}

.link-card:hover {
  border-color: #e2e8f0;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.link-info {
  flex: 1;
  min-width: 180px;
}

.link-info h4 {
  font-size: 14px;
  font-weight: 600;
  color: #1a1a2e;
  margin: 0 0 4px 0;
}

.link-code {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 0;
}

.link-code code {
  font-size: 12px;
  background: #f1f5f9;
  padding: 2px 8px;
  border-radius: 4px;
  color: #475569;
}

.copy-btn-small {
  background: none;
  border: none;
  color: #94a3b8;
  cursor: pointer;
  padding: 2px 6px;
  border-radius: 4px;
  transition: all 0.2s;
}

.copy-btn-small:hover {
  background: #e2e8f0;
  color: #1e3a8a;
}

.link-campaign {
  font-size: 12px;
  color: #64748b;
}

.link-campaign i {
  color: #94a3b8;
  margin-right: 4px;
}

.link-stats {
  display: flex;
  gap: 12px;
  align-items: center;
  font-size: 13px;
  color: #64748b;
  flex-wrap: wrap;
}

.link-stats span {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.conversion-rate {
  background: #dbeafe;
  color: #1e40af;
  padding: 2px 10px;
  border-radius: 12px;
  font-weight: 600;
  font-size: 12px;
}

.btn-link-primary {
  display: inline-block;
  margin-top: 12px;
  padding: 8px 16px;
  background: #2563eb;
  color: white;
  border: none;
  border-radius: 6px;
  text-decoration: none;
  font-size: 13px;
  font-weight: 500;
  transition: background 0.2s;
}

.btn-link-primary:hover {
  background: #1d4ed8;
}

.no-data {
  text-align: center;
  padding: 24px 0;
  color: #94a3b8;
}

.no-data i {
  font-size: 32px;
  margin-bottom: 8px;
}

.no-data p {
  margin: 0 0 8px 0;
}

/* Update section headers to be consistent */
.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.section-header h3 {
  font-size: 16px;
  font-weight: 600;
  color: #1a1a2e;
  margin: 0;
}

.section-header h3 i {
  color: #2563eb;
  margin-right: 8px;
}

.view-all {
  color: #2563eb;
  text-decoration: none;
  font-size: 14px;
  font-weight: 500;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.view-all:hover {
  text-decoration: underline;
}

@media (max-width: 768px) {
  .partner-links-grid {
    grid-template-columns: 1fr;
  }
  
  .link-card {
    flex-direction: column;
    align-items: flex-start;
  }
  
  .link-stats {
    width: 100%;
    justify-content: flex-start;
  }
}

@media (max-width: 480px) {
  .link-stats {
    gap: 8px;
    font-size: 12px;
  }
}

.overview-dashboard {
  padding: 0;
  max-width: 1400px;
  margin: 0 auto;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  flex-wrap: wrap;
  gap: 16px;
}

.header-left h1 {
  font-size: 28px;
  font-weight: 700;
  color: #1a1a2e;
  margin: 0 0 4px 0;
}

.header-left p {
  color: #64748b;
  margin: 0;
  font-size: 16px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.date-display {
  font-size: 14px;
  color: #64748b;
}

.btn-refresh {
  padding: 8px 16px;
  background: white;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  gap: 8px;
  color: #64748b;
  font-size: 14px;
}

.btn-refresh:hover:not(:disabled) {
  background: #f1f5f9;
  color: #1a1a2e;
}

.btn-refresh:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.spinning {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 16px;
  margin-bottom: 24px;
}

.stat-card {
  background: white;
  border-radius: 12px;
  padding: 20px 24px;
  display: flex;
  align-items: center;
  gap: 16px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
  transition: all 0.2s;
}

.stat-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  transform: translateY(-2px);
}

.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  flex-shrink: 0;
}

.stat-icon.blue { background: #dbeafe; color: #2563eb; }
.stat-icon.green { background: #dcfce7; color: #16a34a; }
.stat-icon.orange { background: #fef3c7; color: #f59e0b; }
.stat-icon.purple { background: #f3e8ff; color: #7c3aed; }
.stat-icon.teal { background: #ccfbf1; color: #0d9488; }
.stat-icon.emerald { background: #d1fae5; color: #059669; }

.stat-info {
  flex: 1;
}

.stat-info h3 {
  font-size: 24px;
  font-weight: 700;
  color: #1a1a2e;
  margin: 0 0 2px 0;
  letter-spacing: -0.5px;
}

.stat-info p {
  font-size: 14px;
  color: #64748b;
  margin: 0;
}

.stat-change {
  font-size: 12px;
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-top: 4px;
}

.stat-change.positive { color: #16a34a; }
.stat-change.negative { color: #dc2626; }

.charts-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  margin-bottom: 24px;
}

.chart-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
}

.chart-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.chart-header h3 {
  font-size: 16px;
  font-weight: 600;
  color: #1a1a2e;
  margin: 0;
}

.chart-period {
  font-size: 12px;
  color: #94a3b8;
}

.chart-container {
  height: 200px;
}

.quick-actions {
  margin-bottom: 24px;
}

.quick-actions h3 {
  font-size: 16px;
  font-weight: 600;
  color: #1a1a2e;
  margin: 0 0 12px 0;
}

.actions-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
  gap: 12px;
}

.action-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 20px 16px;
  background: white;
  border-radius: 12px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
  text-decoration: none;
  color: #1a1a2e;
  transition: all 0.2s;
  gap: 8px;
}

.action-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  transform: translateY(-2px);
  color: #2563eb;
}

.action-card i {
  font-size: 24px;
  color: #2563eb;
}

.action-card span {
  font-size: 13px;
  font-weight: 500;
}

.two-column {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  margin-bottom: 24px;
}

.activity-section,
.upcoming-section,
.jobs-section,
.partners-section,
.products-section,
.blog-section {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.section-header h3 {
  font-size: 16px;
  font-weight: 600;
  color: #1a1a2e;
  margin: 0;
}

.section-header h3 i {
  color: #2563eb;
  margin-right: 8px;
}

.view-all {
  color: #2563eb;
  text-decoration: none;
  font-size: 14px;
  font-weight: 500;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.view-all:hover {
  text-decoration: underline;
}

.activity-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.activity-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 0;
  border-bottom: 1px solid #f1f5f9;
}

.activity-item:last-child {
  border-bottom: none;
}

.activity-icon {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  flex-shrink: 0;
}

.activity-icon.login { background: #dbeafe; color: #2563eb; }
.activity-icon.logout { background: #f1f5f9; color: #64748b; }
.activity-icon.create { background: #dcfce7; color: #16a34a; }
.activity-icon.update { background: #fef3c7; color: #f59e0b; }
.activity-icon.delete { background: #fee2e2; color: #dc2626; }
.activity-icon.approve { background: #dcfce7; color: #16a34a; }
.activity-icon.reject { background: #fee2e2; color: #dc2626; }
.activity-icon.booking { background: #dbeafe; color: #2563eb; }
.activity-icon.payment { background: #d1fae5; color: #059669; }

.activity-content {
  flex: 1;
}

.activity-text {
  margin: 0;
  font-size: 14px;
  color: #1a1a2e;
}

.activity-time {
  font-size: 12px;
  color: #94a3b8;
}

.no-activity,
.no-tours,
.no-jobs,
.no-partners,
.no-products,
.no-blogs {
  text-align: center;
  padding: 24px 0;
  color: #94a3b8;
}

.no-activity i,
.no-tours i,
.no-jobs i,
.no-partners i,
.no-products i,
.no-blogs i {
  font-size: 32px;
  margin-bottom: 8px;
}

.no-activity p,
.no-tours p,
.no-jobs p,
.no-partners p,
.no-products p,
.no-blogs p {
  margin: 0;
}

.tour-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.tour-item {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 8px 0;
  border-bottom: 1px solid #f1f5f9;
}

.tour-item:last-child {
  border-bottom: none;
}

.tour-date {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 44px;
  background: #f1f5f9;
  border-radius: 8px;
  padding: 4px 8px;
}

.tour-date .day {
  font-size: 18px;
  font-weight: 700;
  color: #1a1a2e;
  line-height: 1.2;
}

.tour-date .month {
  font-size: 10px;
  color: #64748b;
  text-transform: uppercase;
}

.tour-info {
  flex: 1;
}

.tour-customer {
  margin: 0;
  font-size: 14px;
  font-weight: 500;
  color: #1a1a2e;
}

.tour-status {
  font-size: 11px;
  font-weight: 500;
  text-transform: capitalize;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.tour-status.pending { color: #f59e0b; }
.tour-status.confirmed { color: #2563eb; }
.tour-status.completed { color: #16a34a; }
.tour-status.cancelled { color: #dc2626; }
.tour-status.rejected { color: #dc2626; }
.tour-status.commitment_pending { color: #f59e0b; }
.tour-status.cleared { color: #16a34a; }

.tour-people {
  font-size: 13px;
  color: #64748b;
  display: flex;
  align-items: center;
  gap: 4px;
}

.jobs-grid,
.partners-grid,
.products-grid,
.blog-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 16px;
}

.job-card,
.partner-card,
.product-card,
.blog-card {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px;
  border: 1px solid #f1f5f9;
  border-radius: 8px;
  transition: all 0.2s;
}

.job-card:hover,
.partner-card:hover,
.product-card:hover,
.blog-card:hover {
  border-color: #e2e8f0;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.job-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.job-header h4 {
  font-size: 15px;
  font-weight: 600;
  color: #1a1a2e;
  margin: 0;
}

.job-status,
.partner-status,
.blog-status {
  font-size: 11px;
  font-weight: 500;
  padding: 2px 10px;
  border-radius: 12px;
}

.job-status.active,
.partner-status.active,
.blog-status.published {
  background: #dcfce7;
  color: #16a34a;
}

.job-status.inactive,
.partner-status.inactive,
.blog-status.draft {
  background: #fee2e2;
  color: #dc2626;
}

.job-location {
  font-size: 13px;
  color: #64748b;
  margin: 0;
}

.job-location i {
  margin-right: 4px;
}

.job-meta {
  display: flex;
  gap: 12px;
  font-size: 12px;
  color: #94a3b8;
  flex-wrap: wrap;
}

.job-meta span {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.partner-avatar {
  font-size: 32px;
  color: #94a3b8;
}

.partner-info h4,
.product-info h4,
.blog-info h4 {
  font-size: 14px;
  font-weight: 600;
  color: #1a1a2e;
  margin: 0;
}

.partner-email,
.product-category {
  font-size: 12px;
  color: #64748b;
  margin: 0;
}

.product-image,
.blog-image {
  width: 50px;
  height: 50px;
  border-radius: 8px;
  overflow: hidden;
  flex-shrink: 0;
  background: #f1f5f9;
}

.product-image img,
.blog-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.product-placeholder,
.blog-placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  color: #94a3b8;
}

.blog-excerpt {
  font-size: 13px;
  color: #64748b;
  margin: 4px 0;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

/* Responsive */
@media (max-width: 1024px) {
  .two-column {
    grid-template-columns: 1fr;
  }
  
  .charts-row {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .page-header {
    flex-direction: column;
    align-items: flex-start;
  }
  
  .header-right {
    width: 100%;
    justify-content: space-between;
  }
  
  .stats-grid {
    grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
  }
  
  .actions-grid {
    grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  }
  
  .jobs-grid,
  .partners-grid,
  .products-grid,
  .blog-grid {
    grid-template-columns: 1fr;
  }
  
  .stat-card {
    padding: 16px;
  }
  
  .stat-info h3 {
    font-size: 20px;
  }
}

@media (max-width: 480px) {
  .stats-grid {
    grid-template-columns: 1fr 1fr;
  }
  
  .actions-grid {
    grid-template-columns: 1fr 1fr;
  }
  
  .stat-card {
    flex-direction: column;
    text-align: center;
  }
  
  .chart-container {
    height: 150px;
  }
}
</style>