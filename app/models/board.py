from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Enum
from sqlalchemy.orm import relationship
from app.sql_database import Base
import enum
from app.database import db
from bson import ObjectId


class BoardType(str, enum.Enum):
    Pearl = "Pearl"
    Ruby = "Ruby"
    Sapphire = "Sapphire"
    Emerald = "Emerald"
    Diamond = "Diamond"
    BlackCrownDiamond = "Black Crown Diamond"

    def __str__(self):
        return self.value


class Role(str, enum.Enum):
    beginner = "Beginner"
    helper = "Helper"
    trainer = "Trainer"
    mentor = "Mentor"


class Board(Base):
    __tablename__ = "boards"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True, unique=True)

    users = relationship("BoardMembership", back_populates="board")

    def __repr__(self):
        return f"{self.name}"


class BoardMembership(Base):
    __tablename__ = "board_memberships"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(255), index=True)  # Mongo _id stored here
    board_id = Column(Integer, ForeignKey("boards.id"), index=True)
    role = Column(Enum(Role), default=Role.beginner, index=True)
    is_paid = Column(Boolean, default=False)

    board = relationship("Board", back_populates="users")

    @property
    def user(self):
        """Fetch user from Mongo by ObjectId"""
        try:
            user = db.get_collection("users").find_one({"_id": ObjectId(self.user_id)})
            return user.get("username") if user else "Unknown User"
        except Exception:
            return "Invalid UserId"
