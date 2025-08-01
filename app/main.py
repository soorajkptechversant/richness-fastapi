from fastapi import FastAPI
# from app.routes import auth, users, board, profile

# app = FastAPI()

# app.include_router(auth.router, prefix="/auth")
# app.include_router(users.router, prefix="/users")
# app.include_router(profile.router, prefix="/profiles")
# app.include_router(board.router, prefix="/boards")


from pydantic import BaseModel

app = FastAPI()

class MyModel(BaseModel):
    first_name : str
    last_name :str


validating = MyModel(first_name="Marc" , last_name="Antony")

@app.get("/")
def read_root():
    return {"message": "Welcome to FastAPI!"}

@app.get("/validate")
def get_validated_model():
    return validating