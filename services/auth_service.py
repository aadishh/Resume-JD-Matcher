from functools import wraps
import json
import time
try:
    from flask import request, jsonify, g
except ImportError:
    request = jsonify = g = None
from config import Config
from models.repositories import UserRepository

try:
    from werkzeug.security import generate_password_hash, check_password_hash
except ImportError:
    import hashlib, hmac, secrets
    def generate_password_hash(password, method='scrypt'):
        salt = secrets.token_hex(16)
        h = hashlib.sha256((salt + password).encode()).hexdigest()
        return f"sha256${salt}${h}"
    def check_password_hash(p_hash, password):
        try:
            parts = p_hash.split("$")
            salt, h = parts[1], parts[2]
            return hmac.compare_digest(hashlib.sha256((salt + password).encode()).hexdigest(), h)
        except Exception:
            return False

try:
    from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
    serializer = URLSafeTimedSerializer(Config.JWT_SECRET)
except ImportError:
    import base64, hmac, hashlib
    class SignatureExpired(Exception): pass
    class BadSignature(Exception): pass
    
    class URLSafeTimedSerializer:
        def __init__(self, secret):
            self.secret = secret.encode() if isinstance(secret, str) else secret
        def dumps(self, obj):
            data = json.dumps(obj)
            ts = int(time.time())
            msg = f"{data}|{ts}".encode()
            sig = hmac.new(self.secret, msg, hashlib.sha256).hexdigest()
            return base64.urlsafe_b64encode(f"{msg.decode()}|{sig}".encode()).decode()
        def loads(self, token, max_age=86400):
            try:
                raw = base64.urlsafe_b64decode(token.encode()).decode()
                parts = raw.split("|")
                if len(parts) < 3:
                    raise BadSignature("Malformed token")
                data_str, ts_str, sig = parts[0], parts[1], parts[2]
                msg = f"{data_str}|{ts_str}".encode()
                expected_sig = hmac.new(self.secret, msg, hashlib.sha256).hexdigest()
                if not hmac.compare_digest(sig, expected_sig):
                    raise BadSignature("Invalid signature")
                if time.time() - int(ts_str) > max_age:
                    raise SignatureExpired("Token expired")
                return json.loads(data_str)
            except (SignatureExpired, BadSignature):
                raise
            except Exception as e:
                raise BadSignature(str(e))
    serializer = URLSafeTimedSerializer(Config.JWT_SECRET)

def hash_password(password: str) -> str:
    """Generate secure hash for user password using PBKDF2-SHA256 (cross-platform)."""
    return generate_password_hash(password, method="pbkdf2:sha256")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against stored hash."""
    return check_password_hash(hashed_password, plain_password)

def generate_auth_token(user_id: str) -> str:
    """Generate a tamper-proof cryptographically signed token."""
    return serializer.dumps({"user_id": user_id})

def decode_auth_token(token: str):
    """Decode and verify token validity and expiration."""
    try:
        max_age = Config.JWT_EXPIRATION_HOURS * 3600
        payload = serializer.loads(token, max_age=max_age)
        return payload.get("user_id")
    except (SignatureExpired, BadSignature, Exception):
        return None

def require_auth(f):
    """Decorator to enforce authenticated session or Bearer token on API routes."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        token = None
        
        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1].strip()
        elif "cm_token" in request.cookies:
            token = request.cookies.get("cm_token")
            
        if not token:
            return jsonify({"error": "Unauthorized", "message": "Authentication token missing."}), 401
            
        user_id = decode_auth_token(token)
        if not user_id:
            return jsonify({"error": "Unauthorized", "message": "Token expired or invalid. Please sign in again."}), 401
            
        user = UserRepository.get_by_id(user_id)
        if not user:
            return jsonify({"error": "Unauthorized", "message": "User account no longer exists."}), 401
            
        g.user_id = user_id
        g.user = user
        return f(*args, **kwargs)
    return decorated_function

def optional_auth(f):
    """Decorator for routes that can work anonymously or enhance experience if logged in."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        token = None
        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1].strip()
        elif "cm_token" in request.cookies:
            token = request.cookies.get("cm_token")
            
        if token:
            user_id = decode_auth_token(token)
            if user_id:
                g.user_id = user_id
                g.user = UserRepository.get_by_id(user_id)
            else:
                g.user_id = None
                g.user = None
        else:
            g.user_id = None
            g.user = None
        return f(*args, **kwargs)
    return decorated_function
