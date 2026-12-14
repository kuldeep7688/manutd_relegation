import pytest
from relegation.teams import team_id


def test_maps_names_from_every_source_to_one_id():
    for name in ["Man United", "Man Utd", "Manchester United"]:
        assert team_id(name) == "MUN"
    assert team_id("Spurs") == "TOT"
    assert team_id("Tottenham") == "TOT"
    assert team_id("Nott'm Forest") == "NFO"


def test_name_matching_ignores_case_and_spaces():
    assert team_id("  man utd ") == "MUN"


def test_unknown_name_raises():
    with pytest.raises(KeyError):
        team_id("Real Madrid")
