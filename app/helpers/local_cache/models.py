import os
import pathlib
import pickle
import re
import shutil
import time
from datetime import datetime
from typing import Optional, List

import requests
from fastapi import Request, HTTPException, Response
from url_parser import get_url, UrlObject


class _Path:
    path: str
    hostname: str
    wildcard: str = ''
    wildcard_path: str = ''
    parsed_url: UrlObject

    def __init__(self, path):
        self.parsed_url = get_url(path)
        self.hostname = f"{self.parsed_url.domain}.{self.parsed_url.top_domain}"
        paths = path.split("?")
        this_path = ''
        if len(paths) > 1:
            this_path = '/' + paths[1].replace("?", "/")
            self.wildcard = paths[1].replace("?", "").replace('*', '')
            self.wildcard_path = f'cache/{self.hostname}{self.parsed_url.path}'

        self.path = f'cache/{self.hostname}{self.parsed_url.path}{this_path}'


class _GetRequest:
    data: Optional[dict]

    def __init__(self, request: Request, response: Response, ttl, **kwargs):
        self.ttl = ttl
        self.response = response
        path = request.url.__str__()
        if 'testserver' in path:
            path = path.replace('testserver', 'local.host')
        if 'http://localhost:8000' in path:
            path = path.replace('http://localhost:8000', 'local.host')
        reg_ex_ip = r"https?://\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?/"
        if re.match(reg_ex_ip, path):
            path = re.sub(reg_ex_ip, 'https://local.host/', path)

        parsed_url = get_url(path)
        self.hostname = f"{parsed_url.domain}.{parsed_url.top_domain}"

        if parsed_url.query:
            for q in parsed_url.query:
                if q not in kwargs:
                    raise HTTPException(status_code=403, detail='Not allowed')

        self.base_url = request.base_url.__str__()
        self.full_url = request.url.__str__()
        self.path = self.full_url.replace(self.base_url, '')
        paths = path.split("?")
        if len(paths) > 1:
            self.name = self.path.split('?')[1] if '?' in self.path else self.path
            self.folders = self.path.split('?')[0].split('/')
            self.cache_id = f"{self.hostname}/{self.path.replace('?', '/')}"
        if len(paths) <= 1:
            self.name = self.path
            self.folders = self.path.split('/')
            del self.folders[-1]
            self.cache_id = f"{self.hostname}/{self.path}"

    def set_headers(self, data, hit=True, ttl=None):
        seconds_to_live = int(float(data['meta']['ttl']) - float(data['meta']['created']))
        self.response.headers['LC-HITS'] = str(data['meta']['hits'])
        self.response.headers['LC-CREATED'] = datetime.fromtimestamp(float(data['meta']['created'])).__str__()
        self.response.headers['LC-TTL'] = datetime.fromtimestamp(float(data['meta']['ttl'])).__str__()
        self.response.headers['LC-HIT'] = str(hit)
        self.response.headers['Cache-Control'] = f'public, max-age=0' if ttl is None else f'public, max-age={ttl}'

    def get_data(self):
        try:
            with open('cache/' + self.cache_id + '.cache', 'rb+') as f:
                time_now = int(time.time())
                data = pickle.load(f)
                data['meta']['hits'] += 1
                data['meta']['last_hit'] = time_now
                if data['meta']['ttl'] < time_now:
                    raise FileNotFoundError
                new_data = pickle.dumps(data)
                f.seek(0)
                f.write(new_data)
                f.truncate()
            self.set_headers(data)
            print('Cache hit')
            return data['data']
        except FileNotFoundError:
            return False
        except NotADirectoryError:
            return False

    def save(self, data: dict, ttl=None):
        time_now = int(time.time())
        obj = {
            'data': data,
            'meta': {
                'hits': 1,
                'created': time_now,
                'last_hit': time_now,
                'ttl': (time_now + self.ttl) if not ttl else (time_now + ttl)
            }
        }
        self.set_headers(obj, hit=False, ttl=ttl)
        current_path = os.getcwd()
        self.folders = ['cache', self.hostname] + self.folders
        for folder in self.folders:
            folder = folder.split('?')[0]
            if not os.path.exists(f"{current_path}/{folder}"):
                os.makedirs(f"{current_path}/{folder}", exist_ok=True, mode=0o755)
            current_path = current_path + '/' + folder
        with open('cache/' + self.cache_id + '.cache', "wb") as f:
            pickle.dump(obj, f)


class CacheHelper:
    api_key: str
    nodes: list
    this_node: str

    def __init__(self, api_key: str, nodes: list, this_node: str):
        self.api_key = api_key
        self.nodes = nodes
        self.this_node = this_node

    def _verify_api_key(self, api_key: str):
        if self.api_key != api_key:
            raise HTTPException(status_code=403, detail='Not allowed')

    def purge_all(self, remote_api_key: Optional[str] = '', local: bool = True):
        if not local:
            self._verify_api_key(remote_api_key)
        try:
            shutil.rmtree("cache")
        except FileNotFoundError:
            pass
        for node in self.nodes:
            if node == self.this_node:
                continue
            requests.delete(f"{node}/cache/purge_all?api_key={self.api_key}")

    def purge_tag(self, tag: str, remote_api_key: Optional[str] = '', local: bool = True):
        if not local:
            self._verify_api_key(remote_api_key)
        try:
            shutil.rmtree(f"cache/{tag}")
        except FileNotFoundError:
            pass
        for node in self.nodes:
            if node == self.this_node:
                continue
            requests.delete(f"{node}/cache/purge_tag?tag={tag}&api_key={self.api_key}")

    def purge_one(self, path: str, remote_api_key: Optional[str] = '', local: bool = True):
        self.purge_many([path], remote_api_key, local)

    def purge_many(self, paths: List[str], remote_api_key: Optional[str] = '', local: bool = True):
        if not local:
            self._verify_api_key(remote_api_key)
        for path in paths:
            if '*' not in path:
                this_path = _Path(path)
                if os.path.exists(this_path.path + '.cache'):
                    os.remove(this_path.path + '.cache')
            if '*' in path:
                this_path = _Path(path)
                files = list(pathlib.Path(this_path.wildcard_path).glob(this_path.wildcard))
                for file in files:
                    file.unlink()
        for node in self.nodes:
            if node == self.this_node:
                continue
            requests.delete(f"{node}/cache/purge_many?api_key={self.api_key}", json=paths)
