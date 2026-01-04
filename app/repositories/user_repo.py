# app/repositories/user_repo.py
from datetime import timedelta
from typing import Optional, Dict, Any, Union
from uuid import uuid4

from bson import ObjectId

from app.config import config
from app.helpers.crypto import utcnow
from app.helpers.validation import ensure


async def check_if_username_exists(username: str) -> bool:
    doc = await config.current_db_schema.users.find_one({"username": username, "deleted": {"$ne": True}})
    if doc:
        return True
    return False


async def find_by_username(username: str) -> dict:
    doc = await config.current_db_schema.users.find_one({"username": username, "deleted": {"$ne": True}})
    ensure(doc is not None, 404, f"User with username {username} not found.")
    doc['user_id'] = str(doc['_id'])
    return doc


async def find_by_id(user_id: str) -> Optional[Dict[str, Any]]:
    user_doc = await config.current_db_schema.users.find_one(
        {"_id": ObjectId(user_id)},
        session=config.current_db_session
    )
    ensure(user_doc is not None, 404, f"User with ID {user_id} not found.")
    user_doc['user_id'] = str(user_doc['_id'])
    return user_doc


async def get_all_users() -> list[Dict[str, Any]]:
    cursor = config.current_db_schema.users.find({"deleted": {"$ne": True}}, {'password_hash': 0, 'api_keys': 0})
    users = []
    async for doc in cursor:
        doc['user_id'] = str(doc['_id'])
        del doc['_id']
        users.append(doc)
    return users


async def find_by_reset_token(token: str) -> Optional[Dict[str, Any]]:
    now = utcnow()
    doc = config.current_db_schema.users.find_one({
        "password_reset.token": token,
        "password_reset.expires_at": {"$gt": now},
        "deleted": {"$ne": True},
    })
    ensure(doc is not None, 404, "Reset token not found or expired.")
    return doc


async def create_user(username: str, password_hash: str) -> Dict[str, Any]:
    doc = {
        "username": username,
        "password_hash": password_hash,
        "api_keys": [],
        "is_admin": False,
        "created_at": utcnow(),
        "updated_at": utcnow(),
        "deleted": False,
    }
    data = await config.current_db_schema.users.insert_one(doc)
    doc['user_id'] = str(data.inserted_id)
    del doc['_id']
    return doc


async def change_user_password(user_id: str, new_password_hash: str):
    await config.current_db_schema.users.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": {"password_hash": new_password_hash, "updated_at": utcnow(), 'api_keys': []}}
    )


async def add_api_key(user_id: str, api_key: str, *, name: str = "login"):
    entry = {
        "key": api_key,
        "name": name,
        "created_at": utcnow(),
        "last_used_at": None,
    }
    await config.current_db_schema.users.update_one(
        {"_id": ObjectId(user_id), "deleted": {"$ne": True}},
        {"$push": {"api_keys": entry}, "$set": {"updated_at": utcnow()}}
    )


async def remove_api_key(user_id: str, api_key: str):
    await config.current_db_schema.users.update_one(
        {"_id": ObjectId(user_id)},
        {"$pull": {"api_keys": {"key": api_key}}, "$set": {"updated_at": utcnow()}}
    )


async def set_password(user_id: str, new_password_hash: str):
    await config.current_db_schema.users.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": {"password_hash": new_password_hash, "updated_at": utcnow()}}
    )


async def set_reset_token(user_id: str, token: str, minutes_valid: int = 30):
    await config.current_db_schema.users.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": {
            "password_reset": {
                "token": token,
                "created_at": utcnow(),
                "expires_at": utcnow() + timedelta(minutes=minutes_valid),
            },
            "updated_at": utcnow(),
        }}
    )


async def clear_reset_token(user_id: str):
    await config.current_db_schema.users.update_one(
        {"_id": ObjectId(user_id)},
        {"$unset": {"password_reset": ""}, "$set": {"updated_at": utcnow()}}
    )
