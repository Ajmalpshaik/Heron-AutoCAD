using System;
using System.Collections.Generic;
using System.Linq;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>
    /// What one counted object is and what AutoCAD was doing when it was counted
    /// (D-162): enough to tell "45 changed" apart into one table and 44 of
    /// something else, and to see an ERASE nobody in the chat sent. It only
    /// names; nothing is ever left out of the count for what it says.
    /// </summary>
    public sealed class CountedNote
    {
        /// <summary>For an object that could not say what it is: still counted, still named as something.</summary>
        public static readonly CountedNote Unknown = new CountedNote("object", "");

        public CountedNote(string? type, string? during)
        {
            Type = string.IsNullOrWhiteSpace(type) ? "object" : type!.Trim();
            During = during ?? "";
        }

        /// <summary>In plain words, one of them: "viewport", "block reference" (<see cref="ObjectKinds"/>).</summary>
        public string Type { get; }

        /// <summary>The commands AutoCAD was in, outermost first: "ERASE", "AUTOLISP > ERASE". Empty for none.</summary>
        public string During { get; }
    }

    /// <summary>Counted objects of one type, changed or erased while AutoCAD was in the same command.</summary>
    public sealed class CountedRow
    {
        /// <summary>modified | erased, as the counts are named.</summary>
        public string What { get; set; } = "";
        public string Type { get; set; } = "";
        public string During { get; set; } = "";
        public int Count { get; set; }
        /// <summary>At most <see cref="CountedRows.MostHandles"/> of them; the count is always whole.</summary>
        public string[] Handles { get; set; } = new string[0];
    }

    public static class CountedRows
    {
        /// <summary>Most handles named per row.</summary>
        public const int MostHandles = 10;

        /// <summary>Most rows per kind of count; what is over goes into one last row, so the rows always add up.</summary>
        public const int MostRows = 20;

        public const string Rest = "other object";

        /// <summary>The rows for one count, biggest first. Their counts always add up to the number of objects.</summary>
        public static IEnumerable<CountedRow> Of(string what, IEnumerable<KeyValuePair<string, CountedNote>> objects)
        {
            var rows = objects
                .GroupBy(o => new { o.Value.Type, o.Value.During })
                .Select(g => new CountedRow
                {
                    What = what,
                    Type = g.Key.Type,
                    During = g.Key.During,
                    Count = g.Count(),
                    Handles = g.Take(MostHandles).Select(o => o.Key).ToArray(),
                })
                .OrderByDescending(r => r.Count).ThenBy(r => r.Type, StringComparer.Ordinal).ThenBy(r => r.During, StringComparer.Ordinal)
                .ToList();
            if (rows.Count <= MostRows) return rows;
            var over = rows.Skip(MostRows - 1).ToList();
            return rows.Take(MostRows - 1).Concat(new[]
            {
                new CountedRow
                {
                    What = what,
                    Type = Rest,
                    Count = over.Sum(r => r.Count),
                    Handles = over.SelectMany(r => r.Handles).Take(MostHandles).ToArray(),
                },
            });
        }

        /// <summary>"3 viewports, 1 table" for one count, for the erase question; "" when nothing is named.</summary>
        public static string Say(IEnumerable<CountedRow> rows, string what) =>
            string.Join(", ", rows.Where(r => r.What == what)
                .GroupBy(r => r.Type)
                .Select(g => new { Type = g.Key, Count = g.Sum(r => r.Count) })
                .OrderByDescending(t => t.Count).ThenBy(t => t.Type, StringComparer.Ordinal)
                .Select(t => ObjectKinds.Count(t.Count, t.Type)));
    }

    /// <summary>
    /// An AutoCAD object's type in a modeller's words, from its DXF name. One this
    /// table does not know keeps AutoCAD's own name ("VX_TABLE_RECORD object"),
    /// never a guess: that name is what finds out what it was (#338).
    /// </summary>
    public static class ObjectKinds
    {
        private static readonly Dictionary<string, string> Words = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            ["LINE"] = "line", ["LWPOLYLINE"] = "polyline", ["POLYLINE"] = "polyline", ["CIRCLE"] = "circle", ["ARC"] = "arc",
            ["ELLIPSE"] = "ellipse", ["SPLINE"] = "spline", ["HELIX"] = "helix", ["POINT"] = "point", ["XLINE"] = "construction line",
            ["RAY"] = "ray", ["MLINE"] = "multiline", ["VERTEX"] = "polyline point", ["SEQEND"] = "end marker",
            ["TEXT"] = "text", ["MTEXT"] = "mtext", ["ATTRIB"] = "attribute", ["ATTDEF"] = "attribute definition",
            ["DIMENSION"] = "dimension", ["ARC_DIMENSION"] = "dimension", ["LARGE_RADIAL_DIMENSION"] = "dimension",
            ["LEADER"] = "leader", ["MULTILEADER"] = "multileader", ["TOLERANCE"] = "tolerance",
            ["ACAD_TABLE"] = "table", ["INSERT"] = "block reference", ["HATCH"] = "hatch", ["MPOLYGON"] = "polygon", ["SOLID"] = "2D solid",
            ["3DFACE"] = "3D face", ["3DSOLID"] = "3D solid", ["REGION"] = "region", ["BODY"] = "body", ["MESH"] = "mesh",
            ["SURFACE"] = "surface", ["EXTRUDEDSURFACE"] = "surface", ["LOFTEDSURFACE"] = "surface", ["REVOLVEDSURFACE"] = "surface",
            ["SWEPTSURFACE"] = "surface", ["PLANESURFACE"] = "surface", ["NURBSURFACE"] = "surface",
            ["VIEWPORT"] = "viewport", ["WIPEOUT"] = "wipeout", ["IMAGE"] = "image", ["PDFUNDERLAY"] = "PDF underlay",
            ["DWFUNDERLAY"] = "DWF underlay", ["DGNUNDERLAY"] = "DGN underlay", ["LIGHT"] = "light", ["SECTIONOBJECT"] = "section plane",
            ["ACAD_PROXY_ENTITY"] = "proxy object",
            // Table records: only their erase is counted (a purge).
            ["LAYER"] = "layer", ["BLOCK_RECORD"] = "block definition", ["LTYPE"] = "linetype", ["STYLE"] = "text style",
            ["DIMSTYLE"] = "dimension style", ["UCS"] = "named UCS", ["VIEW"] = "named view", ["VPORT"] = "tiled viewport",
            ["APPID"] = "application name",
        };

        public static string Word(string? dxfName, string? className)
        {
            var name = (dxfName ?? "").Trim();
            if (name.Length > 0 && Words.TryGetValue(name, out var word)) return word;
            if (name.Length == 0) name = (className ?? "").Trim();
            return name.Length == 0 ? "object" : name + " object";
        }

        /// <summary>"1 viewport", "3 hatches", "2 bodies".</summary>
        public static string Count(int count, string word)
        {
            if (count == 1) return "1 " + word;
            if (word.EndsWith("s", StringComparison.Ordinal) || word.EndsWith("x", StringComparison.Ordinal)
                || word.EndsWith("ch", StringComparison.Ordinal) || word.EndsWith("sh", StringComparison.Ordinal)) return count + " " + word + "es";
            if (word.EndsWith("y", StringComparison.Ordinal) && word.Length > 1 && "aeiou".IndexOf(word[word.Length - 2]) < 0)
                return count + " " + word.Substring(0, word.Length - 1) + "ies";
            return count + " " + word + "s";
        }
    }
}
