import os
from typing import List

from fastapi import APIRouter

from app.config import config
from app.helpers.local_cache.main import cache_helper

router = APIRouter(
    prefix='/cache',
    tags=['Cache - Endpoints for purging cache'],
)


@router.delete("/purge_one", include_in_schema=config.include_special_endpoints)
def cdn_purge_one(path: str, api_key: str):
    cache_helper.purge_one(path, api_key, local=False)
    return True


@router.delete("/purge_many", include_in_schema=config.include_special_endpoints)
def cdn_purge_many(paths: List[str], api_key: str):
    cache_helper.purge_many(paths, api_key, local=False)
    return True


@router.delete("/purge_tag", include_in_schema=config.include_special_endpoints)
def cdn_purge_tag(api_key: str, tag: str):
    cache_helper.purge_tag(tag, api_key, local=False)
    return True


@router.delete("/purge_all", include_in_schema=config.include_special_endpoints)
def cdn_purge_hostname(api_key: str):
    cache_helper.purge_all(api_key, local=False)
    return True
