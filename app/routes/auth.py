# from fastapi import APIRouter, HTTPException, Depends
# from app.schemas.user import UserCreate, UserLogin, Token
# from app.models.user import create_user, get_user_by_email
# from passlib.context import CryptContext
# from app.utils.jwt import create_access_token
# from sqlalchemy.orm import Session
# from app.sql_database import get_db
# from app.crud.board import assign_to_board


# router = APIRouter()
# pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# def hash_password(password: str):
#     return pwd_context.hash(password)

# def verify_password(plain_password, hashed_password):
#     return pwd_context.verify(plain_password, hashed_password)



# @router.post("/register", response_model=dict)
# async def register_user(user: UserCreate, db: Session = Depends(get_db)):
#     # Check existing user in Mongo
#     existing = await get_user_by_email(user.email)
#     if existing:
#         raise HTTPException(status_code=400, detail="Email already registered")

#     # Save user in Mongo
#     user_dict = user.dict()
#     user_dict["password"] = hash_password(user_dict.pop("password"))
#     saved_user = await create_user(user_dict)

#     mongo_user_id = str(saved_user["_id"])  # Use this directly in SQL board assignment

#     # Assign Mongo user directly to Pearl board as beginner
#     assign_to_board(db, mongo_user_id)

#     return {"message": "User registered successfully"}


# @router.post("/login", response_model=Token)
# async def login(user: UserLogin):
#     db_user = await get_user_by_email(user.email)
#     if not db_user or not verify_password(user.password, db_user["password"]):

#         raise HTTPException(status_code=401, detail="Invalid credentials")
#     access_token = create_access_token(data={"sub": db_user["email"]})
#     return {"access_token": access_token, "token_type": "bearer"}



from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session
from typing import List
from passlib.context import CryptContext
from datetime import datetime
import os
from app.schemas.user import UserCreate, UserLogin, Token
from app.models.user import create_user, get_user_by_email
from app.sql_database import get_db
from app.crud.board import (
    assign_to_board, mark_as_paid, check_and_promote, BoardMembership, Role, Board, BoardType, _next_board_type
)
from app.utils.jwt import create_access_token
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from datetime import datetime
from typing import Dict, Any
from dotenv import load_dotenv
from app.utils.dependencies import get_current_user  
from datetime import datetime, timedelta

load_dotenv()  # this reads your .env file

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")

router = APIRouter()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = HTTPBearer()

# -------------------
# Password utilities
# -------------------
def hash_password(password: str):
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)




def create_access_token(data: dict, expires_delta: timedelta = timedelta(hours=1)):
    """
    Create a JWT access token.
    data: dict containing user details (sub, role, etc.)
    expires_delta: token validity period
    """
    to_encode = data.copy()
    expire = datetime.utcnow() + expires_delta
    to_encode.update({"exp": expire})

    # Ensure role is always present
    if "role" not in to_encode or not to_encode["role"]:
        to_encode["role"] = "beginner"

    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt



# -------------------
# Dependency wrapper for login required
# -------------------
def require_login(current_user: dict = Depends(get_current_user)):
    return current_user


# -------------------
# Register User (no login required)
# -------------------
@router.post("/register", response_model=dict)
async def register_user(user: UserCreate, db: Session = Depends(get_db)):
    existing = await get_user_by_email(user.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user_dict = user.dict()
    user_dict["password"] = hash_password(user_dict.pop("password"))
    saved_user = await create_user(user_dict)

    mongo_user_id = str(saved_user["_id"])

    try:
        assign_to_board(db, mongo_user_id)
    except HTTPException as e:
        raise e

    return {"message": "User registered successfully", "user_id": mongo_user_id}


# -------------------
# Login User (no login required)
# -------------------




@router.post("/login", response_model=Token)
async def login(user: UserLogin):
    db_user = await get_user_by_email(user.email)
    print("DEBUG USER:", db_user)   # 👈 see what comes back

    if not db_user or not verify_password(user.password, db_user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    access_token = create_access_token(
        data={
            "sub": db_user["email"],
            "role": db_user.get("role")   # 👈 might be None if not projected
        }
    )
    return {"access_token": access_token, "token_type": "bearer"}


# -------------------
# Mark Beginner as Paid (Mentor only)
# -------------------
@router.post("/board/mark-paid/{membership_id}", response_model=dict)
def mark_beginner_paid(
    membership_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_login)  # <-- login required
):
    if current_user["role"] != "mentor":
        raise HTTPException(status_code=403, detail="Only mentors can mark beginners as paid")

    membership = mark_as_paid(db, membership_id)
    return {"message": f"Beginner {membership.user_id} marked as paid"}


# -------------------
# View Board Members
# -------------------
@router.get("/board/{board_name}", response_model=List[dict])
def view_board(
    board_name: str, 
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_login)  # <-- login required
):
    try:
        board_type = BoardType[board_name.lower()]
    except KeyError:
        raise HTTPException(status_code=400, detail="Invalid board name")
    
    board = db.query(Board).filter(Board.name == board_type).first()
    if not board:
        raise HTTPException(status_code=404, detail=f"{board_name} board not found")

    memberships = db.query(BoardMembership).filter(BoardMembership.board_id == board.id).all()
    
    result = []
    for m in memberships:
        result.append({
            "id": m.id,
            "user_id": m.user_id,
            "role": m.role.value,
            "is_paid": m.is_paid
        })
    return result


