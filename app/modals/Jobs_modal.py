from enum import Enum
from typing import List

from app.config import config
from app.helpers.modal_helpers import to_dict
from app.helpers.validation import ensure
from app.modals.Vehicle_modal import VehicleType
from app.repositories import job_repo
from app.schemas.job_schema import JobStatus, JobUnits


class Job:
    job_id: str
    batch_id: str
    job_status: JobStatus
    title: str
    description: str
    job_units: JobUnits
    unit_amount: int
    reward_amount: int
    allowed_vehicle_types: List[VehicleType]
    created_at: str
    updated_at: str
    deleted: bool
    completed_at: str
    vehicle_id: None
    company_id: None
    user_id: None

    async def create_job(
            self,
            title: str,
            description: str,
            job_units: JobUnits,
            unit_amount: int,
            reward_amount: int,
            batch_id: str,
            allowed_vehicle_types: List[VehicleType]
    ):
        ensure(unit_amount > 0, 400, "Unit amount must be greater than 0.")
        ensure(reward_amount >= 0, 400, "Reward amount must be non-negative.")
        ensure(len(allowed_vehicle_types) > 0, 400, "At least one allowed vehicle type must be specified.")
        ensure(job_units in JobUnits.__members__.values(), 400, "Invalid job units.")
        ensure(allowed_vehicle_types and all(vt in VehicleType.__members__.values() for vt in allowed_vehicle_types), 400, "Invalid vehicle types in allowed vehicle types.")
        self.title = title
        self.description = description
        self.job_units = job_units
        self.batch_id = batch_id
        self.unit_amount = unit_amount
        self.reward_amount = reward_amount
        self.allowed_vehicle_types = allowed_vehicle_types
        self.job_status = JobStatus.PENDING
        self.created_at = config.get_datetime_now_as_string()
        self.updated_at = config.get_datetime_now_as_string()
        self.deleted = False
        job = await job_repo.create_job(to_dict(self))
        self.job_id = str(job['job_id'])
        return self

    def load_from_dict(self, job_doc: dict):
        self.job_id = str(job_doc.get('job_id', job_doc.get('_id')))
        self.batch_id = job_doc.get('batch_id')
        self.job_status = job_doc.get('job_status')
        self.title = job_doc.get('title')
        self.description = job_doc.get('description')
        self.job_units = job_doc.get('job_units')
        self.unit_amount = job_doc.get('unit_amount')
        self.reward_amount = job_doc.get('reward_amount')
        self.allowed_vehicle_types = job_doc.get('allowed_vehicle_types')
        self.created_at = job_doc.get('created_at')
        self.updated_at = job_doc.get('updated_at')
        self.deleted = job_doc.get('deleted')
        self.completed_at = job_doc.get('completed_at')
        self.vehicle_id = job_doc.get('vehicle_id')
        self.company_id = job_doc.get('company_id')
        self.user_id = job_doc.get('user_id')
        return self