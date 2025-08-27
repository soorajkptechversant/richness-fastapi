from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from enum import Enum

class Role(str, Enum):
    beginner = "Beginner"
    helper = "Helper"
    trainer = "Trainer"
    mentor = "Mentor"

class BoardType(str, Enum):
    pearl = "Pearl"
    ruby = "Ruby"
    sapphire = "Sapphire"
    emerald = "Emerald"
    diamond = "Diamond"
    black_crown_diamond = "Black Crown Diamond"

class BoardMembershipBase(BaseModel):
    board: BoardType
    role: Role
    is_paid: bool

class BoardMembershipCreate(BaseModel):
    board: BoardType
    role: Optional[Role] = Role.beginner

class BoardMembershipResponse(BoardMembershipBase):
    id: int
    user_id: str
    board_id: int

    class Config:
        orm_mode = True
