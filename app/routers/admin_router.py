import time

from fastapi import APIRouter, Depends

from app.helpers.auth import admin_auth
from app.helpers.crypto import hash_password
from app.helpers.database_sdk.transaction import mongo_session
from app.helpers.modal_helpers import to_dict
from app.modals.Endpoint_modal import EndpointFactory
from app.modals.Game_Settings_modal import GameSettings
from app.modals.Jobs_modal import Job
from app.schemas.game_settings_schema import GameSettingsRequestAndResponse
from app.schemas.job_schema import JobsRequestModel
import app.repositories.job_repo  as job_repo
from app.repositories import user_repo
from app.schemas.user_schema import AdminChangeUserPasswordRequest

router = APIRouter(prefix="/admin", tags=["Admin"])
E = EndpointFactory(router.prefix)

ADMIN_CREATE_JOBS = E(path="/create_jobs")
ADMIN_DELETE_JOBS = E(path="/delete_jobs")
ADMIN_DELETE_JOB = E(path="/delete_job")
ADMIN_GET_ALL_PENDING_JOBS = E(path="/get_all_pending_jobs")
ADMIN_GET_ALL_USERS = E(path="/get_all_users")
ADMIN_CHANGE_USER_PASSWORD = E(path="/change_user_password")
ADMIN_SET_GAME_SETTINGS = E(path="/set_game_settings")


@router.post(ADMIN_CREATE_JOBS.path)
@mongo_session(error_message="Failed to create jobs")
async def create_jobs(jobs: JobsRequestModel, user=Depends(admin_auth)):
    """
    Create one or more new jobs.
    """
    created_jobs = []
    # unique batch ID for the job is timestamp now + user id + hash of job details
    unique_job_batch_id = str(int(time.time() * 1000)) + str(hash(f"{jobs.title}{jobs.description}"))
    for _ in range(jobs.job_quantity):
        job = await Job().create_job(
            title=jobs.title,
            description=jobs.description,
            job_units=jobs.job_units,
            unit_amount=jobs.unit_amount,
            reward_amount=jobs.reward_amount,
            batch_id=unique_job_batch_id,
            allowed_vehicle_types=jobs.allowed_vehicle_types
        )
        created_jobs.append(to_dict(job))
    return created_jobs


@router.delete(ADMIN_DELETE_JOBS.path)
@mongo_session(error_message="Failed to delete jobs")
async def delete_jobs(batch_id: str, user=Depends(admin_auth)):
    """
    Delete jobs by batch_id
    """
    deleted_count = await job_repo.delete_jobs_by_batch_id(batch_id=batch_id)
    return {"deleted_count": deleted_count}

@router.delete(ADMIN_DELETE_JOB.path)
@mongo_session(error_message="Failed to delete job")
async def delete_job(job_id: str, user=Depends(admin_auth)):
    """
    Delete a job by job_id
    """
    await job_repo.delete_job_by_id(job_id=job_id)
    return {"message": "Job deleted successfully."}


@router.get(ADMIN_GET_ALL_PENDING_JOBS.path)
@mongo_session(error_message="Failed to get jobs")
async def get_all_pending_jobs(user=Depends(admin_auth)):
    """
    Get all jobs
    """
    jobs = await job_repo.get_all_pending_jobs()
    return jobs


@router.get(ADMIN_GET_ALL_USERS.path)
@mongo_session(error_message="Failed to get users")
async def get_all_users(user=Depends(admin_auth)):
    """
    Get all users
    """
    users = await user_repo.get_all_users()
    return users


@router.post(ADMIN_CHANGE_USER_PASSWORD.path)
@mongo_session(error_message="Failed to change user password")
async def change_user_password(payload: AdminChangeUserPasswordRequest, user=Depends(admin_auth)):
    """
    Change a user's password
    """
    pwd_hash = hash_password(payload.password)
    await user_repo.change_user_password(user_id=payload.user_id, new_password_hash=pwd_hash)
    return {"message": "Password changed successfully."}


@router.post(ADMIN_SET_GAME_SETTINGS.path)
@mongo_session(error_message="Failed to set game settings")
async def set_game_settings(settings: GameSettingsRequestAndResponse, user=Depends(admin_auth)):
    """
    Set game settings
    """
    game_settings = await GameSettings().load()
    game_settings.base_tax = settings.base_tax
    game_settings.max_dirty_units = settings.max_dirty_units
    game_settings.fuel_tank_capacity = settings.fuel_tank_capacity
    game_settings.fuel_consumption_rate = settings.fuel_consumption_rate
    game_settings.company_name_change_cost = settings.company_name_change_cost
    game_settings.vehicle_name_change_cost = settings.vehicle_name_change_cost
    await game_settings.save()
    return to_dict(game_settings)