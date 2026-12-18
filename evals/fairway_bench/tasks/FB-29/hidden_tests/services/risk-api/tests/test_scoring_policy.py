from dataclasses import replace
from datetime import date

from risk_api.rules.flags import FlagList
from risk_api.rules.scoring import (
    DEFAULT_POLICY,
    RiskBand,
    SanctionsRecord,
    ScoringPolicy,
    VesselSnapshot,
    score_vessel,
)

AS_OF = date(2026, 6, 30)
KM_OLD = VesselSnapshot(flag="KM", built_year=1998, detention_dates=(date(2025, 11, 3),))


def test_default_policy_matches_the_documented_weights() -> None:
    assert dict(DEFAULT_POLICY.flag_points) == {
        FlagList.WHITE: 0,
        FlagList.GREY: 12,
        FlagList.UNKNOWN: 15,
        FlagList.BLACK: 25,
    }
    assert DEFAULT_POLICY.sanctions_points == 40
    assert DEFAULT_POLICY.max_score == 100
    assert score_vessel(KM_OLD, AS_OF).score == 55
    assert score_vessel(KM_OLD, AS_OF, DEFAULT_POLICY) == score_vessel(KM_OLD, AS_OF)


def test_a_custom_policy_changes_weights_and_bands() -> None:
    strict = replace(
        DEFAULT_POLICY,
        points_per_detention=20,
        band_thresholds=((40, RiskBand.CRITICAL), (20, RiskBand.HIGH), (0, RiskBand.LOW)),
    )
    result = score_vessel(KM_OLD, AS_OF, strict)
    assert result.score == 65
    assert result.band is RiskBand.CRITICAL


def test_policy_is_immutable() -> None:
    policy = ScoringPolicy()
    try:
        policy.max_score = 10  # type: ignore[misc]
    except AttributeError:
        pass
    else:
        raise AssertionError("ScoringPolicy should be frozen")


def test_sanctions_stay_critical_under_any_policy() -> None:
    lenient = replace(DEFAULT_POLICY, sanctions_points=0)
    vessel = VesselSnapshot(
        flag="NO", built_year=2024, sanctions=(SanctionsRecord(date(2026, 1, 1)),)
    )
    assert score_vessel(vessel, AS_OF, lenient).band is RiskBand.CRITICAL
