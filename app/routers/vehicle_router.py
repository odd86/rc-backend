from fastapi import APIRouter, Depends

from app.helpers.auth import user_auth
from app.helpers.database_sdk.transaction import mongo_session
from app.helpers.modal_helpers import to_dict
from app.modals.Company_modal import Company
from app.modals.Vehicle_modal import Vehicle, VehicleType
from app.modals.Endpoint_modal import EndpointFactory
import app.repositories.vehicle_repo as vehicle_repo

router = APIRouter(prefix="/vehicles", tags=["Vehicles"])
E = EndpointFactory(router.prefix)

VEHICLE_CREATE = E(path="/create_vehicle")
VEHICLE_GET_USER_VEHICLES = E(path="/get_user_vehicles")


# ---------- Set Organization Owner ----------
# @router.post(ADMIN_SET_ORGANIZATION_OWNER.path)
# @mongo_session(error_message="Failed to set owner")
# async def user_create(account_id: str, organizations_id: str, secret: str):
#     ensure(secret == config.admin_secret, 403, "Invalid admin secret.")
#     user = await User.get_user_from_id(account_id)
#
#     await organization_repo.claim_organization(str(user.user_id), organizations_id)
#     await organization_repo.add_organization_member(organizations_id, str(user.user_id))
#     await user_repo.add_organization_to_user(str(user.user_id), ObjectId(organizations_id))
#
#     clear_user_cache(str(user.user_id), organizations_id)
#     clear_organization_cache(organizations_id, str(user.user_id))
#
#     return {"status": "success"}

@router.post(VEHICLE_CREATE.path)
@mongo_session(error_message="Failed to create vehicle")
async def create_vehicle(vehicle_type: VehicleType, user=Depends(user_auth)):
    """
    Create a new vehicle for the user's company.
    """
    company = await Company().get_user_company(user.user_id)
    vehicle = await Vehicle().create_vehicle(
        vehicle_type=vehicle_type,
        owner_id=user.user_id,
        company_id=company.company_id
    )
    return to_dict(vehicle)


@router.get(VEHICLE_GET_USER_VEHICLES.path)
@mongo_session(error_message="Failed to get company by owner")
async def get_company_by_owner(user=Depends(user_auth)):
    """
    Get company details by owner ID.
    """
    vehicles = await vehicle_repo.get_user_vehicles(user.user_id)
    return vehicles
