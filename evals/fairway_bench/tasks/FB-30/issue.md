# Refactor: reference data out of Python code

The flag white/grey/black lists and the high-risk port list are Python sets in
`rules/flags.py` and `rules/ports.py`. The compliance team maintains these lists
and wants to review changes as data, not code.

Please move them into a JSON file shipped inside the package, loaded by a new
module **`risk_api.reference`**:

- `reference.json` in the `risk_api/reference/` package directory (it must be
  readable with `importlib.resources`, so it works from an installed wheel).
- `load_reference() -> ReferenceData`, loaded once and cached;
  `ReferenceData` is a frozen dataclass with `white_flags`, `grey_flags`,
  `black_flags` and `high_risk_ports` as `frozenset[str]`.
- `classify_flag`, `is_high_risk_port` and `HIGH_RISK_PORTS` keep working as
  today and read from it. No behaviour or API change.
