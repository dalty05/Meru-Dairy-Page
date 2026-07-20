from functools import wraps
from flask import request, jsonify
from datetime import datetime, timedelta

class RateLimiter:
    def __init__(self):
        self.requests = {}  # In production, use Redis
    
    def limit(self, key, max_requests=100, window=60):
        """Decorator for rate limiting"""
        def decorator(f):
            @wraps(f)
            def decorated(*args, **kwargs):
                now = datetime.utcnow()
                if key not in self.requests:
                    self.requests[key] = []
                
                # Clean old requests
                self.requests[key] = [t for t in self.requests[key] 
                                      if now - t < timedelta(seconds=window)]
                
                if len(self.requests[key]) >= max_requests:
                    return jsonify({'error': 'Rate limit exceeded'}), 429
                
                self.requests[key].append(now)
                return f(*args, **kwargs)
            return decorated
        return decorator