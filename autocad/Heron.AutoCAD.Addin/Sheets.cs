using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using Autodesk.AutoCAD.ApplicationServices;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.Geometry;
using Heron.AutoCAD.Bridge;
using AcApp = Autodesk.AutoCAD.ApplicationServices.Application;

namespace Heron.AutoCAD.Addin
{
    /// <summary>
    /// Sheets made in .NET (#64, #65, D-90): a layout with its page setup, and a
    /// viewport in the layout's own block. Over COM both went through
    /// doc.PaperSpace, which threw a bare Automation error on a sheet made with
    /// Layouts.Add (known limit 23), and the page setup went busy part-way
    /// (#40). Here the sheet is one transaction: it all lands, or none of it.
    ///
    /// The scale, the frame and where the viewport goes are worked out by the
    /// server (acad/sheets.py); the plug-in is handed the numbers.
    /// </summary>
    internal static class Sheets
    {
        private const string Collection = "ACDB_ANNOTATIONSCALES";

        // ---------------------------------------------------------------------
        // A new sheet
        // ---------------------------------------------------------------------

        /// <summary>
        /// A new layout, empty or copied from another one with everything on it. An empty
        /// one is set to plot the layout at 1:1 on the plotter and sheet asked; a copy keeps
        /// its source's page setup except what is asked, as AutoCAD's own Move or Copy does
        /// (#339), and its tab goes last or where asked (#340). Every refusal
        /// comes before the layout is made: AutoCAD's layout manager is not trusted
        /// to take a new layout back out when the transaction is aborted.
        /// </summary>
        public static RunResult CreateLayout(Document doc, Database db, Transaction tr, RunArgs args)
        {
            var name = args.Text("name").Trim();
            var copyFrom = args.Text("copy_from").Trim();
            var plotter = args.Text("plotter").Trim();
            var paper = args.Text("paper_size").Trim();
            var orientation = args.Text("orientation").Trim().ToLowerInvariant();
            var styleSheet = args.Text("plot_style_table").Trim();
            var activate = args.Flag("activate", true);
            var place = args.Has("position") ? (int?)args.Number("position") : null;

            if (name.Length == 0) throw new RunRefusal("Give the new sheet a name, e.g. 'E-101'.");
            try
            {
                SymbolUtilityServices.ValidateSymbolName(name, false);
            }
            catch (Autodesk.AutoCAD.Runtime.Exception)
            {
                throw new RunRefusal("'" + name + "' cannot be a layout name.");
            }
            if (string.Equals(name, "Model", StringComparison.OrdinalIgnoreCase))
                throw new RunRefusal("'Model' is model space, not a sheet. Pick another name.");
            var layouts = Layouts(db, tr);
            if (layouts.Keys.Any(k => string.Equals(k, name, StringComparison.OrdinalIgnoreCase)))
                throw new RunRefusal("This drawing already has a layout called '" + name + "'. Pick another name, or change that one with autocad_page_setup.");

            Layout? source = null;
            if (copyFrom.Length > 0)
            {
                var found = layouts.FirstOrDefault(p => string.Equals(p.Key, copyFrom, StringComparison.OrdinalIgnoreCase));
                if (found.Key == null)
                    throw new RunRefusal("This drawing has no layout named '" + copyFrom + "'. Layouts: " + Names(layouts) + ".");
                source = (Layout)tr.GetObject(found.Value, OpenMode.ForRead);
                if (source.ModelType) throw new RunRefusal("'Model' is model space; copy a sheet instead.");
                copyFrom = source.LayoutName;
            }

            var psv = PlotSettingsValidator.Current;
            var plan = Plan(psv, db, source, plotter, paper, orientation, styleSheet);

            var manager = LayoutManager.Current;
            ObjectId id;
            if (source != null)
            {
                manager.CopyLayout(copyFrom, name);
                id = manager.GetLayoutId(name);
            }
            else
            {
                id = manager.CreateLayout(name);
            }

            // Never leave a half-made sheet: a second try would only be told the name is
            // taken. If anything below fails, the layout is deleted once the transaction is
            // aborted and nothing holds it open any more.
            PluginRunner.AfterAbort(() =>
            {
                var after = LayoutManager.Current;
                if (after.LayoutExists(name)) after.DeleteLayout(name);
            });
            var layout = (Layout)tr.GetObject(id, OpenMode.ForWrite);
            var written = new List<(string key, string value)>();
            if (source != null) ApplyToCopy(psv, layout, plan, written);
            else Apply(psv, layout, plan, written);
            // AutoCAD puts each copy at the second tab, ahead of the copy made before it (#340).
            var placed = source != null || place.HasValue;
            if (placed) PlaceTab(db, tr, layout, place);

            // Making it current waits for the commit: a layout that the transaction
            // could still take back must never be the one on screen.
            if (activate) PluginRunner.AfterCommit(() => MakeCurrent(name));

            return RunResult.Done(w =>
            {
                w.WriteBoolean("created", true);
                w.WriteString("layout", layout.LayoutName);
                w.WriteNumber("tab_order", layout.TabOrder);
                if (source != null) w.WriteString("copied_from", copyFrom);
                w.WriteBoolean("activated", activate);
                w.WriteStartObject("page_setup");
                if (source != null) w.WriteString("kept_from", copyFrom);
                foreach (var (key, value) in written) w.WriteString(key, value);
                // Read off the sheet, not what was meant.
                w.WriteString("plot_area", layout.PlotType.ToString().ToLowerInvariant());
                var scale = ScaleOf(layout);
                if (scale.Length > 0) w.WriteString("scale", scale);
                w.WriteBoolean("centred", layout.PlotCentered);
                w.WriteEndObject();
                if (placed) w.WriteBoolean("tab_placed", true);
                WritePaper(w, layout);
            });
        }

        private sealed class PagePlan
        {
            public string Device = "";
            public string Media = "";
            public string StyleSheet = "";
            public string Orientation = "";
        }

        /// <summary>
        /// The plotter, sheet and plot style table, checked against what AutoCAD offers
        /// before anything is made, and tried on a page setup that is not in the drawing:
        /// what AutoCAD would refuse on the new layout it refuses here instead.
        /// </summary>
        private static PagePlan Plan(PlotSettingsValidator psv, Database db, Layout? source, string plotter, string paper, string orientation, string styleSheet)
        {
            var plan = new PagePlan();
            if (orientation.Length > 0 && orientation != "portrait" && orientation != "landscape")
                throw new RunRefusal("orientation must be 'portrait' or 'landscape'.");

            using (var trial = new PlotSettings(false))
            {
                if (source != null)
                {
                    trial.CopyFrom(source);
                    psv.RefreshLists(trial);
                }
                if (plotter.Length > 0)
                {
                    var devices = psv.GetPlotDeviceList().Cast<string>().ToList();
                    var device = devices.FirstOrDefault(d => string.Equals(d, plotter, StringComparison.OrdinalIgnoreCase));
                    if (device == null)
                        throw new RunRefusal("AutoCAD has no plotter called '" + plotter + "'. Use the name exactly as Page Setup lists it, e.g. 'DWG To PDF.pc3'.");
                    psv.SetPlotConfigurationName(trial, device, null);
                    psv.RefreshLists(trial);
                    plan.Device = device;
                }
                if (paper.Length > 0)
                {
                    if (plan.Device.Length == 0 && source == null)
                        throw new RunRefusal("A paper size needs the plotter it comes from: pass plotter (e.g. 'DWG To PDF.pc3') as well, or leave paper_size out.");
                    var names = psv.GetCanonicalMediaNameList(trial).Cast<string>().ToList();
                    if (names.Count == 0)
                        throw new RunRefusal("AutoCAD reported no sheet sizes for the plotter '" + trial.PlotConfigurationName + "'. Set a plotter such as 'DWG To PDF.pc3'.");
                    var wanted = paper;
                    var lower = paper.ToLowerInvariant();
                    if (orientation.Length > 0 && !lower.Contains("portrait") && !lower.Contains("landscape")) wanted = paper + " " + orientation;
                    var media = SheetMath.MatchMedia(names, wanted);
                    if (media == null)
                        throw new RunRefusal("'" + paper + "' is not a paper size the " + trial.PlotConfigurationName + " plotter offers. Sizes it has: "
                            + string.Join(", ", SheetMath.MediaSizes(names)) + ". Add 'portrait' for an upright sheet.");
                    Try(() => psv.SetCanonicalMediaName(trial, media), "AutoCAD would not set the sheet '" + media + "'");
                    plan.Media = media;
                    plan.Orientation = orientation;
                }
                if (styleSheet.Length > 0)
                {
                    var sheets = psv.GetPlotStyleSheetList().Cast<string>().ToList();
                    var sheet = sheets.FirstOrDefault(s => string.Equals(s, styleSheet, StringComparison.OrdinalIgnoreCase));
                    if (sheet == null)
                        throw new RunRefusal("AutoCAD has no plot style table called '" + styleSheet + "'. Tables it has: " + string.Join(", ", sheets.Take(30)) + ".");
                    // A colour-dependent drawing takes a .ctb, a named-style one an .stb.
                    var ctb = sheet.EndsWith(".ctb", StringComparison.OrdinalIgnoreCase);
                    if (db.PlotStyleMode && !ctb)
                        throw new RunRefusal("This drawing uses colour-dependent plot styles, so it takes a .ctb table (such as monochrome.ctb), not '" + sheet + "'.");
                    if (!db.PlotStyleMode && ctb)
                        throw new RunRefusal("This drawing uses named plot styles, so it takes an .stb table (such as monochrome.stb), not '" + sheet + "'.");
                    Try(() => psv.SetCurrentStyleSheet(trial, sheet), "AutoCAD would not use the plot style table '" + sheet + "'");
                    plan.StyleSheet = sheet;
                }
            }
            return plan;
        }

        private static void Try(Action action, string refusal)
        {
            try
            {
                action();
            }
            catch (Autodesk.AutoCAD.Runtime.Exception ex)
            {
                throw new RunRefusal(refusal + " (" + ex.ErrorStatus + ").");
            }
        }

        /// <summary>
        /// The sheet's tab at a place among the sheets, last when none is asked. Every tab
        /// gets its number: AutoCAD wants them one after the other with none twice.
        /// </summary>
        private static void PlaceTab(Database db, Transaction tr, Layout made, int? place)
        {
            var sheets = Layouts(db, tr).Values.Select(id => (Layout)tr.GetObject(id, OpenMode.ForRead)).Where(l => !l.ModelType).ToList();
            var others = sheets.Where(l => l.ObjectId != made.ObjectId).OrderBy(l => l.TabOrder).Select(l => l.LayoutName);
            var order = SheetMath.TabsWith(others, made.LayoutName, place);
            for (var i = 0; i < order.Count; i++)
            {
                var layout = sheets.First(l => l.LayoutName == order[i]);
                if (layout.TabOrder == i + 1) continue;
                if (!layout.IsWriteEnabled) layout.UpgradeOpen();
                layout.TabOrder = i + 1;
            }
        }

        /// <summary>A sheet's plot scale as it goes on the sheet, or "fit".</summary>
        private static string ScaleOf(PlotSettings page)
        {
            if (page.UseStandardScale)
                return page.StdScaleType == StdScaleType.ScaleToFit ? "fit" : page.StdScale > 0 ? SheetMath.ScaleName(page.StdScale) : "";
            var custom = page.CustomPrintScale;
            return custom.Numerator > 0 && custom.Denominator > 0 ? SheetMath.ScaleName(custom.Numerator / custom.Denominator) : "";
        }

        /// <summary>
        /// Only what was asked, written over the page setup a copy brought with it; then
        /// what it has, for the answer. Another plotter keeps the source's sheet size when it
        /// offers it: AutoCAD drops to the plotter's own default size.
        /// </summary>
        private static void ApplyToCopy(PlotSettingsValidator psv, Layout layout, PagePlan plan, List<(string key, string value)> written)
        {
            using (var ps = new PlotSettings(layout.ModelType))
            {
                ps.CopyFrom(layout);
                var changed = false;
                var other = plan.Device.Length > 0 && !string.Equals(plan.Device, layout.PlotConfigurationName, StringComparison.OrdinalIgnoreCase);
                if (other)
                {
                    var mediaWas = layout.CanonicalMediaName ?? "";
                    var turnWas = layout.PlotRotation;
                    psv.SetPlotConfigurationName(ps, plan.Device, plan.Media.Length > 0 ? plan.Media : null);
                    psv.RefreshLists(ps);
                    if (plan.Media.Length == 0 && psv.GetCanonicalMediaNameList(ps).Cast<string>().Contains(mediaWas))
                    {
                        psv.SetCanonicalMediaName(ps, mediaWas);
                        psv.SetPlotRotation(ps, turnWas);
                    }
                    changed = true;
                }
                else if (plan.Media.Length > 0)
                {
                    psv.RefreshLists(ps);
                    psv.SetCanonicalMediaName(ps, plan.Media);
                    changed = true;
                }
                if (plan.Media.Length > 0 && plan.Orientation.Length > 0)
                    psv.SetPlotRotation(ps, SheetMath.PlotTurned(plan.Media, plan.Orientation) ? PlotRotation.Degrees090 : PlotRotation.Degrees000);
                if (plan.StyleSheet.Length > 0)
                {
                    psv.SetCurrentStyleSheet(ps, plan.StyleSheet);
                    ps.PlotPlotStyles = true;
                    changed = true;
                }
                if (changed) layout.CopyFrom(ps);

                written.Add(("plotter", layout.PlotConfigurationName ?? ""));
                written.Add(("paper_size", LocaleName(psv, ps, layout.CanonicalMediaName ?? "")));
                if (plan.Orientation.Length > 0) written.Add(("orientation", plan.Orientation));
                written.Add(("plot_rotation", Rotation(layout.PlotRotation).ToString(System.Globalization.CultureInfo.InvariantCulture)));
                written.Add(("plot_style_table", layout.CurrentStyleSheet ?? ""));
            }
        }

        /// <summary>The page setup written to a new, empty layout.</summary>
        private static void Apply(PlotSettingsValidator psv, Layout layout, PagePlan plan, List<(string key, string value)> written)
        {
            using (var ps = new PlotSettings(layout.ModelType))
            {
                ps.CopyFrom(layout);
                if (plan.Device.Length > 0)
                {
                    psv.SetPlotConfigurationName(ps, plan.Device, plan.Media.Length > 0 ? plan.Media : null);
                    psv.RefreshLists(ps);
                    written.Add(("plotter", plan.Device));
                }
                else if (plan.Media.Length > 0)
                {
                    psv.RefreshLists(ps);
                    psv.SetCanonicalMediaName(ps, plan.Media);
                }
                if (plan.Media.Length > 0)
                {
                    written.Add(("paper_size", LocaleName(psv, ps, plan.Media)));
                    if (plan.Orientation.Length > 0) written.Add(("orientation", plan.Orientation));
                    // The medium was picked the right way round, so the plot is not turned,
                    // whatever the template had (D-125): a new layout kept the template's 90
                    // degrees on an 841 x 594 sheet and was reported upright (2026-11-22).
                    var turned = SheetMath.PlotTurned(plan.Media, plan.Orientation);
                    psv.SetPlotRotation(ps, turned ? PlotRotation.Degrees090 : PlotRotation.Degrees000);
                    written.Add(("plot_rotation", turned ? "90" : "0"));
                }
                psv.SetPlotType(ps, Autodesk.AutoCAD.DatabaseServices.PlotType.Layout);
                psv.SetUseStandardScale(ps, true);
                psv.SetStdScaleType(ps, StdScaleType.StdScale1To1);
                try
                {
                    psv.SetPlotCentered(ps, true);
                }
                catch (Autodesk.AutoCAD.Runtime.Exception)
                {
                    // A layout plot is placed by its own origin; AutoCAD may not centre it.
                }
                if (plan.StyleSheet.Length > 0)
                {
                    psv.SetCurrentStyleSheet(ps, plan.StyleSheet);
                    ps.PlotPlotStyles = true;
                    written.Add(("plot_style_table", plan.StyleSheet));
                }
                layout.CopyFrom(ps);
            }
        }

        private static string LocaleName(PlotSettingsValidator psv, PlotSettings ps, string media)
        {
            try
            {
                var names = psv.GetCanonicalMediaNameList(ps).Cast<string>().ToList();
                var index = names.FindIndex(n => n == media);
                return index >= 0 ? psv.GetLocaleMediaName(ps, index) : media;
            }
            catch (Autodesk.AutoCAD.Runtime.Exception)
            {
                return media;
            }
        }

        /// <summary>
        /// The sheet a layout is set to, the same facts the server reads over COM
        /// (tools/sheets.py _paper_of), in paper-space terms. The layout keeps its
        /// paper size and margins in millimetres and the media's own way round, so
        /// an inch layout is divided by 25.4 and a sheet plotted at 90 or 270 degrees
        /// has its two sides swapped (the rule of Autodesk's GetMaximumExtents sample).
        /// </summary>
        private static void WritePaper(Utf8JsonWriter w, Layout layout)
        {
            var size = layout.PlotPaperSize;
            var margins = layout.PlotPaperMargins;
            var per = layout.PlotPaperUnits == PlotPaperUnit.Inches ? 25.4 : 1.0;
            var turned = layout.PlotRotation == PlotRotation.Degrees090 || layout.PlotRotation == PlotRotation.Degrees270;
            SheetMath.PaperInUnits(size.X, size.Y, margins.MinPoint.X, margins.MinPoint.Y, margins.MaxPoint.X, margins.MaxPoint.Y,
                per, turned, out var sheet, out var edges);
            w.WriteStartObject("paper");
            w.WriteString("media", layout.CanonicalMediaName ?? "");
            w.WriteString("plotter", layout.PlotConfigurationName ?? "");
            w.WriteStartArray("size");
            foreach (var value in sheet) w.WriteNumberValue(Math.Round(value, 4));
            w.WriteEndArray();
            w.WriteStartArray("margins");
            foreach (var value in edges) w.WriteNumberValue(Math.Round(value, 4));
            w.WriteEndArray();
            w.WriteNumber("plot_rotation_degrees", Rotation(layout.PlotRotation));
            w.WriteString("paper_units", layout.PlotPaperUnits == PlotPaperUnit.Inches ? "inches" : layout.PlotPaperUnits == PlotPaperUnit.Pixels ? "pixels" : "mm");
            w.WriteEndObject();
        }

        private static int Rotation(PlotRotation rotation)
        {
            switch (rotation)
            {
                case PlotRotation.Degrees090: return 90;
                case PlotRotation.Degrees180: return 180;
                case PlotRotation.Degrees270: return 270;
                default: return 0;
            }
        }

        // ---------------------------------------------------------------------
        // A viewport
        // ---------------------------------------------------------------------

        /// <summary>
        /// A viewport in a layout's own block, aimed, at an exact scale, twisted,
        /// clipped to an outline when asked, with its annotation scale, and locked.
        /// The view is set from numbers (centre, twist, scale), not by zooming
        /// through it, so it needs no model space inside it and nothing on screen.
        /// </summary>
        public static RunResult AddViewport(Document doc, Database db, Transaction tr, RunArgs args)
        {
            var sheetName = args.Text("layout").Trim();
            var centre = args.Numbers("paper_centre");
            var width = args.Number("paper_width");
            var height = args.Number("paper_height");
            var look = args.Numbers("look_at");
            var twist = args.Number("twist", 0.0);
            var ratio = args.Number("scale_ratio");
            // The scale on paper, when AutoCAD's number is another one: millimetres on a sheet in inches.
            var annotationRatio = args.Number("annotation_ratio", ratio);
            var locked = args.Flag("locked", true);
            var clipHandle = args.Text("clip_handle").Trim();
            var clipFlat = args.Numbers("clip_outline");
            var annotation = args.Text("annotation_scale").Trim();

            if (centre.Length < 2) throw new RunRefusal("The operation needs 'paper_centre' as [x, y].");
            if (look.Length < 2) throw new RunRefusal("The operation needs 'look_at' as [x, y].");
            if (!(width > 0) || !(height > 0)) throw new RunRefusal("A viewport needs a width and a height above zero on the paper.");
            if (!(ratio > 0) || double.IsInfinity(ratio)) throw new RunRefusal("A viewport needs a scale above zero.");
            if (clipHandle.Length > 0 && clipFlat.Length > 0) throw new RunRefusal("Clip to an outline or to an object, not both.");

            var layouts = Layouts(db, tr);
            Layout sheet;
            if (sheetName.Length == 0)
            {
                sheetName = LayoutManager.Current.CurrentLayout;
            }
            var entry = layouts.FirstOrDefault(p => string.Equals(p.Key, sheetName, StringComparison.OrdinalIgnoreCase));
            if (entry.Key == null)
                throw new RunRefusal("This drawing has no layout named '" + sheetName + "'. Layouts: " + Names(layouts) + ".");
            sheet = (Layout)tr.GetObject(entry.Value, OpenMode.ForRead);
            if (sheet.ModelType) throw new RunRefusal("Model space is not a sheet. Name the layout the viewport goes on.");
            sheetName = sheet.LayoutName;
            var blockId = sheet.BlockTableRecordId;

            List<(double x, double y)>? outline = null;
            if (clipFlat.Length > 0)
            {
                outline = SheetMath.Outline(clipFlat, out var refusal);
                if (outline == null) throw new RunRefusal(refusal ?? "That clip outline is not a shape.");
            }
            ObjectId clipId = ObjectId.Null;
            if (clipHandle.Length > 0)
            {
                clipId = RunDrawing.IdOf(db, clipHandle);
                var shape = tr.GetObject(clipId, OpenMode.ForRead);
                if (!(shape is Entity owned) || owned.OwnerId != blockId)
                    throw new RunRefusal(clipHandle + " is not on the sheet '" + sheetName + "'. Draw the clip outline on that sheet, in paper space.");
                var closed = shape is Region || (shape is Curve curve && curve.Closed);
                if (!closed || shape is Viewport)
                    throw new RunRefusal(clipHandle + " is " + RunDrawing.Kind(shape) + ". A viewport is clipped to a closed polyline, circle, ellipse, spline or region.");
            }

            // The annotation scale is found now and only made at the end, after every
            // refusal: the drawing's scale list is not trusted to roll back.
            var annotationScale = FindScaleOrName(db, annotation, annotationRatio, out var scaleToMake);

            var layerName = args.Text("layer").Trim();
            if (layerName.Length > 0)
            {
                try
                {
                    SymbolUtilityServices.ValidateSymbolName(layerName, false);
                }
                catch (Autodesk.AutoCAD.Runtime.Exception)
                {
                    throw new RunRefusal("'" + layerName + "' cannot be a layer name.");
                }
            }

            // On screen, after every refusal and before anything in the layout is opened
            // to write: AutoCAD turns a viewport on in the sheet that is current.
            MakeCurrent(sheetName);

            var notes = new List<(string key, string value)>();
            var space = (BlockTableRecord)tr.GetObject(blockId, OpenMode.ForWrite);
            var vp = new Viewport();
            vp.SetDatabaseDefaults(db);
            vp.CenterPoint = new Point3d(centre[0], centre[1], 0.0);
            vp.Width = width;
            vp.Height = height;
            space.AppendEntity(vp);
            tr.AddNewlyCreatedDBObject(vp, true);
            RunDrawing.Style(vp, db, tr, args);

            vp.ViewDirection = Vector3d.ZAxis;
            vp.ViewTarget = Point3d.Origin;
            vp.TwistAngle = twist * Math.PI / 180.0;
            SheetMath.ViewCentre(look[0], look[1], twist, out var dx, out var dy);
            vp.ViewCenter = new Point2d(dx, dy);
            // CustomScale alone: it makes the scale a custom one itself. Setting
            // StandardScale to CustomScale is refused with eInvalidInput, which failed
            // every viewport on 2026-11-22 (add-in log, Sheets.cs set_StandardScale; D-125).
            vp.CustomScale = ratio;

            string clippedTo = "";
            if (outline != null)
            {
                var border = new Polyline();
                border.SetDatabaseDefaults(db);
                for (var i = 0; i < outline.Count; i++) border.AddVertexAt(i, new Point2d(outline[i].x, outline[i].y), 0, 0, 0);
                border.Closed = true;
                border.Layer = vp.Layer;
                space.AppendEntity(border);
                tr.AddNewlyCreatedDBObject(border, true);
                clipId = border.ObjectId;
                clippedTo = border.Handle.ToString();
            }
            else if (!clipId.IsNull)
            {
                clippedTo = clipHandle.ToUpperInvariant();
            }
            if (!clipId.IsNull)
            {
                vp.NonRectClipEntityId = clipId;
                vp.NonRectClipOn = true;
            }

            vp.On = true;
            vp.Locked = locked;

            var scaleAdded = false;
            if (scaleToMake != null)
            {
                annotationScale = MakeScale(db, scaleToMake, annotationRatio);
                scaleAdded = annotationScale != null;
                if (annotationScale == null) notes.Add(("annotation_scale_note", ScaleNotAdded(scaleToMake)));
            }
            if (annotationScale != null) vp.AnnotationScale = annotationScale;
            // As Viewports.Change does: the annotation scale must not move the viewport's own.
            if (Math.Abs(vp.CustomScale / ratio - 1.0) > 1e-9)
            {
                vp.Locked = false;
                vp.CustomScale = ratio;
                vp.Locked = locked;
            }

            PluginRunner.AfterCommit(() => doc.Editor.Regen());

            var handle = vp.Handle.ToString();
            var layer = vp.Layer;
            var scaleSet = vp.CustomScale;
            var annotationName = annotationScale?.Name ?? "";
            return RunResult.Done(w =>
            {
                w.WriteBoolean("created", true);
                w.WriteString("handle", handle);
                w.WriteString("layout", sheetName);
                w.WriteString("layer", layer);
                w.WriteNumber("scale_set", Math.Round(scaleSet, 12));
                w.WriteBoolean("locked", locked);
                w.WriteStartArray("view_centre");
                w.WriteNumberValue(Math.Round(dx, 6));
                w.WriteNumberValue(Math.Round(dy, 6));
                w.WriteEndArray();
                w.WriteBoolean("clipped", clippedTo.Length > 0);
                if (clippedTo.Length > 0) w.WriteString("clip_handle", clippedTo);
                if (annotationName.Length > 0) w.WriteString("annotation_scale", annotationName);
                if (scaleAdded) w.WriteBoolean("annotation_scale_added", true);
                foreach (var (key, value) in notes) w.WriteString(key, value);
            });
        }

        /// <summary>
        /// The annotation scale asked for, when the drawing has it. When it is the viewport's
        /// own scale and missing, null and the name to make it by; any other missing one is refused.
        /// </summary>
        internal static AnnotationScale? FindScaleOrName(Database db, string annotation, double ratio, out string? toMake)
        {
            toMake = null;
            if (annotation.Length == 0) return null;
            var found = FindScale(db, annotation, ratio);
            if (found != null) return found;
            if (!string.Equals(annotation, SheetMath.ScaleName(ratio), StringComparison.OrdinalIgnoreCase))
                throw new RunRefusal("This drawing has no annotation scale called '" + annotation + "'. Use the viewport's own scale, or one autocad_list_annotation_scales shows.");
            toMake = SheetMath.ScaleName(ratio);
            return null;
        }

        /// <summary>A scale added to the drawing's list, or null when AutoCAD did not add it.</summary>
        internal static AnnotationScale? MakeScale(Database db, string name, double ratio)
        {
            SheetMath.ScaleUnits(ratio, out var paperUnits, out var drawingUnits);
            var collection = db.ObjectContextManager.GetContextCollection(Collection);
            collection.AddContext(new AnnotationScale { Name = name, PaperUnits = paperUnits, DrawingUnits = drawingUnits });
            return FindScale(db, name, ratio);
        }

        internal static string ScaleNotAdded(string name) =>
            "AutoCAD did not add the scale " + name + " to the drawing's list, so the viewport keeps its own annotation scale.";

        /// <summary>An annotation scale of the drawing by name, else one at the same ratio.</summary>
        private static AnnotationScale? FindScale(Database db, string name, double ratio)
        {
            var collection = db.ObjectContextManager.GetContextCollection(Collection);
            AnnotationScale? sameRatio = null;
            foreach (ObjectContext context in collection)
            {
                if (!(context is AnnotationScale scale)) continue;
                if (string.Equals(scale.Name, name, StringComparison.OrdinalIgnoreCase)) return scale;
                if (sameRatio == null && SheetMath.SameScale(scale.PaperUnits, scale.DrawingUnits, ratio)
                    && string.Equals(name, SheetMath.ScaleName(ratio), StringComparison.OrdinalIgnoreCase))
                    sameRatio = scale;
            }
            return sameRatio;
        }

        // ---------------------------------------------------------------------
        // The sheet on screen, for autocad_status (#39)
        // ---------------------------------------------------------------------

        /// <summary>The current layout, how many objects its block holds and how many of them are viewports.</summary>
        public static RunResult ActiveSheet(Database db, Transaction tr)
        {
            var name = LayoutManager.Current.CurrentLayout;
            var id = LayoutManager.Current.GetLayoutId(name);
            var layout = (Layout)tr.GetObject(id, OpenMode.ForRead);
            var block = (BlockTableRecord)tr.GetObject(layout.BlockTableRecordId, OpenMode.ForRead);
            var entities = 0;
            var viewports = 0;
            var viewportClass = Autodesk.AutoCAD.Runtime.RXObject.GetClass(typeof(Viewport));
            foreach (ObjectId item in block)
            {
                entities++;
                if (item.ObjectClass.IsDerivedFrom(viewportClass)) viewports++;
            }
            return RunResult.Done(w =>
            {
                w.WriteString("layout", layout.LayoutName);
                w.WriteBoolean("model", layout.ModelType);
                w.WriteNumber("entities", entities);
                w.WriteNumber("viewports", viewports);
            });
        }

        // ---------------------------------------------------------------------
        // Helpers
        // ---------------------------------------------------------------------

        /// <summary>
        /// Puts a sheet on screen without AutoCAD's own default viewport: Heron cuts the
        /// viewports itself, at a real scale, so LAYOUTCREATEVIEWPORT is off while the
        /// sheet is first opened, and put back straight after.
        /// </summary>
        internal static void MakeCurrent(string name)
        {
            var manager = LayoutManager.Current;
            if (string.Equals(manager.CurrentLayout, name, StringComparison.OrdinalIgnoreCase)) return;
            var was = AcApp.GetSystemVariable("LAYOUTCREATEVIEWPORT");
            try
            {
                AcApp.SetSystemVariable("LAYOUTCREATEVIEWPORT", 0);
                manager.CurrentLayout = name;
            }
            finally
            {
                try
                {
                    AcApp.SetSystemVariable("LAYOUTCREATEVIEWPORT", was);
                }
                catch (System.Exception ex)
                {
                    HeronLog.Error("Put LAYOUTCREATEVIEWPORT back", ex);
                }
            }
        }

        private static Dictionary<string, ObjectId> Layouts(Database db, Transaction tr)
        {
            var found = new Dictionary<string, ObjectId>(StringComparer.OrdinalIgnoreCase);
            var dictionary = (DBDictionary)tr.GetObject(db.LayoutDictionaryId, OpenMode.ForRead);
            foreach (DBDictionaryEntry item in dictionary) found[item.Key] = item.Value;
            return found;
        }

        private static string Names(Dictionary<string, ObjectId> layouts)
        {
            var names = layouts.Keys.Where(k => !string.Equals(k, "Model", StringComparison.OrdinalIgnoreCase)).OrderBy(k => k, StringComparer.OrdinalIgnoreCase).ToList();
            return names.Count == 0 ? "none" : string.Join(", ", names);
        }
    }
}
