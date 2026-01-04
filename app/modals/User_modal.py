from uuid import uuid4

from bson import ObjectId

from app.repositories import user_repo


class User:
    user_id: str
    username: str
    is_admin: bool
    last_login: str
    created_at: str
    updated_at: str
    deleted: bool
    email: str

    def __init__(self, user_doc=None):
        if user_doc:
            self.user_id = str(user_doc.get('_id', user_doc.get('user_id')))
            self.username = user_doc.get('username', '')
            self.is_admin = user_doc.get('is_admin', False)
            self.last_login = user_doc.get('last_login')
            self.created_at = user_doc.get('created_at')
            self.updated_at = user_doc.get('updated_at')
            self.deleted = user_doc.get('deleted', False)
            self.email = user_doc.get('email', '')

    @classmethod
    async def get_user_from_id(cls, user_id: str) -> "User":
        user_doc = await user_repo.find_by_id(user_id)
        return cls(user_doc)

    def safe_dict(self):
        return {
            "user_id": self.user_id,
            "username": self.username,
            "is_admin": self.is_admin,
            "last_login": self.last_login,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "deleted": self.deleted,
        }
