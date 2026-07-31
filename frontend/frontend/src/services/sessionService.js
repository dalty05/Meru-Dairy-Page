import axios from 'axios'
import authService from './auth'

class SessionService {
    constructor() {
        this.sessionCheckInterval = null
        this.countdownInterval = null
        this.remainingTime = 0
        this.isWarning = false
        this.listeners = []
        this.WARNING_THRESHOLD = 3
        this.CHECK_INTERVAL = 120000
        this.COUNTDOWN_INTERVAL = 1000 // Update countdown every second
        this.SESSION_TIMEOUT = 1200
        this.active = false
        this.lastActivity = Date.now()
    }


    init() {
        if (this.active) return
        
        this.active = true
        this.startSessionCheck()
        this.startCountdown()
        this.bindActivityListeners()
        
    }

    startSessionCheck() {
        this.sessionCheckInterval = setInterval(async () => {
            if (!authService.isAuthenticated()) {
                this.stop()
                return
            }
            
            try {
                const response = await axios.get('/api/auth/session-status', {
                    withCredentials: true
                })
                
                if (response.data.authenticated) {
                    const remaining = response.data.remaining || 0
                    this.remainingTime = remaining
                    this.isWarning = remaining <= this.WARNING_THRESHOLD
                    
                    // Notify listeners
                    this.notifyListeners({
                        authenticated: true,
                        remaining: remaining,
                        warning: this.isWarning,
                        expired: remaining <= 0
                    })
                    
                    // Check if session is about to expire
                    if (remaining <= 0) {
                        this.handleSessionExpired()
                    }
                } else {
                    this.handleSessionExpired()
                }
            } catch (error) {
                console.warn('Session check failed:', error)
                if (error.response?.status === 401) {
                    this.handleSessionExpired()
                }
            }
        }, this.CHECK_INTERVAL)
    }

    startCountdown() {
        this.countdownInterval = setInterval(() => {
            if (!authService.isAuthenticated()) {
                return
            }
            
            if (this.remainingTime > 0) {
                this.remainingTime--
                this.isWarning = this.remainingTime <= this.WARNING_THRESHOLD
                
                this.notifyListeners({
                    authenticated: true,
                    remaining: this.remainingTime,
                    warning: this.isWarning,
                    expired: this.remainingTime <= 0
                })
            }
        }, this.COUNTDOWN_INTERVAL)
    }

    bindActivityListeners() {
        const activities = [
            'click', 'mousemove', 'keydown', 'scroll', 
            'touchstart', 'touchmove', 'wheel', 'resize'
        ]
        
        const resetTimer = this.resetTimer.bind(this)
        
        activities.forEach(event => {
            document.addEventListener(event, resetTimer)
        })
        
        // Store for cleanup
        this._activityEvents = activities
        this._resetTimer = resetTimer
    }

    resetTimer() {
        if (!authService.isAuthenticated()) return
        
        const now = Date.now()
        // Only reset if activity is significant (avoid spam)
        if (now - this.lastActivity > 5000) {
            this.lastActivity = now
            
            // Extend session on significant activity
            this.extendSession()
        }
    }

    async extendSession() {
        try {
            await axios.post('/api/auth/extend-session', {}, {
                withCredentials: true
            })
            // Reset remaining time to full session duration
            this.remainingTime = this.SESSION_TIMEOUT
            this.isWarning = false
            
            this.notifyListeners({
                authenticated: true,
                remaining: this.SESSION_TIMEOUT,
                warning: false,
                extended: true
            })
        } catch (error) {
        }
    }

   
    handleSessionExpired() {
        this.stop()
        this.notifyListeners({
            authenticated: false,
            expired: true,
            remaining: 0,
            warning: false
        })
        
        // Clear auth and redirect
        authService.clearUserAndPermissions()
        window.location.href = '/admin/login?expired=true'
    }

    stop() {
        this.active = false
        
        if (this.sessionCheckInterval) {
            clearInterval(this.sessionCheckInterval)
            this.sessionCheckInterval = null
        }
        
        if (this.countdownInterval) {
            clearInterval(this.countdownInterval)
            this.countdownInterval = null
        }
        
        // Remove activity listeners
        if (this._activityEvents && this._resetTimer) {
            this._activityEvents.forEach(event => {
                document.removeEventListener(event, this._resetTimer)
            })
        }
        
    }

    addListener(callback) {
        this.listeners.push(callback)
    }

    removeListener(callback) {
        this.listeners = this.listeners.filter(l => l !== callback)
    }

    notifyListeners(status) {
        this.listeners.forEach(callback => {
            try {
                callback(status)
            } catch (e) {
                console.warn('Session listener error:', e)
            }
        })
    }

    getStatus() {
        return {
            authenticated: authService.isAuthenticated(),
            remaining: this.remainingTime,
            warning: this.isWarning,
            active: this.active
        }
    }
}

// Export singleton
export default new SessionService()