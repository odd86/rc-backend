
from datetime import datetime
from enum import Enum
from typing import Optional, List

from pydantic import BaseModel, constr

from app.modals.Vehicle_modal import VehicleType

title_string = constr(min_length=3, max_length=24)
description_string = constr(min_length=0, max_length=48)



class JobUnits(str, Enum):
    DISTANCE = "distance"
    TIME = "time"


class JobStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


# ---------- Requests ----------
class JobsRequestModel(BaseModel):
    title: title_string
    description: description_string
    job_units: JobUnits
    unit_amount: int
    reward_amount: int
    allowed_vehicle_types: List[VehicleType]
    job_quantity: Optional[int] = 1


class JobsTakeRequestModel(BaseModel):
    batch_id: str
    vehicle_id: str

# ---------- Responses ----------

class UserGetUserDataResponse(BaseModel):
    user_id: str
    username: str
    created_at: datetime
    updated_at: datetime
    is_admin: bool = False
    deleted: bool = False

