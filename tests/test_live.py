"""Tests for the live data. None of them touch the internet."""

import csv

import pytest

from sponsor_scout import live
from sponsor_scout.distance import miles_from_home
from sponsor_scout.loader import load_sponsors
from sponsor_scout.names import company_key, extract_sponsors
from sponsor_scout.models import Sponsor
from sponsor_scout.scoring import rank_sponsors, score_sponsor


def team(number, name, city="Beverly Hills", state="California", zip_code="90212", country="USA"):
    return {"team_number": number, "nickname": f"Bots{number}", "name": name, "school_name": None,
            "city": city, "state_prov": state, "postal_code": zip_code, "country": country}


# The spacing here copies real Blue Alliance names, quirks included.
@pytest.mark.parametrize("raw, expected", [
    ("Raising Cane's/Northrop Grumman&South High School", ["Raising Cane's", "Northrop Grumman"]),
    ("Raytheon Technologies /Boeing&Valencia High School&Academy of the Canyons",
     ["Raytheon Technologies", "Boeing"]),
    ("Boeing & Woodbridge High School", ["Boeing"]),
    ("NASA/Boeing/Los Angeles City College &Benjamin Franklin High School", ["Boeing"]),
    ("LA Lakers/Loza & Loza LLP/Bridge Education&Neighborhood Group&Family Friends",
     ["LA Lakers", "Loza & Loza LLP", "Bridge Education"]),
    ("AT&T&Lincoln High School", ["AT&T"]),
    ("Boeing/Family/Community&Lincoln High School", ["Boeing"]),
    ("Community Bank&Lincoln High School", ["Community Bank"]),
    ("Eagle Rock High School", []),
    # These came from the first run on all 3,842 teams.
    ("Schuring Engineering&Family/Community&Lincoln High School", ["Schuring Engineering"]),
    ("Bernie and Leo the Dogs/The Rice Family/Wheeler Family Foundation&Lincoln High School",
     ["Wheeler Family Foundation"]),
    ("FIRST/FIRST Robotics/First Citizens Bank&Lincoln High School", ["First Citizens Bank"]),
    ("", []),
    (None, []),
])
def test_extract_sponsors(raw, expected):
    assert extract_sponsors(raw) == expected


def test_same_company_spelled_differently_matches():
    assert company_key("The Boeing Company") == company_key("Boeing")
    assert company_key("Raytheon Technologies") == company_key("RTX")
    assert company_key("Acme, Inc.") == company_key("ACME")
    assert company_key("HAAS") == company_key("Gene Haas Foundation") == company_key("Gene Hass")
    assert company_key("Boeing") != company_key("Boston Scientific")


def test_every_hand_entered_company_matches_its_live_name():
    # Regression test: our display name "RTX (Raytheon)" didn't match its own
    # key, so the industry typed into known_companies.csv was ignored.
    known = live.load_known_companies("data/known_companies.csv")
    rows = live.build_rows([team(1, "Raytheon Technologies/Boeing&A High School")], known)
    industry = {r["name"]: r["industry"] for r in rows}
    assert industry["Boeing"] == "aerospace"
    assert industry["RTX (Raytheon)"] == "defense"


def test_company_sizes_reach_the_score():
    known = live.load_known_companies("data/known_companies.csv")
    rows = live.build_rows([team(1, "The Boeing Company/Tiny Shop&A High School")], known)
    size = {r["name"]: r["employee_count"] for r in rows}
    assert int(size["Boeing"]) > 100000
    assert size["Tiny Shop"] == ""  # unknown stays unknown


def test_distance():
    assert miles_from_home(team(1, "")) == 0
    assert 2400 < miles_from_home(team(1, "", "New York", "New York", "10001")) < 2500
    # no ZIP: falls back to the city
    assert 5 < miles_from_home(team(1, "", "Torrance", "California", None)) < 30
    assert miles_from_home(team(1, "", "Nowhereville", "California", None)) is None
    assert miles_from_home(team(1, "", "Toronto", "Ontario", "M5V 2T6", "Canada")) is None


def test_build_rows_merges_teams_and_uses_nearest():
    rows = live.build_rows([
        team(10, "The Boeing Company&A High School", "Seattle", "Washington", "98101"),
        team(11, "Boeing&B High School", "Torrance", "California", "90501"),
        team(12, "Maple Robotics&C High School", "Toronto", "Ontario", "M5V 2T6", "Canada"),
        team(1515, "Enterprise&Beverly Hills High School"),
    ], {company_key("Boeing"): {"industry": "aerospace"}})
    by_name = {r["name"]: r for r in rows}
    assert by_name["Boeing"]["teams_sponsored"] == 2
    assert by_name["Boeing"]["distance_miles"] < 30
    assert by_name["Boeing"]["nearest_teams"].startswith("Team 11 ")
    assert by_name["Boeing"]["industry"] == "aerospace"
    assert by_name["Maple Robotics"]["distance_tier"] == "international"
    assert "guessed" in by_name["Maple Robotics"]["notes"]
    assert by_name["Enterprise"]["existing_relationship"] == "true"


def test_our_sponsors_are_marked_and_always_included():
    known = live.load_known_companies("data/known_companies.csv")
    rows = live.build_rows([
        team(1515, "Enterprise/BHEF&Beverly Hills High School"),
        team(2, "Gene HASS Foundation&A High School"),
    ], known)
    current = {r["name"] for r in rows if r["current_sponsor"] == "true"}
    assert {"Beverly Hills Education Foundation", "Gene Haas Foundation", "Ohana & Co"} <= current
    enterprise = next(r for r in rows if r["name"] == "Enterprise")
    assert enterprise["current_sponsor"] == "" and "Check whether" in enterprise["notes"]


def test_a_teams_own_booster_group_is_not_a_sponsor():
    code_orange = team(3476, "Boeing/Code Orange Robotics, Inc.&A High School") | {"nickname": "Code Orange"}
    assert [r["name"] for r in live.build_rows([code_orange])] == ["Boeing"]


def test_written_file_loads_back_into_the_ranker(tmp_path):
    path = tmp_path / "live.csv"
    live.write_rows(live.build_rows([team(1, "Boeing&A High School")]), str(path))
    sponsor = load_sponsors(str(path))[0]
    assert (sponsor.distance_miles, sponsor.teams_sponsored) == (0, 1)
    assert "distance_tier" not in sponsor.missing_fields


def test_fetch_keeps_going_past_an_empty_page(monkeypatch):
    monkeypatch.setattr(live, "MIN_TEAMS", 2)
    pages = {"/status": {"current_season": 2026}, "/teams/2026/0": [1], "/teams/2026/2": [2]}
    assert live.fetch_teams("key", get=lambda path, key: pages.get(path, [])) == [1, 2]


def test_bad_download_is_refused():
    with pytest.raises(live.LiveDataError):
        live.fetch_teams("key", 2026, get=lambda path, key: [])


def test_failed_update_keeps_the_old_file(tmp_path, monkeypatch):
    path = tmp_path / "live.csv"
    path.write_text("old data")
    monkeypatch.setenv("TBA_API_KEY", "key")
    monkeypatch.setattr("sys.argv", ["live", "--out", str(path)])

    def broken(*args):
        raise live.LiveDataError("site is down")
    monkeypatch.setattr(live, "fetch_teams", broken)
    assert live.main() == 1
    assert path.read_text() == "old data"


def test_missing_key_is_a_clear_error(monkeypatch, capsys):
    monkeypatch.delenv("TBA_API_KEY", raising=False)
    monkeypatch.setattr("sys.argv", ["live"])
    assert live.main() == 1
    assert "TBA_API_KEY" in capsys.readouterr().err


def test_closer_scores_higher():
    scores = [score_sponsor(Sponsor(name="X", distance_miles=m)).total_score
              for m in (25, 75, 200, 500, 2500)]
    assert scores == sorted(scores, reverse=True) and len(set(scores)) == 5


def test_ties_go_to_the_closer_company():
    ranked = rank_sponsors([Sponsor(name="Far", distance_miles=20), Sponsor(name="Near", distance_miles=3)])
    assert [r.sponsor.name for r in ranked] == ["Near", "Far"]


def test_more_teams_scores_higher():
    scores = [score_sponsor(Sponsor(name="X", prior_frc_or_stem_support=True,
                                    teams_sponsored=n)).total_score for n in (1, 2, 5)]
    assert scores == sorted(scores) and len(set(scores)) == 3
