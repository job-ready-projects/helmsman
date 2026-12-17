# Handle "position not available" AIS reports

AIS transponders send latitude **91** and longitude **181** when they have no
GPS fix. ais-ingest currently treats that as a real position (somewhere off the
map), so a moored vessel whose GPS drops out briefly "departs" its port and we
record a port call that ended early.

Please reject reports whose position is not usable: latitude outside
[-90, 90] or longitude outside [-180, 180] (which covers 91/181). They count as
rejected in `IngestStats.Rejected` and don't affect port-call detection.
Positions exactly on the boundary (for example -90, 180) are valid.
