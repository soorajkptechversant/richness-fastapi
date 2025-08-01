from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class Board(BaseModel):
    id: Optional[str]
    board_type: str  # e.g. pearl, ruby, etc.
    mentor_id: Optional[str]
    trainers_ids: List[str] = []
    helpers_ids: List[str] = []
    beginners_ids: List[str] = []
    status: str = "active"
    created_at: Optional[datetime]
