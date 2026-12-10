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
    r"boosters?|pta|ptsa|ptso|4-h|usc-mesa|neighborhood group|fundrais\w*|anonymous)\b",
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
_ALIASES = {
    "raytheon": "RTX (Raytheon)",
    "raytheon technologies": "RTX (Raytheon)",
    "raytheon space and airborne systems": "RTX (Raytheon)",
    "raytheon missiles and defense": "RTX (Raytheon)",
    "rtx": "RTX (Raytheon)",
    "rtx raytheon": "RTX (Raytheon)",  # our own display name has to match too
    "boeing": "Boeing",
    "bhef": "Beverly Hills Education Foundation",
    "gene hass foundation": "Gene Haas Foundation",
    "gene haas foundation": "Gene Haas Foundation",
}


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
        if looks_like_school(right) or (is_last and not spaced):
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
