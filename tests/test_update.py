import pandas as pd

from relegation.update import collect


def test_collect_returns_fresh_value():
    out = collect(lambda: {"p": 0.2}, previous=None, now=pd.Timestamp("2026-12-14", tz="UTC"))
    assert out["p"] == 0.2 and out["stale"] is False
    assert out["fetched"] == "2026-12-14T00:00:00+00:00"


def test_collect_keeps_previous_value_and_marks_stale_on_failure():
    def broken():
        raise ConnectionError("down")
    prev = {"p": 0.18, "stale": False, "fetched": "2026-12-13T00:00:00+00:00"}
    out = collect(broken, previous=prev, now=pd.Timestamp("2026-12-14", tz="UTC"))
    assert out["p"] == 0.18 and out["stale"] is True
    assert out["fetched"] == "2026-12-13T00:00:00+00:00"
    assert "down" in out["error"]


def test_collect_without_previous_value_gives_none():
    def broken():
        raise ConnectionError("down")
    out = collect(broken, previous=None, now=pd.Timestamp("2026-12-14", tz="UTC"))
    assert out["p"] is None and out["stale"] is True


def test_to_json_turns_nan_into_null_and_is_strict():
    import json
    import math

    from relegation.update import to_json
    text = to_json({"a": float("nan"), "b": [1.5, math.nan], "c": "x"})
    assert json.loads(text) == {"a": None, "b": [1.5, None], "c": "x"}
    assert "NaN" not in text
