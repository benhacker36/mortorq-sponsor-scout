"""Works out how far an FRC team is from MorTorq, without using the internet.

The zipcodes package ships with a ZIP code -> latitude/longitude table, so
this keeps working offline. It only covers the US.
"""

import math
from functools import lru_cache
from typing import Optional, Tuple

import zipcodes

HOME_ZIP = "90212"  # Beverly Hills High School
US_NAMES = {"usa", "us", "united states", "united states of america"}


def is_us(country: Optional[str]) -> bool:
    return (country or "").strip().lower() in US_NAMES


@lru_cache(maxsize=None)
def _zip_location(zip5: str) -> Optional[Tuple[float, float]]:
    if not (len(zip5) == 5 and zip5.isdigit()):
        return None
    for match in zipcodes.matching(zip5):
        return float(match["lat"]), float(match["long"])
    return None


@lru_cache(maxsize=None)
def _city_location(city: str, state: str) -> Optional[Tuple[float, float]]:
    matches = zipcodes.filter_by(city=city, state=state)
    if not matches:
        return None
    return float(matches[0]["lat"]), float(matches[0]["long"])


def miles_between(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    """Straight-line miles over the Earth's surface (haversine formula)."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * 3958.8 * math.asin(math.sqrt(h))


def miles_from_home(team: dict) -> Optional[int]:
    """Miles from MorTorq to a team, or None if we can't tell."""
    if not is_us(team.get("country")):
        return None
    spot = _zip_location(str(team.get("postal_code") or "").strip()[:5])
    if spot is None:
        spot = _city_location((team.get("city") or "").strip().title(), STATE_CODES.get(
            (team.get("state_prov") or "").strip().lower(), (team.get("state_prov") or "").strip().upper()))
    if spot is None:
        return None
    return round(miles_between(_zip_location(HOME_ZIP), spot))


# The Blue Alliance spells states out ("California"); zipcodes wants "CA".
STATE_CODES = {name.lower(): code for code, name in (pair.split(":") for pair in (
    "AL:Alabama AK:Alaska AZ:Arizona AR:Arkansas CA:California CO:Colorado CT:Connecticut "
    "DE:Delaware FL:Florida GA:Georgia HI:Hawaii ID:Idaho IL:Illinois IN:Indiana IA:Iowa "
    "KS:Kansas KY:Kentucky LA:Louisiana ME:Maine MD:Maryland MA:Massachusetts MI:Michigan "
    "MN:Minnesota MS:Mississippi MO:Missouri MT:Montana NE:Nebraska NV:Nevada "
    "NH:New_Hampshire NJ:New_Jersey NM:New_Mexico NY:New_York NC:North_Carolina "
    "ND:North_Dakota OH:Ohio OK:Oklahoma OR:Oregon PA:Pennsylvania RI:Rhode_Island "
    "SC:South_Carolina SD:South_Dakota TN:Tennessee TX:Texas UT:Utah VT:Vermont VA:Virginia "
    "WA:Washington WV:West_Virginia WI:Wisconsin WY:Wyoming DC:District_of_Columbia"
).replace("_", "\x01").split())}
STATE_CODES = {name.replace("\x01", " "): code for name, code in STATE_CODES.items()}
