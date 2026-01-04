# app/deps.py
from typing import AsyncGenerator
from fastapi import HTTPException
from pymongo.errors import PyMongoError
from app.config import config

DEFAULT_ERROR_MESSAGE = "Database transaction failed and was rolled back."


async def tx_session_dep(error_message: str = DEFAULT_ERROR_MESSAGE) -> AsyncGenerator:
    """
    FastAPI dependency that yields a session with an active transaction.
    Commits on success; aborts and maps errors to HTTP 500 on failure.
    """
    async with await config.db_session.start_session() as session:
        config.db_start_session(session)
        try:
            async with session.start_transaction():
                yield session
                # leaving the context -> commit
        except HTTPException:
            # passthrough your explicit 4xx/5xx
            raise
        except (PyMongoError, ValueError, RuntimeError, Exception) as e:
            # abort is automatic when exception is raised inside start_transaction() ctx
            raise HTTPException(status_code=500, detail=error_message) from e
        finally:
            await config.db_end_session()


async def ro_session_dep() -> AsyncGenerator:
    """
    Optional: Read-only multi-operation session (no transaction).
    Useful if you want causal consistency across multiple reads.
    """
    async with await config.db_session.start_session() as session:
        config.db_start_session(session)
        try:
            yield session
        finally:
            await config.db_end_session()
