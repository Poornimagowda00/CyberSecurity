import hashlib, hmac, secrets, time
import os

from jose import jwt, JWTError

SECRET = os.getenv("JWT_SECRET", "")
if not SECRET:
    if os.getenv("ENVIRONMENT", "").lower() == "production":
        raise RuntimeError("JWT_SECRET is required in production")
    SECRET = "change-this-secret-in-production"
ALGORITHM = "HS256"

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()
    return f"{salt}${digest}"

def verify_password(password: str, hashed: str) -> bool:
    try:
        salt, digest = hashed.split("$")
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()
        return hmac.compare_digest(candidate, digest)
    except Exception:
        return False

def create_token(user_id: int) -> str:
    return jwt.encode({"sub": str(user_id), "exp": time.time() + 86400}, SECRET, algorithm=ALGORITHM)

def decode_token(token: str) -> int:
    payload = jwt.decode(token, SECRET, algorithms=[ALGORITHM])
    return int(payload["sub"])
