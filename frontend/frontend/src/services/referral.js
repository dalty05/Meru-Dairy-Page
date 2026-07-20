import api from './api'

class ReferralService {
  
  // ============================================================
  // ANALYTICS
  // ============================================================
 
  async getAnalytics(days = 30) {
    const response = await api.get('/admin/referral/analytics', {
      params: { days }
    })
    return response.data
  }

  async getStats() {
    const response = await api.get('/admin/referral/stats')
    return response.data
  }
  

  async getTopLinks(limit = 3, sortBy = 'clicks') {
    const response = await api.get('/admin/referral/top-links', {
      params: { limit, sort_by: sortBy }
    })
    return response.data
  }
  
  // ============================================================
  // REFERRAL LINKS 
  // ============================================================
  
  async getLinks() {
    const response = await api.get('/admin/partners/links')
    return response.data
  }
  
  
  async createLink(data) {
    const response = await api.post('/admin/partners/links', data)
    return response.data
  }
  
  
  async updateLink(id, data) {
    const response = await api.put(`/admin/partners/links/${id}`, data)
    return response.data
  }
  
  
  async deleteLink(id) {
    const response = await api.delete(`/admin/partners/links/${id}`)
    return response.data
  }
  
 
  async toggleLinkStatus(id) {
    const response = await api.put(`/admin/partners/links/${id}/toggle`)
    return response.data
  }
  
  // ============================================================
  // REFERRAL CLICKS
  // ============================================================

  async getClicks(linkId, days = 30) {
    const response = await api.get(`/admin/referral/links/${linkId}/clicks`, {
      params: { days }
    })
    return response.data
  }
  
  
  async recordConversion(linkId) {
    const response = await api.post(`/admin/referral/links/${linkId}/convert`)
    return response.data
  }
  
  // ============================================================
  // PARTNER MANAGEMENT (Admin only)
  // ============================================================
  
 
  async getPartnerStats(partnerId) {
    const response = await api.get(`/admin/referral/partner/${partnerId}/stats`)
    return response.data
  }
  

  async getPartners() {
    const response = await api.get('/admin/referral/partners')
    return response.data
  }
 
  async getAllPartnersWithStats() {
    const response = await api.get('/admin/referral/partners/all')
    return response.data
  }
  
  
  async createPartnerLink(partnerId, data) {
    const response = await api.post(`/admin/referral/partner/${partnerId}/links`, data)
    return response.data
  }
}

export default new ReferralService()