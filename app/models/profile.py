from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class UserProfile(BaseModel):
    user_id: str
    status: str  # 'paid', 'unpaid', 'kickout'

    pearlboard_id: Optional[str]
    rubyboard_id: Optional[str]
    sapphireboard_id: Optional[str]
    emeraldboard_id: Optional[str]
    diamondboard_id: Optional[str]

    executive_automatic_pearl: Optional[str]
    executive_automatic_ruby: Optional[str]
    executive_automatic_sapphire: Optional[str]
    executive_automatic_emerald: Optional[str]
    executive_automatic_diamond: Optional[str]

    pearl_helper_assigned_on: Optional[datetime]
