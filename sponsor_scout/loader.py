"""Loads sponsor-lead data from a CSV file into Sponsor objects.

Real-world input is never clean. This module is deliberately defensive:
- A completely empty file raises a clear error instead of silently
  returning an empty ranking (an empty output could be mistaken for
  "everyone scored zero").
- A row missing its required `name` field is skipped and logged, not
  crashed on.
- Duplicate sponsor names (same company entered twice, e.g. from two
  different outreach spreadsheets) are merged, keeping the row with
  more fields filled in rather than silently dropping one.
"""

import csv
from dataclasses import fields
from typing import List, Tuple

from .models import Sponsor

REQUIRED_FIELD = "name"
VALID_DISTANCE_TIERS = {"local", "regional", "national", "international"}
BOOL_TRUE_STRINGS = {"true", "yes", "y", "1"}
BOOL_FALSE_STRINGS = {"false", "no", "n", "0"}


class EmptySponsorFileError(ValueError):
    """Raised when a sponsor CSV has no usable data rows."""


def _parse_bool(raw: str):
    if raw is None or raw.strip() == "":
        return None
    val = raw.strip().lower()
    if val in BOOL_TRUE_STRINGS:
        return True
    if val in BOOL_FALSE_STRINGS:
        return False
    return None  # unrecognized value treated as "unknown", not False


def _parse_int(raw: str):
    if raw is None or raw.strip() == "":
        return None
    try:
        return int(raw.strip())
    except ValueError:
        return None


def _row_to_sponsor(row: dict) -> Tuple[Sponsor, list]:
    """Builds a Sponsor from one CSV row, tracking which fields were unusable."""
    missing = []

    name = (row.get("name") or "").strip()

    industry = (row.get("industry") or "").strip().lower() or None
    if industry is None:
        missing.append("industry")

    city = (row.get("city") or "").strip() or None
    if city is None:
        missing.append("city")

    distance_miles = _parse_int(row.get("distance_miles"))
    distance_tier = (row.get("distance_tier") or "").strip().lower() or None
    if distance_tier not in VALID_DISTANCE_TIERS:
        distance_tier = None
        if distance_miles is None:  # either one is enough to score distance
            missing.append("distance_tier")

    employee_count = _parse_int(row.get("employee_count"))
    if employee_count is None:
        missing.append("employee_count")

    prior_support = _parse_bool(row.get("prior_frc_or_stem_support"))
    if prior_support is None:
        missing.append("prior_frc_or_stem_support")

    existing_relationship = _parse_bool(row.get("existing_relationship"))
    if existing_relationship is None:
        missing.append("existing_relationship")

    sponsor = Sponsor(
        name=name,
        industry=industry,
        city=city,
        distance_tier=distance_tier,
        employee_count=employee_count,
        prior_frc_or_stem_support=prior_support,
        existing_relationship=existing_relationship,
        notes=(row.get("notes") or "").strip(),
        distance_miles=distance_miles,
        teams_sponsored=_parse_int(row.get("teams_sponsored")),
        nearest_teams=(row.get("nearest_teams") or "").strip(),
        website=(row.get("website") or "").strip(),
        current_sponsor=_parse_bool(row.get("current_sponsor")) is True,
    )
    return sponsor, missing


def _filled_field_count(sponsor: Sponsor) -> int:
    """Used to pick a winner when the same sponsor name appears twice."""
    count = 0
    for f in fields(sponsor):
        if f.name in ("name", "missing_fields", "notes"):
            continue
        if getattr(sponsor, f.name) not in (None, ""):
            count += 1
    return count


def load_sponsors(csv_path: str) -> List[Sponsor]:
    """Reads a sponsor-lead CSV and returns a de-duplicated list of Sponsors.

    Raises EmptySponsorFileError if the file has no rows with a usable name.
    Rows missing the `name` field are skipped silently (there is nothing
    useful to rank without one); everything else is best-effort.
    """
    sponsors_by_key: dict = {}
    skipped_no_name = 0
    total_rows = 0

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            total_rows += 1
            sponsor, missing = _row_to_sponsor(row)

            if not sponsor.name:
                skipped_no_name += 1
                continue

            for field_name in missing:
                sponsor.mark_missing(field_name)

            key = sponsor.name.strip().lower()
            if key in sponsors_by_key:
                existing = sponsors_by_key[key]
                # Keep whichever row has more usable fields filled in.
                if _filled_field_count(sponsor) > _filled_field_count(existing):
                    sponsors_by_key[key] = sponsor
            else:
                sponsors_by_key[key] = sponsor

    if not sponsors_by_key:
        raise EmptySponsorFileError(
            f"No usable sponsor rows found in {csv_path} "
            f"({total_rows} row(s) read, {skipped_no_name} missing a name)."
        )

    return list(sponsors_by_key.values())
