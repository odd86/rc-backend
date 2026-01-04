import time
from typing import Union
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorClientSession
import pymongo


class Database:
    def __init__(self, uri: str):
        self.uri = uri
 
    def table(self, table="", replicaset: Union[bool, str] = False, just_read: bool = False):
        if not just_read:
            client = AsyncIOMotorClient(f"mongodb://{self.uri}/?uuidRepresentation=standard")
        if replicaset and not just_read:
            client = AsyncIOMotorClient(f"mongodb://{self.uri}/?uuidRepresentation=standard", replicaSet=replicaset)
            while not client.is_primary:
                client = AsyncIOMotorClient(f"mongodb://{self.uri}/?uuidRepresentation=standard", replicaSet=replicaset)
                if not client.is_primary:
                    time.sleep(1)

        if replicaset and just_read:
            client = AsyncIOMotorClient(f"mongodb://{self.uri}/?uuidRepresentation=standard", replicaSet=replicaset)
        if not replicaset and not just_read:
            client = AsyncIOMotorClient(f"mongodb://{self.uri}/?uuidRepresentation=standard")
        if not replicaset and just_read:
            client = AsyncIOMotorClient(f"mongodb://{self.uri}/?uuidRepresentation=standard")
        mongodb = client[table]
        return mongodb

    def session(self) -> AsyncIOMotorClientSession:
        client = AsyncIOMotorClient(f"mongodb://{self.uri}/?uuidRepresentation=standard")
        return client
