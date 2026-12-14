"""Map the team names of every data source to one 3-letter id."""
import json
from functools import cache

from relegation.paths import CONFIG


def _key(name: str) -> str:
    return " ".join(name.lower().split())


@cache
def _aliases() -> dict[str, str]:
    table = json.loads((CONFIG / "team_names.json").read_text())
    return {_key(alias): tid for tid, names in table.items() for alias in names}


def team_id(name: str) -> str:
    try:
        return _aliases()[_key(name)]
    except KeyError:
        raise KeyError(f"unknown team name: {name!r}") from None
