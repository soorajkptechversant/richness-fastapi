from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.board import Board, BoardMembership, Role
from typing import Optional

# ----------------------
# Helper functions
# ----------------------

def _sanitize_name(name: str) -> str:
    """Ensure name is printable and under 255 chars."""
    sanitized = "".join(c for c in name if c.isprintable()).strip()
    return sanitized[:255]

def _create_new_board(db: Session, base_name: str = "Pearl") -> Board:
    """Create a new board with a safe, unique name."""
    count = db.query(func.count(Board.id)).filter(Board.name.like(f"{base_name}%")).scalar() or 0
    new_name = f"{base_name}-{count + 1}" if count > 0 else base_name
    new_name = _sanitize_name(new_name)
    board = Board(name=new_name)
    db.add(board)
    db.commit()
    db.refresh(board)
    print(f"[DEBUG] Created board: {repr(new_name)}")
    return board

def _next_board_type(curr: str) -> Optional[str]:
    """Get next board type name."""
    order = ["Pearl", "Ruby", "Sapphire", "Emerald", "Diamond", "Black Crown Diamond"]
    base = curr.split("-")[0].capitalize()
    if base not in order:
        return None
    idx = order.index(base)
    return order[idx + 1] if idx + 1 < len(order) else None

# ----------------------
# Public CRUD
# ----------------------

def assign_to_board(db: Session, user_id: str) -> BoardMembership:
    """Assign a user to the first available Pearl board."""
    pearl_board = db.query(Board).filter(Board.name.like("Pearl%")).first()
    if not pearl_board:
        pearl_board = _create_new_board(db)

    members = db.query(BoardMembership).filter(BoardMembership.board_id == pearl_board.id).all()
    side_a = {"beginner": [], "helper": [], "trainer": []}
    side_b = {"beginner": [], "helper": [], "trainer": []}
    mentor = None

    for m in members:
        if m.role == Role.mentor:
            mentor = m
            continue
        role_key = m.role.value.lower()
        if len(side_a[role_key]) < {"beginner": 4, "helper": 2, "trainer": 1}[role_key]:
            side_a[role_key].append(m)
        else:
            side_b[role_key].append(m)

    # Determine new role
    role = None
    if len(side_a["beginner"]) < 4 or len(side_b["beginner"]) < 4:
        role = Role.beginner
    elif len(side_a["helper"]) < 2 or len(side_b["helper"]) < 2:
        role = Role.helper
    elif len(side_a["trainer"]) < 1 or len(side_b["trainer"]) < 1:
        role = Role.trainer
    else:
        pearl_board = _create_new_board(db)
        role = Role.beginner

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
    """Mark a beginner as paid and trigger promotion."""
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

def check_and_promote(db: Session, board_id: int):
    board = db.query(Board).filter(Board.id == board_id).first()
    if not board:
        return

    members = db.query(BoardMembership).filter(BoardMembership.board_id == board.id).all()
    if not members:
        return

    # Separate by role
    role_map = {"beginner": [], "helper": [], "trainer": [], "mentor": []}
    for m in members:
        role_map[m.role.value.lower()].append(m)

    mentor = role_map["mentor"][0] if role_map["mentor"] else None
    if not mentor:
        print("[DEBUG] No mentor, cannot promote")
        return

    # Split sides dynamically
    def split_side(lst, side_count):
        return lst[:side_count], lst[side_count:]

    side_a_beginners, side_b_beginners = split_side(role_map["beginner"], 4)
    side_a_helpers, side_b_helpers = split_side(role_map["helper"], 2)
    side_a_trainers, side_b_trainers = split_side(role_map["trainer"], 1)

    side_a_paid = side_a_beginners and all(b.is_paid for b in side_a_beginners)
    side_b_paid = side_b_beginners and all(b.is_paid for b in side_b_beginners)

    print(f"[DEBUG] side_a_paid={side_a_paid}, side_b_paid={side_b_paid}")

    # Only promote sides that are fully paid
    def promote_side(beginners, helpers, trainers):
        if not beginners:
            return None
        new_board = _create_new_board(db)
        for b in beginners:
            b.role = Role.helper
            b.board_id = new_board.id
            b.is_paid = False
        for h in helpers:
            h.role = Role.trainer
            h.board_id = new_board.id
            h.is_paid = False
        for t in trainers:
            t.role = Role.mentor
            t.board_id = new_board.id
            t.is_paid = False
        db.flush()
        return new_board

    if side_a_paid:
        promote_side(side_a_beginners, side_a_helpers, side_a_trainers)
    if side_b_paid:
        promote_side(side_b_beginners, side_b_helpers, side_b_trainers)

    # Promote mentor to next board only if both sides are paid
    if side_a_paid and side_b_paid:
        next_board_name = _next_board_type(board.name)
        if next_board_name:
            next_board = db.query(Board).filter(Board.name == next_board_name).first()
            if not next_board:
                next_board = Board(name=_sanitize_name(next_board_name))
                db.add(next_board)
                db.commit()
                db.refresh(next_board)
            print(f"[DEBUG] Moving mentor {mentor.user_id} to {next_board.name}")
            mentor.role = Role.beginner
            mentor.board_id = next_board.id
            db.flush()

    db.commit()
