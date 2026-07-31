<template>
  <div class="booking-detail">
    <!-- Header -->
    <div class="detail-header">
      <div class="header-left">
        <h2><i class="fas fa-ticket-alt"></i> Booking Details</h2>
        <span class="booking-ref">{{ booking.reference }}</span>
      </div>
      <div class="header-right">
        <span class="status-badge" :class="booking.status">
          {{ formatStatus(booking.status) }}
        </span>
      </div>
    </div>

    <!-- Main Grid -->
    <div class="detail-grid">
      <!-- Customer Information -->
      <div class="detail-section customer-section">
        <h3><i class="fas fa-user"></i> Customer Information</h3>
        <div class="info-grid">
          <div class="info-row">
            <span class="label">Name</span>
            <span class="value">{{ booking.customer_name }}</span>
          </div>
          <div class="info-row">
            <span class="label">Email</span>
            <span class="value">{{ booking.customer_email }}</span>
          </div>
          <div class="info-row">
            <span class="label">Phone</span>
            <span class="value">{{ booking.customer_phone || 'N/A' }}</span>
          </div>
          <div class="info-row" v-if="booking.group_name">
            <span class="label">Group</span>
            <span class="value">{{ booking.group_name }}</span>
          </div>
        </div>
      </div>

      <!-- Tour Information -->
      <div class="detail-section tour-section">
        <h3><i class="fas fa-info-circle"></i> Tour Information</h3>
        <div class="info-grid">
          <div class="info-row">
            <span class="label">Package</span>
            <span class="value">{{ booking.package?.name || 'N/A' }}</span>
          </div>
          <div class="info-row">
            <span class="label">Tour Date</span>
            <span class="value">{{ formatFullDate(booking.tour_date) }}</span>
          </div>
          <div class="info-row">
            <span class="label">People Count</span>
            <span class="value">{{ booking.people_count }}</span>
          </div>
          <div class="info-row" v-if="booking.special_requirements">
            <span class="label">Special Requirements</span>
            <span class="value">{{ booking.special_requirements }}</span>
          </div>
        </div>
      </div>

      <!-- Approval Information -->
      <div class="detail-section approval-section" v-if="booking.approved_by">
        <h3><i class="fas fa-check-circle"></i> Approval Details</h3>
        <div class="info-grid">
          <div class="info-row">
            <span class="label">Approved By</span>
            <span class="value approved-by">
              <i class="fas fa-user-check"></i>
              {{ booking.approved_by_name || 'System' }}
            </span>
          </div>
          <div class="info-row">
            <span class="label">Approved At</span>
            <span class="value">{{ formatFullDate(booking.approved_at) }}</span>
          </div>
          <div class="info-row" v-if="booking.status === 'rejected'">
            <span class="label">Rejection Reason</span>
            <span class="value rejected-text">{{ booking.notes || 'No reason provided' }}</span>
          </div>
        </div>
      </div>

      <!-- Pricing Information -->
      <div class="detail-section pricing-section">
        <h3><i class="fas fa-money-bill-wave"></i> Pricing</h3>
        <div class="pricing-grid">
          <div class="info-row">
            <span class="label">Price per Person</span>
            <span class="value">KES {{ formatAmount(booking.price_per_person) }}</span>
          </div>
          <div class="info-row">
            <span class="label">Subtotal</span>
            <span class="value">KES {{ formatAmount(booking.subtotal) }}</span>
          </div>
          <div class="info-row" v-if="booking.discount_applied && booking.discount_applied > 0">
            <span class="label">Discount Applied</span>
            <span class="value discount">- KES {{ formatAmount(booking.discount_applied) }}</span>
          </div>
          <div class="info-row total">
            <span class="label">Total Amount</span>
            <span class="value total-amount">KES {{ formatAmount(booking.total_amount) }}</span>
          </div>
          <div class="info-row">
            <span class="label">Commitment Amount</span>
            <span class="value">KES {{ formatAmount(booking.commitment_amount || 0) }}</span>
          </div>
          <div class="info-row">
            <span class="label">Commitment Paid</span>
            <span class="value">
              <span class="commitment-status" :class="booking.commitment_paid ? 'paid' : 'unpaid'">
                <i :class="booking.commitment_paid ? 'fas fa-check-circle' : 'fas fa-clock'"></i>
                {{ booking.commitment_paid ? 'Yes' : 'No' }}
              </span>
            </span>
          </div>
          <div class="info-row">
            <span class="label">Payment Status</span>
            <span class="payment-badge" :class="booking.payment_status">
              {{ formatPaymentStatus(booking.payment_status) }}
            </span>
          </div>
        </div>
      </div>

      <!-- Notes -->
      <div class="detail-section notes-section" v-if="booking.notes && booking.status !== 'rejected'">
        <h3><i class="fas fa-sticky-note"></i> Notes</h3>
        <div class="notes-content">
          <p>{{ booking.notes }}</p>
        </div>
      </div>

      <!-- Timeline -->
      <div class="detail-section timeline-section">
        <h3><i class="fas fa-history"></i> Timeline</h3>
        <div class="timeline">
          <div class="timeline-item">
            <div class="timeline-icon created">
              <i class="fas fa-plus"></i>
            </div>
            <div class="timeline-content">
              <span class="timeline-title">Booking Created</span>
              <span class="timeline-date">{{ formatFullDate(booking.created_at) }}</span>
            </div>
          </div>
          <div class="timeline-item" v-if="booking.approved_at">
            <div class="timeline-icon approved">
              <i class="fas fa-check"></i>
            </div>
            <div class="timeline-content">
              <span class="timeline-title">Booking {{ booking.status === 'rejected' ? 'Rejected' : 'Approved' }}</span>
              <span class="timeline-date">{{ formatFullDate(booking.approved_at) }}</span>
              <span class="timeline-desc" v-if="booking.approved_by_name">by {{ booking.approved_by_name }}</span>
            </div>
          </div>
          <div class="timeline-item" v-if="booking.commitment_paid_date">
            <div class="timeline-icon payment">
              <i class="fas fa-money-bill-wave"></i>
            </div>
            <div class="timeline-content">
              <span class="timeline-title">Commitment Payment</span>
              <span class="timeline-date">{{ formatFullDate(booking.commitment_paid_date) }}</span>
            </div>
          </div>
          <div class="timeline-item" v-if="booking.full_payment_date">
            <div class="timeline-icon payment">
              <i class="fas fa-check-double"></i>
            </div>
            <div class="timeline-content">
              <span class="timeline-title">Full Payment</span>
              <span class="timeline-date">{{ formatFullDate(booking.full_payment_date) }}</span>
            </div>
          </div>
          <div class="timeline-item" v-if="booking.cancellation_date">
            <div class="timeline-icon cancelled">
              <i class="fas fa-times"></i>
            </div>
            <div class="timeline-content">
              <span class="timeline-title">Booking Cancelled</span>
              <span class="timeline-date">{{ formatFullDate(booking.cancellation_date) }}</span>
              <span class="timeline-desc" v-if="booking.cancellation_reason">{{ booking.cancellation_reason }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Actions -->
    <div class="detail-actions">
      <button 
        v-if="canApprove" 
        @click="approveBooking" 
        class="btn-approve"
      >
        <i class="fas fa-check"></i> Approve Booking
      </button>
      <button 
        v-if="canReject" 
        @click="rejectBooking" 
        class="btn-reject"
      >
        <i class="fas fa-times"></i> Reject Booking
      </button>
      <button 
        v-if="canProcessPayment" 
        @click="processPayment" 
        class="btn-payment"
      >
        <i class="fas fa-money-bill-wave"></i> Process Payment
      </button>
      <button @click="closeDetail" class="btn-close-detail">
        <i class="fas fa-times"></i> Close
      </button>
    </div>
  </div>
</template>

<script>
import axios from 'axios'

export default {
  name: 'BookingDetail',
  props: {
    booking: {
      type: Object,
      required: true
    }
  },
  emits: ['updated', 'close', 'payment'],
  computed: {
    canApprove() {
      return this.booking.status === 'pending'
    },
    canReject() {
      return this.booking.status === 'pending'
    },
    canProcessPayment() {
      if (!this.booking) return false
      if (this.booking.status === 'rejected' || this.booking.status === 'cancelled') {
        return false
      }
      return this.booking.status === 'confirmed' || 
             this.booking.status === 'commitment_pending' ||
             this.booking.status === 'cleared'
    }
  },
  methods: {
    formatDate(dateStr) {
      if (!dateStr) return 'N/A'
      const date = new Date(dateStr)
      return date.toLocaleDateString('en-KE', { 
        day: '2-digit', 
        month: 'short', 
        year: 'numeric'
      })
    },
    formatFullDate(dateStr) {
      if (!dateStr) return 'N/A'
      const date = new Date(dateStr)
      return date.toLocaleString('en-KE', { 
        day: '2-digit', 
        month: 'short', 
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      })
    },
    formatAmount(amount) {
      if (amount === null || amount === undefined) return '0.00'
      return amount.toFixed(2)
    },
    formatStatus(status) {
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
    },
    formatPaymentStatus(status) {
      const map = {
        pending: 'Pending',
        commitment_paid: 'Commitment Paid',
        fully_paid: 'Fully Paid'
      }
      return map[status] || status
    },
    approveBooking() {
      if (!confirm(`Approve booking ${this.booking.reference}?`)) return
      this.$emit('approve', this.booking)
    },
    rejectBooking() {
      const reason = prompt('Reason for rejection:')
      if (reason === null) return
      this.$emit('reject', { booking: this.booking, reason })
    },
    processPayment() {
      this.$emit('payment', this.booking)
    },
    closeDetail() {
      this.$emit('close')
    }
  }
}
</script>

<style scoped>
.booking-detail {
  padding: 24px;
  max-width: 1000px;
  margin: 0 auto;
  background: white;
  border-radius: 16px;
}

/* ========== Header ========== */
.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 20px;
  border-bottom: 2px solid #f1f5f9;
  margin-bottom: 24px;
  flex-wrap: wrap;
  gap: 12px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.header-left h2 {
  font-size: 22px;
  font-weight: 700;
  color: #1a1a2e;
  margin: 0;
}

.header-left h2 i {
  color: #2563eb;
  margin-right: 8px;
}

.booking-ref {
  font-family: monospace;
  font-size: 16px;
  font-weight: 600;
  color: #2563eb;
  background: #dbeafe;
  padding: 4px 12px;
  border-radius: 6px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.status-badge {
  display: inline-block;
  padding: 6px 16px;
  border-radius: 20px;
  font-size: 14px;
  font-weight: 600;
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

/* ========== Grid Layout ========== */
.detail-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  margin-bottom: 24px;
}

.detail-section {
  background: #f8fafc;
  border-radius: 12px;
  padding: 16px 20px;
  border: 1px solid #e2e8f0;
}

.detail-section h3 {
  font-size: 15px;
  font-weight: 600;
  color: #1a1a2e;
  margin: 0 0 16px 0;
  display: flex;
  align-items: center;
  gap: 8px;
  border-bottom: 1px solid #e2e8f0;
  padding-bottom: 10px;
}

.detail-section h3 i {
  color: #2563eb;
}

/* ========== Info Rows ========== */
.info-grid {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.info-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 4px 0;
}

.info-row .label {
  font-size: 14px;
  font-weight: 500;
  color: #64748b;
}

.info-row .value {
  font-size: 14px;
  font-weight: 500;
  color: #1a1a2e;
  text-align: right;
}

.info-row .value.approved-by {
  color: #10b981;
  display: flex;
  align-items: center;
  gap: 6px;
}

.info-row .value.approved-by i {
  font-size: 14px;
}

.info-row .value.discount {
  color: #dc2626;
}

.info-row .value.rejected-text {
  color: #dc2626;
  font-weight: 400;
}

.info-row.total {
  border-top: 2px solid #e2e8f0;
  padding-top: 10px;
  margin-top: 4px;
}

.info-row.total .label {
  font-weight: 700;
  color: #1a1a2e;
  font-size: 15px;
}

.info-row.total .value.total-amount {
  font-weight: 700;
  font-size: 18px;
  color: #2563eb;
}

/* ========== Commitment Status ========== */
.commitment-status {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-weight: 500;
}

.commitment-status.paid {
  color: #16a34a;
}

.commitment-status.unpaid {
  color: #f59e0b;
}

/* ========== Payment Badge ========== */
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

/* ========== Notes ========== */
.notes-section {
  grid-column: 1 / -1;
}

.notes-content {
  background: white;
  padding: 12px 16px;
  border-radius: 8px;
  border: 1px solid #e2e8f0;
}

.notes-content p {
  margin: 0;
  color: #1a1a2e;
  line-height: 1.6;
  white-space: pre-wrap;
}

/* ========== Timeline ========== */
.timeline-section {
  grid-column: 1 / -1;
}

.timeline {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 8px 0;
}

.timeline-item {
  display: flex;
  align-items: flex-start;
  gap: 16px;
  padding: 8px 0;
  border-left: 2px solid #e2e8f0;
  padding-left: 20px;
  position: relative;
}

.timeline-item:last-child {
  border-left-color: transparent;
}

.timeline-icon {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  color: white;
  flex-shrink: 0;
  margin-left: -18px;
}

.timeline-icon.created {
  background: #2563eb;
}

.timeline-icon.approved {
  background: #10b981;
}

.timeline-icon.payment {
  background: #f59e0b;
}

.timeline-icon.cancelled {
  background: #dc2626;
}

.timeline-content {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.timeline-title {
  font-weight: 600;
  color: #1a1a2e;
  font-size: 14px;
}

.timeline-date {
  font-size: 12px;
  color: #94a3b8;
}

.timeline-desc {
  font-size: 13px;
  color: #64748b;
}

/* ========== Actions ========== */
.detail-actions {
  display: flex;
  gap: 12px;
  padding-top: 20px;
  border-top: 2px solid #f1f5f9;
  flex-wrap: wrap;
}

.detail-actions button {
  padding: 10px 20px;
  border: none;
  border-radius: 8px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
}

.btn-approve {
  background: #16a34a;
  color: white;
}

.btn-approve:hover {
  background: #15803d;
  transform: translateY(-1px);
}

.btn-reject {
  background: #dc2626;
  color: white;
}

.btn-reject:hover {
  background: #b91c1c;
  transform: translateY(-1px);
}

.btn-payment {
  background: #f59e0b;
  color: white;
}

.btn-payment:hover {
  background: #d97706;
  transform: translateY(-1px);
}

.btn-close-detail {
  background: #f1f5f9;
  color: #475569;
  margin-left: auto;
}

.btn-close-detail:hover {
  background: #e2e8f0;
}

/* ========== Responsive ========== */
@media (max-width: 768px) {
  .booking-detail {
    padding: 16px;
  }
  
  .detail-grid {
    grid-template-columns: 1fr;
    gap: 16px;
  }
  
  .detail-header {
    flex-direction: column;
    align-items: flex-start;
  }
  
  .header-left {
    flex-wrap: wrap;
  }
  
  .info-row {
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
  }
  
  .info-row .value {
    text-align: left;
    width: 100%;
  }
  
  .detail-actions {
    flex-direction: column;
  }
  
  .detail-actions button {
    width: 100%;
    justify-content: center;
  }
  
  .btn-close-detail {
    margin-left: 0;
  }
  
  .timeline-item {
    padding-left: 16px;
  }
  
  .timeline-icon {
    width: 28px;
    height: 28px;
    font-size: 10px;
    margin-left: -15px;
  }
}

@media (max-width: 480px) {
  .booking-detail {
    padding: 12px;
  }
  
  .header-left h2 {
    font-size: 18px;
  }
  
  .booking-ref {
    font-size: 13px;
    padding: 2px 10px;
  }
  
  .detail-section {
    padding: 12px 14px;
  }
  
  .status-badge {
    font-size: 12px;
    padding: 4px 12px;
  }
}
</style>