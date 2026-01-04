from bson import ObjectId
from fastapi import APIRouter, Depends

from app.config import config
from app.helpers.auth import user_auth
from app.helpers.database_sdk.transaction import mongo_session
from app.helpers.modal_helpers import to_dict
from app.helpers.validation import ensure
from app.modals.Company_modal import Company
from app.modals.Endpoint_modal import EndpointFactory
from app.modals.Game_Settings_modal import GameSettings
from app.modals.User_modal import User
from app.repositories import user_repo
from app.routers.user_router import clear_user_cache

router = APIRouter(prefix="/company", tags=["Company"])
E = EndpointFactory(router.prefix)

COMPANY_GET_BY_OWNER = E(path="/get_my_company")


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

@router.get(COMPANY_GET_BY_OWNER.path)
@mongo_session(error_message="Failed to get company by owner")
async def get_company_by_owner(user=Depends(user_auth)):
    """
    Get company details by owner ID.
    """
    game_settings = await GameSettings().load()
    print(game_settings)
    company = await Company().get_user_company(user.user_id)
    return to_dict(company)