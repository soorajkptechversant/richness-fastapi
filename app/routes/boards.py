from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.sql_database import get_db
from app.crud.board import assign_to_board, mark_as_paid
from app.models.board import Board, BoardMembership, BoardType, Role
from app.schemas.board import (
    BoardMembershipResponse, BoardType as BoardTypeSchema, Role as RoleSchema
)
from app.utils.dependencies import get_current_user  # <-- import your JWT user dependency

router = APIRouter()

@router.post("/assign/{user_id}", response_model=BoardMembershipResponse)
def assign_user_to_pearl(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)  # <-- login required
):
    """
    Assign a user to the first available beginner slot in the Pearl board.
    """
    try:
        m = assign_to_board(db, user_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return BoardMembershipResponse(
        id=m.id,
        user_id=m.user_id,
        board_id=m.board_id,
        board=BoardTypeSchema.pearl,
        role=RoleSchema.beginner,
        is_paid=m.is_paid,
    )

@router.post("/mark-paid/{membership_id}", response_model=BoardMembershipResponse)
def mark_beginner_paid(
    membership_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)  # <-- login required
):
    """
    Mentor action: mark a beginner as paid.
    """
    if current_user["role"] != "mentor":
        raise HTTPException(status_code=403, detail="Only mentors can mark beginners as paid")

    try:
        m = mark_as_paid(db, membership_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    board = db.query(Board).filter(Board.id == m.board_id).first()
    board_base_name = board.name.split('-')[0] if board else "Pearl"
    board_type = BoardTypeSchema(board_base_name)
    
    return BoardMembershipResponse(
        id=m.id,
        user_id=m.user_id,
        board_id=m.board_id,
        board=board_type,
        role=RoleSchema.beginner,
        is_paid=m.is_paid,
    )

@router.get("", response_model=List[Dict[str, Any]])
def list_boards(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)  # <-- login required
):
    """
    List all boards with member counts per role.
    """
    boards = db.query(Board).all()
    out: List[Dict[str, Any]] = []
    for b in boards:
        counts = {
            "beginners": db.query(BoardMembership).filter(
                BoardMembership.board_id == b.id, BoardMembership.role == Role.beginner
            ).count(),
            "helpers": db.query(BoardMembership).filter(
                BoardMembership.board_id == b.id, BoardMembership.role == Role.helper
            ).count(),
            "trainers": db.query(BoardMembership).filter(
                BoardMembership.board_id == b.id, BoardMembership.role == Role.trainer
            ).count(),
            "mentors": db.query(BoardMembership).filter(
                BoardMembership.board_id == b.id, BoardMembership.role == Role.mentor
            ).count(),
        }
        out.append({
            "id": b.id,
            "name": b.name,
            "counts": counts
        })
    return out

@router.get("/{board_type}/members", response_model=List[Dict[str, Any]])
def list_members_by_board(
    board_type: BoardTypeSchema,
    role: Optional[RoleSchema] = Query(default=None, description="Filter by role"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)  # <-- login required
):
    """
    Get memberships on a board; optional role filter.
    """
    board = db.query(Board).filter(Board.name == BoardType(board_type)).first()
    if not board:
        return []

    q = db.query(BoardMembership).filter(BoardMembership.board_id == board.id)
    if role:
        q = q.filter(BoardMembership.role == Role(role))
    rows = q.all()

    result = []
    for m in rows:
        result.append({
            "membership_id": m.id,
            "user_id": m.user_id,
            "board_id": m.board_id,
            "role": m.role,
            "is_paid": m.is_paid
        })
    return result
