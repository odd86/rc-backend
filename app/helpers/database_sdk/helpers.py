import time
from pymongo.errors import NetworkTimeout, AutoReconnect
from datetime import datetime

from app.config import config


def mongodb_exception_handler(func):
    def wrapper(*args, **kwargs):
        while True:
            try:
                current_block = func()
                return current_block
            except (NetworkTimeout, AutoReconnect) as e:
                config.log.error(f'MongoDB error: {e} - Sleeping for 10 seconds')
                time.sleep(10)
    return wrapper
