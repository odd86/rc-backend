from fastapi import APIRouter, Depends, Request, Response

from app.helpers.auth import user_auth
from app.helpers.crypto import hash_password, new_api_key, verify_password
from app.helpers.database_sdk.transaction import mongo_session
from app.helpers.validation import ensure
from app.modals.Company_modal import Company
from app.modals.Endpoint_modal import EndpointFactory
from app.repositories import user_repo
from app.schemas.user_schema import UserRegisterRequest, UserAuthKeyResponse, UserLoginWithUsernameRequest, UserGetUserDataResponse

router = APIRouter(prefix="/user", tags=["User"])
E = EndpointFactory(router.prefix)

USER_CREATE = E(path="/create")
USER_LOGIN_WITH_USERNAME = E(path="/login")
USER_LOGOUT = E(path="/logout")
USER_GET_ME = E(path="/get_me")
USER_GET_ALL = E(path="/get_all")


def clear_user_cache(user_id: str, organization_id: str = None):
    USER_GET_ME.clear_cache([user_id])
    USER_GET_ALL.clear_cache()


# ---------- Create ----------
@router.post(USER_CREATE.path)
@mongo_session(error_message="Failed to create user")
async def user_create(payload: UserRegisterRequest):
    ensure(await user_repo.check_if_username_exists(payload.username) is False, 400, "Username already exists.")
    pwd_hash = hash_password(payload.password)
    user_doc = await user_repo.create_user(
        username=payload.username,
        password_hash=pwd_hash,
    )
    api_key = new_api_key()
    await user_repo.add_api_key(user_doc["user_id"], api_key, name="primary")

    del user_doc["password_hash"]
    del user_doc["api_keys"]

    company = await Company().create_company(user_doc["user_id"])
    await company.save()

    clear_user_cache(str(user_doc["user_id"]))
    return UserAuthKeyResponse(api_key=api_key)


# ---------- Login with username ----------
@router.post(USER_LOGIN_WITH_USERNAME.path, response_model=UserAuthKeyResponse)
@mongo_session(error_message="Failed to login")
async def user_login_with_username(payload: UserLoginWithUsernameRequest):
    user_doc = await user_repo.find_by_username(payload.username)
    ensure(verify_password(payload.password, user_doc.get("password_hash", "")), 401, "Invalid credentials")
    api_key = new_api_key()
    await user_repo.add_api_key(user_doc["user_id"], api_key, name=payload.device_info)

    clear_user_cache(str(user_doc["user_id"]), user_doc.get("organization", None))
    return UserAuthKeyResponse(api_key=api_key)


# ---------- Logout ----------
@router.post(USER_LOGOUT.path)
@mongo_session(error_message="Failed to logout")
async def user_logout(user=Depends(user_auth)):
    removed = await user_repo.remove_api_key(user.user_id, user.api_key)
    ensure(removed, 500, "Failed to remove API key")

    clear_user_cache(user.user_id, user.organization if user.organization else None)


# ---------- Get my data ---------
@router.get(USER_GET_ME.path, response_model=UserGetUserDataResponse)
@mongo_session(error_message="Failed to get user")
async def user_get_me(request: Request, response: Response, user=Depends(user_auth)):
    return user.safe_dict()

# ---------- Get all user data ---------
# @router.get(USER_GET_ALL.path)
# @cache()
# @mongo_session(error_message="Failed to get user")
# async def user_get_all(request: Request, response: Response, user=Depends(user_auth)):
#     # return a list of all users but only with user_id and username
#     users = await user_repo.get_all_users()
#     return [{"user_id": str(u["_id"]), "username": u["username"]} for u in users]
