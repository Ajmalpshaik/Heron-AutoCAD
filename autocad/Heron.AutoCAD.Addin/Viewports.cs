using System;
using System.Collections.Generic;
using System.Text.Json;
using Autodesk.AutoCAD.ApplicationServices;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.Geometry;
using Heron.AutoCAD.Bridge;
using AcApp = Autodesk.AutoCAD.ApplicationServices.Application;

namespace Heron.AutoCAD.Addin
{
    /// <summary>
    /// A viewport that is already on a sheet, read and changed (#342, D-166). The server
    /// reads it, works the new numbers out, asks for the change, and reads it again once
    /// the change is committed: a view that did not move is never answered as done.
    /// </summary>
    internal static class Viewports
    {
        /// <summary>What a viewport is now, before and after a change.</summary>
        private sealed class Facts
        {
            public string Handle = "";
            public string Sheet = "";
            public string Layer = "";
            public bool Main;
            public bool Plan;
            public bool Perspective;
            public bool Locked;
            public bool LayerLocked;
            public bool On;
            public bool Clipped;
            public string ClipHandle = "";
            public string Annotation = "";
            public double CentreX, CentreY, Width, Height, Scale, Twist, LookX, LookY;
        }

        public static RunResult Read(Database db, Transaction tr, RunArgs args)
        {
            var facts = FactsOf(db, tr, RunDrawing.IdOf(db, args.Text("handle")), args.Text("handle"));
            return RunResult.Done(w => Write(w, facts));
        }

        public static RunResult Change(Document doc, Database db, Transaction tr, RunArgs args)
        {
            var handle = args.Text("handle").Trim();
            var id = RunDrawing.IdOf(db, handle);
            var centre = args.Numbers("paper_centre");
            var look = args.Numbers("look_at");
            var annotation = args.Text("annotation_scale").Trim();
            var sized = args.Has("paper_width") || args.Has("paper_height");
            var width = args.Number("paper_width", 1.0);
            var height = args.Number("paper_height", 1.0);
            var scaled = args.Has("scale_ratio");
            var twisted = args.Has("twist");
            if (!(width > 0) || !(height > 0)) throw new RunRefusal("A viewport needs a width and a height above zero on the paper.");
            if (scaled && (!(args.Number("scale_ratio") > 0) || double.IsInfinity(args.Number("scale_ratio")))) throw new RunRefusal("A viewport needs a scale above zero.");
            if (centre.Length == 1) throw new RunRefusal("The operation needs 'paper_centre' as [x, y].");
            if (look.Length == 1) throw new RunRefusal("The operation needs 'look_at' as [x, y].");

            // Read and refused in a transaction of its own, closed again before the sheet is
            // put on screen: AutoCAD writes to a sheet's viewports as it opens the sheet.
            Facts was;
            using (var first = db.TransactionManager.StartOpenCloseTransaction())
            {
                was = FactsOf(db, first, id, handle);
                first.Commit();
            }
            if (was.Main) throw new RunRefusal(MainViewport(handle, was.Sheet));
            // Before its sheet is put on screen: a refusal leaves the modeller where they were.
            if (was.LayerLocked) throw new RunRefusal(handle + " is on the locked layer '" + was.Layer + "'. Unlock the layer first.");
            if (was.Clipped && (sized || centre.Length > 0))
                throw new RunRefusal(handle + " is clipped to the outline " + was.ClipHandle + ", so its size and place come from that outline.");
            if (!was.Plan && (look.Length > 0 || twisted))
                throw new RunRefusal(handle + " shows a 3D view, not a plan, so a drawing point or a twist cannot aim it.");
            if (was.Perspective && scaled) throw new RunRefusal(handle + " is in perspective, which has no scale.");

            var ratio = scaled ? args.Number("scale_ratio") : was.Scale;
            // The scale on paper, when AutoCAD's number is another one: millimetres on a sheet in inches.
            var annotationRatio = args.Number("annotation_ratio", ratio);
            var annotationScale = Sheets.FindScaleOrName(db, annotation, annotationRatio, out var scaleToMake);

            Sheets.MakeCurrent(was.Sheet);
            // Someone working inside a viewport: AutoCAD writes its live view back into it on
            // leaving, which would undo the change. So leave first.
            var left = Convert.ToInt32(AcApp.GetSystemVariable("CVPORT")) != 1;
            if (left) doc.Editor.SwitchToPaperSpace();

            var vp = (Viewport)tr.GetObject(id, OpenMode.ForWrite);
            // Only now, with its sheet open, is the number sure: 1 is the sheet itself.
            if (vp.Number == 1) throw new RunRefusal(MainViewport(handle, was.Sheet));

            vp.Locked = false;
            var viewWas = vp.ViewCenter;
            if (centre.Length > 0) vp.CenterPoint = new Point3d(centre[0], centre[1], vp.CenterPoint.Z);
            if (args.Has("paper_width")) vp.Width = width;
            if (args.Has("paper_height")) vp.Height = height;
            if (sized || scaled || twisted || look.Length > 0)
            {
                // The view is set whole from numbers, the way AddViewport does: a new size or
                // twist alone must leave it looking at the same place, at the same scale.
                var twist = twisted ? args.Number("twist") : was.Twist;
                if (twisted) vp.TwistAngle = twist * Math.PI / 180.0;
                if (was.Plan)
                {
                    var x = look.Length > 0 ? look[0] : was.LookX;
                    var y = look.Length > 0 ? look[1] : was.LookY;
                    SheetMath.ViewCentre(x, y, twist, vp.ViewTarget.X, vp.ViewTarget.Y, out var dx, out var dy);
                    vp.ViewCenter = new Point2d(dx, dy);
                }
                else
                {
                    vp.ViewCenter = viewWas;
                }
            }

            var notes = new List<(string key, string value)>();
            var scaleAdded = false;
            if (scaleToMake != null)
            {
                annotationScale = Sheets.MakeScale(db, scaleToMake, annotationRatio);
                scaleAdded = annotationScale != null;
                if (annotationScale == null) notes.Add(("annotation_scale_note", Sheets.ScaleNotAdded(scaleToMake)));
            }
            if (annotationScale != null) vp.AnnotationScale = annotationScale;
            // The scale last, so neither the size nor the annotation scale moves it (D-125: CustomScale alone).
            if ((sized || scaled) && !was.Perspective && ratio > 0) vp.CustomScale = ratio;
            vp.Locked = args.Flag("locked", was.Locked);
            if (left) notes.Add(("space_note", "You were working inside a viewport; Heron went back to the sheet for this change."));

            PluginRunner.AfterCommit(() => doc.Editor.Regen());

            var now = FactsOf(db, tr, id, handle);
            return RunResult.Done(w =>
            {
                w.WriteBoolean("changed", true);
                Write(w, now);
                if (scaleAdded) w.WriteBoolean("annotation_scale_added", true);
                foreach (var (key, value) in notes) w.WriteString(key, value);
            });
        }

        private static string MainViewport(string handle, string sheet) =>
            handle + " is the main viewport of the sheet '" + sheet + "' (the sheet itself, which AutoCAD keeps), not one showing the drawing. Pick a viewport you see as a frame on the sheet.";

        private static Facts FactsOf(Database db, Transaction tr, ObjectId id, string handle)
        {
            var found = tr.GetObject(id, OpenMode.ForRead);
            if (!(found is Viewport vp)) throw new RunRefusal(handle + " is " + RunDrawing.Kind(found) + ", not a viewport on a sheet. autocad_list_entities on the sheet gives its viewports.");
            var owner = tr.GetObject(vp.OwnerId, OpenMode.ForRead) as BlockTableRecord;
            if (owner == null || !owner.IsLayout) throw new RunRefusal(handle + " is a viewport inside a block, not on a sheet.");
            var sheet = (Layout)tr.GetObject(owner.LayoutId, OpenMode.ForRead);
            if (sheet.ModelType) throw new RunRefusal(handle + " is in model space, not on a sheet.");

            var all = sheet.GetViewports();
            var facts = new Facts
            {
                Handle = vp.Handle.ToString(),
                Sheet = sheet.LayoutName,
                Layer = vp.Layer,
                // Number 1 while its sheet is open; else the first of the sheet's viewports,
                // where AutoCAD keeps its own (EntityReads.OverallViewports).
                Main = vp.Number == 1 || (vp.Number < 1 && all != null && all.Count > 0 && all[0] == id),
                Plan = vp.ViewDirection.IsParallelTo(Vector3d.ZAxis) && vp.ViewDirection.Z > 0 && !vp.PerspectiveOn,
                Perspective = vp.PerspectiveOn,
                Locked = vp.Locked,
                LayerLocked = tr.GetObject(vp.LayerId, OpenMode.ForRead) is LayerTableRecord layer && layer.IsLocked,
                On = vp.On,
                Clipped = vp.NonRectClipOn,
                CentreX = vp.CenterPoint.X,
                CentreY = vp.CenterPoint.Y,
                Width = vp.Width,
                Height = vp.Height,
                Scale = SheetMath.ViewportScale(vp.CustomScale, vp.Height, vp.ViewHeight),
                Twist = vp.TwistAngle * 180.0 / Math.PI,
                Annotation = AnnotationOf(vp),
            };
            if (facts.Clipped && !vp.NonRectClipEntityId.IsNull) facts.ClipHandle = vp.NonRectClipEntityId.Handle.ToString();
            SheetMath.LookingAt(vp.ViewCenter.X, vp.ViewCenter.Y, facts.Twist, vp.ViewTarget.X, vp.ViewTarget.Y, out facts.LookX, out facts.LookY);
            return facts;
        }

        private static string AnnotationOf(Viewport vp)
        {
            try
            {
                return vp.AnnotationScale?.Name ?? "";
            }
            catch (Autodesk.AutoCAD.Runtime.Exception)
            {
                return ""; // left out of the answer, never guessed
            }
        }

        private static void Write(Utf8JsonWriter w, Facts facts)
        {
            w.WriteString("handle", facts.Handle);
            w.WriteString("layout", facts.Sheet);
            w.WriteString("layer", facts.Layer);
            w.WriteBoolean("main", facts.Main);
            w.WriteBoolean("plan", facts.Plan);
            w.WriteBoolean("perspective", facts.Perspective);
            WritePair(w, "paper_centre", facts.CentreX, facts.CentreY);
            w.WriteNumber("paper_width", Math.Round(facts.Width, 9));
            w.WriteNumber("paper_height", Math.Round(facts.Height, 9));
            w.WriteNumber("scale_set", facts.Scale);
            // In a 3D view the middle of the picture is not one drawing point.
            if (facts.Plan) WritePair(w, "looking_at", facts.LookX, facts.LookY);
            w.WriteNumber("twist_degrees", Math.Round(facts.Twist, 9));
            w.WriteBoolean("locked", facts.Locked);
            w.WriteBoolean("on", facts.On);
            w.WriteBoolean("clipped", facts.Clipped);
            if (facts.ClipHandle.Length > 0) w.WriteString("clip_handle", facts.ClipHandle);
            if (facts.Annotation.Length > 0) w.WriteString("annotation_scale", facts.Annotation);
        }

        private static void WritePair(Utf8JsonWriter w, string name, double x, double y)
        {
            w.WriteStartArray(name);
            w.WriteNumberValue(Math.Round(x, 9));
            w.WriteNumberValue(Math.Round(y, 9));
            w.WriteEndArray();
        }
    }
}
