import re
from importlib.resources import files

from risk_api.reference import ReferenceData, load_reference


def test_reference_file_ships_inside_the_package() -> None:
    assert files("risk_api.reference").joinpath("reference.json").is_file()


def test_reference_is_loaded_once() -> None:
    assert load_reference() is load_reference()
    assert isinstance(load_reference(), ReferenceData)


def test_flag_lists_are_disjoint_iso_codes() -> None:
    ref = load_reference()
    lists = (ref.white_flags, ref.grey_flags, ref.black_flags)
    assert all(re.fullmatch(r"[A-Z]{2}", code) for codes in lists for code in codes)
    assert not (ref.white_flags & ref.grey_flags)
    assert not (ref.white_flags & ref.black_flags)
    assert not (ref.grey_flags & ref.black_flags)


def test_high_risk_ports_are_locodes() -> None:
    ports = load_reference().high_risk_ports
    assert "IRBND" in ports
    assert all(re.fullmatch(r"[A-Z]{2}[A-Z0-9]{3}", p) for p in ports)
