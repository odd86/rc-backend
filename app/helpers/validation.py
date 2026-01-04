from fastapi import HTTPException


def ensure(cond: bool, status_code: int, detail: str) -> None:
    if not cond:
        raise HTTPException(status_code, detail)

