<template>
  <div v-if="isOpen" class="tour-modal-overlay" @click.self="closeModal">
    <div class="tour-modal">
      <!-- Close Button -->
      <button class="modal-close" @click="closeModal">
        <i class="fas fa-times"></i>
      </button>

      <!-- Modal Header -->
      <div class="modal-header">
        <div class="header-icon">
          <i class="fas fa-factory"></i>
        </div>
        <h2>Book a Factory Tour</h2>
        <p>Experience the magic of dairy production at Mount Kenya Milk</p>
      </div>

      <!-- Step Indicator -->
      <div class="step-indicator">
        <div 
          v-for="step in steps" 
          :key="step.number"
          class="step"
          :class="{
            'active': currentStep === step.number,
            'completed': currentStep > step.number
          }"
        >
          <div class="step-number">
            <span v-if="currentStep > step.number">✓</span>
            <span v-else>{{ step.number }}</span>
          </div>
          <span class="step-label">{{ step.label }}</span>
        </div>
      </div>

      <!-- Step Content -->
      <div class="step-content">
        <!-- Step 1: Select Package -->
        <div v-if="currentStep === 1" class="step-panel">
          <h3>Select Your Tour Package</h3>
          <p class="step-description">Choose from our curated factory tour experiences</p>
          
          <div class="package-grid">
            <div 
              v-for="pkg in packages" 
              :key="pkg.id"
              class="package-card"
              :class="{ 'selected': selectedPackage === pkg.id }"
              @click="selectPackage(pkg.id)"
            >
              <div class="package-image">
                <img :src="pkg.image_url || '/images/tour-placeholder.jpg'" :alt="pkg.name" @error="setImagePlaceholder">
                <span v-if="pkg.is_featured" class="featured-badge">Featured</span>
              </div>
              <div class="package-info">
                <h4>{{ pkg.name }}</h4>
                <p class="package-description">{{ pkg.short_description || truncate(pkg.description, 80) }}</p>
                <div class="package-details">
                  <span class="duration">
                    <i class="far fa-clock"></i> {{ pkg.duration_hours }} hours
                  </span>
                  <span class="price">KES {{ formatPrice(pkg.base_price) }}/person</span>
                </div>
                <div class="package-includes">
                  <span v-for="item in pkg.includes?.slice(0, 3) || []" :key="item" class="include-tag">
                    <i class="fas fa-check-circle"></i> {{ item }}
                  </span>
                  <span v-if="(pkg.includes?.length || 0) > 3" class="include-tag more">+{{ pkg.includes.length - 3 }} more</span>
                </div>
              </div>
            </div>
          </div>

          <div class="step-actions">
            <button 
              class="btn-next" 
              :disabled="!selectedPackage"
              @click="nextStep"
            >
              Next: Select Date <i class="fas fa-arrow-right"></i>
            </button>
          </div>
        </div>

        <!-- Step 2: Select Date -->
        <div v-if="currentStep === 2" class="step-panel">
          <h3>Select Your Tour Date</h3>
          <p class="step-description">Choose a date that works best for your group</p>

          <div class="date-selection">
            <div class="calendar-container">
              <!-- Month Navigation -->
              <div class="calendar-nav">
                <button @click="prevMonth" class="nav-btn" :disabled="loadingAvailability">
                  <i class="fas fa-chevron-left"></i>
                </button>
                <span class="month-label">{{ currentMonthLabel }}</span>
                <button @click="nextMonth" class="nav-btn" :disabled="loadingAvailability">
                  <i class="fas fa-chevron-right"></i>
                </button>
              </div>

              <!-- Loading Indicator -->
              <div v-if="loadingAvailability" class="availability-loading">
                <div class="spinner"></div>
                <span>Loading availability...</span>
              </div>

              <!-- Calendar Grid -->
              <div class="calendar-grid" v-else>
                <div class="calendar-header">
                  <span v-for="day in weekDays" :key="day" class="day-header">{{ day }}</span>
                </div>
                <div class="calendar-body">
                  <div 
                    v-for="(date, index) in calendarDays" 
                    :key="index"
                    class="calendar-day"
                    :class="{
                      'other-month': date && !date.isCurrentMonth,
                      'available': date && date.isAvailable && date.isCurrentMonth,
                      'unavailable': date && (!date.isAvailable || date.isBlocked) && date.isCurrentMonth,
                      'selected': date && date.isSelected,
                      'today': date && date.isToday,
                      'loading': date && date.isLoading
                    }"
                    @click="date && date.isCurrentMonth && date.isAvailable ? selectDate(date) : null"
                  >
                    <span class="day-number">{{ date ? date.day : '' }}</span>
                    <span v-if="date && date.isAvailable && date.isCurrentMonth" class="availability-dot available"></span>
                    <span v-if="date && date.isBlocked && date.isCurrentMonth" class="availability-dot blocked"></span>
                  </div>
                </div>
              </div>

              <!-- Legend -->
              <div class="calendar-legend">
                <span class="legend-item">
                  <span class="legend-dot available"></span> Available
                </span>
                <span class="legend-item">
                  <span class="legend-dot unavailable"></span> Unavailable
                </span>
                <span class="legend-item">
                  <span class="legend-dot today"></span> Today
                </span>
                <span class="legend-item">
                  <span class="legend-dot selected"></span> Selected
                </span>
              </div>
            </div>
          </div>

          <div class="step-actions">
            <button class="btn-back" @click="prevStep">
              <i class="fas fa-arrow-left"></i> Back
            </button>
            <button 
              class="btn-next" 
              :disabled="!selectedDate"
              @click="nextStep"
            >
              Next: Your Details <i class="fas fa-arrow-right"></i>
            </button>
          </div>
        </div>

        <!-- Step 3: Enter Details -->
        <div v-if="currentStep === 3" class="step-panel">
          <h3>Your Details</h3>
          <p class="step-description">Provide your contact information for the booking</p>

          <form @submit.prevent="submitBooking" class="booking-form">
            <div class="form-row">
              <div class="form-group">
                <label for="customer_name">Full Name *</label>
                <input 
                  type="text" 
                  id="customer_name" 
                  v-model="bookingForm.customer_name" 
                  required
                  placeholder="Enter your full name"
                >
              </div>
              <div class="form-group">
                <label for="customer_email">Email Address *</label>
                <input 
                  type="email" 
                  id="customer_email" 
                  v-model="bookingForm.customer_email" 
                  required
                  placeholder="your@email.com"
                >
              </div>
            </div>

            <div class="form-row">
              <div class="form-group">
                <label for="customer_phone">Phone Number *</label>
                <input 
                  type="tel" 
                  id="customer_phone" 
                  v-model="bookingForm.customer_phone" 
                  required
                  placeholder="+254 7XX XXX XXX"
                >
              </div>
              <div class="form-group">
                <label for="people_count">Number of People *</label>
                <input 
                  type="number" 
                  id="people_count" 
                  v-model="bookingForm.people_count" 
                  required
                  min="1"
                  :max="selectedPackageData?.max_people || 300"
                  @input="calculatePrice"
                >
                <small class="input-hint">Min: {{ selectedPackageData?.min_people || 1 }}, Max: {{ selectedPackageData?.max_people || 300 }}</small>
              </div>
            </div>

            <div class="form-row">
              <div class="form-group">
                <label for="group_name">Group/Organization Name (Optional)</label>
                <input 
                  type="text" 
                  id="group_name" 
                  v-model="bookingForm.group_name" 
                  placeholder="e.g., ABC School, XYZ Company"
                >
              </div>
            </div>

            <div class="form-group full-width">
              <label for="special_requirements">Special Requirements (Optional)</label>
              <textarea 
                id="special_requirements" 
                v-model="bookingForm.special_requirements" 
                rows="3"
                placeholder="Any special requests, accessibility needs, or dietary requirements..."
              ></textarea>
            </div>

            <!-- Price Preview -->
            <div v-if="priceBreakdown" class="price-preview">
              <h4>Price Breakdown</h4>
              <div class="price-details">
                <div class="price-row">
                  <span>Base Price</span>
                  <span>KES {{ formatPrice(selectedPackageData?.base_price || 0) }} × {{ bookingForm.people_count || 0 }}</span>
                </div>
                <div class="price-row">
                  <span>Subtotal</span>
                  <span>KES {{ formatPrice(priceBreakdown.subtotal) }}</span>
                </div>
                <div v-if="priceBreakdown.discount_percentage > 0" class="price-row discount">
                  <span>Discount ({{ priceBreakdown.discount_percentage }}%)</span>
                  <span class="discount-amount">- KES {{ formatPrice(priceBreakdown.discount_amount) }}</span>
                </div>
                <div class="price-row total">
                  <span>Total</span>
                  <span>KES {{ formatPrice(priceBreakdown.total) }}</span>
                </div>
                <div class="price-row commitment">
                  <span>Commitment Deposit ({{ selectedPackageData?.commitment_percentage || 30 }}%)</span>
                  <span>KES {{ formatPrice(priceBreakdown.total * ((selectedPackageData?.commitment_percentage || 30) / 100)) }}</span>
                </div>
                <div class="price-row balance">
                  <span>Balance Due</span>
                  <span>KES {{ formatPrice(priceBreakdown.total * (1 - ((selectedPackageData?.commitment_percentage || 30) / 100))) }}</span>
                </div>
              </div>
              <div class="price-note">
                <i class="fas fa-info-circle"></i>
                <span>Once approved, pay the {{ selectedPackageData?.commitment_percentage || 30 }}% deposit to confirm your booking. Balance due before tour.</span>
              </div>
            </div>

            <div class="step-actions">
              <button type="button" class="btn-back" @click="prevStep">
                <i class="fas fa-arrow-left"></i> Back
              </button>
              <button 
                type="submit" 
                class="btn-submit" 
                :disabled="isSubmitting || !bookingForm.customer_name || !bookingForm.customer_email || !bookingForm.customer_phone || !bookingForm.people_count"
              >
                <span v-if="!isSubmitting">
                  <i class="fas fa-check-circle"></i> Submit for Approval
                </span>
                <span v-else>
                  <i class="fas fa-spinner fa-spin"></i> Processing...
                </span>
              </button>
            </div>
          </form>
        </div>

        <!-- Step 4: Confirmation -->
        <div v-if="currentStep === 4" class="step-panel success-panel">
          <div class="success-animation">
            <i class="fas fa-check-circle"></i>
          </div>
          <h3>Booking Submitted! 🎉</h3>
          <p class="success-message">
            Your factory tour booking has been submitted for approval.
          </p>
          
          <div class="booking-reference">
            <span class="ref-label">Booking Reference</span>
            <span class="ref-number">{{ bookingReference }}</span>
          </div>

          <div class="booking-summary">
            <div class="summary-item">
              <i class="fas fa-user"></i>
              <div>
                <strong>{{ bookingForm.customer_name }}</strong>
                <span>{{ bookingForm.customer_email }}</span>
              </div>
            </div>
            <div class="summary-item">
              <i class="fas fa-calendar-check"></i>
              <div>
                <strong>{{ formatDate(selectedDate) }}</strong>
              </div>
            </div>
            <div class="summary-item">
              <i class="fas fa-users"></i>
              <div>
                <strong>{{ bookingForm.people_count }} people</strong>
                <span>{{ selectedPackageData?.name }}</span>
              </div>
            </div>
          </div>

          <div class="next-steps">
            <h4>What happens next?</h4>
            <ul>
              <li>
                <i class="fas fa-envelope"></i>
                <span>You'll receive a confirmation email with all details</span>
              </li>
              <li>
                <i class="fas fa-clock"></i>
                <span>Our team will review and confirm within 24 hours</span>
              </li>
              <li>
                <i class="fas fa-money-bill-wave"></i>
                <span>Once approved, pay the {{ selectedPackageData?.commitment_percentage || 30 }}% deposit to secure your booking</span>
              </li>
            </ul>
          </div>

          <button class="btn-done" @click="closeModal">
            <i class="fas fa-thumbs-up"></i> Done
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import axios from 'axios'
import { format, isSameDay, isToday, startOfMonth, endOfMonth, eachDayOfInterval } from 'date-fns'

export default {
  name: 'TourBookingModal',
  props: {
    isOpen: {
      type: Boolean,
      default: false
    }
  },
  emits: ['close'],
  data() {
    return {
      currentStep: 1,
      steps: [
        { number: 1, label: 'Package' },
        { number: 2, label: 'Date' },
        { number: 3, label: 'Details' },
        { number: 4, label: 'Confirm' }
      ],
      
      // Packages
      packages: [],
      selectedPackage: null,
      selectedPackageData: null,
      
      // Date
      currentDate: new Date(),
      selectedDate: null,
      availabilityCache: {},
      loadingAvailability: false,
      
      // Booking Form
      bookingForm: {
        customer_name: '',
        customer_email: '',
        customer_phone: '',
        people_count: 1,
        group_name: '',
        special_requirements: ''
      },
      
      // Price
      priceBreakdown: null,
      
      // Status
      isSubmitting: false,
      bookingReference: '',
      
      // Error
      error: null
    }
  },
  computed: {
    weekDays() {
      return ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
    },
    currentMonthLabel() {
      return format(this.currentDate, 'MMMM yyyy')
    },
    calendarDays() {
      const year = this.currentDate.getFullYear()
      const month = this.currentDate.getMonth()
      const firstDay = new Date(year, month, 1).getDay()
      const daysInMonth = new Date(year, month + 1, 0).getDate()
      const daysInPrevMonth = new Date(year, month, 0).getDate()
      
      const days = []
      
      // Previous month days
      const startOffset = firstDay
      for (let i = startOffset - 1; i >= 0; i--) {
        const day = daysInPrevMonth - i
        const date = new Date(year, month - 1, day)
        const dateKey = format(date, 'yyyy-MM-dd')
        const cacheData = this.availabilityCache[dateKey] || { 
          is_available: false, 
          is_blocked: false,
          isLoading: false
        }
        
        days.push({
          day: day,
          date: date,
          isCurrentMonth: false,
          isToday: false,
          isAvailable: false,
          isSelected: false,
          isBlocked: false,
          isLoading: false
        })
      }
      
      // Current month days
      for (let i = 1; i <= daysInMonth; i++) {
        const date = new Date(year, month, i)
        const dateKey = format(date, 'yyyy-MM-dd')
        const cacheData = this.availabilityCache[dateKey] || { 
          is_available: true, 
          is_blocked: false,
          isLoading: true
        }
        const isTodayDate = isToday(date)
        const isSelectedDate = this.selectedDate && isSameDay(date, this.selectedDate)
        
        days.push({
          day: i,
          date: date,
          isCurrentMonth: true,
          isToday: isTodayDate,
          isAvailable: cacheData.is_available !== false && !cacheData.is_blocked,
          isSelected: isSelectedDate,
          isBlocked: cacheData.is_blocked || false,
          isLoading: cacheData.isLoading || false
        })
      }
      
      // Next month days to fill grid
      const totalDays = days.length
      const remainingDays = 42 - totalDays
      for (let i = 1; i <= remainingDays; i++) {
        const date = new Date(year, month + 1, i)
        days.push({
          day: i,
          date: date,
          isCurrentMonth: false,
          isToday: false,
          isAvailable: false,
          isSelected: false,
          isBlocked: false,
          isLoading: false
        })
      }
      
      return days
    }
  },
  watch: {
    async isOpen(newVal) {
      if (newVal) {
        await this.fetchPackages()
        this.resetForm()
      }
    }
  },
  methods: {
    formatPrice(amount) {
      return amount.toLocaleString('en-KE', { 
        minimumFractionDigits: 0, 
        maximumFractionDigits: 0 
      })
    },
    formatDate(date) {
      return date ? format(date, 'EEE, MMM d, yyyy') : ''
    },
    truncate(text, length) {
      if (!text) return ''
      return text.length > length ? text.substring(0, length) + '...' : text
    },
    setImagePlaceholder(event) {
      event.target.src = 'data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" width="200" height="150" viewBox="0 0 200 150"><rect width="200" height="150" fill="%23f1f5f9"/><text x="100" y="75" dominant-baseline="middle" text-anchor="middle" font-family="sans-serif" font-size="14" fill="%2394a3b8">No Image</text></svg>'
    },
    async fetchPackages() {
      try {
        const response = await axios.get('/api/tour/packages')
        
        if (Array.isArray(response.data)) {
          this.packages = response.data
        } else if (response.data.packages) {
          this.packages = response.data.packages
        } else {
          this.packages = []
        }
        
        if (this.packages.length > 0) {
          this.selectedPackage = this.packages[0].id
          this.selectedPackageData = this.packages[0]
          await this.$nextTick()
          await this.loadMonthAvailability()
        }
      } catch (error) {
        console.error('Error fetching packages:', error)
        this.packages = this.getFallbackPackages()
        this.selectedPackage = this.packages[0].id
        this.selectedPackageData = this.packages[0]
        await this.$nextTick()
        await this.loadMonthAvailability()
      }
    },
    getFallbackPackages() {
      return [
        {
          id: 1,
          name: 'Standard Factory Tour',
          description: 'Experience the complete dairy production process',
          short_description: '2-hour guided tour',
          base_price: 1500,
          duration_hours: 2,
          includes: ['Factory tour guide', 'Product tasting', 'Safety gear', 'Certificate'],
          is_featured: true,
          commitment_percentage: 30,
          max_people: 300,
          min_people: 1
        },
        {
          id: 2,
          name: 'Premium Farm-to-Table Experience',
          description: 'Full day experience with farm visit and gourmet lunch',
          short_description: '6-hour complete experience',
          base_price: 3500,
          duration_hours: 6,
          includes: ['Farm visit', 'Factory tour', 'Gourmet lunch', 'Certificate'],
          is_featured: true,
          commitment_percentage: 30,
          max_people: 300,
          min_people: 2
        }
      ]
    },
    async loadMonthAvailability() {
      if (!this.selectedPackage) return
      
      this.loadingAvailability = true
      
      try {
        const year = this.currentDate.getFullYear()
        const month = this.currentDate.getMonth()
        const monthStart = startOfMonth(new Date(year, month, 1))
        const monthEnd = endOfMonth(new Date(year, month, 1))
        const dateRange = eachDayOfInterval({ start: monthStart, end: monthEnd })
        
        // ✅ Fetch availability for all dates in the month in parallel
        const promises = dateRange.map(date => {
          const dateStr = format(date, 'yyyy-MM-dd')
          return axios.get('/api/tour/availability', {
            params: {
              package_id: this.selectedPackage,
              date: dateStr
            }
          }).then(res => ({
            date: dateStr,
            data: res.data
          })).catch(() => ({
            date: dateStr,
            data: { is_available: true, is_blocked: false }
          }))
        })
        
        const results = await Promise.all(promises)
        
        results.forEach(({ date, data }) => {
          this.availabilityCache[date] = {
            is_available: data.is_available !== false && !data.is_blocked,
            is_blocked: data.is_blocked || false,
            isLoading: false
          }
        })
        
        this.$forceUpdate()
        
      } catch (error) {
        console.error('Error loading availability:', error)
      } finally {
        this.loadingAvailability = false
      }
    },
    async fetchAvailability(date) {
      if (!date) return
      
      const dateKey = format(date, 'yyyy-MM-dd')
      
      // Don't refetch if already cached and not loading
      if (this.availabilityCache[dateKey] && !this.availabilityCache[dateKey].isLoading) {
        return
      }
      
      // Set loading state
      this.availabilityCache[dateKey] = { 
        is_available: false, 
        is_blocked: false, 
        isLoading: true 
      }
      
      try {
        const response = await axios.get('/api/tour/availability', {
          params: {
            package_id: this.selectedPackage,
            date: dateKey
          }
        })
        
        this.availabilityCache[dateKey] = {
          is_available: response.data.is_available !== false && !response.data.is_blocked,
          is_blocked: response.data.is_blocked || false,
          isLoading: false
        }
        
        this.$forceUpdate()
      } catch (error) {
        this.availabilityCache[dateKey] = { 
          is_available: true, 
          is_blocked: false, 
          isLoading: false 
        }
      }
    },
    selectPackage(packageId) {
      this.selectedPackage = packageId
      this.selectedPackageData = this.packages.find(p => p.id === packageId)
      this.selectedDate = null
      this.priceBreakdown = null
      this.availabilityCache = {}
      this.$nextTick(() => {
        this.loadMonthAvailability()
      })
    },
    selectDate(date) {
      if (!date || !date.isCurrentMonth || !date.isAvailable) return
      this.selectedDate = date.date
    },
    async prevMonth() {
      this.currentDate = new Date(this.currentDate.getFullYear(), this.currentDate.getMonth() - 1, 1)
      this.availabilityCache = {}
      await this.$nextTick()
      await this.loadMonthAvailability()
    },
    async nextMonth() {
      this.currentDate = new Date(this.currentDate.getFullYear(), this.currentDate.getMonth() + 1, 1)
      this.availabilityCache = {}
      await this.$nextTick()
      await this.loadMonthAvailability()
    },
    calculatePrice() {
      if (!this.selectedPackageData || !this.bookingForm.people_count) {
        this.priceBreakdown = null
        return
      }
      
      const people = parseInt(this.bookingForm.people_count) || 0
      if (people < 1 || people > this.selectedPackageData.max_people) {
        return
      }
      
      const basePrice = this.selectedPackageData.base_price
      let discount = 0
      
      if (people <= 50) discount = 0.05
      else if (people <= 100) discount = 0.10
      else if (people <= 150) discount = 0.15
      else if (people <= 200) discount = 0.20
      else discount = 0.25
      
      const subtotal = basePrice * people
      const discountAmount = subtotal * discount
      const total = subtotal - discountAmount
      
      this.priceBreakdown = {
        subtotal,
        discount_percentage: discount * 100,
        discount_amount: discountAmount,
        total,
        tier_applied: this.getTierLabel(people)
      }
    },
    getTierLabel(people) {
      if (people <= 50) return '1-50 people (5%)'
      if (people <= 100) return '51-100 people (10%)'
      if (people <= 150) return '101-150 people (15%)'
      if (people <= 200) return '151-200 people (20%)'
      return '201+ people (25%)'
    },
    nextStep() {
      if (this.currentStep === 1 && !this.selectedPackage) return
      if (this.currentStep === 2 && !this.selectedDate) return
      
      if (this.currentStep < 4) {
        this.currentStep++
      }
    },
    prevStep() {
      if (this.currentStep > 1) {
        this.currentStep--
      }
    },
    async submitBooking() {
      if (!this.validateForm()) return
      
      this.isSubmitting = true
      this.error = null
      
      try {
        const dateStr = format(this.selectedDate, 'yyyy-MM-dd')
        const fullDateTime = `${dateStr} 10:00:00`
        
        const payload = {
          package_id: parseInt(this.selectedPackage),
          tour_date: fullDateTime,
          people_count: parseInt(this.bookingForm.people_count) || 1,
          customer_name: this.bookingForm.customer_name.trim(),
          customer_email: this.bookingForm.customer_email.trim(),
          customer_phone: this.bookingForm.customer_phone.trim(),
          group_name: this.bookingForm.group_name?.trim() || null,
          special_requirements: this.bookingForm.special_requirements?.trim() || null
        }
        
        const response = await axios.post('/api/tour/booking', payload)
        
        if (response.data.success) {
          this.bookingReference = response.data.booking.reference
          this.currentStep = 4
          this.priceBreakdown = response.data.price_breakdown
        }
      } catch (error) {
        this.error = error.response?.data?.error || 'Failed to submit booking. Please try again.'
        alert(this.error)
      } finally {
        this.isSubmitting = false
      }
    },
    validateForm() {
      const form = this.bookingForm
      if (!form.customer_name) {
        alert('Please enter your full name')
        return false
      }
      if (!form.customer_email || !form.customer_email.includes('@')) {
        alert('Please enter a valid email address')
        return false
      }
      if (!form.customer_phone || form.customer_phone.length < 10) {
        alert('Please enter a valid phone number')
        return false
      }
      if (!form.people_count || form.people_count < 1) {
        alert('Please enter the number of people')
        return false
      }
      return true
    },
    resetForm() {
      this.currentStep = 1
      this.selectedDate = null
      this.bookingForm = {
        customer_name: '',
        customer_email: '',
        customer_phone: '',
        people_count: 1,
        group_name: '',
        special_requirements: ''
      }
      this.priceBreakdown = null
      this.isSubmitting = false
      this.bookingReference = ''
      this.error = null
      this.availabilityCache = {}
    },
    closeModal() {
      this.$emit('close')
    }
  }
}
</script>

<style scoped>
/* ========== OVERLAY ========== */
.tour-modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.75);
  backdrop-filter: blur(8px);
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 20px;
  z-index: 9999;
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

/* ========== MODAL ========== */
.tour-modal {
  background: white;
  border-radius: 24px;
  max-width: 800px;
  width: 100%;
  max-height: 95vh;
  overflow-y: auto;
  padding: 2rem;
  position: relative;
  animation: slideUp 0.3s ease;
}

@keyframes slideUp {
  from {
    opacity: 0;
    transform: translateY(30px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.tour-modal::-webkit-scrollbar {
  width: 6px;
}

.tour-modal::-webkit-scrollbar-track {
  background: #f1f5f9;
  border-radius: 3px;
}

.tour-modal::-webkit-scrollbar-thumb {
  background: #cbd5e1;
  border-radius: 3px;
}

.modal-close {
  position: absolute;
  top: 16px;
  right: 16px;
  width: 40px;
  height: 40px;
  border-radius: 50%;
  border: none;
  background: rgba(0, 0, 0, 0.05);
  color: #64748b;
  font-size: 1.2rem;
  cursor: pointer;
  transition: all 0.3s;
  display: flex;
  align-items: center;
  justify-content: center;
}

.modal-close:hover {
  background: rgba(0, 0, 0, 0.1);
  color: #1a1a2e;
}

/* ========== HEADER ========== */
.modal-header {
  text-align: center;
  margin-bottom: 2rem;
}

.header-icon {
  width: 64px;
  height: 64px;
  border-radius: 50%;
  background: linear-gradient(135deg, #f59e0b, #d97706);
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 1rem;
  color: white;
  font-size: 1.8rem;
}

.modal-header h2 {
  font-size: 1.8rem;
  font-weight: 700;
  color: #1a1a2e;
  margin: 0 0 0.25rem;
}

.modal-header p {
  color: #64748b;
  margin: 0;
  font-size: 1rem;
}

/* ========== STEP INDICATOR ========== */
.step-indicator {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 2rem;
  padding: 0 1rem;
  position: relative;
}

.step-indicator::before {
  content: '';
  position: absolute;
  top: 16px;
  left: 40px;
  right: 40px;
  height: 2px;
  background: #e2e8f0;
  z-index: 0;
}

.step {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.5rem;
  z-index: 1;
}

.step-number {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #e2e8f0;
  color: #94a3b8;
  font-weight: 600;
  font-size: 0.9rem;
  transition: all 0.3s;
}

.step.active .step-number {
  background: #f59e0b;
  color: white;
  box-shadow: 0 4px 12px rgba(245, 158, 11, 0.3);
}

.step.completed .step-number {
  background: #10b981;
  color: white;
}

.step-label {
  font-size: 0.75rem;
  color: #94a3b8;
  font-weight: 500;
}

.step.active .step-label {
  color: #1a1a2e;
}

/* ========== STEP PANELS ========== */
.step-panel {
  animation: fadeSlide 0.3s ease;
}

@keyframes fadeSlide {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.step-panel h3 {
  font-size: 1.3rem;
  color: #1a1a2e;
  margin: 0 0 0.25rem;
}

.step-description {
  color: #64748b;
  margin: 0 0 1.5rem;
}

/* ========== PACKAGE GRID ========== */
.package-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.package-card {
  border: 2px solid #e2e8f0;
  border-radius: 12px;
  overflow: hidden;
  cursor: pointer;
  transition: all 0.3s;
}

.package-card:hover {
  border-color: #f59e0b;
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
}

.package-card.selected {
  border-color: #f59e0b;
  box-shadow: 0 0 0 4px rgba(245, 158, 11, 0.15);
}

.package-image {
  position: relative;
  height: 120px;
  overflow: hidden;
}

.package-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.featured-badge {
  position: absolute;
  top: 8px;
  right: 8px;
  background: linear-gradient(135deg, #f59e0b, #d97706);
  color: white;
  padding: 2px 10px;
  border-radius: 12px;
  font-size: 0.65rem;
  font-weight: 600;
}

.package-info {
  padding: 0.75rem 1rem;
}

.package-info h4 {
  font-size: 1rem;
  color: #1a1a2e;
  margin: 0 0 0.25rem;
}

.package-description {
  font-size: 0.85rem;
  color: #64748b;
  margin: 0 0 0.5rem;
}

.package-details {
  display: flex;
  justify-content: space-between;
  font-size: 0.8rem;
  color: #64748b;
}

.package-details .price {
  color: #f59e0b;
  font-weight: 600;
}

.package-includes {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem;
  margin-top: 0.5rem;
}

.include-tag {
  font-size: 0.65rem;
  background: #f1f5f9;
  padding: 2px 8px;
  border-radius: 12px;
  color: #475569;
}

.include-tag i {
  color: #10b981;
  margin-right: 2px;
}

.include-tag.more {
  background: #fef3c7;
  color: #92400e;
}

/* ========== CALENDAR ========== */
.calendar-container {
  background: #f8fafc;
  border-radius: 12px;
  padding: 1rem;
}

.calendar-nav {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
}

.nav-btn {
  background: none;
  border: none;
  color: #64748b;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 6px;
  transition: all 0.3s;
}

.nav-btn:hover:not(:disabled) {
  background: #e2e8f0;
  color: #1a1a2e;
}

.nav-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.month-label {
  font-weight: 600;
  color: #1a1a2e;
  font-size: 1.1rem;
}

.calendar-grid {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.calendar-header {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 4px;
  text-align: center;
}

.day-header {
  font-size: 0.75rem;
  font-weight: 600;
  color: #94a3b8;
  padding: 4px 0;
}

.calendar-body {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 4px;
}

.calendar-day {
  aspect-ratio: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  cursor: default;
  font-size: 0.85rem;
  color: #94a3b8;
  transition: all 0.2s;
  position: relative;
}

.calendar-day.available {
  cursor: pointer;
  color: #1a1a2e;
}

.calendar-day.available:hover {
  background: #dbeafe;
}

.calendar-day.unavailable {
  color: #94a3b8;
  cursor: not-allowed;
  opacity: 0.5;
}

.calendar-day.selected {
  background: #f59e0b;
  color: white;
}

.calendar-day.selected:hover {
  background: #d97706;
}

.calendar-day.today {
  border: 2px solid #f59e0b;
}

.calendar-day.other-month {
  opacity: 0.3;
}

.availability-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  margin-top: 2px;
}

.availability-dot.available {
  background: #10b981;
}

.availability-dot.blocked {
  background: #ef4444;
}

.calendar-legend {
  display: flex;
  justify-content: center;
  gap: 1rem;
  margin-top: 1rem;
  flex-wrap: wrap;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 0.75rem;
  color: #64748b;
}

.legend-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  flex-shrink: 0;
}

.legend-dot.available {
  background: #10b981;
}

.legend-dot.unavailable {
  background: #e2e8f0;
}

.legend-dot.today {
  border: 2px solid #f59e0b;
}

.legend-dot.selected {
  background: #f59e0b;
}

.availability-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 2rem 0;
  gap: 1rem;
}

.availability-loading .spinner {
  width: 36px;
  height: 36px;
  border: 3px solid #e2e8f0;
  border-top-color: #f59e0b;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* ========== FORM ========== */
.booking-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
}

.form-group.full-width {
  grid-column: 1 / -1;
}

.form-group label {
  display: block;
  font-size: 0.85rem;
  font-weight: 600;
  color: #1a1a2e;
  margin-bottom: 0.25rem;
}

.form-group input,
.form-group textarea,
.form-group select {
  width: 100%;
  padding: 0.6rem 0.75rem;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  font-size: 0.9rem;
  transition: border-color 0.3s;
}

.form-group input:focus,
.form-group textarea:focus,
.form-group select:focus {
  outline: none;
  border-color: #f59e0b;
  box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.1);
}

.input-hint {
  display: block;
  font-size: 0.7rem;
  color: #94a3b8;
  margin-top: 0.25rem;
}

/* ========== PRICE PREVIEW ========== */
.price-preview {
  background: #f8fafc;
  border-radius: 12px;
  padding: 1rem;
}

.price-preview h4 {
  font-size: 0.9rem;
  color: #1a1a2e;
  margin: 0 0 0.5rem;
}

.price-details {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.price-row {
  display: flex;
  justify-content: space-between;
  font-size: 0.85rem;
  color: #475569;
}

.price-row.total {
  font-weight: 700;
  color: #1a1a2e;
  border-top: 1px solid #e2e8f0;
  padding-top: 0.5rem;
  margin-top: 0.25rem;
}

.price-row.discount {
  color: #10b981;
}

.discount-amount {
  color: #10b981;
}

.price-row.commitment {
  color: #f59e0b;
}

.price-row.balance {
  color: #64748b;
}

.price-note {
  display: flex;
  gap: 0.5rem;
  margin-top: 0.5rem;
  font-size: 0.75rem;
  color: #64748b;
  background: #fef3c7;
  padding: 0.5rem 0.75rem;
  border-radius: 8px;
}

.price-note i {
  color: #f59e0b;
  margin-top: 2px;
}

/* ========== SUCCESS ========== */
.success-panel {
  text-align: center;
}

.success-animation {
  font-size: 4rem;
  color: #10b981;
  margin-bottom: 1rem;
  animation: popIn 0.6s ease;
}

@keyframes popIn {
  0% {
    transform: scale(0);
    opacity: 0;
  }
  50% {
    transform: scale(1.2);
  }
  100% {
    transform: scale(1);
    opacity: 1;
  }
}

.success-message {
  color: #64748b;
  margin-bottom: 1.5rem;
}

.booking-reference {
  background: #f8fafc;
  border-radius: 12px;
  padding: 1rem;
  margin-bottom: 1.5rem;
}

.ref-label {
  font-size: 0.75rem;
  color: #94a3b8;
  display: block;
}

.ref-number {
  font-size: 1.5rem;
  font-weight: 700;
  color: #1a1a2e;
  font-family: monospace;
}

.booking-summary {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.summary-item {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  background: #f8fafc;
  padding: 0.75rem;
  border-radius: 8px;
  text-align: left;
}

.summary-item i {
  font-size: 1.2rem;
  color: #f59e0b;
}

.summary-item strong {
  display: block;
  font-size: 0.85rem;
  color: #1a1a2e;
}

.summary-item span {
  font-size: 0.75rem;
  color: #64748b;
}

.next-steps {
  text-align: left;
  margin-bottom: 1.5rem;
}

.next-steps h4 {
  font-size: 0.9rem;
  color: #1a1a2e;
  margin: 0 0 0.5rem;
}

.next-steps ul {
  list-style: none;
  padding: 0;
  margin: 0;
}

.next-steps li {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.5rem 0;
  border-bottom: 1px solid #f1f5f9;
  font-size: 0.85rem;
  color: #475569;
}

.next-steps li:last-child {
  border-bottom: none;
}

.next-steps li i {
  color: #f59e0b;
  width: 20px;
  text-align: center;
}

/* ========== BUTTONS ========== */
.step-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  margin-top: 1.5rem;
}

.btn-back {
  background: none;
  border: none;
  color: #64748b;
  cursor: pointer;
  font-size: 0.9rem;
  padding: 0.5rem 1rem;
  transition: all 0.3s;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.btn-back:hover {
  color: #1a1a2e;
}

.btn-next,
.btn-submit,
.btn-done {
  padding: 0.6rem 1.5rem;
  border: none;
  border-radius: 8px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s;
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
}

.btn-next {
  background: #f59e0b;
  color: white;
}

.btn-next:hover:not(:disabled) {
  background: #d97706;
  transform: translateY(-2px);
}

.btn-next:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-submit {
  background: linear-gradient(135deg, #f59e0b, #d97706);
  color: white;
}

.btn-submit:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(245, 158, 11, 0.3);
}

.btn-submit:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-done {
  background: #10b981;
  color: white;
}

.btn-done:hover {
  background: #059669;
  transform: translateY(-2px);
}

/* ========== RESPONSIVE ========== */
@media (max-width: 768px) {
  .tour-modal {
    padding: 1.5rem;
    max-height: 98vh;
  }
  
  .package-grid {
    grid-template-columns: 1fr;
  }
  
  .form-row {
    grid-template-columns: 1fr;
  }
  
  .booking-summary {
    grid-template-columns: 1fr;
  }
  
  .step-indicator {
    padding: 0;
  }
  
  .step-indicator::before {
    left: 20px;
    right: 20px;
  }
  
  .step-label {
    font-size: 0.6rem;
  }
  
  .calendar-day {
    font-size: 0.75rem;
  }
  
  .step-actions {
    flex-direction: column;
  }
  
  .btn-back {
    order: 2;
  }
  
  .btn-next,
  .btn-submit {
    width: 100%;
    justify-content: center;
  }
}

@media (max-width: 480px) {
  .tour-modal {
    padding: 1rem;
  }
  
  .modal-header h2 {
    font-size: 1.3rem;
  }
  
  .calendar-day {
    font-size: 0.65rem;
  }
  
  .calendar-container {
    padding: 0.5rem;
  }
}
</style>