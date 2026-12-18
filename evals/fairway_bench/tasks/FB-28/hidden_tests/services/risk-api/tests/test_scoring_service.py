from datetime import date

from risk_api.models import Detention, FlagChange, PortCall, SanctionsHit, Vessel
from risk_api.services.scoring import score_for, snapshot_of, to_response

AS_OF = date(2026, 6, 30)


def _vessel() -> Vessel:
    vessel = Vessel(imo=9321483, name="Moroni Star", flag="KM", built_year=1998)
    vessel.detentions = [Detention(detained_on=date(2025, 11, 3), port="NLRTM", reason="ISM")]
    vessel.port_calls = [PortCall(port="IRBND", arrived_on=date(2026, 3, 14), departed_on=None)]
    vessel.sanctions_hits = [
        SanctionsHit(list_name="EU", listed_on=date(2024, 1, 1), delisted_on=date(2025, 1, 1))
    ]
    vessel.flag_changes = [
        FlagChange(changed_on=date(2025, 9, 1), from_flag="PA", to_flag="KM"),
    ]
    return vessel


def test_snapshot_copies_all_scoring_inputs() -> None:
    snapshot = snapshot_of(_vessel())
    assert snapshot.flag == "KM"
    assert snapshot.detention_dates == (date(2025, 11, 3),)
    assert snapshot.port_calls == (("IRBND", date(2026, 3, 14)),)
    assert len(snapshot.sanctions) == 1
    assert snapshot.flag_change_dates == (date(2025, 9, 1),)


def test_score_for_works_without_a_database() -> None:
    result = score_for(_vessel(), AS_OF)
    assert result.score == 58
    assert result.band.value == "high"


def test_to_response_can_drop_zero_factors() -> None:
    result = score_for(_vessel(), AS_OF)
    full = to_response(9321483, result)
    trimmed = to_response(9321483, result, include_zero=False)
    assert len(full.factors) == 6
    assert [f.name for f in trimmed.factors] == ["flag_state", "age", "detentions", "port_calls"]
    assert trimmed.score == full.score == 58
