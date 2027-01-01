#!/usr/bin/env python3
"""Check the registration URLs listed in the live README."""

from __future__ import annotations

import concurrent.futures
import re
import sys
from datetime import date
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


README_URL = (
    "https://raw.githubusercontent.com/w1207433681/ai-welfare-api-invites/"
    "main/README.md"
)
TIMEOUT_SECONDS = 15
REGISTRATION_LINK = re.compile(r"\[点击注册\]\((https?://[^)]+)\)")
TABLE_ROW = re.compile(r"^\|\s*([^|]+?)\s*\|(.+?)\|\s*([^|]+?)\s*\|$")


def read_readme() -> str:
    request = Request(
        README_URL,
        headers={"User-Agent": "ai-welfare-site-checker/1.0"},
    )
    with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return response.read().decode("utf-8")


def get_registration_sites(readme: str) -> list[tuple[str, str]]:
    sites = []
    for line in readme.splitlines():
        row = TABLE_ROW.match(line)
        if not row:
            continue
        link = REGISTRATION_LINK.search(row.group(2))
        if link:
            sites.append((row.group(1).strip(), link.group(1)))
    return sites


def check_site(site: tuple[str, str]) -> tuple[str, bool, str]:
    name, url = site
    request = Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; ai-welfare-site-checker/1.0)",
            "Range": "bytes=0-0",
        },
    )
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            status = response.status
    except HTTPError as error:
        status = error.code
    except (URLError, TimeoutError, OSError) as error:
        reason = getattr(error, "reason", error)
        return name, False, str(reason)
    return name, status < 500, str(status)


def main() -> int:
    try:
        sites = get_registration_sites(read_readme())
    except (URLError, TimeoutError, OSError) as error:
        print(f"Could not read the project README: {error}", file=sys.stderr)
        return 1

    if not sites:
        print("No registration links found in the project README.", file=sys.stderr)
        return 1

    today = date.today().isoformat()
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(check_site, sites))

    print(f"Measured on {today}")
    print("| Site | Date | Status | HTTP / Error |")
    print("| --- | --- | --- | --- |")
    for name, is_online, detail in results:
        icon = "🟢" if is_online else "🔴"
        label = "Online" if is_online else "Unavailable"
        print(f"| {name} | {today} | {icon} {label} | {detail} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
