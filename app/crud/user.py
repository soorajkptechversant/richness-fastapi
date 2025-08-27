from app.crud.board import assign_to_board

def create_user(db: Session, user: schemas.UserCreate):
    db_user = models.User(
        email=user.email,
        full_name=user.full_name,
        hashed_password=get_password_hash(user.password)
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    # Assign to Pearl board
    assign_to_board(db, db_user.id)

    return db_user
