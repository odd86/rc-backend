import datetime
import functools
import os
import pathlib
import time
from app.config import config

from fastapi import Request, Response

from app.helpers.local_cache.models import CacheHelper, _GetRequest

API_KEY = os.getenv('CACHE_API_KEY', 'changeMe')
NODES_URI = os.getenv('CACHE_NODES_URI', [])
if NODES_URI:
    if ',' in NODES_URI:
        NODES_URI = NODES_URI.split(',')
    else:
        NODES_URI = [NODES_URI]
THIS_NODE_URI = config.this_node_cache_url

cache_helper = CacheHelper(API_KEY, NODES_URI, THIS_NODE_URI)

cache_folder = pathlib.Path('cache')
cache_folder.mkdir(exist_ok=True, mode=0o755)

if cache_folder.exists():
    for folder in cache_folder.iterdir():
        sub_folder = pathlib.Path(folder)
        sub_folder.mkdir(exist_ok=True, mode=0o755)
        if sub_folder.exists():
            for sub_sub_folder in sub_folder.iterdir():
                sub_sub_folder.mkdir(exist_ok=True, mode=0o755)


def cache(func=None, ttl=(3650 * 86400), cache_time_in_doc=False):
    if func is None:
        return functools.partial(cache, ttl=ttl, cache_time_in_doc=cache_time_in_doc)

    @functools.wraps(func)
    async def wrapper(request: Request, response: Response, *args, **kwargs):
        check_cache = _GetRequest(request, response, ttl, **kwargs)
        if 'Authorization' not in request.headers:
            result = check_cache.get_data()
            if result:
                return result
        raw_result = await func(request, response, *args, **kwargs)
        response.headers['LC-HIT'] = 'False'
        seconds_to_live = None
        if cache_time_in_doc:
            live_to_timestamp = int((raw_result['time']) + (15 * 1000)) / 1000
            seconds_to_live = int(live_to_timestamp - int(time.time()))
        check_cache.save(raw_result, ttl=seconds_to_live)
        return raw_result

    return wrapper
