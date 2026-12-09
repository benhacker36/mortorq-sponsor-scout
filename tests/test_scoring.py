import pytest

from sponsor_scout.models import Sponsor
from sponsor_scout.scoring import (
    score_sponsor,
    rank_sponsors,
    validate_weights,
    InvalidWeightsError,
    DEFAULT_WEIGHTS,
)


def test_default_weights_are_valid():
    # Guards against a classic float trap: 0.30 + 0.25 + 0.20 + 0.15 + 0.10
    # is 0.9999999999999999 in float math, not exactly 1.0. That's why
    # validate_weights() compares with a tolerance instead of `== 1.0`.
    # If someone "simplifies" it to exact equality, this test fails.
    validate_weights(DEFAULT_WEIGHTS)  # should not raise


def test_validate_weights_rejects_wrong_keys():
    with pytest.raises(InvalidWeightsError):
        validate_weights({"industry_fit": 1.0})


def test_validate_weights_rejects_bad_total():
    bad = dict(DEFAULT_WEIGHTS)
    bad["industry_fit"] = 0.9  # now sums to way more than 1.0
    with pytest.raises(InvalidWeightsError):
        validate_weights(bad)


def test_strong_sponsor_scores_high():
    sponsor = Sponsor(
        name="Great Fit Co",
        industry="aerospace",
        distance_tier="local",
        employee_count=200,
        prior_frc_or_stem_support=True,
        existing_relationship=True,
    )
    scored = score_sponsor(sponsor)
    assert scored.total_score > 85


def test_weak_sponsor_scores_low():
    sponsor = Sponsor(
        name="Bad Fit Co",
        industry="retail",  # not aligned or adjacent
        distance_tier="national",
        employee_count=5000,
        prior_frc_or_stem_support=False,
        existing_relationship=False,
    )
    scored = score_sponsor(sponsor)
    assert scored.total_score < 35


def test_missing_fields_get_neutral_score_not_zero():
    sponsor = Sponsor(name="Mystery Co")  # nothing else filled in
    scored = score_sponsor(sponsor)
    # All factors neutral (5.0/10) -> total should be exactly 50.0, not 0.
    assert scored.total_score == 50.0


def test_rationale_mentions_missing_fields():
    sponsor = Sponsor(name="Mystery Co")
    sponsor.mark_missing("industry")
    scored = score_sponsor(sponsor)
    assert "industry" in scored.rationale


def test_rationale_has_no_weakest_factor_when_all_scores_tied():
    # Regression test: a sponsor that scores 10/10 on every factor used to
    # get a rationale like "Weakest factor: Existing relationship (10/10)"
    # because the old code picked "weakest" by weighted contribution
    # (lowest weight) instead of raw score. A perfect score should never
    # be described as a weak point.
    sponsor = Sponsor(
        name="Perfect Co", industry="aerospace", distance_tier="local",
        employee_count=300, prior_frc_or_stem_support=True,
        existing_relationship=True,
    )
    scored = score_sponsor(sponsor)
    assert "Weakest factor" not in scored.rationale


def test_rationale_weakest_factor_uses_raw_score_not_weight():
    # Industry fit (weight 0.30) and relationship (weight 0.10) are both
    # low here, but industry fit should NOT be called "weakest" just
    # because relationship has a smaller weight -- raw score should win.
    sponsor = Sponsor(
        name="Mixed Co", industry="retail", distance_tier="local",
        employee_count=200, prior_frc_or_stem_support=True,
        existing_relationship=True,
    )
    scored = score_sponsor(sponsor)
    assert "Weakest factor: Industry fit" in scored.rationale


def test_rank_sponsors_orders_descending():
    strong = Sponsor(
        name="Strong", industry="aerospace", distance_tier="local",
        employee_count=200, prior_frc_or_stem_support=True,
        existing_relationship=True,
    )
    weak = Sponsor(
        name="Weak", industry="retail", distance_tier="national",
        employee_count=5000, prior_frc_or_stem_support=False,
        existing_relationship=False,
    )
    ranked = rank_sponsors([weak, strong])
    assert ranked[0].sponsor.name == "Strong"
    assert ranked[1].sponsor.name == "Weak"


def test_custom_weights_change_outcome():
    # A sponsor with no track record but huge headcount should rank higher
    # when giving_capacity is weighted heavily, and lower when it isn't.
    sponsor = Sponsor(
        name="Big But Cold", industry="retail", distance_tier="national",
        employee_count=10000, prior_frc_or_stem_support=False,
        existing_relationship=False,
    )
    capacity_heavy_weights = {
        "industry_fit": 0.05,
        "prior_support": 0.05,
        "proximity": 0.05,
        "giving_capacity": 0.80,
        "relationship": 0.05,
    }
    default_score = score_sponsor(sponsor, DEFAULT_WEIGHTS).total_score
    capacity_score = score_sponsor(sponsor, capacity_heavy_weights).total_score
    assert capacity_score > default_score
