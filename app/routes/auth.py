from fastapi import APIRouter, HTTPException
from app.db import db
from app.auth.jwt_handler import sign_jwt
from app.models.user import User
from bson import ObjectId

router = APIRouter()

@router.post("/register")
async def register_user(user: User):
    existing = await db.users.find_one({"email": user.email})
    if existing:
        raise HTTPException(status_code=400, detail="User already exists")
    user_dict = user.dict(by_alias=True)
    res = await db.users.insert_one(user_dict)
    return {"msg": "User created", "user_id": str(res.inserted_id)}

@router.post("/login")
async def login(email: str, phone_number: str):
    user = await db.users.find_one({"email": email, "phone_number": phone_number})
    if user:
        return sign_jwt(str(user["_id"]))
    raise HTTPException(status_code=401, detail="Invalid credentials")
