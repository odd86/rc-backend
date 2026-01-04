
from datetime import datetime
from enum import Enum
from typing import Optional, List

from pydantic import BaseModel, constr

from app.modals.Vehicle_modal import VehicleType



# ---------- Requests ----------
class GameSettingsRequestAndResponse(BaseModel):
    base_tax: float
    max_dirty_units: int
    fuel_tank_capacity: int
    fuel_consumption_rate: int
    company_name_change_cost: int
    vehicle_name_change_cost: int


