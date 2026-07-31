
from flask import request, jsonify, session, current_app
from flask_login import current_user
from datetime import datetime, timedelta
from functools import wraps
import time

SESSION_TIMEOUT = 20* 60  

# Warning threshold )
WARNING_THRESHOLD = 1 * 60  

def check_session_timeout():
 
    if not current_user.is_authenticated:
        return {'authenticated': False}
    
    # Get last activity timestamp from session
    last_activity = session.get('last_activity')
    
    if not last_activity:
        # First activity - set it
        session['last_activity'] = time.time()
        return {'authenticated': True, 'remaining': SESSION_TIMEOUT}
    
    # Calculate elapsed time
    elapsed = time.time() - last_activity
    
    # Check if session has expired
    if elapsed >= SESSION_TIMEOUT:
        return {
            'authenticated': False,
            'expired': True,
            'message': 'Session expired due to inactivity'
        }
    
    # Calculate remaining time
    remaining = SESSION_TIMEOUT - elapsed
    
    # Update last activity (sliding window)
    session['last_activity'] = time.time()
    
    return {
        'authenticated': True,
        'remaining': remaining,
        'warning': remaining <= WARNING_THRESHOLD
    }

def session_timeout_required(f):
    """
    Decorator to check session timeout on protected routes.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Skip for public/auth routes
        if request.path.startswith('/api/auth/') or request.path.startswith('/api/health'):
            return f(*args, **kwargs)
        
        # Skip for OPTIONS requests (CORS)
        if request.method == 'OPTIONS':
            return f(*args, **kwargs)
        
        # Check session timeout for authenticated users
        if current_user.is_authenticated:
            session_status = check_session_timeout()
            
            if not session_status.get('authenticated'):
                # Session expired - logout user
                from flask_login import logout_user
                logout_user()
                session.clear()
                return jsonify({
                    'error': 'Session expired',
                    'code': 'SESSION_EXPIRED',
                    'redirect': '/admin/login'
                }), 401
            
            # Add remaining time to response headers for client
            # This is optional - can be used for client-side countdown
            if 'remaining' in session_status:
                remaining = int(session_status['remaining'])
                # Store in g for use in response
                from flask import g
                g.session_remaining = remaining
        
        return f(*args, **kwargs)
    return decorated_function

def update_session_activity():
    """
    Update the last activity timestamp in session.
    Called on every request via before_request.
    """
    if current_user.is_authenticated:
        session['last_activity'] = time.time()
        # Refresh the session cookie
        session.modified = True

def get_session_status():
    """
    Get current session status for the client.
    Returns dict with auth status and remaining time.
    """
    if not current_user.is_authenticated:
        return {'authenticated': False}
    
    last_activity = session.get('last_activity')
    if not last_activity:
        session['last_activity'] = time.time()
        return {'authenticated': True, 'remaining': SESSION_TIMEOUT}
    
    elapsed = time.time() - last_activity
    remaining = max(0, SESSION_TIMEOUT - elapsed)
    
    return {
        'authenticated': True,
        'remaining': remaining,
        'warning': remaining <= WARNING_THRESHOLD
    }