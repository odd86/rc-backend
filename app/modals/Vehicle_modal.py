import datetime
import random
from enum import Enum

from app.config import config
from app.helpers.generators import NorwegianFunnyCompanyNameGen, FunnyTruckNameGenerator
from app.helpers.modal_helpers import to_dict
import app.repositories.company_repo as company_repo
import app.repositories.vehicle_repo as vehicle_repo
from app.helpers.validation import ensure


from enum import Enum


class VehicleUnits(str, Enum):
    DISTANCE = "distance"
    TIME = "time"


class VehicleType(str, Enum):
    # Gravemaskiner og masseflytting
    EXCAVATOR = "excavator"                 # Gravemaskin
    BACKHOE = "backhoe"                     # Traktorgraver
    BULLDOZER = "bulldozer"                 # Bulldoser
    WHEEL_LOADER = "wheel_loader"           # Hjullaster
    SKID_STEER = "skid_steer"               # Kompaktlaster / minilaster

    # Transport og logistikk
    DUMP_TRUCK = "dump_truck"               # Tippbil
    ARTICULATED_DUMP_TRUCK = "articulated_dump_truck"  # Dumper (ledd)
    SEMI_TRUCK = "semi_truck"               # Semitrailer trekkvogn
    TRACTOR_TRUCK = "tractor_truck"         # Lastebil trekkvogn
    TRAILER = "trailer"                     # Tilhenger / henger

    # Løft og materialhåndtering
    FORKLIFT = "forklift"                   # Gaffeltruck
    TELEHANDLER = "telehandler"             # Teleskoptruck
    CRANE = "crane"                         # Mobilkran
    TOWER_CRANE = "tower_crane"             # Tårnkran
    KNUCKLE_BOOM_CRANE = "knuckle_boom_crane"  # Kranbil / lastebilkran

    # Grunnarbeid og ferdigstillelse
    GRADER = "grader"                       # Veihøvel
    ROLLER = "roller"                       # Veivals
    ASPHALT_PAVER = "asphalt_paver"         # Asfaltutlegger
    COMPACTOR = "compactor"                 # Jordpakker / vibroplate

    # Landbruk
    TRACTOR = "tractor"                     # Traktor
    AGRICULTURAL_IMPLEMENT = "agricultural_implement"  # Landbruksredskap

    # Service og støtte
    SERVICE_TRUCK = "service_truck"         # Servicebil
    FUEL_TRUCK = "fuel_truck"               # Tankbil / drivstoffbil
    WATER_TRUCK = "water_truck"             # Vannbil
    TOW_TRUCK = "tow_truck"                 # Bergingsbil
    MAINTENANCE_VEHICLE = "maintenance_vehicle"  # Vedlikeholdskjøretøy

    # Spesialmaskiner
    DEMOLITION_MACHINE = "demolition_machine"  # Rivningsmaskin
    DRILL_RIG = "drill_rig"                 # Borerigg
    CONVEYOR = "conveyor"                   # Transportbånd
    ROCK_CRUSHER = "rock_crusher"           # Stein- / knuseverk

    # Annet / spesial
    SPECIALTY = "specialty"                 # Spesialkjøretøy


class VehicleTypeUnitsMapping:
    mapping = {
        # Earthmoving & stationary work machines → HOURS
        VehicleType.EXCAVATOR: VehicleUnits.TIME,
        VehicleType.BACKHOE: VehicleUnits.TIME,
        VehicleType.BULLDOZER: VehicleUnits.TIME,
        VehicleType.WHEEL_LOADER: VehicleUnits.TIME,
        VehicleType.SKID_STEER: VehicleUnits.TIME,
        VehicleType.GRADER: VehicleUnits.TIME,
        VehicleType.ROLLER: VehicleUnits.TIME,
        VehicleType.ASPHALT_PAVER: VehicleUnits.TIME,
        VehicleType.COMPACTOR: VehicleUnits.TIME,
        VehicleType.DEMOLITION_MACHINE: VehicleUnits.TIME,
        VehicleType.DRILL_RIG: VehicleUnits.TIME,
        VehicleType.ROCK_CRUSHER: VehicleUnits.TIME,
        VehicleType.CONVEYOR: VehicleUnits.TIME,

        # Cranes → HOURS (this one was already right)
        VehicleType.CRANE: VehicleUnits.TIME,
        VehicleType.TOWER_CRANE: VehicleUnits.TIME,
        VehicleType.KNUCKLE_BOOM_CRANE: VehicleUnits.TIME,

        # Industrial lifting
        VehicleType.FORKLIFT: VehicleUnits.TIME,
        VehicleType.TELEHANDLER: VehicleUnits.TIME,

        # Road vehicles → DISTANCE
        VehicleType.DUMP_TRUCK: VehicleUnits.DISTANCE,
        VehicleType.ARTICULATED_DUMP_TRUCK: VehicleUnits.DISTANCE,
        VehicleType.SEMI_TRUCK: VehicleUnits.DISTANCE,
        VehicleType.TRACTOR_TRUCK: VehicleUnits.DISTANCE,
        VehicleType.SERVICE_TRUCK: VehicleUnits.DISTANCE,
        VehicleType.FUEL_TRUCK: VehicleUnits.DISTANCE,
        VehicleType.WATER_TRUCK: VehicleUnits.DISTANCE,
        VehicleType.TOW_TRUCK: VehicleUnits.DISTANCE,
        VehicleType.MAINTENANCE_VEHICLE: VehicleUnits.DISTANCE,

        # Agriculture
        VehicleType.TRACTOR: VehicleUnits.TIME,
        VehicleType.AGRICULTURAL_IMPLEMENT: VehicleUnits.DISTANCE,

        # Passive / pulled
        VehicleType.TRAILER: VehicleUnits.DISTANCE,

        # Catch-all
        VehicleType.SPECIALTY: VehicleUnits.TIME,
    }



class Vehicle:
    vehicle_id: str
    vehicle_type: VehicleType
    owner_id: str
    company_id: str
    name: str
    created_at: str
    updated_at: str
    deleted: bool
    vehicle_units:VehicleUnits
    total_units: int
    jobs_completed: int
    money_earned: int
    money_spent: int
    last_service_date: str
    last_service_units: int
    last_wheel_change_date: str
    last_wheel_change_units: int
    last_cleaned_date: str
    last_cleaned_units: int
    dirty_percent: int

    async def create_vehicle(self, vehicle_type, owner_id, company_id):
        ensure(vehicle_type in VehicleType.__members__.values(), 400, "Invalid vehicle type.")
        seed = random.randint(0, 100000000000)
        self.vehicle_type = vehicle_type
        self.owner_id = owner_id
        self.company_id = company_id
        self.name = FunnyTruckNameGenerator(seed=seed).generate()
        self.created_at = config.get_datetime_now_as_string()
        self.updated_at = config.get_datetime_now_as_string()
        self.deleted = False
        self.total_units = 0
        self.vehicle_units = VehicleTypeUnitsMapping.mapping[self.vehicle_type]
        self.jobs_completed = 0
        self.money_earned = 0
        self.money_spent = 0
        self.last_service_date = config.get_datetime_now_as_string()
        self.last_service_units = 0
        self.last_wheel_change_date = config.get_datetime_now_as_string()
        self.last_wheel_change_units = 0
        self.last_cleaned_date = config.get_datetime_now_as_string()
        self.last_cleaned_units = 0
        self.dirty_percent = 0
        vehicle = await vehicle_repo.create_vehicle(to_dict(self))
        self.vehicle_id = str(vehicle['vehicle_id'])
        return self

    def load_from_dict(self, vehicle_doc: dict):
        self.vehicle_id = str(vehicle_doc.get('vehicle_id', vehicle_doc.get('_id')))
        self.vehicle_type = vehicle_doc.get('vehicle_type')
        self.owner_id = vehicle_doc.get('owner_id')
        self.company_id = vehicle_doc.get('company_id')
        self.name = vehicle_doc.get('name')
        self.created_at = vehicle_doc.get('created_at')
        self.updated_at = vehicle_doc.get('updated_at')
        self.deleted = vehicle_doc.get('deleted')
        self.total_units = vehicle_doc.get('total_units')
        self.vehicle_units = vehicle_doc.get('vehicle_units')
        self.jobs_completed = vehicle_doc.get('jobs_completed')
        self.money_earned = vehicle_doc.get('money_earned')
        self.money_spent = vehicle_doc.get('money_spent')
        self.last_service_date = vehicle_doc.get('last_service_date')
        self.last_service_units = vehicle_doc.get('last_service_units')
        self.last_wheel_change_date = vehicle_doc.get('last_wheel_change_date')
        self.last_wheel_change_units = vehicle_doc.get('last_wheel_change_units')
        self.last_cleaned_date = vehicle_doc.get('last_cleaned_date')
        self.last_cleaned_units = vehicle_doc.get('last_cleaned_units')
        self.dirty_percent = vehicle_doc.get('dirty_percent')
        return self

    async def get_vehicle_by_id(self, vehicle_id):
        vehicle_doc = await vehicle_repo.find_by_id(vehicle_id)
        if vehicle_doc:
            self.load_from_dict(vehicle_doc)
            return self
        return None

    async def save(self):
        self.updated_at = config.get_datetime_now_as_string()
        await vehicle_repo.update_vehicle(self.vehicle_id, to_dict(self))

    async def update_stats(self, units: int, money_earned: int, dirty_percent: int):
        self.jobs_completed += 1
        self.total_units += units
        self.money_earned += money_earned
        self.dirty_percent = dirty_percent
        await self.save()




