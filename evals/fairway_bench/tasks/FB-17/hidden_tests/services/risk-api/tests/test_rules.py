from datetime import date

import pytest

from risk_api.rules.flags import FlagList, classify_flag
from risk_api.rules.imo import is_valid_imo
from risk_api.rules.scoring import (
    RiskBand,
    SanctionsRecord,
    VesselSnapshot,
    age_factor,
    band_for,
    detention_factor,
    port_call_factor,
    score_vessel,
)

AS_OF = date(2026, 6, 30)


@pytest.mark.parametrize("imo", [9074729, 9321483])
def test_valid_imo_numbers(imo: int) -> None:
    assert is_valid_imo(imo)


@pytest.mark.parametrize("imo", [9074728, 123456, 12345678, 0, -9074729])
def test_invalid_imo_numbers(imo: int) -> None:
    assert not is_valid_imo(imo)


@pytest.mark.parametrize(
    ("flag", "expected"),
    [
        ("DK", FlagList.WHITE),
        ("pa", FlagList.GREY),
        (" KM ", FlagList.BLACK),
        ("ZZ", FlagList.UNKNOWN),
    ],
)
def test_classify_flag(flag: str, expected: FlagList) -> None:
    assert classify_flag(flag) is expected


@pytest.mark.parametrize(
    ("built", "points"),
    [(2026, 0), (2022, 0), (2021, 5), (2012, 5), (2011, 12), (2002, 12), (2001, 20), (1980, 20)],
)
def test_age_factor_boundaries(built: int, points: int) -> None:
    assert age_factor(built, AS_OF).points == points


def test_age_factor_ignores_future_build_year() -> None:
    assert age_factor(2030, AS_OF).points == 0


def test_detentions_outside_window_do_not_count() -> None:
    dates = (date(2026, 1, 10), date(2020, 1, 10), date(2027, 1, 1))
    assert detention_factor(dates, AS_OF).points == 10


def test_detention_points_are_capped() -> None:
    dates = tuple(date(2025, m, 1) for m in range(1, 6))
    assert detention_factor(dates, AS_OF).points == 25


def test_port_calls_count_only_recent_high_risk() -> None:
    calls = (
        ("IRBND", date(2026, 5, 1)),
        ("irbnd", date(2026, 4, 1)),
        ("NLRTM", date(2026, 5, 1)),
        ("SYLTK", date(2024, 5, 1)),
    )
    assert port_call_factor(calls, AS_OF).points == 6


def test_port_call_points_are_capped() -> None:
    calls = tuple(("KPNAM", date(2026, 1, d)) for d in range(1, 11))
    assert port_call_factor(calls, AS_OF).points == 15


def test_sanctions_record_activity() -> None:
    assert SanctionsRecord(date(2025, 1, 1)).active_on(AS_OF)
    assert not SanctionsRecord(date(2027, 1, 1)).active_on(AS_OF)
    assert not SanctionsRecord(date(2025, 1, 1), date(2026, 1, 1)).active_on(AS_OF)


@pytest.mark.parametrize(
    ("score", "band"),
    [
        (0, RiskBand.LOW),
        (24, RiskBand.LOW),
        (25, RiskBand.MEDIUM),
        (49, RiskBand.MEDIUM),
        (50, RiskBand.HIGH),
        (74, RiskBand.HIGH),
        (75, RiskBand.CRITICAL),
        (100, RiskBand.CRITICAL),
    ],
)
def test_band_boundaries(score: int, band: RiskBand) -> None:
    assert band_for(score, sanctioned=False) is band


def test_clean_modern_vessel_scores_zero() -> None:
    result = score_vessel(VesselSnapshot(flag="NO", built_year=2024), AS_OF)
    assert result.score == 0
    assert result.band is RiskBand.LOW
    assert [f.name for f in result.factors] == [
        "flag_state",
        "age",
        "detentions",
        "port_calls",
        "flag_changes",
        "sanctions",
    ]


def test_sanctioned_vessel_is_critical_even_with_low_total() -> None:
    vessel = VesselSnapshot(
        flag="NO", built_year=2024, sanctions=(SanctionsRecord(date(2025, 3, 1)),)
    )
    result = score_vessel(vessel, AS_OF)
    assert result.score == 40
    assert result.band is RiskBand.CRITICAL


def test_score_is_capped_at_100() -> None:
    vessel = VesselSnapshot(
        flag="KM",
        built_year=1990,
        detention_dates=tuple(date(2025, m, 1) for m in range(1, 6)),
        port_calls=tuple(("IRBND", date(2026, 1, d)) for d in range(1, 11)),
        sanctions=(SanctionsRecord(date(2025, 3, 1)),),
    )
    result = score_vessel(vessel, AS_OF)
    assert sum(f.points for f in result.factors) == 125
    assert result.score == 100


def test_two_flag_changes_in_24_months_is_flag_hopping() -> None:
    from risk_api.rules.scoring import flag_change_factor

    assert flag_change_factor((date(2025, 9, 1),), AS_OF).points == 0
    assert flag_change_factor((date(2025, 9, 1), date(2026, 2, 1)), AS_OF).points == 10
    assert flag_change_factor((date(2023, 1, 1), date(2026, 2, 1)), AS_OF).points == 0


def test_flag_changes_after_as_of_do_not_count() -> None:
    from risk_api.rules.scoring import flag_change_factor

    later = (date(2026, 8, 1), date(2026, 9, 1))
    assert flag_change_factor(later, AS_OF).points == 0
    assert flag_change_factor((date(2026, 1, 1), *later), AS_OF).points == 0
