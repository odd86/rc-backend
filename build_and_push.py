# ======================= EDITABLE PER PROJECT ========================

NAME = "neo-governance-backend"  # image name (without registry)
REGISTRY = "adapted"  # docker namespace/registry
DOCKERFILE = "Dockerfile"  # path to Dockerfile
CONTEXT = "."  # docker build context
PLATFORM = ""  # e.g. "linux/amd64" or "" to skip

# Add/modify nodes here:
NODES = [
    # {"name": "EU1", "url": "https://example.com/webhook"},
]

# Defaults for the prompts (you can leave prompts blank to accept these)
DEFAULT_NO_CACHE = False
DEFAULT_PUSH = True
DEFAULT_TRIGGER_WEBHOOKS = True
DEFAULT_SLEEP_DEV = 1
DEFAULT_SLEEP_PROD = 25

# Optional: health check endpoint per node (add "health": "https://node/health" in NODES and set True)
ENABLE_HEALTH_CHECKS = False


# region Script - No need to edit below this line
# ======================= STANDARD PROCESS (DO NOT EDIT) =============

import datetime as dt
import json
import os
import shlex
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

USE_COLOR = sys.stdout.isatty()


def c(code): return f"\033[{code}m" if USE_COLOR else ""


GREEN, RED, YELLOW, BLUE, BOLD, RESET = c("32"), c("31"), c("33"), c("34"), c("1"), c("0")


def banner(msg, ok=True):
    color = GREEN if ok else RED
    line = "=" * max(48, len(msg) + 4)
    print(color + line)
    print(f"  {msg}")
    print(line + RESET)


def info(msg): print(BLUE + "[INFO] " + RESET + msg)


def warn(msg): print(YELLOW + "[WARN] " + RESET + msg)


def err(msg):  print(RED + "[ERROR] " + RESET + msg)


def run_stream(cmd: str, env=None, check=True) -> int:
    """Run a shell command, streaming output. Raise on error if check=True."""
    info(f"$ {cmd}")
    proc = subprocess.Popen(shlex.split(cmd), env=env)
    proc.wait()
    if check and proc.returncode != 0:
        raise subprocess.CalledProcessError(proc.returncode, cmd)
    return proc.returncode


def git_sha_short():
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], text=True, capture_output=True, check=True)
        return out.stdout.strip()
    except Exception:
        return None


def post_webhook(url: str, payload: dict, timeout=30):
    data = json.dumps(payload).encode("utf-8")
    req = Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(req, timeout=timeout) as r:
            body = r.read(512).decode("utf-8", "ignore")
            return r.status, body
    except HTTPError as e:
        return e.code, e.read(512).decode("utf-8", "ignore")
    except URLError as e:
        return None, str(e)


def health_check(url: str, timeout=10):
    try:
        with urlopen(url, timeout=timeout) as r:
            body = r.read(512).decode("utf-8", "ignore")
            return r.status, body
    except Exception as e:
        return None, str(e)


def yn(prompt: str, default: bool) -> bool:
    suffix = "Y/n" if default else "y/N"
    ans = input(f"{prompt} [{suffix}]: ").strip().lower()
    if not ans:
        return default
    return ans in ("y", "yes")


def main():
    # Keep your original speed prompt
    speed = input('[DEPLOY]: type "fast" for dev, "slow" for production. ANY KEY to cancel: ').strip().lower()
    if speed not in ("fast", "slow"):
        warn("Canceled.")
        return

    env_label = "dev" if speed == "fast" else "prod"
    sleep_seconds = DEFAULT_SLEEP_DEV if env_label == "dev" else DEFAULT_SLEEP_PROD

    # Small optional toggles
    no_cache = yn("Build with --no-cache?", DEFAULT_NO_CACHE)
    do_push = yn("Push images to registry?", DEFAULT_PUSH)
    do_hooks = yn("Trigger webhooks after push?", DEFAULT_TRIGGER_WEBHOOKS if NODES else False)

    # Optional manual tag
    manual_tag = input("Custom image tag (leave blank for git sha or timestamp): ").strip() or None

    # Figure out tag
    tag = manual_tag or git_sha_short() or dt.datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    image_base = f"{REGISTRY}/{NAME}"
    full = f"{image_base}:{tag}"
    latest = f"{image_base}:latest"

    # Build command
    build_env = os.environ.copy()
    build_env["DOCKER_BUILDKIT"] = "1"

    cmd = [
        "docker", "build", CONTEXT,
        "-f", DOCKERFILE,
        "-t", full,
        "-t", latest,
    ]
    if no_cache:
        cmd.append("--no-cache")
    if PLATFORM:
        cmd += ["--platform", PLATFORM]

    build_cmd = " ".join(shlex.quote(x) for x in cmd)

    try:
        banner(f"Building {full}")
        run_stream(build_cmd, env=build_env, check=True)
        banner("BUILD OK ✓", ok=True)
    except subprocess.CalledProcessError:
        banner("BUILD FAILED ✗", ok=False)
        sys.exit(1)

    if do_push:
        try:
            banner(f"Pushing {full}")
            run_stream(f"docker push {shlex.quote(full)}", check=True)
            banner(f"Pushing {latest}")
            run_stream(f"docker push {shlex.quote(latest)}", check=True)
            banner("PUSH OK ✓", ok=True)
        except subprocess.CalledProcessError:
            banner("PUSH FAILED ✗", ok=False)
            sys.exit(2)
    else:
        warn("Push skipped.")

    if do_hooks and NODES:
        payload = {
            "service": NAME,
            "image": image_base,
            "tag": tag,
            "env": env_label,
            "timestamp": dt.datetime.utcnow().isoformat() + "Z",
        }
        banner("Triggering webhooks")
        failures = 0
        for node in NODES:
            name, url = node["name"], node["url"]
            status, body = post_webhook(url, payload)
            if status and 200 <= status < 300:
                info(f"{name}: webhook OK ({status})")
            else:
                failures += 1
                err(f"{name}: webhook FAILED (status={status}) {body[:180]}")
        if failures:
            banner(f"WEBHOOKS: {len(NODES) - failures} ok / {failures} failed", ok=False)
        else:
            banner("All webhooks OK ✓", ok=True)

        if sleep_seconds > 0:
            info(f"Waiting {sleep_seconds}s for nodes to roll…")
            time.sleep(sleep_seconds)

        if ENABLE_HEALTH_CHECKS:
            banner("Health checks")
            for node in NODES:
                if "health" in node:
                    status, body = health_check(node["health"])
                    if status and 200 <= status < 300:
                        info(f"{node['name']}: healthy ({status}) {body[:120]}")
                    else:
                        warn(f"{node['name']}: health unknown/failed (status={status}) {body[:120]}")
    else:
        if not NODES:
            warn("No nodes configured; skipping webhooks.")
        else:
            warn("Webhooks skipped.")

    banner("Deploy finished ✔", ok=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
        err("Aborted by user")
        sys.exit(130)

# endregion
