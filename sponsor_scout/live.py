"""Builds the sponsor list from every FRC team on The Blue Alliance.

Usage:
    export TBA_API_KEY=your_key
    python -m sponsor_scout.live

GitHub runs this once a day (see .github/workflows/daily-update.yml).
If anything goes wrong it stops with an error and leaves the last good
file alone, so a bad day can't wipe out the list.
"""

import argparse
import csv
import json
import os
import re
import sys
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from typing import Dict, List

from .distance import is_us, miles_from_home
from .names import company_key, display_name, extract_sponsors

API = "https://www.thebluealliance.com/api/v3"
OUR_TEAM = 1515
MIN_TEAMS = 1000       # a normal season has 3,000+, so fewer means a bad download
MAX_PAGES = 40         # 500 team numbers per page, so up to team 19,999
EMPTY_PAGES_TO_STOP = 4

COLUMNS = [
    "name", "industry", "city", "distance_tier", "distance_miles", "employee_count",
    "prior_frc_or_stem_support", "teams_sponsored", "existing_relationship",
    "current_sponsor", "nearest_teams", "website", "notes",
]

# Only used when the company's own name says what it does.
_INDUSTRY_WORDS = [
    ("aerospace", r"aerospace|aircraft|aviation"),
    ("robotics", r"robotics?|automation"),
    ("electronics", r"electronics?|semiconductors?"),
    ("software", r"software"),
    ("manufacturing", r"manufacturing|machining|machine shop|fabrication"),
    ("automotive", r"automotive|motors"),
    ("engineering", r"engineering|engineers"),
    ("construction", r"construction|contractors"),
    ("energy", r"energy|electric|power"),
]


class LiveDataError(RuntimeError):
    """Raised when the download can't be trusted."""


def _get(path: str, key: str):
    request = urllib.request.Request(
        API + path, headers={"X-TBA-Auth-Key": key, "User-Agent": "mortorq-sponsor-scout"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as e:
        hint = " Check that TBA_API_KEY is right." if e.code in (401, 403) else ""
        raise LiveDataError(f"The Blue Alliance returned error {e.code} for {path}.{hint}") from e
    except (OSError, ValueError) as e:
        raise LiveDataError(f"Couldn't read {path} from The Blue Alliance: {e}") from e


def fetch_teams(key: str, season: int = None, get=_get) -> List[dict]:
    """Downloads every team that competed in the season (default: current)."""
    season = season or get("/status", key)["current_season"]
    teams, empty_in_a_row = [], 0
    for page in range(MAX_PAGES):
        batch = get(f"/teams/{season}/{page}", key)
        teams.extend(batch)
        # Pages go by team number, so one can be empty with more after it.
        empty_in_a_row = 0 if batch else empty_in_a_row + 1
        if empty_in_a_row == EMPTY_PAGES_TO_STOP:
            break
    if len(teams) < MIN_TEAMS:
        raise LiveDataError(
            f"Only got {len(teams)} teams for {season}, expected at least {MIN_TEAMS}. "
            "Keeping the old list.")
    return teams


def guess_industry(name: str) -> str:
    for industry, words in _INDUSTRY_WORDS:
        if re.search(rf"\b({words})\b", name, re.IGNORECASE):
            return industry
    return ""


def load_known_companies(path: str) -> Dict[str, dict]:
    """Facts the team looked up by hand. These always beat a guess."""
    if not os.path.exists(path):
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {company_key(row["name"]): row for row in csv.DictReader(f) if row.get("name")}


def build_rows(teams: List[dict], known: Dict[str, dict] = None) -> List[dict]:
    """Turns a list of teams into one row per company."""
    known = known or {}
    spellings = defaultdict(Counter)
    backed = defaultdict(list)
    for team in teams:
        for name in extract_sponsors(team.get("name"), team.get("school_name")):
            nickname = (team.get("nickname") or "").lower()
            if len(nickname) >= 5 and nickname in name.lower():
                continue  # the team's own booster group, like "Code Orange Robotics, Inc."
            key = company_key(name)
            spellings[key][display_name(name)] += 1
            backed[key].append(team)

    miles = {team["team_number"]: miles_from_home(team) for team in teams}
    rows = []
    for key, its_teams in backed.items():
        name = min(spellings[key], key=lambda n: (-spellings[key][n], n))
        others = [t for t in its_teams if t["team_number"] != OUR_TEAM]
        sponsors_us = len(others) < len(its_teams)
        others.sort(key=lambda t: (
            miles[t["team_number"]] is None, miles[t["team_number"]] or 0, t["team_number"]))

        # A company that only sponsors us is as close as it gets.
        nearest = miles[(others or its_teams)[0]["team_number"]]
        abroad = bool(others) and not any(is_us(t.get("country")) for t in others)
        facts = known.get(key, {})

        relationship = (facts.get("existing_relationship") or "").strip()
        notes = [facts.get("notes") or ""]
        if sponsors_us:
            relationship = "true"
            if facts.get("current_sponsor") != "true":
                notes.append("Listed in our FIRST team name but not on team1515.com. "
                             "Check whether they still sponsor us.")
        industry = (facts.get("industry") or "").strip()
        if not industry and guess_industry(name):
            industry = guess_industry(name)
            notes.append("Industry guessed from the company name.")

        rows.append({
            "name": name,
            "industry": industry,
            "city": facts.get("city") or "",
            "distance_tier": "international" if abroad else "",
            "distance_miles": "" if nearest is None else nearest,
            "employee_count": facts.get("employee_count") or "",
            "prior_frc_or_stem_support": "true",
            "teams_sponsored": len(its_teams),
            "existing_relationship": relationship,
            "current_sponsor": facts.get("current_sponsor") or "",
            "website": facts.get("website") or "",
            "nearest_teams": "; ".join(_describe(t, miles[t["team_number"]]) for t in others[:5]),
            "notes": " ".join(n for n in notes if n),
        })
    # Our own sponsors belong in the report even if no team name mentions them.
    for key, facts in known.items():
        if key not in backed and facts.get("current_sponsor") == "true":
            rows.append({c: facts.get(c) or "" for c in COLUMNS}
                        | {"prior_frc_or_stem_support": "true"})
    return sorted(rows, key=lambda r: r["name"].lower())


def _describe(team: dict, miles) -> str:
    place = ", ".join(p for p in (team.get("city"), team.get("state_prov")) if p)
    away = f", {miles} mi" if miles is not None else ""
    return f"Team {team['team_number']} {team.get('nickname') or ''}".strip() + f" ({place}{away})"


def write_rows(rows: List[dict], path: str) -> None:
    if not rows:
        raise LiveDataError("No sponsors found in the team names. Keeping the old list.")
    # Write to a side file first so a crash can't leave a half-written list.
    temp = path + ".tmp"
    with open(temp, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    os.replace(temp, path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Download FRC sponsors from The Blue Alliance.")
    parser.add_argument("--out", default="data/live_sponsors.csv")
    parser.add_argument("--known", default="data/known_companies.csv")
    parser.add_argument("--season", type=int, help="year to use (default: current season)")
    args = parser.parse_args()

    key = os.environ.get("TBA_API_KEY", "").strip()
    if not key:
        print("Error: TBA_API_KEY isn't set. See README.md for how to get one.", file=sys.stderr)
        return 1
    try:
        teams = fetch_teams(key, args.season)
        rows = build_rows(teams, load_known_companies(args.known))
        write_rows(rows, args.out)
    except LiveDataError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    print(f"Found {len(rows)} companies across {len(teams)} teams. Saved to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
