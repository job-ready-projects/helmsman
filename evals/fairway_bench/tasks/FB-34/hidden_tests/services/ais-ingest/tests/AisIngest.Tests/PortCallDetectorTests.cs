using static AisIngest.Tests.Fixtures;

namespace AisIngest.Tests;

public class PortCallDetectorTests
{
    private readonly PortCallDetector _detector = new(PortCatalog.Default);

    [Fact]
    public void Arrive_then_leave_records_one_port_call()
    {
        Assert.Null(_detector.Process(Msg(SeaLat, SeaLon, 12, "2026-05-01T06:00:00Z")));
        Assert.Null(_detector.Process(Msg(RtmLat, RtmLon, 0.3, "2026-05-01T10:00:00Z")));
        Assert.Null(_detector.Process(Msg(RtmLat, RtmLon, 0.0, "2026-05-02T10:00:00Z")));

        var call = _detector.Process(Msg(SeaLat, SeaLon, 11, "2026-05-03T08:00:00Z"));

        Assert.Equal(new PortCall(Imo, "NLRTM", new DateOnly(2026, 5, 1), new DateOnly(2026, 5, 3)), call);
    }

    [Fact]
    public void Returning_to_the_same_port_is_a_second_port_call()
    {
        var calls = new[]
        {
            _detector.Process(Msg(RtmLat, RtmLon, 0.1, "2026-05-01T10:00:00Z")),
            _detector.Process(Msg(SeaLat, SeaLon, 12, "2026-05-03T10:00:00Z")),
            _detector.Process(Msg(RtmLat, RtmLon, 0.2, "2026-05-10T10:00:00Z")),
            _detector.Process(Msg(SeaLat, SeaLon, 12, "2026-05-12T10:00:00Z")),
        }.OfType<PortCall>().ToList();

        Assert.Equal(
            [
                new PortCall(Imo, "NLRTM", new DateOnly(2026, 5, 1), new DateOnly(2026, 5, 3)),
                new PortCall(Imo, "NLRTM", new DateOnly(2026, 5, 10), new DateOnly(2026, 5, 12)),
            ],
            calls);
    }

    [Fact]
    public void Passing_through_a_port_area_at_speed_is_not_a_port_call()
    {
        _detector.Process(Msg(RtmLat, RtmLon, 9.5, "2026-05-01T10:00:00Z"));
        Assert.Null(_detector.Process(Msg(SeaLat, SeaLon, 11, "2026-05-01T12:00:00Z")));
    }

    [Fact]
    public void Vessels_are_tracked_independently()
    {
        _detector.Process(Msg(RtmLat, RtmLon, 0.1, "2026-05-01T10:00:00Z", imo: 9074729));
        _detector.Process(Msg(SeaLat, SeaLon, 10, "2026-05-01T11:00:00Z", imo: 9321483));

        var call = _detector.Process(Msg(SeaLat, SeaLon, 10, "2026-05-04T10:00:00Z", imo: 9074729));

        Assert.Equal("NLRTM", call?.Locode);
    }
}
