from __future__ import annotations

import json
from urllib.request import Request, urlopen


USER_AGENT = "zixun-ai-daily/0.1"


def fetch_json(url: str, timeout_seconds: int = 12) -> dict:
    text = fetch_text(url, timeout_seconds)
    return json.loads(text)


def fetch_text(url: str, timeout_seconds: int = 12) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=timeout_seconds) as response:
        return response.read().decode("utf-8", errors="replace")
