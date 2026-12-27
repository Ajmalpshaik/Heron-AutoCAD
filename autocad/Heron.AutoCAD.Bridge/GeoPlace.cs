using System;
using System.Globalization;
using System.Text.RegularExpressions;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>
    /// The pure side of the drawing's geographic location (GEOGRAPHICLOCATION,
    /// D-111): which way north is, and the checks that AutoCAD's own transform
    /// puts the drawing point at the place asked, with north where asked.
    /// Tested offline; the plug-in writes the location.
    ///
    /// The north angle is radians from the drawing's +Y (up the screen) to true
    /// north, clockwise, as a compass reads: 0 = north is up.
    /// </summary>
    public static class GeoPlace
    {
        /// <summary>Metres in one degree of latitude, near enough for a 2 % check.</summary>
        public const double MetresPerDegree = 111_320.0;

        /// <summary>How far apart in degrees the point asked and the point read back may be (about 0.1 m).</summary>
        public const double SameDegrees = 1e-6;

        /// <summary>The north check walks this far, in metres, and allows a fiftieth of it either way: a UTM zone is within 0.8 m everywhere.</summary>
        public const double CheckMetres = 100.0;

        public static double[] NorthVector(double northAngle) => new[] { Math.Sin(northAngle), Math.Cos(northAngle) };

        /// <summary>The north angle of a direction in the drawing, 0 to 2 pi.</summary>
        public static double NorthAngle(double x, double y)
        {
            var angle = Math.Atan2(x, y);
            if (angle < 0) angle += 2 * Math.PI;
            return Math.Abs(angle - 2 * Math.PI) < 1e-12 ? 0 : angle;
        }

        /// <summary>Null when the latitude and longitude are a place on Earth, else why not.</summary>
        public static string? Ranges(double latitude, double longitude)
        {
            if (double.IsNaN(latitude) || latitude < -90 || latitude > 90) return "The latitude must be -90 to 90 degrees, north positive.";
            if (double.IsNaN(longitude) || longitude < -180 || longitude > 180) return "The longitude must be -180 to 180 degrees, east positive.";
            if (Math.Abs(latitude) > 85) return "Heron sets a place up to 85 degrees north or south; the maps it uses do not reach the poles.";
            return null;
        }

        /// <summary>
        /// The short code of a coordinate system. It is set by its code, but AutoCAD reads
        /// it back as the whole XML definition, with the code as the system's id.
        /// </summary>
        public static string SystemCode(string? read)
        {
            var text = (read ?? "").Trim();
            if (!text.StartsWith("<", StringComparison.Ordinal)) return text;
            var id = Regex.Match(text, "<(?:Projected|Geodetic|Geographic|Arbitrary\\w*)CoordinateSystem\\s[^>]*?\\bid=\"([^\"]+)\"");
            return id.Success ? id.Groups[1].Value : text;
        }

        /// <summary>
        /// The UTM zone (WGS 84) a place is in, by AutoCAD's code for it: UTM84-39N for
        /// Doha. All 120 are in AutoCAD's library and true to size within 0.8 %.
        /// </summary>
        public static string LocalSystem(double latitude, double longitude)
        {
            var zone = Math.Min(60, (int)Math.Floor((longitude + 180) / 6) + 1);
            return "UTM84-" + zone.ToString(CultureInfo.InvariantCulture) + (latitude < 0 ? "S" : "N");
        }

        /// <summary>Null when AutoCAD reads the point back at the place asked, else why not.</summary>
        public static string? SamePlace(double askedLatitude, double askedLongitude, double readLatitude, double readLongitude)
        {
            if (Math.Abs(readLatitude - askedLatitude) <= SameDegrees && Math.Abs(Wrap(readLongitude - askedLongitude)) <= SameDegrees) return null;
            return "AutoCAD reads the drawing point back at latitude " + Num(readLatitude) + ", longitude " + Num(readLongitude)
                + ", not at " + Num(askedLatitude) + ", " + Num(askedLongitude) + " as asked.";
        }

        /// <summary>
        /// Null when a point <see cref="CheckMetres"/> along the asked north reads
        /// that far north on the ground, within a fiftieth, else why not. This catches
        /// north the wrong way, the drawing units read wrong, and a coordinate system
        /// that is not true to size there (Mercator away from the equator).
        /// </summary>
        public static string? NorthCheck(string system, double latitude, double longitude, double aheadLatitude, double aheadLongitude)
        {
            var north = (aheadLatitude - latitude) * MetresPerDegree;
            var east = Wrap(aheadLongitude - longitude) * MetresPerDegree * Math.Cos(latitude * Math.PI / 180);
            var slack = CheckMetres / 50;
            if (Math.Abs(north - CheckMetres) <= slack && Math.Abs(east) <= slack) return null;
            if (Math.Abs(east) <= slack && north > CheckMetres / 4 && north < CheckMetres * 4)
                return "The coordinate system " + system + " is not true to size at that place: " + Num(CheckMetres) + " m in the drawing would be "
                    + Num(north) + " m on the ground. Leave the coordinate system out for the UTM zone of the place.";
            return "A point " + Num(CheckMetres) + " m along the north asked reads " + Num(north) + " m north and " + Num(east)
                + " m east on the ground, so north or the drawing units came out wrong.";
        }

        private static double Wrap(double degrees)
        {
            while (degrees > 180) degrees -= 360;
            while (degrees < -180) degrees += 360;
            return degrees;
        }

        private static string Num(double value) => Math.Round(value, 6).ToString("0.######", CultureInfo.InvariantCulture);
    }
}
