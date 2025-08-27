from sqlalchemy.orm import Session
from app import models, schemas
from app.models.board import Board, BoardMembership, BoardType, Role
from typing import Optional, List
from fastapi import HTTPException

# --- helpers ---

def _get_or_create_board(db: Session, board_type: BoardType) -> Board:
    board = db.query(Board).filter(Board.name == board_type).first()
    if not board:
        board = Board(name=board_type)
        db.add(board)
        db.commit()
        db.refresh(board)
    return board

def _next_board_type(curr: BoardType) -> Optional[BoardType]:
    order = [
        BoardType.pearl, BoardType.ruby, BoardType.sapphire,
        BoardType.emerald, BoardType.diamond, BoardType.black_crown_diamond
    ]
    if curr not in order:
        return None
    idx = order.index(curr)
    return order[idx + 1] if idx + 1 < len(order) else None

# --- public crud ---

def assign_to_board(db: Session, user_id: str) -> BoardMembership:
    """
    Assign a new user to the correct side on the first available Pearl board.
    Follows the structure:
    - 4 Beginners per side
    - 2 Helpers per side
    - 1 Trainer per side
    - Mentor is common per board
    """
    # Get or create Pearl board
    pearl_board = db.query(Board).filter(Board.name == BoardType.pearl).first()
    if not pearl_board:
        pearl_board = Board(name=BoardType.pearl)
        db.add(pearl_board)
        db.commit()
        db.refresh(pearl_board)

    # Fetch current members on this board
    members = db.query(BoardMembership).filter(BoardMembership.board_id == pearl_board.id).all()

    # Count roles per side
    side_a = {'beginner': [], 'helper': [], 'trainer': []}
    side_b = {'beginner': [], 'helper': [], 'trainer': []}
    mentor = None

    # Assign existing members to sides
    for m in members:
        if m.role == Role.mentor:
            mentor = m
            continue
        # Determine which side to place based on counts
        if len(side_a[m.role.value.lower()]) < {'beginner': 4, 'helper': 2, 'trainer': 1}[m.role.value.lower()]:
            side_a[m.role.value.lower()].append(m)
        else:
            side_b[m.role.value.lower()].append(m)

    # Determine new user's role
    if len(side_a['beginner']) < 4:
        role = Role.beginner
        side = 'A'
    elif len(side_b['beginner']) < 4:
        role = Role.beginner
        side = 'B'
    elif len(side_a['helper']) < 2:
        role = Role.helper
        side = 'A'
    elif len(side_b['helper']) < 2:
        role = Role.helper
        side = 'B'
    elif len(side_a['trainer']) < 1:
        role = Role.trainer
        side = 'A'
    elif len(side_b['trainer']) < 1:
        role = Role.trainer
        side = 'B'
    else:
        # If all slots full, create a new Pearl board
        pearl_board = Board(name=BoardType.pearl)
        db.add(pearl_board)
        db.commit()
        db.refresh(pearl_board)
        role = Role.beginner
        side = 'A'

    # Create the membership
    membership = BoardMembership(
        user_id=user_id,
        board_id=pearl_board.id,
        role=role,
        is_paid=False
    )
    db.add(membership)
    db.commit()
    db.refresh(membership)

    return membership


def mark_as_paid(db: Session, membership_id: int) -> BoardMembership:
    membership = db.query(BoardMembership).filter(
        BoardMembership.id == membership_id,
        BoardMembership.role == Role.beginner
    ).first()

    if not membership:
        raise ValueError("Beginner membership not found.")

    membership.is_paid = True
    db.commit()
    db.refresh(membership)

    check_and_promote(db, membership.board_id)
    return membership

# --- placeholder promotion logic (side-aware version comes next step) ---

def _next_board_type(curr: BoardType) -> BoardType:
    """Get next board type in order"""
    order = [
        BoardType.pearl, BoardType.ruby, BoardType.sapphire,
        BoardType.emerald, BoardType.diamond, BoardType.black_crown_diamond
    ]
    idx = order.index(curr)
    return order[idx + 1] if idx + 1 < len(order) else None


def check_and_promote(db: Session, board_id: int):
    """Side-based promotion according to your rules"""
    board = db.query(Board).filter(Board.id == board_id).first()
    if not board:
        return

    # Fetch all roles
    beginners = db.query(BoardMembership).filter(
        BoardMembership.board_id == board_id,
        BoardMembership.role == Role.beginner
    ).order_by(BoardMembership.id).all()

    helpers = db.query(BoardMembership).filter(
        BoardMembership.board_id == board_id,
        BoardMembership.role == Role.helper
    ).order_by(BoardMembership.id).all()

    trainers = db.query(BoardMembership).filter(
        BoardMembership.board_id == board_id,
        BoardMembership.role == Role.trainer
    ).order_by(BoardMembership.id).all()

    mentor = db.query(BoardMembership).filter(
        BoardMembership.board_id == board_id,
        BoardMembership.role == Role.mentor
    ).first()

    if not mentor or len(beginners) < 8 or len(helpers) < 4 or len(trainers) < 2:
        # Not enough users to promote
        return

    # Check if either side is fully paid (4 beginners + 2 helpers + 1 trainer)
    # Side A: first half, Side B: second half
    side_a_beginners = beginners[:4]
    side_b_beginners = beginners[4:8]
    side_a_helpers = helpers[:2]
    side_b_helpers = helpers[2:4]
    side_a_trainer = trainers[:1]
    side_b_trainer = trainers[1:2]

    # Check if side A is complete
    side_a_paid = all(b.is_paid for b in side_a_beginners)
    side_b_paid = all(b.is_paid for b in side_b_beginners)

    if not (side_a_paid or side_b_paid):
        return  # Nothing to promote

    # --- Promote Mentor to next board if any side is complete ---
    next_board_type = _next_board_type(board.name)
    if next_board_type:
        next_board_for_mentor = _get_or_create_board(db, next_board_type)
        mentor.board_id = next_board_for_mentor.id

    # --- Create a new Pearl board for promotions ---
    new_pearl_board = Board(name=BoardType.pearl)
    db.add(new_pearl_board)
    db.commit()
    db.refresh(new_pearl_board)

    # --- Function to promote one side ---
    def promote_side(beginners, helpers, trainer):
        for b in beginners:
            b.role = Role.helper
            b.board_id = new_pearl_board.id
            b.is_paid = False
        for h in helpers:
            h.role = Role.trainer
            h.board_id = new_pearl_board.id
            h.is_paid = False
        for t in trainer:
            t.role = Role.mentor
            t.board_id = new_pearl_board.id
            t.is_paid = False

    # Promote completed sides
    if side_a_paid:
        promote_side(side_a_beginners, side_a_helpers, side_a_trainer)
    if side_b_paid:
        promote_side(side_b_beginners, side_b_helpers, side_b_trainer)

    db.commit()
