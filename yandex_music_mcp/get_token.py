"""Obtain a Yandex Music OAuth token via device flow.

Uses the Yandex Music mobile app client_id/secret (publicly known). Prints the
token to stdout on success so it can be captured, e.g.:

    export YANDEX_MUSIC_TOKEN=$(yandex-music-mcp-token)
"""

from __future__ import annotations

import sys
import time

import requests

CLIENT_ID = "23cabbbdc6cd418abb4b39c32c41195d"
CLIENT_SECRET = "53bc75238f0c4d08a118e51fe9203300"
DEVICE_CODE_URL = "https://oauth.yandex.ru/device/code"
TOKEN_URL = "https://oauth.yandex.ru/token"


def eprint(*args, **kwargs) -> None:
    print(*args, file=sys.stderr, **kwargs)


def request_device_code() -> dict:
    resp = requests.post(
        DEVICE_CODE_URL,
        data={"client_id": CLIENT_ID, "device_name": "yandex-music-mcp"},
        timeout=15,
    )
    if resp.status_code != 200:
        eprint(f"device/code failed: HTTP {resp.status_code}: {resp.text}")
        sys.exit(1)
    return resp.json()


def poll_token(device_code: str, interval: int, expires_in: int) -> str:
    deadline = time.monotonic() + expires_in
    while time.monotonic() < deadline:
        time.sleep(interval)
        resp = requests.post(
            TOKEN_URL,
            data={
                "grant_type": "device_code",
                "code": device_code,
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
            },
            timeout=15,
        )
        data = resp.json()
        if resp.status_code == 200 and "access_token" in data:
            return data["access_token"]
        error = data.get("error")
        if error == "authorization_pending":
            continue
        if error == "slow_down":
            interval += 2
            continue
        eprint(f"token request failed: {data}")
        sys.exit(1)
    eprint("device code expired before user completed authorization")
    sys.exit(1)


def main() -> None:
    info = request_device_code()
    user_code = info.get("user_code")
    verification_url = info.get("verification_url", "https://yandex.ru/activate")
    device_code = info["device_code"]
    interval = int(info.get("interval", 5))
    expires_in = int(info.get("expires_in", 600))

    eprint("Open this URL in any browser and enter the code below:")
    eprint(f"  URL:  {verification_url}")
    eprint(f"  code: {user_code}")
    eprint(f"(waiting up to {expires_in}s, polling every {interval}s)")

    token = poll_token(device_code, interval, expires_in)
    print(token)


if __name__ == "__main__":
    main()
