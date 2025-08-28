from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Dev default (SQLite). Replace with a real RDBMS when ready.


# SQLALCHEMY_DATABASE_URL = "mysql+pymysql://sooraj:admin@localhost:3306/boards"
# SQLALCHEMY_DATABASE_URL ="mysql+pymysql://sooraj:admin@mysql-db:3306/boards"
SQLALCHEMY_DATABASE_URL ="mysql+pymysql://sooraj:admin@mysql-db:3306/boards?charset=utf8mb4"


engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    pool_pre_ping=True
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
