"""Pulls company names out of an FRC team's official name.

FIRST builds a team's official name by gluing its sponsors and school
together, for example:

    The Boeing Company/Raytheon Technologies/Moog&South High School

Sponsors are separated by "/" and the school comes after "&". The catch is
that "&" also shows up inside real company names ("Loza & Loza LLP"), so we
can't just split on every "&".
"""

import re
from typing import List

# Companies with a tight "&" in their own name. Protected before splitting.
_AMPERSAND_NAMES = ["AT&T", "P&G", "S&P", "Johnson&Johnson", "B&H", "R&D"]
_PLACEHOLDER = "\x00"

_SCHOOL = re.compile(
    r"\b(high|middle|elementary|charter|preparatory|prep|magnet)\b.*\b(school|schools|academy)\b"
    r"|\b(school|schools|academy|academies|college|university|universities|isd|lyc[eé]e)\b"
    r"|\bh\.?s\.?$|\b\w*usd\b|learning (center|centre|ctr)",
    re.IGNORECASE,
)

# Things that fund teams but aren't companies you can pitch.
_NOT_A_COMPANY = re.compile(
    r"\b(nasa|dod|dodstem|department of|city of|county of|state of|government|grants?|"
    r"school district|education(al)? foundation|career (and |& )?technical education|cte|"
    r"boosters?|friends of|in memory of|memory of|memorial|the (dogs?|cats?)|"
    r"national aeronautics and space administration|dow ?stem|ministry of|workforce commission|"
    r"pta|ptsa|ptso|4-h|usc-mesa|neighborhood group|fundrais\w*|anonymous)\b"
    r"|\b(family|families)$|^first$|^first (robotics|washington|in )",
    re.IGNORECASE,
)

# These only disqualify a name made of nothing else, so "Family Friends" is
# dropped but "Community Bank" and "Smith Family Dentistry" are kept.
_GENERIC_WORDS = {
    "family", "families", "friends", "parent", "parents", "alumni", "donor", "donors",
    "community", "communities", "individual", "individuals", "local", "businesses",
    "team", "mentors", "supporters", "members", "sponsors", "our", "the", "and", "of",
}

_SUFFIXES = {"inc", "llc", "llp", "corp", "corporation", "co", "company", "ltd", "limited"}

# Same company, different spellings. Key is the cleaned-up name.
_SPELLINGS = {
    "RTX (Raytheon)": ["raytheon", "raytheon technologies", "raytheon space and airborne systems",
                       "raytheon missiles and defense", "raytheon intelligence and space",
                       "raytheon rtx", "rtx", "rtx raytheon"],
    "Boeing": ["boeing"],
    "Beverly Hills Education Foundation": ["bhef"],
    # Haas Automation is grouped in on purpose: its foundation already sponsors
    # us, so nobody should cold-pitch the company by accident.
    "Gene Haas Foundation": ["gene haas foundation", "gene hass foundation", "gene haas foundaiton",
                             "gene haas", "gene hass", "haas", "hass", "haas foundation",
                             "haas automation"],
    "SpaceX": ["spacex", "space x"],
    "Jet Propulsion Laboratory (JPL)": ["jpl", "jet propulsion laboratory",
                                        "jet propulsion laboratory jpl", "nasa jpl"],
    "Online Metals": ["online metals", "onlinemetals", "onlinemetalscom"],
    "General Motors": ["general motors", "gm"],
    "Argosy Foundation": ["argosy foundation", "argosy"],
    "Walt Disney Imagineering": ["walt disney imagineering", "walt disney imagineers"],
    "Moog": ["moog", "moog aircraft group"],
    "Collins Aerospace": ["collins aerospace", "collins aerospace rtx"],
}
_ALIASES = {spelling: name for name, spellings in _SPELLINGS.items() for spelling in spellings}


def looks_like_school(text: str) -> bool:
    return bool(_SCHOOL.search(text))


def is_company(text: str) -> bool:
    """False for schools, government, families and other non-companies."""
    words = re.findall(r"[^\W\d_]+", text.lower())
    if sum(map(len, words)) < 2 or all(w in _GENERIC_WORDS for w in words):
        return False
    return not looks_like_school(text) and not _NOT_A_COMPANY.search(text)


def _drop_school_part(chunk: str, is_last: bool) -> str:
    """Cuts off the '&School' part of one '/'-separated chunk."""
    for match in re.finditer("&", chunk):
        left, right = chunk[: match.start()], chunk[match.end():]
        # "Loza & Loza" has a space on both sides. "Moog&South High" doesn't.
        spaced = left.endswith(" ") and right.startswith(" ")
        generic = all(w in _GENERIC_WORDS for w in right.lower().split())
        if looks_like_school(right) or generic or (is_last and not spaced):
            return left
    return chunk


def extract_sponsors(team_name: str, school_name: str = "") -> List[str]:
    """Returns the company names found in one team's official name."""
    text = team_name or ""
    for name in _AMPERSAND_NAMES:
        text = re.sub(re.escape(name), name.replace("&", _PLACEHOLDER), text, flags=re.IGNORECASE)

    found, seen = [], set()
    chunks = text.split("/")
    for i, chunk in enumerate(chunks):
        name = _drop_school_part(chunk, is_last=i == len(chunks) - 1)
        name = " ".join(name.replace(_PLACEHOLDER, "&").split())
        if not is_company(name) or name.lower() == (school_name or "").strip().lower():
            continue
        key = company_key(name)
        if key not in seen:
            seen.add(key)
            found.append(name)
    return found


def _clean(name: str) -> str:
    words = re.sub(r"[^\w\s]", "", name.lower().replace("&", " and ")).split()
    if len(words) > 1 and words[0] == "the":
        words = words[1:]
    while len(words) > 1 and words[-1] in _SUFFIXES:
        words = words[:-1]
    return " ".join(words)


def company_key(name: str) -> str:
    """One key per company, so 'The Boeing Company' and 'Boeing' match."""
    cleaned = _clean(name)
    return _ALIASES.get(cleaned, cleaned).lower()


def display_name(name: str) -> str:
    return _ALIASES.get(_clean(name), name)
