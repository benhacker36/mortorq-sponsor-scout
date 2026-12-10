"""Data model for a single prospective sponsor lead."""

from dataclasses import dataclass, field
from typing import Optional


# Industries we consider closely aligned with an FRC robotics team's work.
# Lives here (not buried in scoring.py) so it's easy to find and argue with.
ALIGNED_INDUSTRIES = {
    "aerospace",
    "manufacturing",
    "robotics",
    "engineering",
    "software",
    "automotive",
    "electronics",
    "defense",
}

ADJACENT_INDUSTRIES = {
    "technology",
    "education",
    "energy",
    "construction",
}


@dataclass
class Sponsor:
    """One row of sponsor-lead data, after loading and light cleanup.

    Fields are intentionally optional (except name) because real lead lists
    are messy: a cold lead from a spreadsheet rarely has every column filled
    in. Missing data gets a neutral score rather than crashing the pipeline
    or silently becoming a zero (see scoring.py).
    """

    name: str
    industry: Optional[str] = None
    city: Optional[str] = None
    distance_tier: Optional[str] = None  # local | regional | national | international
    employee_count: Optional[int] = None
    prior_frc_or_stem_support: Optional[bool] = None
    existing_relationship: Optional[bool] = None
    notes: str = ""

    # Only filled in by live data (see live.py). Blank for hand-made CSVs.
    distance_miles: Optional[int] = None  # to the nearest team they sponsor
    teams_sponsored: Optional[int] = None
    nearest_teams: str = ""
    website: str = ""
    current_sponsor: bool = False  # already supports us, so not a lead

    # Filled in after scoring; not part of the raw input.
    missing_fields: list = field(default_factory=list)

    def mark_missing(self, field_name: str) -> None:
        if field_name not in self.missing_fields:
            self.missing_fields.append(field_name)
