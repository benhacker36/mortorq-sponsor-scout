"""Weighted-sum scoring for sponsor leads.

Why weighted-sum and not a rules/tiering system or an ML model: see
DESIGN.md for the full comparison. Short version: with ~20-50 leads and no
historical "did they actually sponsor us" labels to train on, an ML model
would be fitting noise. A pure if/else tiering system is harder to tune
and to explain in a review ("why is this one tier 2 and not tier 3?").
A transparent weighted sum lets every score be justified as a sum of
named, inspectable parts.

Each factor is normalized to 0-10 before weighting, so the weights below
are directly comparable as "how much this factor matters" rather than
being tangled up with unit differences (dollars vs. miles vs. headcount).
"""

from dataclasses import dataclass
from typing import Dict, List

from .models import Sponsor, ALIGNED_INDUSTRIES, ADJACENT_INDUSTRIES

# Must sum to 1.0 -- enforced in validate_weights() rather than assumed,
# because a silent typo here (weights that sum to 0.9 or 1.1) would make
# every score quietly wrong in a way that's easy to miss by eye.
DEFAULT_WEIGHTS = {
    "industry_fit": 0.30,
    "prior_support": 0.25,
    "proximity": 0.20,
    "giving_capacity": 0.15,
    "relationship": 0.10,
}

NEUTRAL_SCORE = 5.0  # out of 10 -- used when a field is missing


class InvalidWeightsError(ValueError):
    pass


def validate_weights(weights: Dict[str, float]) -> None:
    expected_keys = set(DEFAULT_WEIGHTS.keys())
    if set(weights.keys()) != expected_keys:
        raise InvalidWeightsError(
            f"Weights must define exactly {sorted(expected_keys)}, "
            f"got {sorted(weights.keys())}"
        )
    total = sum(weights.values())
    if abs(total - 1.0) > 1e-6:
        raise InvalidWeightsError(
            f"Weights must sum to 1.0, got {total:.4f}: {weights}"
        )


def _score_industry_fit(sponsor: Sponsor) -> float:
    if sponsor.industry is None:
        return NEUTRAL_SCORE
    if sponsor.industry in ALIGNED_INDUSTRIES:
        return 10.0
    if sponsor.industry in ADJACENT_INDUSTRIES:
        return 6.0
    return 2.0


def _score_prior_support(sponsor: Sponsor) -> float:
    if sponsor.prior_frc_or_stem_support is None:
        return NEUTRAL_SCORE
    if not sponsor.prior_frc_or_stem_support:
        return 1.0
    # Live data tells us how many FRC teams they back. Every live company
    # backs at least one, so a plain yes/no would give them all the same score.
    if sponsor.teams_sponsored is None or sponsor.teams_sponsored >= 5:
        return 10.0
    return 8.0 if sponsor.teams_sponsored >= 2 else 6.0


def _score_proximity(sponsor: Sponsor) -> float:
    """Closer is better. Real miles win over the hand-typed tier."""
    if sponsor.distance_miles is not None:
        for limit, score in ((25, 10.0), (75, 8.0), (200, 6.0), (500, 4.0)):
            if sponsor.distance_miles <= limit:
                return score
        return 2.0
    if sponsor.distance_tier is None:
        return NEUTRAL_SCORE
    return {"local": 10.0, "regional": 6.0, "national": 2.0,
            "international": 1.0}[sponsor.distance_tier]


def _score_giving_capacity(sponsor: Sponsor) -> float:
    """Employee count as a rough proxy for ability to give.

    This is explicitly a proxy, not a measure of actual budget -- a 40-person
    engineering firm that loves STEM outreach can out-give a 2,000-person
    company with no local presence. It's weighted lowest (0.15) on purpose
    because of that. See DESIGN.md "Known limitations."
    """
    if sponsor.employee_count is None:
        return NEUTRAL_SCORE
    n = sponsor.employee_count
    if n < 10:
        return 2.0
    if n < 50:
        return 5.0
    if n < 250:
        return 8.0
    return 10.0


def _score_relationship(sponsor: Sponsor) -> float:
    if sponsor.existing_relationship is None:
        return NEUTRAL_SCORE
    return 10.0 if sponsor.existing_relationship else 3.0


_FACTOR_SCORERS = {
    "industry_fit": _score_industry_fit,
    "prior_support": _score_prior_support,
    "proximity": _score_proximity,
    "giving_capacity": _score_giving_capacity,
    "relationship": _score_relationship,
}

_FACTOR_LABELS = {
    "industry_fit": "Industry fit",
    "prior_support": "Prior FRC/STEM support",
    "proximity": "Geographic proximity",
    "giving_capacity": "Giving capacity (company size)",
    "relationship": "Existing relationship",
}


@dataclass
class ScoredSponsor:
    sponsor: Sponsor
    total_score: float  # 0-100
    factor_scores: Dict[str, float]  # each 0-10, before weighting
    rationale: str


def score_sponsor(sponsor: Sponsor, weights: Dict[str, float] = None) -> ScoredSponsor:
    weights = weights or DEFAULT_WEIGHTS
    validate_weights(weights)

    factor_scores = {
        factor: scorer(sponsor) for factor, scorer in _FACTOR_SCORERS.items()
    }

    # Weighted sum of 0-10 factors, scaled to a 0-100 total.
    total = sum(factor_scores[f] * weights[f] for f in factor_scores) * 10

    rationale = _build_rationale(sponsor, factor_scores, weights)

    return ScoredSponsor(
        sponsor=sponsor,
        total_score=round(total, 1),
        factor_scores=factor_scores,
        rationale=rationale,
    )


def _build_rationale(sponsor: Sponsor, factor_scores: Dict[str, float],
                      weights: Dict[str, float]) -> str:
    # NOTE: this originally picked "strongest"/"weakest" by weighted
    # contribution (factor_score * weight). That produced nonsense output
    # for a sponsor who scored 10/10 on every factor: the lowest-weighted
    # factor (existing_relationship, weight 0.10) still got labeled
    # "Weakest factor: Existing relationship (10/10)" -- a perfect score
    # described as the weakest thing about the sponsor. Found this by
    # running the CLI against sample_sponsors.csv, not from a unit test
    # (the unit tests all used mixed scores, so the all-10s case never
    # came up). Fixed by ranking factors on their raw 0-10 score, which is
    # what a human actually means by "strongest/weakest factor", and by
    # not calling out a "weakest" factor at all when every factor is tied.
    best = max(factor_scores, key=factor_scores.get)
    worst = min(factor_scores, key=factor_scores.get)

    parts = [f"Strongest factor: {_FACTOR_LABELS[best]} ({factor_scores[best]:.0f}/10)."]
    if factor_scores[worst] < factor_scores[best]:
        parts.append(f"Weakest factor: {_FACTOR_LABELS[worst]} ({factor_scores[worst]:.0f}/10).")
    # city isn't scored, so a blank one doesn't make the score less certain.
    unscored = [f for f in sponsor.missing_fields if f != "city"]
    if unscored:
        parts.append(
            f"Scored with neutral defaults for missing: {', '.join(unscored)}."
        )
    return " ".join(parts)


def rank_sponsors(sponsors: List[Sponsor], weights: Dict[str, float] = None) -> List[ScoredSponsor]:
    scored = [score_sponsor(s, weights) for s in sponsors]
    # Ties go to whoever is closer. Unknown distance goes last.
    return sorted(scored, key=lambda s: (
        -s.total_score,
        float("inf") if s.sponsor.distance_miles is None else s.sponsor.distance_miles,
    ))
