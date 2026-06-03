from __future__ import annotations

import json
import ssl
from urllib.request import Request, urlopen


USER_AGENT = "zixun-ai-daily/0.1"


def fetch_json(url: str, timeout_seconds: int = 12, verify_tls: bool = True) -> dict:
    text = fetch_text(url, timeout_seconds, verify_tls)
    return json.loads(text)


def fetch_text(url: str, timeout_seconds: int = 12, verify_tls: bool = True) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    context = None if verify_tls else ssl._create_unverified_context()
    with urlopen(request, timeout=timeout_seconds, context=context) as response:
        return response.read().decode("utf-8", errors="replace")
