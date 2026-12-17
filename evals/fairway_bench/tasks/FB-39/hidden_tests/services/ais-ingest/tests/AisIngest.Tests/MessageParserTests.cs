using static AisIngest.Tests.Fixtures;

namespace AisIngest.Tests;

public class MessageParserTests
{
    [Fact]
    public void Parses_a_valid_position_report()
    {
        var ok = MessageParser.TryParse(Json(RtmLat, RtmLon, 0.2, "2026-05-01T10:00:00Z"), out var msg);

        Assert.True(ok);
        Assert.NotNull(msg);
        Assert.Equal(Imo, msg.Imo);
        Assert.Equal(0.2, msg.SpeedKnots);
        Assert.Equal(new DateTimeOffset(2026, 5, 1, 10, 0, 0, TimeSpan.Zero), msg.Timestamp);
    }

    [Theory]
    [InlineData(91, 4.1)]
    [InlineData(51.9, 181)]
    [InlineData(91, 181)]
    [InlineData(-90.5, 4.1)]
    [InlineData(51.9, -180.5)]
    public void Rejects_unavailable_or_out_of_range_positions(double lat, double lon) =>
        Assert.False(MessageParser.TryParse(Json(lat, lon, 0.1, "2026-05-01T10:00:00Z"), out _));

    [Fact]
    public void Accepts_positions_on_the_valid_boundary() =>
        Assert.True(MessageParser.TryParse(Json(-90, 180, 0.1, "2026-05-01T10:00:00Z"), out _));

    [Fact]
    public void Rejects_oversized_payloads_even_if_valid_json()
    {
        var padding = new string('x', MessageParser.MaxMessageBytes);
        var raw = Json(RtmLat, RtmLon, 0.1, "2026-05-01T10:00:00Z").TrimEnd('}') + $$""","note":"{{padding}}"}""";

        Assert.False(MessageParser.TryParse(raw, out _));
    }

    [Theory]
    [InlineData("24412345")]
    [InlineData("2441234567")]
    [InlineData("24412345X")]
    [InlineData("２４４１２３４５６")]
    [InlineData("244 12345")]
    public void Rejects_malformed_mmsi(string mmsi)
    {
        var raw = Json(RtmLat, RtmLon, 0.1, "2026-05-01T10:00:00Z").Replace("244123456", mmsi, StringComparison.Ordinal);

        Assert.False(MessageParser.TryParse(raw, out _));
    }

    [Theory]
    [InlineData("not json")]
    [InlineData("{}")]
    [InlineData("""{"messageId":"m1","mmsi":"244123456","lat":51.9,"lon":4.1,"sog":0.1,"timestamp":"2026-05-01T10:00:00Z"}""")]
    [InlineData("""{"messageId":"m1","mmsi":"244123456","imo":"9074729","lat":51.9,"lon":4.1,"sog":0.1,"timestamp":"2026-05-01T10:00:00Z"}""")]
    public void Rejects_malformed_or_incomplete_payloads(string raw)
    {
        Assert.False(MessageParser.TryParse(raw, out var msg));
        Assert.Null(msg);
    }
}
