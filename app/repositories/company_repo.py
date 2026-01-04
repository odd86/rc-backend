# app/repositories/company_repo.py
from typing import Optional, Dict, Any

from bson import ObjectId

from app.config import config
from app.helpers.validation import ensure


async def find_by_owner_id(user_id: str) -> Optional[Dict[str, Any]]:
    doc = await config.current_db_schema.companies.find_one(
        {"owner_id": str(user_id)},
        session=config.current_db_session
    )
    ensure(doc is not None, 404, f"Company for User ID {user_id} not found.")
    doc['company_id'] = str(doc['_id'])
    return doc


async def update_company(company_id: str, data: dict):
    await config.current_db_schema.companies.update_one(
        {"_id": ObjectId(company_id)},
        {"$set": data},
        session=config.current_db_session
    )


async def create_company(data: dict) -> Dict[str, Any]:
    doc = await config.current_db_schema.companies.insert_one(data)
    data['company_id'] = str(doc.inserted_id)
    del data['_id']
    return data
