# app/repositories/job_repo.py
from typing import Optional, Dict, Any

from bson import ObjectId

from app.config import config
from app.helpers.validation import ensure
from app.schemas.job_schema import JobStatus


async def find_by_batch_id(batch_id: str) -> Optional[Dict[str, Any]]:
    doc = await config.current_db_schema.jobs.find_one(
        {"batch_id": batch_id, 'job_status': 'pending', 'deleted': False},
        session=config.current_db_session
    )
    ensure(doc is not None, 404, f"Job with batch ID {batch_id} not found.")
    doc['job_id'] = str(doc['_id'])
    return doc


async def get_all_pending_jobs() -> list[Dict[str, Any]]:
    cursor = config.current_db_schema.jobs.find(
        {"job_status": JobStatus.PENDING, 'deleted': False},
        session=config.current_db_session
    )
    jobs = []
    async for doc in cursor:
        doc['job_id'] = str(doc['_id'])
        del doc['_id']
        jobs.append(doc)
    return jobs

async def get_vehicle_active_jobs(vehicle_id: str) -> Optional[Dict[str, Any], None]:
    doc = await config.current_db_schema.jobs.find_one(
        {"vehicle_id": vehicle_id, 'job_status': JobStatus.IN_PROGRESS, 'deleted': False},
        session=config.current_db_session
    )
    if doc:
        doc['job_id'] = str(doc['_id'])
        return doc
    return None

async def get_user_active_jobs(user_id: str) -> list[Dict[str, Any]]:
    cursor = config.current_db_schema.jobs.find(
        {"user_id": user_id, 'job_status': JobStatus.IN_PROGRESS, 'deleted': False},
        session=config.current_db_session
    )
    jobs = []
    async for doc in cursor:
        doc['job_id'] = str(doc['_id'])
        del doc['_id']
        jobs.append(doc)
    return jobs

async def find_by_id(job_id: str) -> Optional[Dict[str, Any]]:
    doc = await config.current_db_schema.jobs.find_one(
        {"_id": ObjectId(job_id)},
        session=config.current_db_session
    )
    ensure(doc is not None, 404, f"Job with ID {job_id} not found.")
    doc['job_id'] = str(doc['_id'])
    return doc


async def create_job(data: dict) -> Dict[str, Any]:
    doc = await config.current_db_schema.jobs.insert_one(data)
    data['job_id'] = str(doc.inserted_id)
    del data['_id']
    return data


async def take_job(job_batch_id, vehicle, user_id) -> Optional[Dict[str, Any]]:
    doc = await config.current_db_schema.jobs.find_one_and_update(
        {
            "batch_id": job_batch_id,
            "job_status": JobStatus.PENDING,
            "deleted": False,
            "allowed_vehicle_types": {"$in": [vehicle.vehicle_type]},
        },
        {
            "$set": {
                "job_status": JobStatus.IN_PROGRESS,
                "vehicle_id": vehicle.vehicle_id,
                "company_id": vehicle.company_id,
                "user_id": user_id,
                "updated_at": config.get_datetime_now_as_string(),
            }
        },
        session=config.current_db_session,
        return_document=True,
    )

    ensure(doc is not None,404,f"Job with batch ID {job_batch_id} not found, already taken, or vehicle not allowed.",)
    doc["job_id"] = str(doc["_id"])
    del doc["_id"]
    return doc



async def complete_job(vehicle_id, user_id) -> Dict[str, Any]:
    doc = await config.current_db_schema.jobs.find_one_and_update(
        {
            "vehicle_id": vehicle_id,
            "user_id": user_id,
            'job_status': JobStatus.IN_PROGRESS,
            'deleted': False
        },
        {
            "$set": {
                "job_status": JobStatus.COMPLETED,
                "completed_at": config.get_datetime_now_as_string(),
                "updated_at": config.get_datetime_now_as_string()
            }
        },
        session=config.current_db_session,
        return_document=True
    )
    ensure(doc is not None, 404, f"No active job found for vehicle ID {vehicle_id} and user ID {user_id}.")
    doc['job_id'] = str(doc['_id'])
    del doc['_id']
    return doc


async def delete_jobs_by_batch_id(batch_id: str) -> int:
    result = await config.current_db_schema.jobs.update_many(
        {"batch_id": batch_id, "deleted": False},
        {
            "$set": {
                "deleted": True,
                "updated_at": config.get_datetime_now_as_string()
            }
        },
        session=config.current_db_session
    )
    return result.modified_count


async def delete_job_by_id(job_id: str) -> None:
    result = await config.current_db_schema.jobs.update_one(
        {"_id": ObjectId(job_id), "deleted": False},
        {
            "$set": {
                "deleted": True,
                "updated_at": config.get_datetime_now_as_string()
            }
        },
        session=config.current_db_session
    )
    ensure(result.modified_count > 0, 404, f"Job with ID {job_id} not found.")