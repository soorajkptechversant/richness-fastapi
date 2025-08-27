from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime

class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    phone_number: str
    password: str
    terms_accepted: bool

class UserInDB(BaseModel):
    id: Optional[str]
    full_name: str
    email: EmailStr
    phone_number: str
    is_active: bool = True
    terms_accepted: bool = False
    groups: List[str] = []
    user_permissions: List[str] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)


    # Boards info
    pearl_board_ids: List[int] = []
    ruby_board_ids: List[int] = []
    sapphire_board_ids: List[int] = []
    emerald_board_ids: List[int] = []
    diamond_board_ids: List[int] = []
    black_crown_diamond_board_ids: List[int] = []

# Login schema
class UserLogin(BaseModel):
    email: EmailStr
    password: str

# Token schema
class Token(BaseModel):
    access_token: str
    token_type: str
