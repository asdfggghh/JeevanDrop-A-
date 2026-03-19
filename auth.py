import jwt
import os
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify

SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "fallback_hackathon_super_secret_key")

def generate_token(user_id, role, entity_id=None):
    payload = {
        'user_id': user_id,
        'role': role,
        'entity_id': entity_id,
        'exp': datetime.utcnow() + timedelta(hours=24)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm='HS256')

def token_required(roles=None):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            token = None
            if 'Authorization' in request.headers:
                auth_header = request.headers['Authorization']
                if auth_header.startswith("Bearer "):
                    token = auth_header.split(" ")[1]
                    
            if not token:
                return jsonify({'error': 'Token is missing'}), 401
                
            try:
                data = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
                if roles and data['role'] not in roles:
                    return jsonify({'error': 'Unauthorized for this role'}), 403
            except jwt.ExpiredSignatureError:
                return jsonify({'error': 'Token has expired'}), 401
            except jwt.InvalidTokenError:
                return jsonify({'error': 'Invalid token'}), 401
            
            return f(current_user=data, *args, **kwargs)
        return decorated
    return decorator
