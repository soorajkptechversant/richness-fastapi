from app.database import db
from app.schemas.user import UserInDB
from bson.objectid import ObjectId
from sqlalchemy.orm import relationship


user_collection = db.get_collection("users")

# async def get_user_by_email(email: str):
#     return await user_collection.find_one({"email": email})


async def get_user_by_email(email: str):
    return await db.users.find_one({"email": email})

async def create_user(user_data: dict):
    user_data["created_at"] = user_data.get("created_at")
    new_user = await user_collection.insert_one(user_data)
    created_user = await user_collection.find_one({"_id": new_user.inserted_id})
    return created_user