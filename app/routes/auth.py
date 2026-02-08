from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr
from datetime import datetime

from app.db import db
from app.utils.security import hash_password, verify_password, create_token

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterIn(BaseModel):
    email: EmailStr
    password: str
    fullName: str


class LoginIn(BaseModel):
    email: EmailStr
    password: str


@router.post("/register")
def register(data: RegisterIn):
    email = data.email.lower().strip()

    if db.users.find_one({"email": email}):
        raise HTTPException(status_code=409, detail="Email already exists")

    user_doc = {
        "email": email,
        "passwordHash": hash_password(data.password),
        "fullName": data.fullName.strip(),
        "role": "user",
        "createdAt": datetime.utcnow(),
    }

    res = db.users.insert_one(user_doc)
    user_id = str(res.inserted_id)

    token = create_token(user_id=user_id, email=email)
    return {"status": "ok", "userId": user_id, "token": token}


@router.post("/login")
def login(data: LoginIn):
    email = data.email.lower().strip()

    user = db.users.find_one({"email": email})
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if not verify_password(data.password, user["passwordHash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    user_id = str(user["_id"])
    token = create_token(user_id=user_id, email=email)
    return {"status": "ok", "userId": user_id, "token": token}