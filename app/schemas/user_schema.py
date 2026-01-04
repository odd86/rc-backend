# app/schemas/user_schema.py
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, constr

PasswordStr = constr(min_length=8, max_length=72)
UserNameStr = constr(min_length=3, max_length=20)


# ---------- Requests ----------
class UserRegisterRequest(BaseModel):
    username: UserNameStr
    password: PasswordStr


class UserLoginWithUsernameRequest(BaseModel):
    username: UserNameStr
    password: PasswordStr
    device_info: Optional[str] = None


class AdminChangeUserPasswordRequest(BaseModel):
    user_id: str
    password: PasswordStr

# ---------- Responses ----------
class UserAuthKeyResponse(BaseModel):
    api_key: str


class UserGetUserDataResponse(BaseModel):
    user_id: str
    username: str
    created_at: datetime
    updated_at: datetime
    is_admin: bool = False
    deleted: bool = False


