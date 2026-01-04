import asyncio
import base64
import hashlib
import time
from datetime import datetime, timezone

import requests

from app.config import config

UTC = timezone.utc

RPC_URLS = [
    "https://mainnet1.neo.coz.io:443",
    "https://mainnet2.neo.coz.io:443",
    "https://mainnet3.neo.coz.io:443",
    "https://mainnet4.neo.coz.io:443",
    "https://mainnet5.neo.coz.io:443"
]
DEFAULT_RPC_URL = RPC_URLS[0]

NEO_TOKEN_HASH = "0xef4073a0f2b305a38ec4050e4d3d28bc40ea63f5"
INFO_CONTRACT_HASH = "0xb776afb6ad0c11565e70f8ee1dd898da43e51be1"


def send_rpc(method, params=None):
    global DEFAULT_RPC_URL
    if params is None:
        params = []
    payload = {
        "jsonrpc": "2.0",
        "method": method,
        "params": params,
        "id": 1
    }
    # Prioritize the default URL first, then others
    urls_to_try = [DEFAULT_RPC_URL] + [url for url in RPC_URLS if url != DEFAULT_RPC_URL]
    for url in urls_to_try:
        try:
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            # Success, update default
            DEFAULT_RPC_URL = url
            print(f"Successful RPC call to {url}, set as default.")
            return response.json()["result"]
        except (requests.Timeout, requests.RequestException) as e:
            print(f"RPC failed for {url}: {e}")
            continue
    raise Exception("All RPC endpoints failed")


def decode_base64_to_str(b64_str):
    try:
        return base64.b64decode(b64_str).decode("utf-8")
    except UnicodeDecodeError:
        return base64.b64decode(b64_str).hex()  # Fallback to hex if not UTF-8


def compute_script_hash(pubkey_bytes):
    script = b'\x0c\x21' + pubkey_bytes + b'\x41\x56\xe7\xb3\x27'
    sha = hashlib.sha256(script).digest()
    ripemd = hashlib.new('ripemd160', sha).digest()
    return ripemd


def compute_address(script_hash_bytes):
    prefix = b'\x35'  # Neo N3 prefix (0x35 for 'N' addresses)
    data = prefix + script_hash_bytes
    sha1 = hashlib.sha256(data).digest()
    sha2 = hashlib.sha256(sha1).digest()
    checksum = sha2[:4]
    address_bytes = data + checksum
    alphabet = b'123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
    num = int.from_bytes(address_bytes, 'big')
    result = []
    while num > 0:
        num, rem = divmod(num, 58)
        result.append(alphabet[rem])
    address = bytes(result[::-1]).decode('ascii')
    return address


def fetch_node_info():
    # Fetch candidates first to get public keys and other data
    candidates_result = send_rpc("getcandidates")
    pubkey_to_data = {}
    for cand in candidates_result:
        pubkey_hex = cand["publickey"]
        pubkey_bytes = bytes.fromhex(pubkey_hex)
        script_hash_bytes = compute_script_hash(pubkey_bytes)
        script_hash_hex_le = script_hash_bytes.hex()  # little-endian hex
        script_hash_hex_be = script_hash_bytes[::-1].hex()  # big-endian hex
        votes = int(cand["votes"])
        pubkey_to_data[pubkey_hex] = {
            "script_hash_hex_le": script_hash_hex_le,
            "script_hash_hex_be": script_hash_hex_be,
            "address": compute_address(script_hash_bytes),
            "votes": votes,
        }

    # Fetch static info from getAllInfo
    info_result = send_rpc("invokefunction", [INFO_CONTRACT_HASH, "getAllInfo", [], []])
    stack = info_result["stack"][0]["value"]
    nodes = []
    for item in stack:
        node_values = item["value"]
        script_hash_b64 = node_values[0]["value"]
        script_hash_bytes = base64.b64decode(script_hash_b64)
        script_hash_hex_le = script_hash_bytes.hex()  # little-endian hex
        script_hash_hex_be = script_hash_bytes[::-1].hex()  # big-endian hex
        node_data = [decode_base64_to_str(sub["value"]) for sub in node_values]
        node = {
            "address": compute_address(script_hash_bytes),
            "public_key": "",  # To be filled if matched
            "name": node_data[1],
            "location": node_data[2],
            "website": node_data[3],
            "email": node_data[4],
            "github": node_data[5],
            "telegram": node_data[6],
            "twitter": node_data[7],
            "description": node_data[8],
            "votes": 0,
        }
        # Match with candidates using script_hash_hex_le
        matched = False
        for pubkey_hex, data in pubkey_to_data.items():
            if data["script_hash_hex_le"] == script_hash_hex_le:
                node["public_key"] = pubkey_hex
                node["votes"] = data["votes"]
                matched = True
                break
        if not matched:
            print(f"No matching candidate for script hash {script_hash_hex_le}")
        nodes.append(node)

    return nodes


async def check_if_in_database(nodes):
    nodes_in_db = await config.db_read('organizations').find({}, {'public_key': 1}).to_list(None)
    db_nodes_pubkeys = {db_node['public_key'] for db_node in nodes_in_db if 'public_key' in db_node}
    for node in nodes:
        if node['public_key'] in db_nodes_pubkeys:
            continue
        if node['public_key'] == "":
            continue
        doc = {
            "public_key": node["public_key"],
            "name": node["name"],
            "admin_id": None,
            "voter_id": None,
            "members": [],
            "proposers": [],
            "updated_at": datetime.now(UTC),
        }
        await config.db_write('organizations').insert_one(doc)


async def store_stats(nodes):
    doc = {
        'timestamp': datetime.now(UTC),
        'stats': {}
    }
    for node in nodes:
        if not node.get("public_key"):
            continue
        doc['stats'][node["public_key"]] = node["votes"]
    await config.db_write('organization_stats').insert_one(doc)


async def fetch_and_store():
    try:
        nodes = fetch_node_info()
        await check_if_in_database(nodes)
        # print(nodes)
        await store_stats(nodes)
    except Exception as e:
        print(f"Error: {e}")


async def main():
    while True:
        start = int(time.time())
        await fetch_and_store()
        execution_time = int(time.time()) - start
        sleep_duration = max(0, 3600 - execution_time)
        print(f"Sleeping for {sleep_duration} seconds until next run.")
        await asyncio.sleep(sleep_duration)


if __name__ == "__main__":
    asyncio.run(main())



# TODO: Create a proposal parser that ends proposals and makes stats.

