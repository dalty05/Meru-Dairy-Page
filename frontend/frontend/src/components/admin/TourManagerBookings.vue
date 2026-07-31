<template>
  <div class="tour-manager-bookings">
    <!-- Page Header -->
    <div class="page-header">
      <div>
        <h1><i class="fas fa-ticket-alt"></i> Tour Bookings</h1>
        <p class="subtitle">Manage all factory tour bookings</p>
      </div>
      <div class="header-actions">
        <button @click="exportBookings" class="btn-export">
          <i class="fas fa-file-export"></i> Export
        </button>
        <button @click="refreshData" class="btn-refresh" :disabled="loading">
          <i :class="loading ? 'fas fa-spinner fa-spin' : 'fas fa-sync-alt'"></i>
          {{ loading ? 'Loading...' : 'Refresh' }}
        </button>
      </div>
    </div>

    <!-- Stats Summary -->
    <div class="stats-summary">
      <div class="stat-chip" v-for="stat in statusStats" :key="stat.status">
        <span class="chip-label">{{ stat.label }}</span>
        <span class="chip-value" :class="stat.status">{{ stat.count }}</span>
      </div>
    </div>

    <!-- Filters -->
    <div class="filters-section">
      <div class="filter-group">
        <div class="filter-input">
          <i class="fas fa-search"></i>
          <input 
            type="text" 
            v-model="filters.search" 
            placeholder="Search by reference, customer, email..."
            @input="applyFilters"
          >
        </div>
      </div>
      <div class="filter-group">
        <select v-model="filters.status" class="filter-select" @change="applyFilters">
          <option value="">All Status</option>
          <option value="pending">Pending</option>
          <option value="confirmed">Confirmed</option>
          <option value="commitment_pending">Commitment Pending</option>
          <option value="cleared">Cleared</option>
          <option value="completed">Completed</option>
          <option value="cancelled">Cancelled</option>
          <option value="rejected">Rejected</option>
        </select>
      </div>
      <div class="filter-group">
        <select v-model="filters.package_id" class="filter-select" @change="applyFilters">
          <option value="">All Packages</option>
          <option v-for="pkg in packages" :key="pkg.id" :value="pkg.id">
            {{ pkg.name }}
          </option>
        </select>
      </div>
      <div class="filter-group">
        <input type="date" v-model="filters.date_from" class="filter-date" @change="applyFilters" placeholder="From">
      </div>
      <div class="filter-group">
        <input type="date" v-model="filters.date_to" class="filter-date" @change="applyFilters" placeholder="To">
      </div>
      <button @click="clearFilters" class="btn-clear-filters">
        <i class="fas fa-undo"></i> Clear
      </button>
    </div>

    <!-- Bookings Table -->
    <div class="table-container">
      <div v-if="loading" class="loading-state">
        <div class="loading-spinner"></div>
        <p>Loading bookings...</p>
      </div>

      <div v-else-if="bookings.length === 0" class="empty-state">
        <i class="fas fa-inbox"></i>
        <h3>No Bookings Found</h3>
        <p>Try adjusting your filters or check back later</p>
        <button @click="clearFilters" class="btn-primary small">Clear Filters</button>
      </div>

      <div v-else class="table-wrapper">
        <table class="bookings-table">
          <thead>
            <tr>
              <th style="width: 40px;">
                <input type="checkbox" v-model="selectAll" @change="toggleSelectAll">
              </th>
              <th>Reference</th>
              <th>Customer</th>
              <th>Package</th>
              <th>Date</th>
              <th>People</th>
              <th>Amount</th>
              <th>Status</th>
              <th>Payment</th>
              <th>Approved By</th>
              <th style="width: 160px;">Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="booking in paginatedBookings" :key="booking.id">
              <td>
                <input type="checkbox" v-model="selectedBookings" :value="booking.id">
              </td>
              <td>
                <span class="ref-code">{{ booking.reference }}</span>
              </td>
              <td>
                <div class="customer-info">
                  <span class="customer-name">{{ booking.customer_name }}</span>
                  <span class="customer-email">{{ booking.customer_email }}</span>
                </div>
              </td>
              <td>{{ booking.package?.name || 'N/A' }}</td>
              <td>{{ formatDate(booking.tour_date) }}</td>
              <td>{{ booking.people_count }}</td>
              <td class="amount">KES {{ formatAmount(booking.total_amount) }}</td>
              <td>
                <span class="status-badge" :class="booking.status">
                  {{ formatStatus(booking.status) }}
                </span>
              </td>
              <td>
                <span class="payment-badge" :class="booking.payment_status">
                  {{ formatPaymentStatus(booking.payment_status) }}
                </span>
              </td>
              
              
              <td>
                <span v-if="booking.approved_by_name" class="approver-info">
                  <i class="fas fa-user-check"></i>
                  {{ booking.approved_by_name }}
                </span>
                <span v-else-if="booking.notes && booking.notes.includes('Approved by')" class="approver-info">
                  <i class="fas fa-user-check"></i>
                  {{ extractApproverFromNotes(booking.notes) }}
                </span>
                <span v-else class="approver-info empty">—</span>
              </td>
              
              <td>
                <div class="action-buttons">
                  <button @click="viewBooking(booking)" class="btn-action view" title="View Details">
                    <i class="fas fa-eye"></i>
                  </button>
                  
                  <button @click="exportBookingReport(booking)" class="btn-action report" title="Generate Report">
                    <i class="fas fa-file-alt"></i>
                  </button>
                  
                  <button 
                    v-if="booking.status === 'pending'" 
                    @click="approveBooking(booking)" 
                    class="btn-action approve"
                    title="Approve"
                  >
                    <i class="fas fa-check"></i>
                  </button>
                  <button 
                    v-if="booking.status === 'pending'" 
                    @click="rejectBooking(booking)" 
                    class="btn-action reject"
                    title="Reject"
                  >
                    <i class="fas fa-times"></i>
                  </button>
                  <button 
                    v-if="canProcessPayment(booking)" 
                    @click="openPaymentModal(booking)" 
                    class="btn-action payment"
                    title="Process Payment"
                  >
                    <i class="fas fa-money-bill-wave"></i>
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Pagination -->
      <div v-if="bookings.length > 0" class="pagination">
        <div class="pagination-info">
          Showing {{ (currentPage - 1) * perPage + 1 }} to 
          {{ Math.min(currentPage * perPage, filteredBookings.length) }} of 
          {{ filteredBookings.length }} bookings
        </div>
        <div class="pagination-controls">
          <button @click="prevPage" :disabled="currentPage === 1" class="page-btn">
            <i class="fas fa-chevron-left"></i>
          </button>
          <span class="page-info">Page {{ currentPage }} of {{ totalPages }}</span>
          <button @click="nextPage" :disabled="currentPage === totalPages" class="page-btn">
            <i class="fas fa-chevron-right"></i>
          </button>
        </div>
      </div>
    </div>

    <!-- Booking Detail Modal -->
    <div v-if="selectedBooking" class="modal-overlay" @click.self="closeDetailModal">
      <div class="modal-container booking-detail-modal">
        <button class="modal-close" @click="closeDetailModal">
          <i class="fas fa-times"></i>
        </button>
        <BookingDetail 
          :booking="selectedBooking" 
          @close="closeDetailModal"
          @updated="handleBookingUpdated"
          @approve="handleApprove"
          @reject="handleReject"
          @payment="openPaymentModal"
        />
      </div>
    </div>

    <!-- Payment Modal -->
    <div v-if="paymentBooking" class="modal-overlay" @click.self="paymentBooking = null">
      <div class="modal-container payment-modal">
        <button class="modal-close" @click="paymentBooking = null">
          <i class="fas fa-times"></i>
        </button>
        <PaymentForm 
          :booking="paymentBooking" 
          @confirmed="handlePaymentConfirmed"
          @close="paymentBooking = null"
        />
      </div>
    </div>
  </div>
</template>


<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import axios from 'axios'
import authService from '@/services/auth'
import BookingDetail from '@/components/tours/BookingDetail.vue'
import PaymentForm from '@/components/tours/PaymentForm.vue'

 
// STATE
 
const bookings = ref([])
const packages = ref([])
const loading = ref(false)
const currentPage = ref(1)
const perPage = ref(10)
const selectedBookings = ref([])
const selectAll = ref(false)
const selectedBooking = ref(null)
const paymentBooking = ref(null)

const filters = ref({
  search: '',
  status: '',
  package_id: '',
  date_from: '',
  date_to: ''
})

 
// COMPUTED
 
const filteredBookings = computed(() => {
  let result = bookings.value || []
  
  if (filters.value.search) {
    const query = filters.value.search.toLowerCase()
    result = result.filter(b => 
      b.reference?.toLowerCase().includes(query) ||
      b.customer_name?.toLowerCase().includes(query) ||
      b.customer_email?.toLowerCase().includes(query)
    )
  }
  
  if (filters.value.status) {
    result = result.filter(b => b.status === filters.value.status)
  }
  
  if (filters.value.package_id) {
    result = result.filter(b => b.package_id === parseInt(filters.value.package_id))
  }
  
  if (filters.value.date_from) {
    result = result.filter(b => b.tour_date && new Date(b.tour_date) >= new Date(filters.value.date_from))
  }
  if (filters.value.date_to) {
    result = result.filter(b => b.tour_date && new Date(b.tour_date) <= new Date(filters.value.date_to))
  }
  
  return result
})

const paginatedBookings = computed(() => {
  const start = (currentPage.value - 1) * perPage.value
  return filteredBookings.value.slice(start, start + perPage.value)
})

const totalPages = computed(() => {
  return Math.ceil(filteredBookings.value.length / perPage.value)
})

const statusStats = computed(() => {
  const stats = [
    { status: 'all', label: 'All', count: bookings.value.length },
    { status: 'pending', label: 'Pending', count: bookings.value.filter(b => b.status === 'pending').length },
    { status: 'confirmed', label: 'Confirmed', count: bookings.value.filter(b => b.status === 'confirmed').length },
    { status: 'commitment_pending', label: 'Commitment Pending', count: bookings.value.filter(b => b.status === 'commitment_pending').length },
    { status: 'cleared', label: 'Cleared', count: bookings.value.filter(b => b.status === 'cleared').length },
    { status: 'completed', label: 'Completed', count: bookings.value.filter(b => b.status === 'completed').length },
    { status: 'rejected', label: 'Rejected', count: bookings.value.filter(b => b.status === 'rejected').length }
  ]
  return stats
})

 
// METHODS
 

const getCurrentUser = () => {
  return authService.getUser()
}

const canProcessPayment = (booking) => {
  if (!booking) return false
  
  const allowedStatuses = ['confirmed', 'commitment_pending', 'cleared']
  
  if (booking.status === 'pending') {
    return true
  }
  
  return allowedStatuses.includes(booking.status)
}

const loadBookings = async () => {
  loading.value = true
  try {
    const params = {}
    if (filters.value.status) params.status = filters.value.status
    if (filters.value.package_id) params.package_id = filters.value.package_id
    
    const response = await axios.get('/api/admin/tour/bookings', { params })
    
    
    bookings.value = response.data.bookings || []
  } catch (error) {
    console.error('Error loading bookings:', error)
    bookings.value = []
  } finally {
    loading.value = false
  }
}

const loadPackages = async () => {
  try {
    const response = await axios.get('/api/admin/tour/packages')
    packages.value = response.data.packages || []
  } catch (error) {
    packages.value = []
  }
}

const refreshData = () => {
  loadBookings()
}

const applyFilters = () => {
  currentPage.value = 1
  loadBookings()
}

const clearFilters = () => {
  filters.value = {
    search: '',
    status: '',
    package_id: '',
    date_from: '',
    date_to: ''
  }
  selectedBookings.value = []
  selectAll.value = false
  applyFilters()
}

const toggleSelectAll = () => {
  if (selectAll.value) {
    selectedBookings.value = paginatedBookings.value.map(b => b.id)
  } else {
    selectedBookings.value = []
  }
}

const viewBooking = (booking) => {
  selectedBooking.value = booking
}

const closeDetailModal = () => {
  selectedBooking.value = null
}

const handleBookingUpdated = () => {
  loadBookings()
}

//  Handle approve from modal
const handleApprove = async (booking) => {
  try {
    const currentUser = getCurrentUser()
    const response = await axios.put(`/api/admin/tour/bookings/${booking.id}/status`, {
      status: 'confirmed',
      notes: `Approved by ${currentUser?.full_name || 'System'}`
    })
    
    if (response.data.success) {
      //   Update the booking in the list with the full response data
      const index = bookings.value.findIndex(b => b.id === booking.id)
      if (index !== -1) {
        // Preserve existing data and merge with new data
        bookings.value[index] = { 
          ...bookings.value[index], 
          ...response.data.booking,
          approved_by_name: response.data.booking?.approved_by_name || currentUser?.full_name
        }
      }
      closeDetailModal()
      loadBookings()
    }
  } catch (error) {
    console.error('Error approving booking:', error)
    alert('Failed to approve booking')
  }
}

//  Handle reject from modal
const handleReject = async ({ booking, reason }) => {
  try {
    const currentUser = getCurrentUser()
    const response = await axios.put(`/api/admin/tour/bookings/${booking.id}/status`, {
      status: 'rejected',
      notes: `Rejected by ${currentUser?.full_name || 'System'}: ${reason}`
    })
    
    if (response.data.success) {
      //   Update the booking in the list
      const index = bookings.value.findIndex(b => b.id === booking.id)
      if (index !== -1) {
        bookings.value[index] = { 
          ...bookings.value[index], 
          ...response.data.booking,
          approved_by_name: response.data.booking?.approved_by_name || currentUser?.full_name
        }
      }
      closeDetailModal()
      loadBookings()
    }
  } catch (error) {
    console.error('Error rejecting booking:', error)
    alert('Failed to reject booking')
  }
}

//  Approve from table
const approveBooking = async (booking) => {
  if (!confirm(`Approve booking ${booking.reference}?`)) return
  
  try {
    const currentUser = getCurrentUser()
    const response = await axios.put(`/api/admin/tour/bookings/${booking.id}/status`, {
      status: 'confirmed',
      notes: `Approved by ${currentUser?.full_name || 'System'}`
    })
    
    if (response.data.success) {
      //   Update the specific booking in the list
      const index = bookings.value.findIndex(b => b.id === booking.id)
      if (index !== -1) {
        bookings.value[index] = { 
          ...bookings.value[index], 
          ...response.data.booking,
          approved_by_name: response.data.booking?.approved_by_name || currentUser?.full_name
        }
      }
      // Reload to ensure consistency
      await loadBookings()
    }
  } catch (error) {
    console.error('Error approving booking:', error)
    alert('Failed to approve booking')
  }
}

//  Reject from table
const rejectBooking = async (booking) => {
  const reason = prompt('Reason for rejection:')
  if (reason === null) return
  
  try {
    const currentUser = getCurrentUser()
    const response = await axios.put(`/api/admin/tour/bookings/${booking.id}/status`, {
      status: 'rejected',
      notes: `Rejected by ${currentUser?.full_name || 'System'}: ${reason}`
    })
    
    if (response.data.success) {
      await loadBookings()
    }
  } catch (error) {
    console.error('Error rejecting booking:', error)
    alert('Failed to reject booking')
  }
}

const openPaymentModal = (booking) => {
  if (!booking) return
  
  if (booking.status === 'pending') {
    if (!confirm(`This booking is still pending. Do you want to process payment anyway?`)) {
      return
    }
  }
  
  if (!canProcessPayment(booking)) {
    alert('Cannot process payment for this booking. The booking must be confirmed or cleared.')
    return
  }
  
  paymentBooking.value = booking
}

const handlePaymentConfirmed = () => {
  paymentBooking.value = null
  loadBookings()
}

const exportBookingReport = async (booking) => {
  try {
    const currentUser = getCurrentUser()
    const response = await axios.get(`/api/admin/tour/bookings/${booking.id}`)
    const fullBooking = response.data
    
    let approvedByName = fullBooking.approved_by_name || null
    
    // If not found in approved_by_name, extract from notes
    if (!approvedByName && fullBooking.notes) {
      const notes = fullBooking.notes
      // Pattern 1: "Approved by Name" 
      const match1 = notes.match(/Approved by ([^\n]+)/i)
      if (match1) {
        approvedByName = match1[1].trim()
      } else {
        // Pattern 2: "by Name on date"
        const match2 = notes.match(/by ([a-zA-Z\s]+) on/i)
        if (match2) {
          approvedByName = match2[1].trim()
        } else {
          // Pattern 3: Just "Approved by Name" without newline
          const match3 = notes.match(/Approved by ([a-zA-Z\s]+)/i)
          if (match3) {
            approvedByName = match3[1].trim()
          }
        }
      }
    }
    
    // Final fallback
    if (!approvedByName) {
      approvedByName = 'Not approved yet'
    }
    
    
    const reportLines = []
    const separator = '='.repeat(60)
    const divider = '-'.repeat(40)
    
    reportLines.push(separator)
    reportLines.push('MERU DAIRY TOUR BOOKING REPORT')
    reportLines.push(separator)
    reportLines.push('')
    reportLines.push(`Reference: ${fullBooking.reference}`)
    reportLines.push(`Status: ${formatStatus(fullBooking.status)}`)
    reportLines.push(`Approved By: ${approvedByName}`)
    reportLines.push(`Payment Status: ${formatPaymentStatus(fullBooking.payment_status)}`)
    reportLines.push('')
    
    reportLines.push(divider)
    reportLines.push('CUSTOMER DETAILS')
    reportLines.push(divider)
    reportLines.push(`Name: ${fullBooking.customer_name}`)
    reportLines.push(`Email: ${fullBooking.customer_email}`)
    reportLines.push(`Phone: ${fullBooking.customer_phone || 'N/A'}`)
    if (fullBooking.group_name) {
      reportLines.push(`Group: ${fullBooking.group_name}`)
    }
    reportLines.push('')
    
    reportLines.push(divider)
    reportLines.push('TOUR DETAILS')
    reportLines.push(divider)
    reportLines.push(`Package: ${fullBooking.package?.name || 'N/A'}`)
    reportLines.push(`Date: ${formatFullDate(fullBooking.tour_date)}`)
    reportLines.push(`People: ${fullBooking.people_count}`)
    if (fullBooking.special_requirements) {
      reportLines.push(`Special Requirements: ${fullBooking.special_requirements}`)
    }
    reportLines.push('')
    
    reportLines.push(divider)
    reportLines.push('PRICING')
    reportLines.push(divider)
    reportLines.push(`Price per Person: KES ${formatAmount(fullBooking.price_per_person)}`)
    reportLines.push(`Subtotal: KES ${formatAmount(fullBooking.subtotal)}`)
    reportLines.push(`Discount Applied: KES ${formatAmount(fullBooking.discount_applied || 0)}`)
    reportLines.push(`Total Amount: KES ${formatAmount(fullBooking.total_amount)}`)
    reportLines.push(`Commitment Amount: KES ${formatAmount(fullBooking.commitment_amount || 0)}`)
    reportLines.push(`Commitment Paid: ${fullBooking.commitment_paid ? 'Yes' : 'No'}`)
    reportLines.push('')
    
    reportLines.push(divider)
    reportLines.push('BOOKING TIMELINE')
    reportLines.push(divider)
    reportLines.push(`Created: ${formatFullDate(fullBooking.created_at)}`)
    if (fullBooking.updated_at) {
      reportLines.push(`Last Updated: ${formatFullDate(fullBooking.updated_at)}`)
    }
    if (fullBooking.commitment_paid_date) {
      reportLines.push(`Commitment Paid: ${formatFullDate(fullBooking.commitment_paid_date)}`)
    }
    if (fullBooking.full_payment_date) {
      reportLines.push(`Full Payment: ${formatFullDate(fullBooking.full_payment_date)}`)
    }
    reportLines.push('')
    
    if (fullBooking.notes) {
      
      let notesContent = fullBooking.notes
      if (notesContent.includes('Approved by')) {
        
        reportLines.push(divider)
        reportLines.push('NOTES')
        reportLines.push(divider)
        reportLines.push(notesContent)
        reportLines.push('')
      }
    }
    
    
    if (fullBooking.payments && fullBooking.payments.length > 0) {
      reportLines.push(divider)
      reportLines.push('PAYMENT HISTORY')
      reportLines.push(divider)
      fullBooking.payments.forEach(p => {
        reportLines.push(`  ${formatFullDate(p.payment_date)} - KES ${formatAmount(p.amount)} (${p.payment_type})`)
        reportLines.push(`    Method: ${p.payment_method || 'Manual'}`)
        reportLines.push(`    Reference: ${p.reference_number || 'N/A'}`)
        reportLines.push(`    Status: ${p.status || 'Verified'}`)
        if (p.verification_notes) {
          reportLines.push(`    Notes: ${p.verification_notes}`)
        }
        reportLines.push('')
      })
    }
    
    reportLines.push(separator)
    reportLines.push(`Report Generated: ${formatFullDate(new Date().toISOString())}`)
    reportLines.push(`Generated By: ${currentUser?.full_name || 'System'}`)
    reportLines.push(separator)
    
    const content = reportLines.join('\n')
    const blob = new Blob([content], { type: 'text/plain' })
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `booking_report_${fullBooking.reference}_${new Date().toISOString().split('T')[0]}.txt`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    window.URL.revokeObjectURL(url)
    
  } catch (error) {
    console.error('Error generating report:', error)
    alert('Failed to generate report')
  }
}
const extractApproverFromNotes = (notes) => {
  if (!notes) return null
  const match = notes.match(/Approved by ([^\n]+)/i)
  if (match) {
    return match[1].trim()
  }
  return null
}
const exportBookings = () => {
  if (filteredBookings.value.length === 0) {
    alert('No bookings to export')
    return
  }
  
  const headers = [
    'Reference', 'Customer', 'Email', 'Phone', 'Package', 
    'Date', 'People', 'Total Amount', 'Status', 'Payment Status',
    'Approved By', 'Created At'
  ]
  
  const rows = filteredBookings.value.map(b => [
    b.reference,
    b.customer_name,
    b.customer_email,
    b.customer_phone || 'N/A',
    b.package?.name || 'N/A',
    formatDate(b.tour_date),
    b.people_count,
    b.total_amount,
    b.status,
    b.payment_status,
    b.approved_by_name || 'N/A',
    formatFullDate(b.created_at)
  ])
  
  const csv = [headers.join(','), ...rows.map(r => r.join(','))].join('\n')
  const blob = new Blob([csv], { type: 'text/csv' })
  const url = window.URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `bookings_${new Date().toISOString().split('T')[0]}.csv`
  a.click()
  window.URL.revokeObjectURL(url)
}

const prevPage = () => {
  if (currentPage.value > 1) currentPage.value--
}

const nextPage = () => {
  if (currentPage.value < totalPages.value) currentPage.value++
}

const formatAmount = (amount) => {
  if (amount === null || amount === undefined) return '0.00'
  return amount.toFixed(2)
}

const formatDate = (dateStr) => {
  if (!dateStr) return 'N/A'
  const date = new Date(dateStr)
  return date.toLocaleDateString('en-KE', { 
    day: '2-digit', 
    month: 'short', 
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  })
}

const formatFullDate = (dateStr) => {
  if (!dateStr) return 'N/A'
  const date = new Date(dateStr)
  return date.toLocaleString('en-KE', { 
    day: '2-digit', 
    month: 'short', 
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  })
}

const formatStatus = (status) => {
  const map = {
    pending: 'Pending',
    confirmed: 'Confirmed',
    commitment_pending: 'Commitment Pending',
    cleared: 'Cleared',
    completed: 'Completed',
    cancelled: 'Cancelled',
    rejected: 'Rejected'
  }
  return map[status] || status
}

const formatPaymentStatus = (status) => {
  const map = {
    pending: 'Pending',
    commitment_paid: 'Commitment Paid',
    fully_paid: 'Fully Paid'
  }
  return map[status] || status
}

 
// WATCHERS
 
watch(() => filters.value, () => {
  applyFilters()
}, { deep: true })

 
// LIFECYCLE
 
onMounted(() => {
  loadBookings()
  loadPackages()
})
</script>

<style scoped>
.tour-manager-bookings {
  padding: 24px;
  max-width: 1400px;
  margin: 0 auto;
}

/* ========== Page Header ========== */
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  flex-wrap: wrap;
  gap: 16px;
}

.page-header h1 {
  font-size: 28px;
  font-weight: 700;
  color: #1a1a2e;
  margin: 0 0 4px 0;
}

.page-header h1 i {
  color: #2563eb;
  margin-right: 8px;
}

.subtitle {
  color: #64748b;
  margin: 0;
  font-size: 16px;
}

.header-actions {
  display: flex;
  gap: 12px;
}

.btn-export,
.btn-refresh {
  padding: 10px 20px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 500;
  background: white;
  color: #1a1a2e;
}

.btn-export:hover {
  background: #f1f5f9;
  border-color: #94a3b8;
}

.btn-refresh:hover:not(:disabled) {
  background: #f1f5f9;
}

.btn-refresh:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* ========== Stats Summary ========== */
.stats-summary {
  display: flex;
  gap: 12px;
  margin-bottom: 24px;
  flex-wrap: wrap;
}

.stat-chip {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  background: white;
  border-radius: 8px;
  border: 1px solid #e2e8f0;
  font-size: 14px;
}

.chip-label {
  color: #64748b;
}

.chip-value {
  font-weight: 600;
  padding: 0 8px;
  border-radius: 4px;
}

.chip-value.pending { color: #f59e0b; }
.chip-value.confirmed { color: #2563eb; }
.chip-value.completed { color: #16a34a; }
.chip-value.rejected { color: #dc2626; }
.chip-value.commitment_pending { color: #8b5cf6; }
.chip-value.cleared { color: #059669; }
.chip-value.all { color: #1a1a2e; }

/* ========== Filters ========== */
.filters-section {
  display: flex;
  gap: 12px;
  margin-bottom: 24px;
  flex-wrap: wrap;
  align-items: center;
}

.filter-group {
  display: flex;
  align-items: center;
}

.filter-input {
  position: relative;
  display: flex;
  align-items: center;
}

.filter-input i {
  position: absolute;
  left: 12px;
  color: #94a3b8;
}

.filter-input input {
  padding: 8px 12px 8px 36px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  font-size: 14px;
  min-width: 220px;
  outline: none;
  transition: border-color 0.2s;
}

.filter-input input:focus {
  border-color: #2563eb;
}

.filter-select,
.filter-date {
  padding: 8px 12px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  font-size: 14px;
  background: white;
  outline: none;
  transition: border-color 0.2s;
  min-width: 140px;
}

.filter-select:focus,
.filter-date:focus {
  border-color: #2563eb;
}

.btn-clear-filters {
  padding: 8px 16px;
  background: #f1f5f9;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
  color: #64748b;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  gap: 6px;
}

.btn-clear-filters:hover {
  background: #e2e8f0;
}

/* ========== Table ========== */
.table-container {
  background: white;
  border-radius: 12px;
  border: 1px solid #e2e8f0;
  overflow: hidden;
}

.table-wrapper {
  overflow-x: auto;
}

.bookings-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14px;
}

.bookings-table thead {
  background: #f8fafc;
}

.bookings-table th {
  text-align: left;
  padding: 12px 16px;
  font-weight: 600;
  color: #475569;
  border-bottom: 1px solid #e2e8f0;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  white-space: nowrap;
}

.bookings-table td {
  padding: 12px 16px;
  border-bottom: 1px solid #f1f5f9;
  vertical-align: middle;
}

.bookings-table tbody tr:hover {
  background: #f8fafc;
}

.ref-code {
  font-weight: 600;
  color: #1a1a2e;
  font-family: monospace;
  font-size: 13px;
}

.customer-info {
  display: flex;
  flex-direction: column;
}

.customer-name {
  font-weight: 500;
  color: #1a1a2e;
}

.customer-email {
  font-size: 12px;
  color: #94a3b8;
}

.amount {
  font-weight: 600;
  color: #1a1a2e;
  white-space: nowrap;
}

/* ========== Status Badges ========== */
.status-badge {
  display: inline-block;
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 500;
  text-transform: capitalize;
}

.status-badge.pending {
  background: #fef3c7;
  color: #92400e;
}

.status-badge.confirmed {
  background: #dbeafe;
  color: #1e40af;
}

.status-badge.commitment_pending {
  background: #f3e8ff;
  color: #5b21b6;
}

.status-badge.cleared {
  background: #d1fae5;
  color: #065f46;
}

.status-badge.completed {
  background: #d1fae5;
  color: #065f46;
}

.status-badge.cancelled {
  background: #fee2e2;
  color: #991b1b;
}

.status-badge.rejected {
  background: #fee2e2;
  color: #991b1b;
}

/* ========== Payment Badges ========== */
.payment-badge {
  display: inline-block;
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 500;
}

.payment-badge.pending {
  background: #fef3c7;
  color: #92400e;
}

.payment-badge.commitment_paid {
  background: #dbeafe;
  color: #1e40af;
}

.payment-badge.fully_paid {
  background: #d1fae5;
  color: #065f46;
}

/* ========== Approver Info ========== */
.approver-info {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  color: #1a1a2e;
}

.approver-info i {
  color: #10b981;
  font-size: 12px;
}

.approver-info.empty {
  color: #94a3b8;
}

/* ========== Action Buttons ========== */
.action-buttons {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}

.btn-action {
  width: 32px;
  height: 32px;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  background: transparent;
}

.btn-action:hover {
  transform: scale(1.1);
}

.btn-action.view { color: #2563eb; }
.btn-action.view:hover { background: #dbeafe; }

.btn-action.report { color: #8b5cf6; }
.btn-action.report:hover { background: #f3e8ff; }

.btn-action.approve { color: #16a34a; }
.btn-action.approve:hover { background: #dcfce7; }

.btn-action.reject { color: #dc2626; }
.btn-action.reject:hover { background: #fee2e2; }

.btn-action.payment { color: #f59e0b; }
.btn-action.payment:hover { background: #fef3c7; }

/* ========== Pagination ========== */
.pagination {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  border-top: 1px solid #e2e8f0;
  flex-wrap: wrap;
  gap: 12px;
}

.pagination-info {
  font-size: 14px;
  color: #64748b;
}

.pagination-controls {
  display: flex;
  align-items: center;
  gap: 12px;
}

.page-btn {
  padding: 6px 12px;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  background: white;
  cursor: pointer;
  transition: all 0.2s;
}

.page-btn:hover:not(:disabled) {
  background: #f1f5f9;
}

.page-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.page-info {
  font-size: 14px;
  color: #1a1a2e;
}

/* ========== Loading & Empty States ========== */
.loading-state,
.empty-state {
  text-align: center;
  padding: 60px 20px;
}

.loading-spinner {
  width: 40px;
  height: 40px;
  border: 4px solid #e2e8f0;
  border-top-color: #2563eb;
  border-radius: 50%;
  margin: 0 auto 16px;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.empty-state i {
  font-size: 48px;
  color: #cbd5e1;
  margin-bottom: 16px;
}

.empty-state h3 {
  color: #1a1a2e;
  margin: 0 0 8px 0;
}

.empty-state p {
  color: #94a3b8;
  margin: 0 0 20px 0;
}

.btn-primary.small {
  padding: 8px 16px;
  font-size: 14px;
  background: #2563eb;
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.2s;
}

.btn-primary.small:hover {
  background: #1d4ed8;
}

/* ========== Modals ========== */
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.65);
  backdrop-filter: blur(4px);
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 20px;
  z-index: 1000;
}

.modal-container {
  width: 100%;
  max-width: 900px;
  max-height: 90vh;
  overflow-y: auto;
  background: white;
  border-radius: 16px;
  position: relative;
  animation: modalPop 0.25s ease;
}

@keyframes modalPop {
  from {
    opacity: 0;
    transform: scale(0.95) translateY(10px);
  }
  to {
    opacity: 1;
    transform: scale(1) translateY(0);
  }
}

.modal-close {
  position: absolute;
  top: 16px;
  right: 16px;
  width: 36px;
  height: 36px;
  border: none;
  background: rgba(0, 0, 0, 0.05);
  border-radius: 50%;
  cursor: pointer;
  font-size: 18px;
  color: #64748b;
  transition: all 0.2s;
  z-index: 10;
}

.modal-close:hover {
  background: rgba(0, 0, 0, 0.1);
  color: #1a1a2e;
}

/* ========== Responsive ========== */
@media (max-width: 1024px) {
  .filters-section {
    flex-direction: column;
    align-items: stretch;
  }
  
  .filter-group {
    width: 100%;
  }
  
  .filter-input input,
  .filter-select,
  .filter-date {
    width: 100%;
    min-width: unset;
  }
  
  .stats-summary {
    justify-content: center;
  }
}

@media (max-width: 768px) {
  .page-header {
    flex-direction: column;
    align-items: flex-start;
  }
  
  .header-actions {
    width: 100%;
    justify-content: flex-start;
  }
  
  .stat-chip {
    font-size: 12px;
    padding: 6px 12px;
  }
  
  .bookings-table {
    font-size: 12px;
  }
  
  .bookings-table th,
  .bookings-table td {
    padding: 8px 10px;
  }
  
  .action-buttons {
    gap: 2px;
  }
  
  .btn-action {
    width: 28px;
    height: 28px;
    font-size: 12px;
  }
  
  .modal-container {
    max-width: 100%;
    margin: 10px;
    max-height: 95vh;
  }
}

@media (max-width: 480px) {
  .stats-summary {
    gap: 6px;
  }
  
  .stat-chip {
    font-size: 11px;
    padding: 4px 10px;
  }
  
  .pagination {
    flex-direction: column;
    align-items: center;
  }
  
  .ref-code {
    font-size: 11px;
  }
}
</style>