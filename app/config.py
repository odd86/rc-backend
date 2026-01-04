# app/config.py
import datetime
import os
from typing import Any

import requests
from dotenv import load_dotenv
from pymongo import WriteConcern
from pymongo.read_concern import ReadConcern

from app.helpers.database_sdk.modals import Database
from app.helpers.database_sdk.main import get_connection, get_collection, get_session
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: F401


load_dotenv()

DISCORD_WARNING_WEBHOOK = os.getenv("DISCORD_WARNING_WEBHOOK")
DISCORD_NEO_EVENT_WEBHOOK = os.getenv("DISCORD_NEO_EVENT_WEBHOOK")


class Config:
    db_table = "rc_sim"
    app_version: str = os.getenv("DISCORD_WARNING_WEBHOOK", "0.0.1")
    app_title: str = (
        (os.getenv("APP_TITLE", "API") + "Production")
        if os.getenv("ENVIRONMENT", "development") == "production"
        else "development"
    )
    location: str = os.getenv("SERVER", "MOON")
    this_node_cache_url: str = os.getenv("CACHE_THIS_NODE_URI", "local.host")
    include_special_endpoints: bool = os.getenv("HIDE_ENDPOINTS", "False") != "True"

    # DB connectors
    db_read_connection: Database
    db_write_collection: Database
    db_session = get_session()

    # Session bindings for the current request/task context
    current_db_session: Any = None
    current_db_schema: Any = None

    # Defaults for TX concerns (used by tx.py when starting a transaction)
    default_read_concern = ReadConcern("local")
    default_write_concern = WriteConcern(w="majority")

    api_base_url: str = os.getenv("API_BASE_URL", "http://localhost:8000")
    admin_secret: str = os.getenv("ADMIN_SECRET", "supersecret")

    # Game settings
    TAX: float =  os.getenv("GAME_TAX", "0.2") # 20% tax
    MAX_DIRTY_UNITS: int =  os.getenv("GAME_MAX_DIRTY_UNITS", "500") # 500 units

    def __init__(self):
        self.db_read_connection = get_connection(self.db_table, just_read=True, replicaset=False)
        self.db_write_collection = get_connection(self.db_table, just_read=False, replicaset=False)

    # --- Collection accessors ---
    def db_read(self, collection_name) -> Database.table:
        return get_collection(self.db_read_connection, collection_name, just_read=True)

    def db_write(self, collection_name) -> Database.table:
        return get_collection(self.db_write_collection, collection_name, just_read=False)

    # --- Session lifecycle binding (no TX control here!) ---
    def db_start_session(self, session: Any):
        """
        Bind the session to config for downstream helpers.
        Do NOT start a transaction here; tx.py controls TX lifecycle.
        """
        print("Starting a new database session (bound, no TX here)")
        self.current_db_session = session
        self.current_db_schema = self.db_session.rc_sim

    async def db_end_session(self):
        """
        Unbind and clean context. Never commit/abort here.
        The tx decorator will already have committed/aborted.
        """
        self.current_db_session = None
        self.current_db_schema = None
        print("Session context cleared")

    # --- Optional helpers (tx.py usually calls commit/abort directly on session) ---
    async def db_commit_session(self):
        if self.current_db_session and self.current_db_session.in_transaction:
            await self.current_db_session.commit_transaction()

    async def db_abort_session(self):
        if self.current_db_session and self.current_db_session.in_transaction:
            await self.current_db_session.abort_transaction()

    # --- Alerts ---
    def send_warning(self, message: str):
        message = f"**{self.app_title} - {self.location}**\n{message}"
        try:
            requests.post(DISCORD_WARNING_WEBHOOK, json={"content": message}, timeout=5)
        except Exception as e:
            # Avoid raising from here; just log so API flow isn't broken by webhook issues.
            print(f"Failed to send warning webhook: {e}")

    def get_datetime_now_as_string(self):
        return datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d %H:%M:%S")


config = Config()