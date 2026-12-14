"""Small HTTP helper with a file cache in data/raw/."""
import time
from pathlib import Path

import requests

from relegation.paths import RAW

HEADERS = {"User-Agent": "relegation-tracker/0.1 (personal project)"}


def fetch(url: str, cache_name: str, max_age_hours: float | None) -> Path:
    """Download url to data/raw/<cache_name>.

    max_age_hours=None means: never download again once cached.
    """
    path = RAW / cache_name
    if path.exists():
        age_h = (time.time() - path.stat().st_mtime) / 3600
        if max_age_hours is None or age_h < max_age_hours:
            return path
    try:
        resp = requests.get(url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
    except requests.RequestException as e:
        if path.exists():  # an old copy is better than no update at all
            print(f"warning: {url} failed ({e}); using the cached copy from {time.ctime(path.stat().st_mtime)}")
            return path
        raise
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(resp.content)
    tmp.replace(path)
    return path
