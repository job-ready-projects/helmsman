namespace AisIngest.Tests;

public class GeoTests
{
    [Fact]
    public void Distance_to_self_is_zero() =>
        Assert.Equal(0, Geo.DistanceKm(51.9, 4.1, 51.9, 4.1), precision: 9);

    [Fact]
    public void Distance_is_symmetric() =>
        Assert.Equal(
            Geo.DistanceKm(51.9, 4.1, 1.26, 103.84),
            Geo.DistanceKm(1.26, 103.84, 51.9, 4.1),
            precision: 6);

    [Fact]
    public void Rotterdam_to_Antwerp_is_about_77_km()
    {
        var km = Geo.DistanceKm(51.9490, 4.1420, 51.2700, 4.3300);
        Assert.InRange(km, 75, 79);
    }

    [Fact]
    public void A_point_8_km_from_a_port_is_outside_its_5_km_geofence() =>
        Assert.Null(PortCatalog.Default.Find(51.9490 + (8 / 111.2), 4.1420));

    [Fact]
    public void Port_centre_is_inside_its_own_geofence() =>
        Assert.Equal("SGSIN", PortCatalog.Default.Find(1.2640, 103.8400)?.Locode);

    [Theory]
    [InlineData(51.9100, 4.4000, "NLSCI")]
    [InlineData(51.9000, 4.3400, "NLVLA")]
    [InlineData(51.9050, 4.3750, "NLSCI")]
    public void Overlapping_geofences_resolve_to_the_nearest_port(double lat, double lon, string expected) =>
        Assert.Equal(expected, PortCatalog.Default.Find(lat, lon)?.Locode);

    [Fact]
    public void Each_port_has_its_own_radius()
    {
        var catalog = new PortCatalog([new Port("XXBIG", 0, 0, RadiusKm: 20), new Port("XXSML", 1, 1)]);

        Assert.Equal("XXBIG", catalog.Find(15 / 111.2, 0)?.Locode);
        Assert.Null(catalog.Find(1 + (6 / 111.2), 1));
        Assert.Equal(PortCatalog.DefaultRadiusKm, catalog.Ports[1].RadiusKm);
    }

    [Fact]
    public void Singapore_anchorages_count_as_in_port() =>
        Assert.Equal("SGSIN", PortCatalog.Default.Find(1.2640 + (10 / 111.2), 103.8400)?.Locode);

    [Fact]
    public void Open_sea_is_in_no_port() =>
        Assert.Null(PortCatalog.Default.Find(Fixtures.SeaLat, Fixtures.SeaLon));
}
