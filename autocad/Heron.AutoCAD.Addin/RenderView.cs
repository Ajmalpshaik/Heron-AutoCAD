using System;
using System.Collections.Generic;
using System.Text.Json;
using Autodesk.AutoCAD.ApplicationServices;
using Autodesk.AutoCAD.Colors;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.Geometry;
using Autodesk.AutoCAD.Runtime;
using Heron.AutoCAD.Bridge;
using AcApp = Autodesk.AutoCAD.ApplicationServices.Core.Application;
using AcException = Autodesk.AutoCAD.Runtime.Exception;
using DbLight = Autodesk.AutoCAD.DatabaseServices.Light;
using Gi = Autodesk.AutoCAD.GraphicsInterface;

namespace Heron.AutoCAD.Addin
{
    /// <summary>
    /// Setting a render up from the chat (D-86, D-87): the visual style read
    /// back, a named perspective camera, the sun's date and time, and the
    /// lights listed and switched. Heron never renders: the modeller presses
    /// Render. COM has no call for any of these.
    /// </summary>
    internal static class RenderView
    {
        /// <summary>Read: the active viewport's visual style, and whether it looks in perspective.</summary>
        public static RunResult CurrentView(Document doc, Transaction tr)
        {
            var db = doc.Database;
            var styles = StyleNames(db, tr);
            string? onScreen = null, saved = null;
            bool perspective;
            double lens;
            using (var view = doc.Editor.GetCurrentView())
            {
                onScreen = StyleName(styles, view.VisualStyleId);
                perspective = view.PerspectiveEnabled;
                lens = view.LensLength;
            }
            var active = doc.Editor.ActiveViewportId;
            if (!active.IsNull && !active.IsErased)
            {
                var record = tr.GetObject(active, OpenMode.ForRead);
                if (record is AbstractViewTableRecord tile) saved = StyleName(styles, tile.VisualStyleId);
                else if (record is Viewport viewport) saved = StyleName(styles, viewport.VisualStyleId);
            }
            return RunResult.Done(w =>
            {
                WriteText(w, "visual_style", onScreen ?? saved);
                WriteText(w, "visual_style_on_screen", onScreen);
                WriteText(w, "visual_style_saved", saved);
                w.WriteBoolean("model_tab", db.TileMode);
                w.WriteBoolean("perspective", perspective);
                if (perspective) w.WriteNumber("lens_mm", Math.Round(lens, 3));
            });
        }

        /// <summary>
        /// Change: a named perspective view at an eye point, looking at a
        /// target, through a lens. Written as a view record with perspective on
        /// and the lens set (never DVIEW, which waits for picks). It can also be
        /// put on screen, so the modeller sees it and presses Render.
        /// </summary>
        public static RunResult AddCameraView(Document doc, Transaction tr, RunArgs args)
        {
            var db = doc.Database;
            if (!db.TileMode) throw new RunRefusal("A camera view looks at the model: switch to the Model tab first.");
            var name = args.Text("name").Trim();
            if (name.Length == 0) throw new RunRefusal("A camera view needs a name.");
            try
            {
                SymbolUtilityServices.ValidateSymbolName(name, false);
            }
            catch (AcException)
            {
                throw new RunRefusal("'" + name + "' cannot be a view name.");
            }

            var eye = Point(args, "eye");
            var target = Point(args, "target");
            var toEye = eye - target;
            if (toEye.Length < 1e-9) throw new RunRefusal("The eye and the target are the same point, so the camera looks nowhere.");
            var lens = args.Number("lens", 50.0);
            var why = CameraLens.Check(lens);
            if (why != null) throw new RunRefusal(why);

            double aspect;
            using (var current = doc.Editor.GetCurrentView())
                aspect = current.Height > 0 ? current.Width / current.Height : double.NaN;
            aspect = CameraLens.Aspect(aspect);
            CameraLens.Field(toEye.Length, lens, aspect, out var width, out var height);

            var views = (ViewTable)tr.GetObject(db.ViewTableId, OpenMode.ForRead);
            var record = Saved(views, tr, name);
            var replaced = record != null;
            if (record != null)
            {
                if (record.IsPaperspaceView)
                    throw new RunRefusal("'" + record.Name + "' is a layout's view (paper space), not a camera. Give the camera another name.");
                if (!args.Flag("replace", false))
                    throw new RunRefusal("This drawing already has a view called '" + record.Name + "'. Pass replace=true to move it, or give another name.");
                record.UpgradeOpen();
            }
            else
            {
                record = new ViewTableRecord { Name = name };
                views.UpgradeOpen();
                views.Add(record);
                tr.AddNewlyCreatedDBObject(record, true);
            }
            Aim(record, eye, target, lens, width, height);

            var shown = false;
            if (args.Flag("look_through", true))
            {
                // A copy that is not in the drawing: the record itself is still open in the transaction.
                // Blank on purpose: from 2D Wireframe AutoCAD then goes to its 3D Wireframe, which shows the
                // perspective (measured 2026-12-27). A copy of the view on screen would carry 2D Wireframe along.
                using (var look = new ViewTableRecord())
                {
                    Aim(look, eye, target, lens, width, height);
                    doc.Editor.SetCurrentView(look);
                }
                shown = true;
            }

            var saved = record;
            return RunResult.Done(w =>
            {
                w.WriteBoolean(replaced ? "replaced" : "created", true);
                w.WriteString("name", saved.Name);
                w.WriteString("handle", saved.Handle.ToString());
                RunDrawing.WritePoint(w, "eye", eye.X, eye.Y, eye.Z);
                RunDrawing.WritePoint(w, "target", target.X, target.Y, target.Z);
                w.WriteNumber("lens_mm", Math.Round(saved.LensLength, 3));
                w.WriteBoolean("perspective", saved.PerspectiveEnabled);
                w.WriteNumber("field_of_view_degrees", Math.Round(CameraLens.FieldOfViewDegrees(lens, aspect), 2));
                w.WriteNumber("distance", Math.Round(toEye.Length, 6));
                w.WriteNumber("view_width", Math.Round(saved.Width, 6));
                w.WriteNumber("view_height", Math.Round(saved.Height, 6));
                w.WriteBoolean("on_screen", shown);
            });
        }

        /// <summary>
        /// Change: the view on screen as a named view, as it is: angle, twist, lens and perspective (D-210).
        /// With no command typed, so nothing can be asked. The UCS is not kept with it.
        /// </summary>
        public static RunResult SaveScreenView(Document doc, Transaction tr, RunArgs args)
        {
            var db = doc.Database;
            var name = args.Text("name").Trim();
            if (name.Length == 0) throw new RunRefusal("A view needs a name.");
            try
            {
                SymbolUtilityServices.ValidateSymbolName(name, false);
            }
            catch (AcException)
            {
                throw new RunRefusal("'" + name + "' cannot be a view name.");
            }
            // A sheet's own paper, not the model seen through a viewport on it.
            var paper = !db.TileMode && Convert.ToInt32(AcApp.GetSystemVariable("CVPORT")) == 1;
            var views = (ViewTable)tr.GetObject(db.ViewTableId, OpenMode.ForWrite);
            var old = Saved(views, tr, name);
            var replaced = old != null;
            if (old != null)
            {
                if (!args.Flag("replace", false))
                    throw new RunRefusal("This drawing already has a view called '" + old.Name + "'. Pass replace=true to replace it, or give another name.");
                if (old.IsPaperspaceView != paper)
                    throw new RunRefusal("'" + old.Name + "' is a view of " + (paper ? "the model" : "a layout (a sheet)") + ", so it is not replaced. Give the new view another name.");
                old.UpgradeOpen();
                old.Erase();
            }

            ViewTableRecord record;
            using (var current = doc.Editor.GetCurrentView()) record = (ViewTableRecord)current.Clone();
            record.Name = name;
            record.IsPaperspaceView = paper;
            views.Add(record);
            tr.AddNewlyCreatedDBObject(record, true);
            return RunResult.Done(w =>
            {
                w.WriteBoolean(replaced ? "replaced" : "created", true);
                w.WriteString("name", record.Name);
                w.WriteString("handle", record.Handle.ToString());
                w.WriteBoolean("perspective", record.PerspectiveEnabled);
            });
        }

        /// <summary>Change: the active viewport's sun gets a date, a clock time and daylight saving. Made if it has none.</summary>
        public static RunResult SetSun(Document doc, Transaction tr, RunArgs args)
        {
            var vport = ActiveTile(doc, tr);
            Sun sun;
            var made = false;
            if (vport.SunId.IsNull)
            {
                vport.UpgradeOpen();
                sun = new Sun();
                vport.SetSun(sun);
                tr.AddNewlyCreatedDBObject(sun, true);
                made = true;
            }
            else
            {
                sun = (Sun)tr.GetObject(vport.SunId, OpenMode.ForWrite);
            }

            var why = SunClock.Compose(sun.DateTime, Whole(args, "year"), Whole(args, "month"), Whole(args, "day"),
                Whole(args, "hour"), Whole(args, "minute"), out var when);
            if (why != null) throw new RunRefusal(why);
            if (args.Has("year") || args.Has("hour")) sun.DateTime = when;
            if (args.Has("daylight_saving")) sun.IsDaylightSavingsOn = args.Flag("daylight_saving", false);

            return RunResult.Done(w =>
            {
                w.WriteBoolean("sun_made", made);
                w.WritePropertyName("sun");
                // Its azimuth and altitude were seen to be the ones from before the change
                // here (#321): the server takes them from list_lights, asked after this.
                WriteSun(w, sun);
            });
        }

        /// <summary>Read: every light in model space and inside block definitions, and the sun of the active viewport.</summary>
        public static RunResult ListLights(Document doc, Transaction tr)
        {
            var found = Lights(doc.Database, tr);
            Sun? sun = null;
            string? noSun = null;
            if (!doc.Database.TileMode) noSun = "The sun is read on the Model tab; this is a layout.";
            else
            {
                var vport = ActiveTile(doc, tr);
                if (vport.SunId.IsNull) noSun = "This viewport has no sun yet (it is made the first time the sun is set or switched on).";
                else sun = (Sun)tr.GetObject(vport.SunId, OpenMode.ForRead);
            }
            return RunResult.Done(w =>
            {
                w.WriteNumber("count", found.Count);
                w.WriteStartArray("lights");
                foreach (var light in found) WriteLight(w, light);
                w.WriteEndArray();
                if (sun != null)
                {
                    w.WritePropertyName("sun");
                    WriteSun(w, sun);
                }
                else
                {
                    w.WriteNull("sun");
                    w.WriteString("sun_note", noSun);
                }
            });
        }

        /// <summary>Change: lights switched on or off, by handle or name; all of them, or none if one is not found.</summary>
        public static RunResult SwitchLights(Database db, Transaction tr, RunArgs args)
        {
            var found = Lights(db, tr);
            var tags = new List<LightTag>();
            foreach (var light in found) tags.Add(new LightTag(light.Light.Handle.ToString(), light.Light.Name));

            var all = args.Text("all").Trim().ToLowerInvariant();
            var on = new List<int>();
            var off = new List<int>();
            if (all.Length > 0)
            {
                if (all != "on" && all != "off") throw new RunRefusal("all must be 'on' or 'off'.");
                if (found.Count == 0) throw new RunRefusal(LightPick.Available(tags));
                for (var i = 0; i < found.Count; i++) (all == "on" ? on : off).Add(i);
            }
            else
            {
                var why = LightPick.Resolve(tags, args.Texts("on"), out on) ?? LightPick.Resolve(tags, args.Texts("off"), out off);
                if (why != null) throw new RunRefusal(why);
                foreach (var index in on)
                    if (off.Contains(index))
                        throw new RunRefusal("'" + tags[index].Name + "' (" + tags[index].Handle + ") is asked to go both on and off.");
                if (on.Count == 0 && off.Count == 0) throw new RunRefusal("Say which lights to switch on or off.");
            }

            var changed = new List<FoundLight>();
            foreach (var (indexes, state) in new[] { (on, true), (off, false) })
            {
                foreach (var index in indexes)
                {
                    var light = found[index].Light;
                    if (light.IsOn == state) continue;
                    light.UpgradeOpen();
                    light.IsOn = state;
                    changed.Add(found[index]);
                }
            }

            return RunResult.Done(w =>
            {
                w.WriteNumber("asked_on", on.Count);
                w.WriteNumber("asked_off", off.Count);
                w.WriteNumber("changed", changed.Count);
                w.WriteStartArray("lights");
                foreach (var light in changed) WriteLight(w, light);
                w.WriteEndArray();
            });
        }

        /// <summary>
        /// Change: lights already in the drawing get a new brightness, colour, aim,
        /// place or shadow setting (#325, D-169). Only what is given, all of the
        /// lights or none, and a light that already is that way is not touched.
        /// Each one is answered as it was and as it is.
        /// </summary>
        public static RunResult ChangeLight(Database db, Transaction tr, RunArgs args)
        {
            var found = Lights(db, tr);
            var tags = new List<LightTag>();
            foreach (var light in found) tags.Add(new LightTag(light.Light.Handle.ToString(), light.Light.Name));
            var why = LightPick.Resolve(tags, args.Texts("lights"), out var picked);
            if (why != null) throw new RunRefusal(why);
            if (picked.Count == 0) throw new RunRefusal("Say which light to change. " + LightPick.Available(tags));

            var method = args.Has("intensity_method") ? RenderSetup.Method(args.Text("intensity_method")) : (PhysicalIntensityMethod?)null;
            var kinds = new List<LightKind>();
            foreach (var index in picked)
            {
                var light = found[index].Light;
                kinds.Add(new LightKind(light.Name.Length > 0 ? light.Name : light.Handle.ToString(), Kind(light.LightType),
                    Unit(light.PhysicalIntensityMethod), found[index].Block));
            }
            why = LightChange.Check(kinds, args.Has("position"), args.Has("target"), args.Has("direction"), method.HasValue ? Unit(method.Value) : "");
            if (why != null) throw new RunRefusal(why);

            var intensity = args.Number("intensity", 1.0);
            if (!(intensity > 0) || double.IsInfinity(intensity)) throw new RunRefusal("The intensity must be above zero.");
            var kelvin = args.Number("kelvin", 3000.0);
            if (!(kelvin >= 1000 && kelvin <= 20000)) throw new RunRefusal("The colour temperature must be 1000-20000 K.");
            var rgb = args.Numbers("rgb");
            if (args.Has("rgb") && (rgb.Length != 3 || Array.Exists(rgb, v => !(v >= 0 && v <= 255))))
                throw new RunRefusal("The light's rgb must be three numbers 0-255.");

            var changed = new List<(string before, string after)>();
            for (var i = 0; i < picked.Count; i++)
            {
                var one = found[picked[i]];
                var light = one.Light;
                var todo = new List<Action>();
                if (args.Has("intensity") && ((method.HasValue && light.PhysicalIntensityMethod != method.Value) || Differ(light.PhysicalIntensity, intensity)))
                    todo.Add(() =>
                    {
                        if (method.HasValue) light.PhysicalIntensityMethod = method.Value;
                        light.PhysicalIntensity = intensity;
                    });
                if (args.Has("kelvin") && (light.LampColorType != LampColorType.Kelvin || Differ(light.LampColorTemp, kelvin)))
                    todo.Add(() =>
                    {
                        light.LampColorType = LampColorType.Kelvin;
                        light.LampColorTemp = kelvin;
                    });
                if (rgb.Length == 3)
                {
                    var now = Filter(light) ?? new[] { 255, 255, 255 };
                    if (now[0] != (byte)rgb[0] || now[1] != (byte)rgb[1] || now[2] != (byte)rgb[2])
                        todo.Add(() => light.LightColor = Color.FromRgb((byte)rgb[0], (byte)rgb[1], (byte)rgb[2]));
                }
                if (args.Has("shadows"))
                {
                    var shadow = light.Shadow;
                    if (shadow == null) throw new RunRefusal("AutoCAD gives no shadow setting for '" + kinds[i].Label + "'.");
                    var wanted = args.Flag("shadows", true);
                    if (shadow.ShadowsOn != wanted)
                        todo.Add(() =>
                        {
                            shadow.ShadowsOn = wanted;
                            light.Shadow = shadow;
                        });
                }
                PlaceAndAim(light, kinds[i], args, todo);
                if (todo.Count == 0) continue;

                var before = LightRow(one);
                light.UpgradeOpen();
                foreach (var act in todo) act();
                changed.Add((before, LightRow(one)));
            }

            return RunResult.Done(w =>
            {
                w.WriteNumber("asked", picked.Count);
                w.WriteNumber("changed", changed.Count);
                w.WriteStartArray("lights");
                foreach (var (before, after) in changed)
                {
                    w.WriteStartObject();
                    WriteRow(w, "before", before);
                    WriteRow(w, "after", after);
                    w.WriteEndObject();
                }
                w.WriteEndArray();
            });
        }

        /// <summary>What a new place or aim means for one light, added to its list of things to do. LightChange has checked it.</summary>
        private static void PlaceAndAim(DbLight light, LightKind kind, RunArgs args, List<Action> todo)
        {
            bool moved = args.Has("position"), targeted = args.Has("target"), directed = args.Has("direction");
            if (!moved && !targeted && !directed) return;
            var place = moved ? Point(args, "position") : light.Position;
            var way = new Vector3d();
            if (directed)
            {
                var point = Point(args, "direction");
                way = new Vector3d(point.X, point.Y, point.Z);
            }
            if (targeted) way = Point(args, "target") - place;
            if ((targeted || directed) && way.Length < 1e-9)
                throw new RunRefusal("The light '" + kind.Label + "' would aim at itself, so it points nowhere.");

            if (kind.Kind == "distant")
            {
                // Only its direction counts; the place asked for was the start of it. AutoCAD keeps, and
                // undoes, the place and the target, not Direction (row BW3, D-205), so all three are
                // written and say the same. The direction last.
                way = way.GetNormal();
                var now = Way(light);
                if (now.HasValue && (now.Value - way).Length <= 1e-9) return;
                var ahead = LightAim.Target(new[] { place.X, place.Y, place.Z }, new[] { way.X, way.Y, way.Z },
                    light.Position.DistanceTo(light.TargetLocation));
                var goal = targeted ? Point(args, "target") : new Point3d(ahead[0], ahead[1], ahead[2]);
                todo.Add(() =>
                {
                    light.Position = place;
                    light.TargetLocation = goal;
                    light.Direction = way;
                });
                return;
            }

            if (!kind.Aimed)
            {
                if (place.DistanceTo(light.Position) > 1e-9) todo.Add(() => light.Position = place);
                return;
            }

            // The target is always written after the place, so it is where Heron says and
            // not where AutoCAD may have carried it. Moved alone, the light goes on aiming at
            // the same point; one without a target grip (a free light) keeps its direction.
            var was = light.TargetLocation;
            var aim = targeted ? Point(args, "target")
                : directed ? place + way.GetNormal() * Reach(light.Position.DistanceTo(was))
                : light.HasTarget ? was : was + (place - light.Position);
            if (aim.DistanceTo(place) < 1e-9)
                throw new RunRefusal("The light '" + kind.Label + "' would sit on the point it aims at, so it points nowhere. Give a target or a direction too.");
            var grip = (targeted || directed) && !light.HasTarget;
            if (place.DistanceTo(light.Position) <= 1e-9 && aim.DistanceTo(was) <= 1e-9 && !grip) return;
            todo.Add(() =>
            {
                light.Position = place;
                light.TargetLocation = aim;
                if (grip) light.HasTarget = true;
            });
        }

        /// <summary>How far away a target is put when only a direction is given: as far as it was.</summary>
        private static double Reach(double was) => was > 1e-9 ? was : 1.0;

        private static bool Differ(double a, double b) => Math.Abs(a - b) > 1e-9 * Math.Max(1.0, Math.Abs(b));

        private static string LightRow(FoundLight light)
        {
            using (var stream = new System.IO.MemoryStream())
            {
                using (var writer = new Utf8JsonWriter(stream)) WriteLight(writer, light);
                return System.Text.Encoding.UTF8.GetString(stream.ToArray());
            }
        }

        private static void WriteRow(Utf8JsonWriter w, string name, string row)
        {
            w.WritePropertyName(name);
            using (var parsed = JsonDocument.Parse(row)) parsed.RootElement.WriteTo(w);
        }

        private sealed class FoundLight
        {
            public FoundLight(DbLight light, string block, int inserts)
            {
                Light = light;
                Block = block;
                Inserts = inserts;
            }

            public DbLight Light { get; }

            /// <summary>Empty for model space, else the block definition it is in.</summary>
            public string Block { get; }

            public int Inserts { get; }
        }

        /// <summary>Model space first, then every block definition that holds a light (not layouts, not xrefs).</summary>
        private static List<FoundLight> Lights(Database db, Transaction tr)
        {
            var found = new List<FoundLight>();
            var lightClass = RXObject.GetClass(typeof(DbLight));
            var blocks = (BlockTable)tr.GetObject(db.BlockTableId, OpenMode.ForRead);
            var modelId = SymbolUtilityServices.GetBlockModelSpaceId(db);
            Collect(found, (BlockTableRecord)tr.GetObject(modelId, OpenMode.ForRead), "", 0, tr, lightClass);
            foreach (ObjectId id in blocks)
            {
                if (id == modelId || id.IsErased) continue;
                var block = (BlockTableRecord)tr.GetObject(id, OpenMode.ForRead);
                if (block.IsLayout || block.IsFromExternalReference || block.IsDependent) continue;
                Collect(found, block, block.Name, -1, tr, lightClass);
            }
            return found;
        }

        private static void Collect(List<FoundLight> found, BlockTableRecord space, string name, int inserts, Transaction tr, RXClass lightClass)
        {
            var count = inserts;
            foreach (ObjectId id in space)
            {
                if (id.IsErased || !id.ObjectClass.IsDerivedFrom(lightClass)) continue;
                if (count < 0) count = space.GetBlockReferenceIds(true, false).Count;
                found.Add(new FoundLight((DbLight)tr.GetObject(id, OpenMode.ForRead), name, count));
            }
        }

        private static void WriteLight(Utf8JsonWriter w, FoundLight found)
        {
            var light = found.Light;
            w.WriteStartObject();
            w.WriteString("handle", light.Handle.ToString());
            w.WriteString("name", light.Name);
            w.WriteString("kind", Kind(light.LightType));
            w.WriteBoolean("on", light.IsOn);
            w.WriteNumber("intensity", Math.Round(light.PhysicalIntensity, 6));
            w.WriteString("intensity_unit", Unit(light.PhysicalIntensityMethod));
            if (light.LampColorType == LampColorType.Kelvin) w.WriteNumber("kelvin", Math.Round(light.LampColorTemp, 3));
            else if (light.LampColorType == LampColorType.Preset) w.WriteString("lamp_preset", light.LampColorPreset.ToString());
            var filter = Filter(light);
            if (filter != null && (filter[0] != 255 || filter[1] != 255 || filter[2] != 255)) RunDrawing.WriteNumbers(w, "filter_rgb", filter);
            var shadows = Held(() => light.Shadow?.ShadowsOn);
            if (shadows.HasValue) w.WriteBoolean("shadows", shadows.Value);
            w.WriteString("layer", light.Layer);
            if (light.LightType != Gi.DrawableType.DistantLight)
                RunDrawing.WritePoint(w, "position", light.Position.X, light.Position.Y, light.Position.Z);
            WriteAim(w, light);
            if (found.Block.Length > 0)
            {
                w.WriteString("block", found.Block);
                w.WriteNumber("inserts", found.Inserts);
            }
            w.WriteEndObject();
        }

        /// <summary>
        /// Where a light aims, as AutoCAD holds it (#326): the target of a spot or web
        /// light (and that it has no target grip, for a free one), the direction the
        /// rays of a distant light travel. A point light has none.
        /// </summary>
        private static void WriteAim(Utf8JsonWriter w, DbLight light)
        {
            if (light.LightType == Gi.DrawableType.SpotLight || light.LightType == Gi.DrawableType.WebLight)
            {
                var target = Held<Point3d>(() => light.TargetLocation);
                if (target.HasValue && Finite(target.Value.X, target.Value.Y, target.Value.Z))
                    RunDrawing.WritePoint(w, "target", target.Value.X, target.Value.Y, target.Value.Z);
                if (Held<bool>(() => light.HasTarget) == false) w.WriteBoolean("targeted", false);
            }
            else if (light.LightType == Gi.DrawableType.DistantLight)
            {
                var way = Way(light);
                if (way.HasValue) RunDrawing.WritePoint(w, "direction", way.Value.X, way.Value.Y, way.Value.Z);
            }
        }

        /// <summary>The way a distant light's rays travel (LightAim.Way), or null when nothing says it.</summary>
        private static Vector3d? Way(DbLight light)
        {
            var place = light.Position;
            var target = Held<Point3d>(() => light.TargetLocation) ?? place;
            var held = Held<Vector3d>(() => light.Direction);
            var way = LightAim.Way(new[] { place.X, place.Y, place.Z }, new[] { target.X, target.Y, target.Z },
                held.HasValue ? new[] { held.Value.X, held.Value.Y, held.Value.Z } : null);
            return way == null ? (Vector3d?)null : new Vector3d(way[0], way[1], way[2]);
        }

        /// <summary>The light's filter colour, or null when it holds no colour of its own.</summary>
        private static int[]? Filter(DbLight light)
        {
            try
            {
                var colour = light.LightColor;
                if (colour == null || !(colour.IsByColor || colour.IsByAci)) return null;
                var value = colour.ColorValue;
                // Colour 7 is AutoCAD's black-or-white: on a light it is no filter.
                if (colour.IsByAci && colour.ColorIndex == 7) return null;
                return new int[] { value.R, value.G, value.B };
            }
            catch (AcException)
            {
                return null;
            }
        }

        /// <summary>A value AutoCAD may not hold for this light: null then, so one light never stops the list.</summary>
        private static T? Held<T>(Func<T?> read) where T : struct
        {
            try
            {
                return read();
            }
            catch (AcException)
            {
                return null;
            }
        }

        private static bool Finite(double x, double y, double z) =>
            !(double.IsNaN(x + y + z) || double.IsInfinity(x) || double.IsInfinity(y) || double.IsInfinity(z));

        private static void WriteSun(Utf8JsonWriter w, Sun sun)
        {
            var when = sun.DateTime;
            w.WriteStartObject();
            w.WriteBoolean("on", sun.IsOn);
            w.WriteString("date", when.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture));
            w.WriteString("time", when.ToString("HH:mm:ss", System.Globalization.CultureInfo.InvariantCulture));
            w.WriteBoolean("daylight_saving", sun.IsDaylightSavingsOn);
            // As AutoCAD gives them; their unit is checked live (NEEDS-CHECKING group AE).
            w.WriteNumber("azimuth", Math.Round(sun.Azimuth, 6));
            w.WriteNumber("altitude", Math.Round(sun.Altitude, 6));
            w.WriteNumber("intensity", Math.Round(sun.Intensity, 6));
            w.WriteEndObject();
        }

        /// <summary>The model tab's current viewport, for its sun; a refusal on a layout.</summary>
        private static ViewportTableRecord ActiveTile(Document doc, Transaction tr)
        {
            if (!doc.Database.TileMode) throw new RunRefusal("The sun belongs to a model viewport: switch to the Model tab first.");
            var id = doc.Editor.ActiveViewportId;
            if (id.IsNull) id = doc.Database.CurrentViewportTableRecordId;
            if (id.IsNull || !(tr.GetObject(id, OpenMode.ForRead) is ViewportTableRecord vport))
                throw new RunRefusal("AutoCAD gave no current model viewport. Click in the drawing once, then ask again.");
            return vport;
        }

        /// <summary>
        /// Whether a saved view is a sheet's or the Model tab's (D-201). COM's LayoutId
        /// does not tell for a model view: AutoCAD keeps no layout for one, however it
        /// was saved. The record's own paper space mark does.
        /// </summary>
        public static RunResult ViewSpace(Database db, Transaction tr, RunArgs args)
        {
            var record = Saved((ViewTable)tr.GetObject(db.ViewTableId, OpenMode.ForRead), tr, args.Text("name").Trim());
            return RunResult.Done(w =>
            {
                w.WriteBoolean("found", record != null);
                if (record != null) w.WriteBoolean("paper_space", record.IsPaperspaceView);
            });
        }

        private static ViewTableRecord? Saved(ViewTable views, Transaction tr, string name)
        {
            foreach (ObjectId id in views)
            {
                if (id.IsErased) continue;
                var found = (ViewTableRecord)tr.GetObject(id, OpenMode.ForRead);
                if (string.Equals(found.Name, name, StringComparison.OrdinalIgnoreCase)) return found;
            }
            return null;
        }

        private static void Aim(AbstractViewTableRecord view, Point3d eye, Point3d target, double lens, double width, double height)
        {
            view.Target = target;
            view.ViewDirection = eye - target;
            view.CenterPoint = Point2d.Origin;
            view.ViewTwist = 0.0;
            view.Height = height;
            view.Width = width;
            view.LensLength = lens;
            view.PerspectiveEnabled = true;
            view.FrontClipEnabled = false;
            view.BackClipEnabled = false;
        }

        /// <summary>Each visual style's name in the drawing, by its id (the dictionary key is the name AutoCAD shows).</summary>
        private static Dictionary<ObjectId, string> StyleNames(Database db, Transaction tr)
        {
            var names = new Dictionary<ObjectId, string>();
            if (db.VisualStyleDictionaryId.IsNull) return names;
            var styles = (DBDictionary)tr.GetObject(db.VisualStyleDictionaryId, OpenMode.ForRead);
            foreach (DBDictionaryEntry entry in styles) names[entry.Value] = entry.Key;
            return names;
        }

        private static string? StyleName(Dictionary<ObjectId, string> names, ObjectId id) =>
            !id.IsNull && names.TryGetValue(id, out var name) ? name : null;

        private static string Kind(Gi.DrawableType type)
        {
            switch (type)
            {
                case Gi.DrawableType.PointLight: return "point";
                case Gi.DrawableType.SpotLight: return "spot";
                case Gi.DrawableType.WebLight: return "web";
                case Gi.DrawableType.DistantLight: return "distant";
                default: return type.ToString();
            }
        }

        private static string Unit(PhysicalIntensityMethod method)
        {
            switch (method)
            {
                case PhysicalIntensityMethod.Flux: return "lm";
                case PhysicalIntensityMethod.Illuminance: return "lux";
                default: return "cd";
            }
        }

        private static Point3d Point(RunArgs args, string name)
        {
            var values = args.Numbers(name);
            if (values.Length != 3) throw new RunRefusal("The operation needs '" + name + "' as [x, y, z].");
            return new Point3d(values[0], values[1], values[2]);
        }

        private static int? Whole(RunArgs args, string name) => args.Has(name) ? (int?)(int)Math.Round(args.Number(name)) : null;

        private static void WriteText(Utf8JsonWriter w, string name, string? value)
        {
            if (value == null) w.WriteNull(name);
            else w.WriteString(name, value);
        }
    }
}
