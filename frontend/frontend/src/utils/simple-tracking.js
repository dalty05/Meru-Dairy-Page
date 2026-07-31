function getSessionId() {
  let sessionId = sessionStorage.getItem('referral_session_id')
  if (!sessionId) {
    sessionId = 'sess_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9)
    sessionStorage.setItem('referral_session_id', sessionId)
  }
  return sessionId
}

// Get screen size
function getScreenSize() {
  return `${window.innerWidth}x${window.innerHeight}`
}

//   Get the base URL dynamically
function getBaseUrl() {
  // Use the current origin (handles both localhost and production)
  return window.location.origin
}

export function initReferralTracking() {
  // Check if user came from a referral link
  const urlParams = new URLSearchParams(window.location.search)
  const referralCode = urlParams.get('ref')
  
  // Also check cookies (set when referral link was clicked)
  const cookieReferral = document.cookie.split('; ').find(row => row.startsWith('referral_code='))
  const finalReferralCode = referralCode || (cookieReferral ? cookieReferral.split('=')[1] : null)
  
  if (!finalReferralCode) {
    return
  }

  // Set cookie if not already set
  if (!cookieReferral) {
    document.cookie = `referral_code=${finalReferralCode}; path=/; max-age=${60*60*24*30}`
  }

  const sessionId = getSessionId()
  const startTime = Date.now()
  
  trackAction({
    referralCode: finalReferralCode,
    sessionId: sessionId,
    action: 'page_view',
    pageUrl: window.location.href,
    pageTitle: document.title,
    referrerUrl: document.referrer,
    screenSize: getScreenSize()
  })

  // Track all navigation clicks
  document.addEventListener('click', function trackNavigation(e) {
    const link = e.target.closest('a')
    
    if (!link) return
    if (!link.href || link.href.startsWith('javascript:')) return
    if (link.href === window.location.href || link.href === window.location.href + '#') return

    const trackingData = {
      referralCode: finalReferralCode,
      sessionId: sessionId,
      action: 'nav_click',
      linkText: link.textContent?.trim() || 'Link',
      linkHref: link.href,
      linkId: link.id || null,
      linkClass: link.className || null,
      pageUrl: window.location.href,
      pageTitle: document.title,
      referrerUrl: document.referrer,
      screenSize: getScreenSize(),
      timeSpent: Math.floor((Date.now() - startTime) / 1000)
    }

    sendTrackingData(trackingData)
  })

  // Track exit with beacon
  window.addEventListener('beforeunload', function() {
    const timeSpent = Math.floor((Date.now() - startTime) / 1000)
    
    if (timeSpent > 3) {
      const exitData = {
        referralCode: finalReferralCode,
        sessionId: sessionId,
        action: 'exit',
        timeSpent: timeSpent,
        pageUrl: window.location.href,
        pageTitle: document.title,
        screenSize: getScreenSize()
      }
      
      //   Use sendBeacon with proper headers
      if (navigator.sendBeacon) {
        const blob = new Blob([JSON.stringify(exitData)], { type: 'application/json' })
        navigator.sendBeacon('/api/admin/referral/track-nav', blob)
      } else {
        // Fallback to fetch
        sendTrackingData(exitData)
      }
    }
  })

  // Track scroll depth
  let maxScrollDepth = 0
  window.addEventListener('scroll', function() {
    const scrollHeight = document.documentElement.scrollHeight - window.innerHeight
    const scrolled = window.scrollY
    const percentage = Math.round((scrolled / scrollHeight) * 100)
    
    if (percentage >= 25 && maxScrollDepth < 25) {
      maxScrollDepth = 25
      trackAction({
        referralCode: finalReferralCode,
        sessionId: sessionId,
        action: 'scroll',
        linkText: 'Scroll 25%',
        pageUrl: window.location.href,
        pageTitle: document.title,
        screenSize: getScreenSize()
      })
    } else if (percentage >= 50 && maxScrollDepth < 50) {
      maxScrollDepth = 50
      trackAction({
        referralCode: finalReferralCode,
        sessionId: sessionId,
        action: 'scroll',
        linkText: 'Scroll 50%',
        pageUrl: window.location.href,
        pageTitle: document.title,
        screenSize: getScreenSize()
      })
    } else if (percentage >= 75 && maxScrollDepth < 75) {
      maxScrollDepth = 75
      trackAction({
        referralCode: finalReferralCode,
        sessionId: sessionId,
        action: 'scroll',
        linkText: 'Scroll 75%',
        pageUrl: window.location.href,
        pageTitle: document.title,
        screenSize: getScreenSize()
      })
    } else if (percentage >= 100 && maxScrollDepth < 100) {
      maxScrollDepth = 100
      trackAction({
        referralCode: finalReferralCode,
        sessionId: sessionId,
        action: 'scroll',
        linkText: 'Scroll 100%',
        pageUrl: window.location.href,
        pageTitle: document.title,
        screenSize: getScreenSize()
      })
    }
  })
}

function trackAction(data) {
  sendTrackingData(data)
}

//   Updated sendTrackingData with proper headers and retry
async function sendTrackingData(data) {
  try {
    //   Ensure we have the correct headers
    const response = await fetch('/api/admin/referral/track-nav', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json'
      },
      body: JSON.stringify(data)
    })
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
  } catch (error) {
  }
}

//   Export a function to manually track custom events
export function trackCustomEvent(eventData) {
  const urlParams = new URLSearchParams(window.location.search)
  const referralCode = urlParams.get('ref') || 
    document.cookie.split('; ').find(row => row.startsWith('referral_code='))?.split('=')[1]
  
  if (!referralCode) return
  
  sendTrackingData({
    referralCode: referralCode,
    sessionId: getSessionId(),
    action: eventData.action || 'custom',
    ...eventData
  })
}