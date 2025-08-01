from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from bson import ObjectId

class User(BaseModel):
    id: Optional[str] = Field(alias="_id")
    full_name: str
    email: EmailStr
    phone_number: str
    referrer_id: Optional[str]
    is_active: bool = True
    terms_accepted: bool = False
    groups: List[str] = []
    user_permissions: List[str] = []
