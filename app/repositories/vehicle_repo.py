# app/repositories/user_repo.py
from datetime import timedelta
from typing import Optional, Dict, Any, Union
from uuid import uuid4

from bson import ObjectId

from app.config import config
from app.helpers.crypto import utcnow
from app.helpers.validation import ensure


async def get_user_vehicles(owner_id: str) -> list:
    cursor = config.current_db_schema.vehicles.find({"owner_id": owner_id})
    vehicles = []
    async for doc in cursor:
        doc['vehicle_id'] = str(doc['_id'])
        del doc['_id']
        vehicles.append(doc)
    return vehicles



async def find_by_id(vehicle_id: str) -> Optional[Dict[str, Any]]:
    doc = await config.current_db_schema.vehicles.find_one(
        {"_id":ObjectId(vehicle_id)},
        session=config.current_db_session
    )
    ensure(doc is not None, 404, f"Vehicle with ID {vehicle_id} not found.")
    doc['vehicle_id'] = str(doc['_id'])
    return doc


async def update_vehicle(vehicle_id: str, data: dict):
    await config.current_db_schema.vehicles.update_one(
        {"_id": ObjectId(vehicle_id)},
        {"$set": data},
        session=config.current_db_session
    )



async def create_vehicle(data: dict) -> Dict[str, Any]:
    doc = await config.current_db_schema.vehicles.insert_one(data)
    data['vehicle_id'] = str(doc.inserted_id)
    del data['_id']
    return data
