using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.Geometry;
using Autodesk.AutoCAD.Runtime;
using Heron.AutoCAD.Bridge;
using AcException = Autodesk.AutoCAD.Runtime.Exception;

namespace Heron.AutoCAD.Addin
{
    /// <summary>
    /// A 3D model cut and looked at in 2D, for a shop drawing (D-95). Both
    /// operations use AutoCAD's own section object (SECTIONPLANE) and its
    /// GenerateSectionGeometry, the call behind "Generate Section / Elevation":
    ///
    /// * flat_views: FLATSHOT / SOLPROF. A section plane is put outside the
    ///   solids for each view (front, top, right...), so it cuts nothing and
    ///   the 2D "background" it gives back is the view, hidden lines removed.
    /// * section_plane: a section plane through the modeller's points, kept in
    ///   the drawing, and its 2D section (cut outlines, hatch, what is seen
    ///   beyond) made as a block. A jogged section line (several legs) is laid
    ///   out leg by leg (JoggedSection, D-152).
    ///
    /// Hidden lines in a flat view (D-152): the view is generated twice, hidden
    /// lines off and then on, and what the second adds (ObscuredLines) goes on
    /// its own layer with the HIDDEN linetype.
    ///
    /// Main thread, inside PluginRunner's lock and one transaction: the
    /// temporary section planes are erased in the same transaction, and a
    /// refusal leaves nothing.
    /// </summary>
    internal static class Sections
    {
        private const int MostSources = 1000;
        private const string FlatPrefix = "FLATSHOT-";
        private const string SectionPrefix = "SECTION-";
        private const int CurveSamples = 8;

        public static RunResult FlatViews(Database db, Transaction tr, RunArgs args)
        {
            var handles = args.Texts("handles");
            if (handles.Length == 0) throw new RunRefusal("Give the solids to flatten, by handle.");
            if (handles.Length > MostSources) throw new RunRefusal("At most " + MostSources + " solids at once; flatten them in groups.");
            var solids = handles.Select(h => RunDrawing.Open<Solid3d>(tr, db, h, OpenMode.ForRead, "a 3D solid")).ToList();
            var names = args.Texts("views").Select(n => n.Trim().ToLowerInvariant()).ToArray();
            if (names.Length == 0) names = new[] { "front", "top", "right" };
            foreach (var name in names)
                if (!SectionMath.TryView(name, out _, out _))
                    throw new RunRefusal("'" + name + "' is not a view. Views: " + string.Join(", ", SectionMath.ViewNames) + ".");
            names = names.Select(n => n == "plan" ? "top" : n).ToArray();
            if (names.Distinct().Count() != names.Length) throw new RunRefusal("A view is asked for twice.");
            var at = InsertPoint(args);
            var projection = args.Text("projection", "third").Trim().ToLowerInvariant();
            if (projection != "third" && projection != "first") throw new RunRefusal("projection is 'third' or 'first'.");

            var (low, high) = Box(solids);
            var size = Math.Max(high[0] - low[0], Math.Max(high[1] - low[1], high[2] - low[2]));
            var gap = args.Number("gap", -1);
            if (!(gap > 0)) gap = Math.Max(size * 0.25, 1.0);
            var space = ModelSpace(db, tr);
            var tangents = args.Flag("tangent_edges", false);
            var hiddenLines = args.Flag("hidden_lines", false);
            HiddenStyle? hiddenStyle = hiddenLines ? HiddenLayer(db, tr, args.Text("hidden_layer").Trim()) : null;

            // join: one temporary union of copies, so a solid hides what is behind it.
            var temporary = new List<Entity>();
            List<Entity> sources = solids.Cast<Entity>().ToList();
            if (args.Flag("join", false) && solids.Count > 1)
            {
                var union = (Solid3d)solids[0].Clone();
                foreach (var other in solids.Skip(1))
                {
                    var copy = (Solid3d)other.Clone();
                    try
                    {
                        union.BooleanOperation(BooleanOperationType.BoolUnite, copy);
                    }
                    catch (AcException ex)
                    {
                        union.Dispose();
                        throw new RunRefusal("AutoCAD could not join the solids for one view (" + ex.ErrorStatus + "). Flatten them without join.");
                    }
                    finally
                    {
                        copy.Dispose();
                    }
                }
                space.AppendEntity(union);
                tr.AddNewlyCreatedDBObject(union, true);
                temporary.Add(union);
                sources = new List<Entity> { union };
            }

            var lines = new Dictionary<string, List<Entity>>();
            var obscured = new HashSet<Entity>();
            var hiddenCounts = new Dictionary<string, int>();
            var extents = new Dictionary<string, double[]>();
            var lying = new SortedSet<string>();
            var empty = new List<string>();
            var dropped = 0;
            foreach (var name in names)
            {
                SectionMath.TryView(name, out var forward, out var up);
                var right = SectionMath.Right(forward, up);
                var origin = SectionMath.OutsidePoint(low, high, forward);
                var found = new List<Entity>();
                var section = NewSection(db, space, tr, origin, right, up, forward, size, cut: false, hatch: false, background: true, tangents);
                try
                {
                    foreach (var source in sources) Generate(section, source, found, cut: false, hatch: false, background: true, tangents, out _);
                }
                finally
                {
                    section.Erase();
                }
                var hidden = new HashSet<Entity>();
                if (hiddenLines)
                {
                    // Again with hidden lines on: what that adds to the visible lines is hidden.
                    var all = new List<Entity>();
                    var again = NewSection(db, space, tr, origin, right, up, forward, size, cut: false, hatch: false, background: true, tangents, hiddenLines: true);
                    try
                    {
                        foreach (var source in sources) Generate(again, source, all, cut: false, hatch: false, background: true, tangents, out _);
                    }
                    finally
                    {
                        again.Erase();
                    }
                    foreach (var entity in Obscured(all, found, origin, right, up, size)) hidden.Add(entity);
                    found.AddRange(hidden);
                }
                var flat = LayFlat(found, origin, right, up, forward, out var where, ref dropped, hidden);
                if (flat.Count(e => !hidden.Contains(e)) == 0)
                {
                    foreach (var entity in flat) entity.Dispose();
                    empty.Add(name);
                    continue;
                }
                lying.Add(where.ToString().ToLowerInvariant());
                lines[name] = flat;
                obscured.UnionWith(hidden);
                if (hiddenLines) hiddenCounts[name] = flat.Count(hidden.Contains);
                extents[name] = Extents(flat);
            }
            foreach (var entity in temporary) entity.Erase();
            if (lines.Count == 0)
                throw new RunRefusal("AutoCAD gave no lines for any view of these solids. Check they are 3D solids with volume (autocad_solid_properties).");

            var places = SectionMath.Layout(extents, projection, gap);
            // insert_at is the front view's lower-left corner (or, with no front view, the point the views are set out from).
            var frontLow = extents.TryGetValue("front", out var fe) ? new[] { fe[0], fe[1] } : new[] { 0.0, 0.0 };
            var origin0 = new[] { at[0] - frontLow[0], at[1] - frontLow[1], at[2] };
            var blocks = (BlockTable)tr.GetObject(db.BlockTableId, OpenMode.ForRead);
            var prefix = BlockPrefix(args.Text("name"), blocks, FlatPrefix);
            var made = new List<(string view, BlockReference reference, string block, double[] box, int count)>();
            foreach (var name in names.Where(lines.ContainsKey))
            {
                var blockName = prefix + "-" + name.ToUpperInvariant();
                if (blocks.Has(blockName)) throw new RunRefusal("There is already a block called '" + blockName + "'. Give another name.");
                var place = places[name];
                var insert = new Point3d(origin0[0] + place[0], origin0[1] + place[1], origin0[2]);
                var reference = Insert(db, tr, space, blockName, lines[name], insert, args, obscured, hiddenStyle);
                var e = extents[name];
                made.Add((name, reference, blockName, new[] { insert.X + e[0], insert.Y + e[1], insert.X + e[2], insert.Y + e[3] },
                    lines[name].Count(l => !obscured.Contains(l))));
            }
            return RunResult.Done(w =>
            {
                w.WriteBoolean("created", true);
                w.WriteString("handle", made[0].reference.Handle.ToString());
                w.WriteStartArray("views");
                foreach (var view in made)
                {
                    w.WriteStartObject();
                    w.WriteString("view", view.view);
                    w.WriteString("block", view.block);
                    w.WriteString("handle", view.reference.Handle.ToString());
                    RunDrawing.WritePoint(w, "insert", view.reference.Position.X, view.reference.Position.Y, view.reference.Position.Z);
                    w.WriteStartArray("box");
                    foreach (var v in view.box) w.WriteNumberValue(Math.Round(v, 6));
                    w.WriteEndArray();
                    w.WriteNumber("lines", view.count);
                    if (hiddenLines) w.WriteNumber("hidden_lines", hiddenCounts.TryGetValue(view.view, out var n) ? n : 0);
                    w.WriteEndObject();
                }
                w.WriteEndArray();
                if (empty.Count > 0) WriteTexts(w, "no_lines", empty);
                w.WriteString("projection", projection);
                w.WriteNumber("gap", Math.Round(gap, 6));
                w.WriteNumber("solids", solids.Count);
                w.WriteBoolean("joined", temporary.Count > 0);
                WriteTexts(w, "laid_flat_from", lying);
                if (dropped > 0) w.WriteNumber("dropped", dropped);
                if (hiddenStyle != null)
                {
                    w.WriteString("hidden_layer", hiddenStyle.Layer);
                    w.WriteString("hidden_linetype", hiddenStyle.OnTheLines ? "HIDDEN" : "ByLayer");
                    if (hiddenStyle.MadeLayer) w.WriteBoolean("hidden_layer_made", true);
                }
                StyleNotes(db, tr, args, w);
            });
        }

        public static RunResult SectionPlaneOp(Database db, Transaction tr, RunArgs args)
        {
            var corners = Points(args.Element("section_line"));
            var points = Points(args.Element("points"));
            var look = args.Numbers("look_towards");
            JoggedSection? jogged = null;
            var plane = new SectionPlane();
            if (corners.Count > 0)
            {
                // A jogged section line: corners in plan, each leg a vertical cut (D-152).
                var bad = JoggedSection.Build(corners, look.Length > 0 ? look : null, out jogged);
                if (bad != null) throw new RunRefusal(bad);
                var j = jogged!;
                plane = new SectionPlane
                {
                    Origin = j.Origin,
                    Along = j.Legs[0].Along,
                    Vertical = JoggedSection.Up,
                    Forward = j.Forward,
                    Right = j.Right,
                    Up = JoggedSection.Up,
                };
            }
            else
            {
                var error = SectionMath.Plane(points, look.Length > 0 ? look : null, out plane);
                if (error != null) throw new RunRefusal(error);
            }
            var at = InsertPoint(args);
            var space = ModelSpace(db, tr);
            var handles = args.Texts("handles");
            List<Entity> sources;
            if (handles.Length > 0)
                sources = handles.Select(h => (Entity)RunDrawing.Open<Solid3d>(tr, db, h, OpenMode.ForRead, "a 3D solid")).ToList();
            else
            {
                sources = new List<Entity>();
                foreach (ObjectId id in space)
                {
                    if (!id.ObjectClass.IsDerivedFrom(RXObject.GetClass(typeof(Solid3d)))) continue;
                    if (sources.Count == MostSources)
                        throw new RunRefusal("Model space has more than " + MostSources + " solids; give the ones to cut by handle.");
                    sources.Add((Entity)tr.GetObject(id, OpenMode.ForRead));
                }
                if (sources.Count == 0) throw new RunRefusal("Model space has no 3D solids to cut.");
            }
            var hatch = args.Flag("hatch", true);
            // Read before anything is made, so a bad setting changes nothing (#298, D-160).
            var largeFill = hatch ? LargeCutFill.From(args) : null;
            var background = args.Flag("background", true);
            var keep = args.Flag("keep_plane", true);
            var (low, high) = Box(sources);
            var size = Math.Max(SectionMath.Distance(low, high), 1.0);

            var blocks = (BlockTable)tr.GetObject(db.BlockTableId, OpenMode.ForRead);
            var name = args.Text("name").Trim();
            if (name.Length == 0) name = FreeName(blocks, SectionPrefix);
            else if (blocks.Has(name)) throw new RunRefusal("There is already a block called '" + name + "'. Give another name, or leave it out.");
            Validate(name);

            var section = jogged != null
                ? NewSection(db, space, tr, Line(jogged), Vec(JoggedSection.Up), Vec(jogged.Forward), cut: true, hatch, background, tangents: false)
                : NewSection(db, space, tr, plane.Origin, plane.Along, plane.Vertical, plane.Forward, size, cut: true, hatch, background, tangents: false);
            var found = new List<Entity>();
            var cut = 0;
            var dropped = 0;
            var onJogs = 0;
            var where = Lying.Plane;
            List<Entity> flat;
            if (jogged != null)
            {
                var far = SectionMath.Distance(jogged.Origin, new[] { (low[0] + high[0]) / 2, (low[1] + high[1]) / 2, (low[2] + high[2]) / 2 });
                flat = CutByLeg(db, space, tr, jogged, sources, 2 * (size + far), hatch, background, out cut, out onJogs);
            }
            else
            {
                foreach (var source in sources)
                {
                    Generate(section, source, found, cut: true, hatch, background, tangents: false, out var cutThis);
                    if (cutThis) cut++;
                }
                flat = LayFlat(found, plane.Origin, plane.Right, plane.Up, plane.Forward, out where, ref dropped);
            }
            if (flat.Count == 0)
                throw new RunRefusal("The plane neither cuts nor sees any of the " + sources.Count + " solid(s). Check the points and the side it looks at (look_towards).");
            var e = Extents(flat);
            // The block's base point is the section's lower-left corner, which goes on insert_at.
            var shift = Matrix3d.Displacement(new Vector3d(-e[0], -e[1], 0));
            foreach (var entity in flat) entity.TransformBy(shift);
            var reference = Insert(db, tr, space, name, flat, new Point3d(at[0], at[1], at[2]), args);
            var patterned = 0;
            var unmeasured = 0;
            if (largeFill != null) Repattern(flat, largeFill, out patterned, out unmeasured);
            string? planeHandle = null;
            if (keep)
            {
                try
                {
                    section.Name = name;
                }
                catch (AcException)
                {
                    // A name AutoCAD will not take for a section plane: it keeps its own.
                }
                var planeLayer = args.Text("plane_layer").Trim();
                if (planeLayer.Length > 0) section.Layer = Layer(db, tr, planeLayer);
                planeHandle = section.Handle.ToString();
            }
            else section.Erase();
            return RunResult.Done(w =>
            {
                w.WriteBoolean("created", true);
                w.WriteString("handle", reference.Handle.ToString());
                w.WriteString("block", name);
                if (planeHandle != null) w.WriteString("section_plane", planeHandle);
                w.WriteNumber("solids", sources.Count);
                w.WriteNumber("cut", cut);
                w.WriteNumber("lines", flat.Count);
                w.WriteStartArray("size");
                w.WriteNumberValue(Math.Round(e[2] - e[0], 6));
                w.WriteNumberValue(Math.Round(e[3] - e[1], 6));
                w.WriteEndArray();
                RunDrawing.WritePoint(w, "looking", plane.Forward[0], plane.Forward[1], plane.Forward[2]);
                RunDrawing.WritePoint(w, "right", plane.Right[0], plane.Right[1], plane.Right[2]);
                RunDrawing.WritePoint(w, "up", plane.Up[0], plane.Up[1], plane.Up[2]);
                w.WriteString("laid_flat_from", where.ToString().ToLowerInvariant());
                if (dropped > 0) w.WriteNumber("dropped", dropped);
                if (largeFill != null)
                {
                    // Said even when 0, so the server knows this plug-in read the setting.
                    w.WriteNumber("large_cut_patterned", patterned);
                    if (unmeasured > 0) w.WriteNumber("large_cut_unmeasured", unmeasured);
                }
                if (jogged != null)
                {
                    w.WriteNumber("legs", jogged.Legs.Count);
                    w.WriteNumber("jogs", jogged.Jogs);
                    if (onJogs > 0) w.WriteNumber("left_out_on_jogs", onJogs);
                }
                StyleNotes(db, tr, args, w);
            });
        }

        /// <summary>A straight 2D section plane through origin along a line, resident (its settings live in the drawing).</summary>
        private static Section NewSection(Database db, BlockTableRecord space, Transaction tr, double[] origin, double[] along, double[] vertical,
            double[] forward, double size, bool cut, bool hatch, bool background, bool tangents, bool hiddenLines = false)
        {
            var start = new Point3d(origin[0], origin[1], origin[2]);
            var line = Vec(along) * Math.Max(size, 1.0);
            return NewSection(db, space, tr, new Point3dCollection { start, start + line }, Vec(vertical), Vec(forward), cut, hatch, background,
                tangents, hiddenLines);
        }

        /// <summary>
        /// A 2D section plane through a section line of one or more legs,
        /// showing only what was asked for. Hidden lines (of what is seen
        /// beyond) are off unless asked; a flat view asks for them on its
        /// second pass only.
        /// </summary>
        private static Section NewSection(Database db, BlockTableRecord space, Transaction tr, Point3dCollection line, Vector3d vertical,
            Vector3d forward, bool cut, bool hatch, bool background, bool tangents, bool hiddenLines = false)
        {
            Section section;
            try
            {
                section = new Section(line, vertical, forward);
                section.SetDatabaseDefaults(db);
                section.State = SectionState.Plane;
                space.AppendEntity(section);
                tr.AddNewlyCreatedDBObject(section, true);
            }
            catch (AcException ex)
            {
                HeronLog.Error("Section plane", ex);
                throw new RunRefusal("AutoCAD would not make the section plane (" + ex.ErrorStatus + ").");
            }
            if (section.Settings.IsNull)
                throw new RunRefusal("AutoCAD made the section plane without its settings, so it cannot generate a 2D section here.");
            var settings = (SectionSettings)tr.GetObject(section.Settings, OpenMode.ForWrite);
            const SectionType Flat = SectionType.Section2d;
            Setting("section type (2D section)", true, () => settings.CurrentSectionType = Flat);
            // The cut outline (intersection boundary) has no on/off switch: AutoCAD
            // always draws it and refuses SetVisibility on it (eInvalidInput, #292).
            // Generate keeps it only for a cut. A 2D section has no foreground lines
            // either. A switch for something thrown away anyway may be refused; one
            // for what is kept may not, and its refusal names the setting.
            Setting("cut hatch (intersection fill)", cut && hatch, () => settings.SetVisibility(Flat, SectionGeometry.IntersectionFill, cut && hatch));
            Setting("cut hatch (intersection fill)", cut && hatch, () => settings.SetHatchVisibility(Flat, SectionGeometry.IntersectionFill, cut && hatch));
            Setting("lines seen beyond (background lines)", background, () => settings.SetVisibility(Flat, SectionGeometry.BackgroundGeometry, background));
            if (background)
                Setting("hidden lines of the lines seen beyond", true, () => settings.SetHiddenLine(Flat, SectionGeometry.BackgroundGeometry, hiddenLines));
            Setting("curve tangency lines", tangents, () => settings.SetVisibility(Flat, SectionGeometry.CurveTangencyLines, tangents));
            return section;
        }

        /// <summary>
        /// One setting of a section plane. When the lines it governs are kept, a
        /// refusal stops the job and names the setting; otherwise it is logged
        /// and the job goes on, as those lines are thrown away (Generate).
        /// </summary>
        private static void Setting(string what, bool needed, Action set)
        {
            try
            {
                set();
            }
            catch (AcException ex) when (!needed)
            {
                HeronLog.Write("Section setting '" + what + "' not taken (" + ex.ErrorStatus + "); its lines are not kept anyway.");
            }
            catch (AcException ex)
            {
                HeronLog.Error("Section setting '" + what + "'", ex);
                throw new RunRefusal("AutoCAD would not set the section plane's " + what + " (" + ex.ErrorStatus + ").");
            }
        }

        /// <summary>One source's 2D section lines; what was not asked for is thrown away.</summary>
        private static void Generate(Section section, Entity source, List<Entity> into, bool cut, bool hatch, bool background, bool tangents, out bool wasCut)
        {
            Array boundary, fill, behind, front, tangency;
            try
            {
                try
                {
                    section.GenerateSectionGeometry(source, out boundary, out fill, out behind, out front, out tangency);
                }
                catch (AcException ex) when (ex.ErrorStatus == ErrorStatus.NotOpenForWrite && !source.IsWriteEnabled)
                {
                    source.UpgradeOpen();
                    section.GenerateSectionGeometry(source, out boundary, out fill, out behind, out front, out tangency);
                }
            }
            catch (AcException ex)
            {
                // Named, so a refusal says which step failed (#292), not only the status.
                HeronLog.Error("GenerateSectionGeometry", ex);
                throw new RunRefusal("AutoCAD could not generate the 2D section of " + source.Handle + " (" + ex.ErrorStatus + ").");
            }
            wasCut = Count(boundary) > 0;
            Take(into, boundary, cut);
            Take(into, fill, cut && hatch);
            Take(into, behind, background);
            Take(into, front, false);
            Take(into, tangency, tangents);
        }

        /// <summary>
        /// The cut faces bigger than the modeller's area given a pattern at the
        /// modeller's scale (#298, D-160), once they are in the block. Only a cut
        /// face is a hatch here: what is seen beyond is lines. A face whose area
        /// AutoCAD will not give is left as it is and counted.
        /// </summary>
        private static void Repattern(IEnumerable<Entity> lines, LargeCutFill fill, out int patterned, out int unmeasured)
        {
            patterned = 0;
            unmeasured = 0;
            foreach (var face in lines.OfType<Hatch>())
            {
                double area;
                try
                {
                    area = face.Area;
                }
                catch (AcException)
                {
                    unmeasured++;
                    continue;
                }
                if (!fill.Applies(area)) continue;
                try
                {
                    // The scale first: SetHatchPattern builds the lines at the scale already set.
                    face.PatternScale = fill.Scale;
                    face.SetHatchPattern(HatchPatternType.PreDefined, fill.Pattern);
                    face.EvaluateHatch(true);
                }
                catch (AcException ex)
                {
                    HeronLog.Error("Section large cut pattern", ex);
                    throw new RunRefusal("AutoCAD would not hatch a large cut face with the pattern '" + fill.Pattern + "' (" + ex.ErrorStatus +
                        "). Give a pattern from AutoCAD's own list (the HATCH command's patterns), such as ANSI31.");
                }
                patterned++;
            }
        }

        private static int Count(Array? items) => items == null ? 0 : items.Cast<object>().Count(i => i is Entity);

        private static void Take(List<Entity> into, Array? items, bool keep)
        {
            if (items == null) return;
            foreach (var item in items)
                if (item is Entity entity)
                {
                    if (keep) into.Add(entity);
                    else entity.Dispose();
                }
        }

        /// <summary>
        /// The lines turned flat into the sheet's XY plane, as the viewer sees
        /// them (right along X, up along Y), round the plane's origin. Where they
        /// lie decides how (SectionMath.Where): on the plane they are turned; flat
        /// already they are only moved; spread out each curve is projected onto
        /// the plane first, and anything else is dropped and counted.
        /// </summary>
        private static List<Entity> LayFlat(List<Entity> lines, double[] origin, double[] right, double[] up, double[] forward, out Lying where, ref int dropped,
            ISet<Entity>? marked = null)
        {
            var o = new Point3d(origin[0], origin[1], origin[2]);
            var r = new Vector3d(right[0], right[1], right[2]);
            var u = new Vector3d(up[0], up[1], up[2]);
            var f = new Vector3d(forward[0], forward[1], forward[2]);
            where = SectionMath.Where(lines.OfType<Curve>().SelectMany(Samples), origin, forward);
            var toSheet = Matrix3d.AlignCoordinateSystem(o, r, u, f.Negate(), Point3d.Origin, Vector3d.XAxis, Vector3d.YAxis, Vector3d.ZAxis);
            var flat = new List<Entity>();
            if (where == Lying.Flat)
            {
                var e = Extents3(lines);
                var move = Matrix3d.Displacement(new Vector3d(-(e[0] + e[3]) / 2, -(e[1] + e[4]) / 2, -e[2]));
                foreach (var entity in lines)
                {
                    entity.TransformBy(move);
                    flat.Add(entity);
                }
                return flat;
            }
            var plane = new Plane(o, f);
            foreach (var entity in lines)
            {
                var piece = entity;
                if (where == Lying.Spread)
                {
                    if (!(entity is Curve curve))
                    {
                        entity.Dispose();
                        dropped++;
                        continue;
                    }
                    try
                    {
                        piece = curve.GetOrthoProjectedCurve(plane);
                    }
                    catch (AcException)
                    {
                        // A curve seen end on projects to a point: nothing to draw.
                        marked?.Remove(entity);
                        entity.Dispose();
                        dropped++;
                        continue;
                    }
                    if (marked != null && marked.Remove(entity)) marked.Add(piece);
                    entity.Dispose();
                }
                piece.TransformBy(toSheet);
                flat.Add(piece);
            }
            return flat;
        }

        /// <summary>
        /// A jogged section, cut leg by leg (D-201). AutoCAD gives the whole line's
        /// cuts already pushed onto the first leg's plane, so an angled leg comes out
        /// short. So each drawn leg is cut by a straight plane of its own, bounded at
        /// the leg's corners (the first and last reach on past theirs), and turned
        /// flat beside the one before at true size. The planes are taken out again;
        /// the one the modeller keeps is the whole line. Where one solid runs on
        /// from leg to leg, both cuts end with the same line at the corner: that
        /// line is not in the solid, so both are left out and counted.
        /// </summary>
        private static List<Entity> CutByLeg(Database db, BlockTableRecord space, Transaction tr, JoggedSection jogged, List<Entity> sources,
            double reach, bool hatch, bool background, out int cut, out int onCorners)
        {
            var wasCut = new HashSet<Entity>();
            var perLeg = new List<List<Entity>>();
            var corners = new List<double>();
            foreach (var leg in jogged.Legs)
            {
                if (leg.IsJog) continue;
                var line = leg.CutLine(reach);
                Point3d from = Pt(line[0]), to = Pt(line[1]);
                var deep = Vec(leg.Forward) * reach;
                var section = NewSection(db, space, tr, new Point3dCollection { from, to }, Vector3d.ZAxis, Vec(leg.Forward), cut: true, hatch,
                    background, tangents: false);
                try
                {
                    section.State = SectionState.Boundary;
                    // Boundary, named instead, can only be read.
#pragma warning disable CS0618
                    section.Vertices = new Point3dCollection { from, to, to + deep, from + deep };
#pragma warning restore CS0618
                }
                catch (AcException ex)
                {
                    HeronLog.Error("Bound the section plane of a leg", ex);
                    throw new RunRefusal("AutoCAD would not hold a section plane to one leg of the line (" + ex.ErrorStatus + ").");
                }
                var lines = new List<Entity>();
                foreach (var source in sources)
                {
                    Generate(section, source, lines, cut: true, hatch, background, tangents: false, out var cutThis);
                    if (cutThis) wasCut.Add(source);
                }
                section.Erase();
                var move = LegToSheet(leg);
                foreach (var entity in lines) entity.TransformBy(move);
                if (perLeg.Count > 0) corners.Add(leg.Offset);
                perLeg.Add(lines);
            }
            cut = wasCut.Count;
            onCorners = 0;
            var tolerance = 1e-6 * Math.Max(1.0, reach);
            for (var i = 0; i < corners.Count; i++)
            {
                var before = Ends(perLeg[i]);
                var after = Ends(perLeg[i + 1]);
                foreach (var pair in new[] { (Lines: perLeg[i], Own: before, Other: after), (Lines: perLeg[i + 1], Own: after, Other: before) })
                    foreach (var line in pair.Own.Where(l => JoggedSection.RunsOn(l.Value, pair.Other.Values, corners[i], tolerance)))
                    {
                        pair.Lines.Remove(line.Key);
                        line.Key.Dispose();
                        onCorners++;
                    }
            }
            return perLeg.SelectMany(l => l).ToList();
        }

        /// <summary>The straight lines and their two ends on the sheet.</summary>
        private static Dictionary<Entity, double[]> Ends(IEnumerable<Entity> lines) =>
            lines.OfType<Line>().ToDictionary(l => (Entity)l, l => new[] { l.StartPoint.X, l.StartPoint.Y, l.EndPoint.X, l.EndPoint.Y });

        /// <summary>A leg's own move onto the sheet: its line along X from its place across the section, up along Y, never mirrored.</summary>
        private static Matrix3d LegToSheet(SectionLeg leg) =>
            Matrix3d.AlignCoordinateSystem(Pt(leg.Start), Vec(leg.Right), Vector3d.ZAxis, Vec(leg.Forward).Negate(),
                new Point3d(leg.Offset, 0, 0), Vector3d.XAxis, Vector3d.YAxis, Vector3d.ZAxis);

        private static Point3dCollection Line(JoggedSection jogged)
        {
            var line = new Point3dCollection { Pt(jogged.Legs[0].Start) };
            foreach (var leg in jogged.Legs) line.Add(Pt(leg.End));
            return line;
        }

        /// <summary>
        /// The lines of the second pass (hidden lines on) that the visible lines
        /// do not cover: the hidden ones (ObscuredLines). Measured in the view's
        /// own 2D, so a hidden edge right behind a visible one is not drawn
        /// twice. The covered ones are thrown away.
        /// </summary>
        private static List<Entity> Obscured(List<Entity> all, List<Entity> visible, double[] origin, double[] right, double[] up, double size)
        {
            var o = origin;
            double[] Flat2(Point3d p)
            {
                var d = new[] { p.X - o[0], p.Y - o[1], p.Z - o[2] };
                return new[] { SectionMath.Dot(d, right), SectionMath.Dot(d, up) };
            }
            var cover = visible.OfType<Curve>().Select(c => (IList<double[]>)CoverPoints(c).Select(Flat2).ToList()).ToList();
            var fractions = ObscuredLines.ProbeFractions();
            var probes = all.Select(e => (IList<double[]>)(e is Curve c ? ProbePoints(c, fractions).Select(Flat2).ToList() : new List<double[]>())).ToList();
            var hidden = ObscuredLines.Hidden(probes, cover, ObscuredLines.Tolerance(size));
            var kept = new List<Entity>();
            for (var i = 0; i < all.Count; i++)
            {
                if (hidden[i]) kept.Add(all[i]);
                else all[i].Dispose();
            }
            return kept;
        }

        /// <summary>Points along a visible line to measure against: a straight line's ends, a polyline's corners, a curve closely.</summary>
        private static IEnumerable<Point3d> CoverPoints(Curve curve)
        {
            var points = new List<Point3d>();
            try
            {
                if (curve is Line line)
                {
                    points.Add(line.StartPoint);
                    points.Add(line.EndPoint);
                    return points;
                }
                double from = curve.StartParam, to = curve.EndParam;
                if (curve is Polyline polyline)
                {
                    for (var i = 0; i < polyline.NumberOfVertices; i++)
                    {
                        points.Add(polyline.GetPoint3dAt(i));
                        if (i + 1 >= polyline.NumberOfVertices && !polyline.Closed) break;
                        if (polyline.GetSegmentType(i) != SegmentType.Arc) continue;
                        for (var k = 1; k < 32; k++) points.Add(curve.GetPointAtParameter(i + k / 32.0));
                    }
                    if (polyline.Closed && polyline.NumberOfVertices > 0) points.Add(polyline.GetPoint3dAt(0));
                    return points;
                }
                for (var k = 0; k <= ObscuredLines.CoverSamples; k++)
                    points.Add(curve.GetPointAtParameter(from + (to - from) * k / ObscuredLines.CoverSamples));
            }
            catch (AcException)
            {
                // A curve AutoCAD cannot walk covers nothing.
            }
            return points;
        }

        /// <summary>Points along a line of the second pass, never at its ends.</summary>
        private static IEnumerable<Point3d> ProbePoints(Curve curve, double[] fractions)
        {
            var points = new List<Point3d>();
            try
            {
                double from = curve.StartParam, to = curve.EndParam;
                foreach (var t in fractions) points.Add(curve.GetPointAtParameter(from + (to - from) * t));
            }
            catch (AcException)
            {
                // No probes: it is not drawn as hidden.
            }
            return points;
        }

        /// <summary>The hidden lines' layer and linetype.</summary>
        private sealed class HiddenStyle
        {
            public string Layer { get; set; } = "HIDDEN";
            public ObjectId LayerId { get; set; }
            public ObjectId Linetype { get; set; }
            /// <summary>The layer's own linetype is continuous, so the lines carry HIDDEN themselves.</summary>
            public bool OnTheLines { get; set; }
            public bool MadeLayer { get; set; }
        }

        /// <summary>
        /// The layer for hidden lines (HIDDEN unless named), made with the HIDDEN
        /// linetype if missing; the linetype loaded from acadiso.lin (a metric
        /// drawing) or acad.lin if the drawing does not have it. A layer already
        /// there keeps its settings: if its linetype is continuous, the hidden
        /// lines carry HIDDEN themselves so they still show dashed.
        /// </summary>
        private static HiddenStyle HiddenLayer(Database db, Transaction tr, string name)
        {
            var style = new HiddenStyle { Layer = name.Length > 0 ? name : "HIDDEN" };
            style.Linetype = HiddenLinetype(db, tr);
            var layers = (LayerTable)tr.GetObject(db.LayerTableId, OpenMode.ForRead);
            if (layers.Has(style.Layer))
            {
                style.LayerId = layers[style.Layer];
                var record = (LayerTableRecord)tr.GetObject(style.LayerId, OpenMode.ForRead);
                style.OnTheLines = record.LinetypeObjectId == db.ContinuousLinetype;
                return style;
            }
            try
            {
                SymbolUtilityServices.ValidateSymbolName(style.Layer, false);
            }
            catch (AcException)
            {
                throw new RunRefusal("'" + style.Layer + "' cannot be a layer name.");
            }
            layers.UpgradeOpen();
            var made = new LayerTableRecord { Name = style.Layer, LinetypeObjectId = style.Linetype };
            style.LayerId = layers.Add(made);
            tr.AddNewlyCreatedDBObject(made, true);
            style.MadeLayer = true;
            return style;
        }

        private static ObjectId HiddenLinetype(Database db, Transaction tr)
        {
            const string Name = "HIDDEN";
            var types = (LinetypeTable)tr.GetObject(db.LinetypeTableId, OpenMode.ForRead);
            if (types.Has(Name)) return types[Name];
            var files = db.Measurement == MeasurementValue.Metric ? new[] { "acadiso.lin", "acad.lin" } : new[] { "acad.lin", "acadiso.lin" };
            foreach (var file in files)
            {
                try
                {
                    db.LoadLineTypeFile(Name, file);
                }
                catch (AcException)
                {
                    continue;
                }
                types = (LinetypeTable)tr.GetObject(db.LinetypeTableId, OpenMode.ForRead);
                if (types.Has(Name)) return types[Name];
            }
            throw new RunRefusal("AutoCAD could not load the HIDDEN linetype from acadiso.lin or acad.lin, so hidden lines cannot be shown dashed. " +
                                 "Make the hidden layer with linetype HIDDEN first (autocad_create_layer), or flatten without hidden lines.");
        }

        private static Point3d Pt(double[] p) => new Point3d(p[0], p[1], p[2]);

        private static Vector3d Vec(double[] v) => new Vector3d(v[0], v[1], v[2]);

        private static IEnumerable<double[]> Samples(Curve curve)
        {
            var points = new List<double[]>();
            try
            {
                double from = curve.StartParam, to = curve.EndParam;
                for (var k = 0; k <= CurveSamples; k++)
                {
                    var p = curve.GetPointAtParameter(from + (to - from) * k / CurveSamples);
                    points.Add(new[] { p.X, p.Y, p.Z });
                }
            }
            catch (AcException)
            {
                // A curve AutoCAD cannot walk still lies where its extents say.
            }
            return points;
        }

        /// <summary>[minX, minY, maxX, maxY] of flat lines.</summary>
        private static double[] Extents(List<Entity> lines)
        {
            var e = Extents3(lines);
            return new[] { e[0], e[1], e[3], e[4] };
        }

        private static double[] Extents3(List<Entity> lines)
        {
            var low = new[] { double.MaxValue, double.MaxValue, double.MaxValue };
            var high = new[] { double.MinValue, double.MinValue, double.MinValue };
            foreach (var entity in lines)
            {
                try
                {
                    var box = entity.GeometricExtents;
                    low[0] = Math.Min(low[0], box.MinPoint.X);
                    low[1] = Math.Min(low[1], box.MinPoint.Y);
                    low[2] = Math.Min(low[2], box.MinPoint.Z);
                    high[0] = Math.Max(high[0], box.MaxPoint.X);
                    high[1] = Math.Max(high[1], box.MaxPoint.Y);
                    high[2] = Math.Max(high[2], box.MaxPoint.Z);
                }
                catch (AcException)
                {
                    // No extents: it is still drawn.
                }
            }
            if (low[0] == double.MaxValue) return new double[6];
            return new[] { low[0], low[1], low[2], high[0], high[1], high[2] };
        }

        private static (double[] low, double[] high) Box(IEnumerable<Entity> entities)
        {
            var low = new[] { double.MaxValue, double.MaxValue, double.MaxValue };
            var high = new[] { double.MinValue, double.MinValue, double.MinValue };
            foreach (var entity in entities)
            {
                Extents3d box;
                try
                {
                    box = entity.GeometricExtents;
                }
                catch (AcException)
                {
                    continue;
                }
                low[0] = Math.Min(low[0], box.MinPoint.X);
                low[1] = Math.Min(low[1], box.MinPoint.Y);
                low[2] = Math.Min(low[2], box.MinPoint.Z);
                high[0] = Math.Max(high[0], box.MaxPoint.X);
                high[1] = Math.Max(high[1], box.MaxPoint.Y);
                high[2] = Math.Max(high[2], box.MaxPoint.Z);
            }
            if (low[0] == double.MaxValue) throw new RunRefusal("AutoCAD gives no extents for these solids, so there is nothing to look at.");
            return (low, high);
        }

        /// <summary>A new block of the lines (layer 0, ByBlock, as a block should be) and one reference to it.</summary>
        private static BlockReference Insert(Database db, Transaction tr, BlockTableRecord space, string name, List<Entity> lines, Point3d at, RunArgs args,
            ISet<Entity>? hidden = null, HiddenStyle? hiddenStyle = null)
        {
            Validate(name);
            var blocks = (BlockTable)tr.GetObject(db.BlockTableId, OpenMode.ForWrite);
            var holder = new BlockTableRecord { Name = name, Origin = Point3d.Origin };
            var holderId = blocks.Add(holder);
            tr.AddNewlyCreatedDBObject(holder, true);
            foreach (var entity in lines)
            {
                holder.AppendEntity(entity);
                tr.AddNewlyCreatedDBObject(entity, true);
                if (hiddenStyle != null && hidden != null && hidden.Contains(entity))
                {
                    // A hidden line on its own layer, dashed, so it can be turned off or plotted lighter.
                    entity.LayerId = hiddenStyle.LayerId;
                    entity.ColorIndex = 256;
                    if (hiddenStyle.OnTheLines) entity.LinetypeId = hiddenStyle.Linetype;
                    else entity.Linetype = "ByLayer";
                    continue;
                }
                entity.LayerId = db.LayerZero;
                entity.ColorIndex = 0;
            }
            var reference = new BlockReference(at, holderId);
            reference.SetDatabaseDefaults(db);
            space.AppendEntity(reference);
            tr.AddNewlyCreatedDBObject(reference, true);
            RunDrawing.Style(reference, db, tr, args);
            return reference;
        }

        private static void StyleNotes(Database db, Transaction tr, RunArgs args, Utf8JsonWriter w)
        {
            var layer = args.Text("layer").Trim();
            if (layer.Length > 0) w.WriteString("layer", layer);
        }

        /// <summary>A layer by name, made if missing (as every Heron tool does).</summary>
        private static string Layer(Database db, Transaction tr, string layer)
        {
            var layers = (LayerTable)tr.GetObject(db.LayerTableId, OpenMode.ForRead);
            if (layers.Has(layer)) return layer;
            try
            {
                SymbolUtilityServices.ValidateSymbolName(layer, false);
            }
            catch (AcException)
            {
                throw new RunRefusal("'" + layer + "' cannot be a layer name.");
            }
            layers.UpgradeOpen();
            var record = new LayerTableRecord { Name = layer };
            layers.Add(record);
            tr.AddNewlyCreatedDBObject(record, true);
            return layer;
        }

        private static BlockTableRecord ModelSpace(Database db, Transaction tr)
        {
            var blocks = (BlockTable)tr.GetObject(db.BlockTableId, OpenMode.ForRead);
            return (BlockTableRecord)tr.GetObject(blocks[BlockTableRecord.ModelSpace], OpenMode.ForWrite);
        }

        private static double[] InsertPoint(RunArgs args)
        {
            var at = args.Numbers("insert_at");
            if (at.Length < 2 || at.Length > 3) throw new RunRefusal("insert_at must be [x, y] or [x, y, z]: where the 2D drawing goes.");
            return new[] { at[0], at[1], at.Length == 3 ? at[2] : 0.0 };
        }

        private static List<double[]> Points(JsonElement value)
        {
            var points = new List<double[]>();
            if (value.ValueKind != JsonValueKind.Array) return points;
            foreach (var item in value.EnumerateArray())
            {
                if (item.ValueKind != JsonValueKind.Array) throw new RunRefusal("Every point must be [x, y] or [x, y, z].");
                points.Add(item.EnumerateArray().Where(v => v.ValueKind == JsonValueKind.Number).Select(v => v.GetDouble()).ToArray());
            }
            return points;
        }

        private static string BlockPrefix(string given, BlockTable blocks, string prefix)
        {
            var name = (given ?? "").Trim();
            if (name.Length > 0)
            {
                Validate(name);
                return name;
            }
            for (var n = 1; ; n++)
            {
                var candidate = prefix + n;
                if (!SectionMath.ViewNames.Any(v => blocks.Has(candidate + "-" + v.ToUpperInvariant()))) return candidate;
            }
        }

        private static string FreeName(BlockTable blocks, string prefix)
        {
            for (var n = 1; ; n++)
                if (!blocks.Has(prefix + n)) return prefix + n;
        }

        private static void Validate(string name)
        {
            try
            {
                SymbolUtilityServices.ValidateSymbolName(name, false);
            }
            catch (AcException)
            {
                throw new RunRefusal("'" + name + "' cannot be a block name.");
            }
        }

        private static void WriteTexts(Utf8JsonWriter w, string name, IEnumerable<string> values)
        {
            w.WriteStartArray(name);
            foreach (var value in values) w.WriteStringValue(value);
            w.WriteEndArray();
        }
    }
}
