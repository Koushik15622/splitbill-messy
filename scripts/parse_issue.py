"""Read a 'Score my fork' issue and print fork_url and city."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path


def field(body: str, heading: str) -> str:
    capture = False
    for line in body.splitlines():
        stripped = line.strip()
        if stripped == f"### {heading}":
            capture = True
            continue
        if capture and stripped.startswith("### "):
            break
        if capture and stripped:
            return stripped
    return ""


def main() -> None:
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    body = event["issue"]["body"] or ""
    fork_url = field(body, "Fork URL")
    city = field(body, "City")
    if not re.fullmatch(r"https://github\.com/[A-Za-z0-9-]+/[A-Za-z0-9_.-]+/?", fork_url):
        raise SystemExit("The issue needs a https://github.com/owner/repository fork URL.")
    if city not in {"blr", "other"}:
        raise SystemExit("Choose blr or other as the city.")
    json.dump({"fork_url": fork_url, "city": city, "number": event["issue"]["number"]}, sys.stdout)


if __name__ == "__main__":
    main()
