# app/user_schema.py
from datetime import datetime, timezone

from bson import ObjectId
from fastapi import HTTPException, Security, status
from fastapi.security.api_key import APIKeyHeader

from app.config import config
from app.modals.User_modal import User

API_KEY_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)


async def _get_organization(organization_id: str) -> dict:
    organization = await config.db_read('organizations').find_one({"_id": ObjectId(organization_id)})
    if not organization:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )
    organization['organization_id'] = str(organization['_id'])
    del organization['_id']
    return organization


async def user_auth(api_key: str = Security(api_key_header)) -> User:
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing API Key",
            headers={"WWW-Authenticate": "API key"},
        )
    user_doc = await config.db_read('users').find_one({"api_keys.key": api_key})
    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API Key",
            headers={"WWW-Authenticate": "API key"},
        )

    # Update last_used_at for this key
    await config.db_write('users').update_one(
        {"_id": user_doc["_id"], "api_keys.key": api_key},
        {"$set": {"api_keys.$.last_used_at": datetime.now(timezone.utc)}}
    )

    return User(user_doc)



async def admin_auth(api_key: str = Security(api_key_header)) -> User:
    user = await user_auth(api_key)
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
            headers={"WWW-Authenticate": "API key"},
        )
    return user

