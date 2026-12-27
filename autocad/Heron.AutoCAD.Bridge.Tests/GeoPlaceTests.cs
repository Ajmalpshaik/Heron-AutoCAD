using System;
using Heron.AutoCAD.Bridge;

namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>
/// The drawing's geographic location (D-111): which way north is, and the two
/// checks that refuse a location AutoCAD would read back wrong.
/// </summary>
public class GeoPlaceTests
{
    [Theory]
    [InlineData(0, 0, 1)]
    [InlineData(90, 1, 0)]
    [InlineData(180, 0, -1)]
    [InlineData(270, -1, 0)]
    public void North_is_measured_clockwise_from_up_the_screen(double degrees, double x, double y)
    {
        var v = GeoPlace.NorthVector(degrees * Math.PI / 180);
        Assert.Equal(x, v[0], 12);
        Assert.Equal(y, v[1], 12);
        Assert.Equal(degrees * Math.PI / 180, GeoPlace.NorthAngle(v[0], v[1]), 9);
    }

    [Fact]
    public void North_fifteen_degrees_right_of_up_points_up_and_right()
    {
        var v = GeoPlace.NorthVector(15 * Math.PI / 180);
        Assert.True(v[0] > 0 && v[1] > 0);
        Assert.Equal(15 * Math.PI / 180, GeoPlace.NorthAngle(v[0], v[1]), 12);
    }

    [Theory]
    [InlineData(25.29, 51.53, null)]
    [InlineData(-33.87, 151.21, null)]
    [InlineData(91, 0, "latitude")]
    [InlineData(0, 181, "longitude")]
    [InlineData(86, 0, "85 degrees")]
    [InlineData(double.NaN, 0, "latitude")]
    public void The_place_must_be_on_the_map(double latitude, double longitude, string? words)
    {
        var why = GeoPlace.Ranges(latitude, longitude);
        if (words == null) Assert.Null(why);
        else Assert.Contains(words, why);
    }

    [Fact]
    public void The_same_place_read_back_passes_and_a_metre_off_does_not()
    {
        Assert.Null(GeoPlace.SamePlace(25.29, 51.53, 25.2900000004, 51.5299999996));
        var why = GeoPlace.SamePlace(25.29, 51.53, 25.29001, 51.53);
        Assert.Contains("25.29001", why);
    }

    [Fact]
    public void Latitude_and_longitude_swapped_are_caught()
    {
        Assert.NotNull(GeoPlace.SamePlace(25.29, 51.53, 51.53, 25.29));
    }

    [Fact]
    public void The_date_line_is_one_place()
    {
        Assert.Null(GeoPlace.SamePlace(-17.7, 180, -17.7, -180));
    }

    [Fact]
    public void A_hundred_metres_north_reads_as_a_hundred_metres_north()
    {
        var lat = 25.29;
        Assert.Null(GeoPlace.NorthCheck("UTM84-39N", lat, 51.53, lat + 100 / GeoPlace.MetresPerDegree, 51.53));
    }

    [Fact]
    public void North_the_wrong_way_is_caught()
    {
        var lat = 25.29;
        var why = GeoPlace.NorthCheck("UTM84-39N", lat, 51.53, lat - 100 / GeoPlace.MetresPerDegree, 51.53);
        Assert.Contains("-100", why);
    }

    [Fact]
    public void North_turned_a_right_angle_is_caught()
    {
        var lat = 25.29;
        var east = 100 / (GeoPlace.MetresPerDegree * Math.Cos(lat * Math.PI / 180));
        Assert.NotNull(GeoPlace.NorthCheck("UTM84-39N", lat, 51.53, lat, 51.53 + east));
    }

    [Theory]
    [InlineData(0.1)] // millimetres read as metres-ish: a tenth of the distance
    [InlineData(1000)] // metres read as millimetres
    [InlineData(1.2)] // a Mercator grid used one-to-one at 34 degrees
    public void The_drawing_units_read_wrong_are_caught(double factor)
    {
        var lat = 25.29;
        Assert.NotNull(GeoPlace.NorthCheck("UTM84-39N", lat, 51.53, lat + factor * 100 / GeoPlace.MetresPerDegree, 51.53));
    }

    [Theory]
    [InlineData(25.29, 51.53, "UTM84-39N")]
    [InlineData(9.93, 76.27, "UTM84-43N")]
    [InlineData(-33.87, 151.21, "UTM84-56S")]
    [InlineData(0, -180, "UTM84-1N")]
    [InlineData(0, 180, "UTM84-60N")]
    [InlineData(40.7, -74, "UTM84-18N")]
    [InlineData(1, 6, "UTM84-32N")]
    public void A_place_gets_the_code_of_its_own_utm_zone(double latitude, double longitude, string code)
    {
        Assert.Equal(code, GeoPlace.LocalSystem(latitude, longitude));
    }

    [Theory]
    [InlineData("<?xml version=\"1.0\" encoding=\"UTF-16\" standalone=\"no\" ?>\n<Dictionary version=\"1.0\" xmlns=\"http://www.osgeo.org/mapguide/coordinatesystem\">\n\n  <ProjectedCoordinateSystem id=\"UTM84-39N\">\n    <Name>UTM84-39N</Name>", "UTM84-39N")]
    [InlineData("UTM84-39N", "UTM84-39N")] // plain, should AutoCAD ever say it so
    [InlineData("<Dictionary><Other id=\"x\"/></Dictionary>", "<Dictionary><Other id=\"x\"/></Dictionary>")] // not understood: as it is
    [InlineData(null, "")]
    public void The_system_is_named_by_its_code_not_its_definition(string? read, string code)
    {
        Assert.Equal(code, GeoPlace.SystemCode(read));
    }

    [Theory]
    [InlineData(90.914)] // measured: WORLD-MERCATOR at Doha
    [InlineData(50.084)] // and at 60 degrees north
    public void A_system_not_true_to_size_there_is_refused_by_name(double metres)
    {
        var why = GeoPlace.NorthCheck("WORLD-MERCATOR", 25.29, 51.53, 25.29 + metres / GeoPlace.MetresPerDegree, 51.53);
        Assert.Contains("WORLD-MERCATOR is not true to size", why);
        Assert.Contains("Leave the coordinate system out", why);
    }

    [Theory]
    [InlineData(100.527)] // measured: UTM84-39N at Doha
    [InlineData(99.29)] // the worst of all 120 zones was 0.71 off
    public void A_utm_zone_passes(double metres)
    {
        Assert.Null(GeoPlace.NorthCheck("UTM84-39N", 25.29, 51.53, 25.29 + metres / GeoPlace.MetresPerDegree, 51.53));
    }
}
