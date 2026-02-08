import os
import time
from dotenv import load_dotenv
from passlib.context import CryptContext
from jose import jwt

load_dotenv()

JWT_SECRET = os.getenv("JWT_SECRET", "change-me")
JWT_ALG = "HS256"

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(password: str, hashed: str) -> bool:
    return pwd_context.verify(password, hashed)

def create_token(user_id: str, email: str, expires_sec: int = 60 * 60 * 24) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "iat": int(time.time()),
        "exp": int(time.time()) + expires_sec,
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)