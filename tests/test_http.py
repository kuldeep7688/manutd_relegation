import os
import time

import pytest
import requests

from relegation.sources import http


def test_fetch_uses_old_cache_when_download_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(http, "RAW", tmp_path)
    old = tmp_path / "x.json"
    old.write_text("cached")
    t = time.time() - 48 * 3600
    os.utime(old, (t, t))

    def fail(*a, **k):
        raise requests.ConnectionError("down")
    monkeypatch.setattr(http.requests, "get", fail)
    assert http.fetch("https://example.invalid/x", "x.json", max_age_hours=1).read_text() == "cached"


def test_fetch_raises_when_download_fails_and_no_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(http, "RAW", tmp_path)

    def fail(*a, **k):
        raise requests.ConnectionError("down")
    monkeypatch.setattr(http.requests, "get", fail)
    with pytest.raises(requests.ConnectionError):
        http.fetch("https://example.invalid/x", "x.json", max_age_hours=1)
