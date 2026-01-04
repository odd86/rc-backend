# app/models/common.py
from datetime import datetime, timezone
from enum import Enum
from pydantic import BaseModel, Field

def utcnow() -> datetime:
    return datetime.now(timezone.utc)

class Cadence(str, Enum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    ONCE = "once"

class MetricType(str, Enum):
    DISTANCE = "distance"
    TIME = "time"
    UNITS = "units"
    JOBS_COMPLETED = "jobs_completed"

class EventType(str, Enum):
    DISTANCE_LOGGED = "distance_logged"
    TIME_LOGGED = "time_logged"
    UNITS_LOGGED = "units_logged"
    JOB_COMPLETED = "job_completed"

class MongoModel(BaseModel):
    id: str = Field(default_factory=lambda: "")
