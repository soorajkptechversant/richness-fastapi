from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime

class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    phone_number: str
    password: str
    referrer_id: Optional[str]
    terms_accepted: bool

class UserInDB(BaseModel):
    id: Optional[str]
    full_name: str
    email: EmailStr
    phone_number: str
    referrer_id: Optional[str]
    is_active: bool = True
    terms_accepted: bool = False
    groups: List[str] = []
    user_permissions: List[str] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
