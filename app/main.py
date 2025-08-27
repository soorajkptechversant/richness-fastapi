

from fastapi import FastAPI
from app.routes import auth, boards
from app.models import board   # <-- your SQLAlchemy models (e.g., Board)
from app.sql_database import engine, Base
from sqladmin import Admin, ModelView
from app.models.board import Board, BoardMembership
# ---------------------
# Create database tables
# ---------------------
Base.metadata.create_all(bind=engine)

# ---------------------
# FastAPI App
# ---------------------
app = FastAPI()

# Register your routes
app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(boards.router, prefix="/boards", tags=["Boards"])


@app.get("/")
def read_root():
    return {"message": "FastAPI + MongoDB + SQL Boards + JWT"}

# ---------------------
# ✅ SQLAdmin (Django-like Admin for MySQL)
# ---------------------
admin = Admin(app, engine)


# Example: Admin view for Boards
class BoardAdmin(ModelView, model=Board):
    column_list = [Board.id, Board.name]

class BoardMembershipAdmin(ModelView, model=BoardMembership):
    # Use .user (property) instead of raw user_id
    column_list = [BoardMembership.id, BoardMembership.board, "user", BoardMembership.role, BoardMembership.is_paid]

admin.add_view(BoardAdmin)
admin.add_view(BoardMembershipAdmin)