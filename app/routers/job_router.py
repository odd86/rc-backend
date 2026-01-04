import time
from enum import unique

from fastapi import APIRouter, Depends

from app.config import config
from app.helpers.auth import user_auth
from app.helpers.database_sdk.transaction import mongo_session
from app.helpers.modal_helpers import to_dict
from app.helpers.validation import ensure
from app.modals.Company_modal import Company
from app.modals.Game_Settings_modal import GameSettings
from app.modals.Jobs_modal import Job
from app.modals.Endpoint_modal import EndpointFactory
from app.modals.Vehicle_modal import Vehicle
from app.repositories import job_repo
from app.schemas.job_schema import JobsRequestModel, JobsTakeRequestModel

router = APIRouter(prefix="/jobs", tags=["Jobs"])
E = EndpointFactory(router.prefix)

JOBS_GET_ALL_PENDING = E(path="/get_all_pending_jobs")
JOBS_GET_MY_ACTIVE_JOBS = E(path="/get_my_active_jobs")
JOBS_TAKE = E(path="/take_job")
JOBS_COMPLETE = E(path="/complete_job")


@router.post(JOBS_TAKE.path)
@mongo_session(error_message="Failed to take job")
async def take_job(data: JobsTakeRequestModel, user=Depends(user_auth)):
    """
    Take a job by batch_id
    """
    vehicle = await Vehicle().get_vehicle_by_id(data.vehicle_id)

    ensure(vehicle.owner_id == user.user_id, 403, "You do not own this vehicle.")

    already_have_job = await job_repo.get_vehicle_active_jobs(vehicle_id=vehicle.vehicle_id)
    ensure(already_have_job is None, 403, "This vehicle is already assigned to an active job.")

    this_job = await job_repo.find_by_batch_id(batch_id=data.batch_id)
    ensure(this_job['job_status'] == 'pending', 400, "This job is not available to be taken.")
    ensure(this_job['deleted'] == False, 400, "This job is not available to be taken.")
    ensure(vehicle.vehicle_type in this_job['allowed_vehicle_types'], 400, "This vehicle type is not allowed for this job.")

    job = await job_repo.take_job(job_batch_id=data.batch_id, vehicle=vehicle,user_id=user.user_id)

    # create game scenario for the job here (omitted for brevity)

    return job


@router.post(JOBS_COMPLETE.path)
@mongo_session(error_message="Failed to complete job")
async def complete_job(vehicle_id: str, user=Depends(user_auth)):
    """
    Complete a job by vehicle_id
    """
    vehicle = await Vehicle().get_vehicle_by_id(vehicle_id=vehicle_id)
    ensure(vehicle.owner_id == user.user_id, 403, "You do not own this vehicle.")

    job_doc = await job_repo.complete_job(vehicle_id=vehicle_id, user_id=user.user_id)
    job = Job().load_from_dict(job_doc)

    game_settings = await GameSettings().load()
    print(vehicle.total_units)
    print(job.unit_amount)
    current_units = vehicle.total_units + job.unit_amount
    dirty_units = max(0, current_units - vehicle.last_cleaned_units)
    dirty_percent = min(100, (dirty_units / int(game_settings.max_dirty_units)) * 100)

    if dirty_percent >= 75:
        reputation = -3
    elif dirty_percent >= 50:
        reputation = -2
    elif dirty_percent >= 25:
        reputation = -1
    else:
        reputation = 2

    await vehicle.update_stats(units=job.unit_amount, money_earned=job.reward_amount, dirty_percent=dirty_percent)

    company = await Company().get_user_company(user.user_id)

    new_reputation = reputation + company.reputation

    xp = job.unit_amount * new_reputation
    tax = job.reward_amount * game_settings.base_tax

    print(f"xp: {xp}, reputation: {reputation}, tax: {tax}")
    print(f"company reputation: {company.reputation} -> {new_reputation}")
    print(f"job reward: {job.reward_amount} -> after tax: {job.reward_amount - tax}")
    reward_after_tax = int(job.reward_amount - tax)

    await company.update_stats(unit_type=job.job_units, units=job.unit_amount, reward=reward_after_tax, xp=xp, reputation=reputation)

    return job


@router.get(JOBS_GET_ALL_PENDING.path)
@mongo_session(error_message="Failed to get jobs")
async def get_all_pending_jobs(user=Depends(user_auth)):
    """
    Get all pending jobs
    """
    jobs = await job_repo.get_all_pending_jobs()
    return jobs


@router.get(JOBS_GET_MY_ACTIVE_JOBS.path)
@mongo_session(error_message="Failed to get my active jobs")
async def get_my_active_jobs(user=Depends(user_auth)):
    """
    Get my active jobs
    """
    jobs = await job_repo.get_user_active_jobs(user_id=user.user_id)
    return jobs