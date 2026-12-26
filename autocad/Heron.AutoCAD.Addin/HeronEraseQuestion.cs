using System;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using Autodesk.AutoCAD.ApplicationServices;
using Autodesk.AutoCAD.DatabaseServices;
using Heron.AutoCAD.Bridge;
using AcApp = Autodesk.AutoCAD.ApplicationServices.Application;
using S = Heron.AutoCAD.Addin.HeronWindowStyle;

namespace Heron.AutoCAD.Addin
{
    /// <summary>
    /// "N objects were erased while this job ran: keep them erased, or bring them
    /// back?" Asked after every job that erased something, whether Ask to Keep is on or off
    /// (D-50), because a chat could otherwise approve its own delete. Enter,
    /// Esc, closing the box or no answer in time all bring them back: only a
    /// clear "keep them erased" erases. For a job that replaced objects (join,
    /// explode, a circle trimmed or broken into an arc) the server asks for the
    /// whole-change question instead (D-136): "Keep the change, or undo the
    /// whole change?", whose default undoes the whole job, so the old and the
    /// new shape are never left on top of each other. The words are
    /// <see cref="EraseWords"/>, tested offline. Main thread only. Not shown at all
    /// while the modeller has turned the erase question off in Settings: the
    /// bridge answers "kept, not asked" itself (BridgeProtocol.AskErase).
    /// </summary>
    internal static class HeronEraseQuestion
    {
        public const string Title = "Objects were erased";
        private const double CardWidth = 460;

        /// <summary>keep_erased | restore (a whole-change question: keep_erased | undo_whole)</summary>
        public static string Ask(string summary, int count, bool whole = false, string kinds = "")
        {
            var words = EraseWords.For(count, whole, HeronActions.EraseQuestionName, kinds);
            var fallback = whole ? EraseWords.UndoWhole : "restore";
            var answer = fallback;
            S.Shell? shell = null;
            void Answer(string what)
            {
                answer = what;
                shell!.Close();
            }

            var headline = new TextBlock
            {
                Text = words.Headline,
                FontFamily = new FontFamily(S.BodyFont),
                FontSize = 20,
                FontWeight = FontWeights.SemiBold,
                Foreground = new SolidColorBrush(S.TextPrimary),
                TextWrapping = TextWrapping.Wrap,
            };
            var what = S.Body(summary, S.TextSecondary, 13);
            what.Margin = new Thickness(0, 6, 0, 0);
            var note = S.Body(words.Note, S.TextMuted, 12);
            note.Margin = new Thickness(0, 6, 0, 4);

            var back = Choice(words.DefaultChoice, words.DefaultNote);
            var keep = Choice(words.KeepChoice, words.KeepNote);
            back.Click += (s, e) => Answer(fallback);
            keep.Click += (s, e) => Answer("keep_erased");
            back.IsDefault = true;
            back.IsCancel = true;

            var choices = new StackPanel { Margin = new Thickness(0, 6, 0, 0) };
            System.Windows.Input.KeyboardNavigation.SetDirectionalNavigation(choices, System.Windows.Input.KeyboardNavigationMode.Cycle);
            choices.Children.Add(back);
            choices.Children.Add(keep);

            var top = new StackPanel { Margin = new Thickness(S.Gutter, 20, S.Gutter, 0) };
            top.Children.Add(headline);
            top.Children.Add(what);
            top.Children.Add(note);
            top.Children.Add(choices);
            var body = new StackPanel();
            body.Children.Add(top);
            body.Children.Add(S.Footer(S.Body(words.Footer, S.TextMuted, 12)));

            shell = S.Build(Title, CardWidth, body, S.AccentColour, () => Answer(fallback));
            var window = shell.Window;
            var deadline = new System.Windows.Threading.DispatcherTimer { Interval = HeronKeepQuestion.Deadline };
            deadline.Tick += (s, e) => { deadline.Stop(); Answer(fallback); };
            window.Loaded += (s, e) =>
            {
                deadline.Start();
                window.Activate();
                back.Focus();
                System.Windows.Input.Keyboard.Focus(back);
            };
            window.Closed += (s, e) => deadline.Stop();
            AcApp.ShowModalWindow(AcApp.MainWindow.Handle, window, false);
            return answer;
        }

        /// <summary>
        /// Bring the job's erased objects back, each in the drawing it was erased from, in front or
        /// not (#358, D-177). Main thread only. Says on the command line only what did not come back.
        /// </summary>
        public static BringBack Restore(ErasedObject[] erased)
        {
            var open = new Dictionary<string, Document>();
            foreach (Document doc in AcApp.DocumentManager) open[ChangeWatch.IdOf(doc)] = doc;
            var done = BringBack.Run(erased, (drawing, handles) => open.TryGetValue(drawing, out var doc) ? RestoreIn(doc, handles) : null,
                drawing => open.TryGetValue(drawing, out var doc) ? doc.Name : ChangeWatch.Drawings.ClosedName(drawing), HeronLog.Error);
            HeronLog.Write("brought back " + done.Back + " of " + done.Asked + " erased object(s) in " + done.Drawings.Count + " drawing(s)");
            if (done.Message.Length == 0) return done;
            HeronLog.Write(done.Message);
            HeronActions.Say("Heron: " + done.Message);
            return done;
        }

        /// <summary>One drawing, one lock, one transaction, one undo step in that drawing.</summary>
        private static DrawingBack RestoreIn(Document doc, string[] handles)
        {
            var result = new DrawingBack { Name = doc.Name };
            var db = doc.Database;
            var found = new List<ObjectId>();
            var tried = new HashSet<ObjectId>();
            var refused = new Dictionary<ObjectId, string>();
            var working = HostApplicationServices.WorkingDatabase;
            using (doc.LockDocument())
            {
                try
                {
                    // AutoCAD's own code looks here for "the drawing" while an object of another one is written.
                    HostApplicationServices.WorkingDatabase = db;
                    using (var tr = db.TransactionManager.StartTransaction())
                    {
                        foreach (var text in handles)
                        {
                            if (!ShowPick.TryParseHandle(text, out var value) || !db.TryGetObjectId(new Handle(value), out var id) || id.IsNull)
                                result.Leave(BringBack.Gone);
                            else
                                found.Add(id);
                        }
                        // What holds it first: an object inside a block definition, or an attribute, is
                        // no use back while its block is erased. So go round again until nothing moves.
                        for (var moved = true; moved;)
                        {
                            moved = false;
                            foreach (var id in found)
                            {
                                // Back already: with its block reference, as an attribute comes back with it.
                                if (!id.IsErased || tried.Contains(id)) continue;
                                try
                                {
                                    var owner = tr.GetObject(id, OpenMode.ForRead, true).OwnerId;
                                    if (!owner.IsNull && owner.IsErased)
                                    {
                                        refused[id] = BringBack.OwnerErased;
                                        continue;
                                    }
                                    // Once each, whatever AutoCAD says of it afterwards: this loop must end.
                                    tried.Add(id);
                                    refused.Remove(id);
                                    // On a locked layer too: it was there before the job.
                                    tr.GetObject(id, OpenMode.ForWrite, true, true).Erase(false);
                                    moved = true;
                                }
                                catch (Autodesk.AutoCAD.Runtime.Exception ex)
                                {
                                    tried.Add(id);
                                    refused[id] = BringBack.Refused(ex.ErrorStatus.ToString());
                                    HeronLog.Error("Bring back " + id.Handle, ex);
                                }
                            }
                        }
                        // Counted from what is there now, not from what was tried.
                        foreach (var id in found)
                        {
                            if (!id.IsErased) result.Back++;
                            else result.Leave(refused.TryGetValue(id, out var why) ? why : BringBack.Refused("still erased"));
                        }
                        tr.Commit();
                    }
                }
                finally
                {
                    HostApplicationServices.WorkingDatabase = working;
                }
            }
            return result;
        }

        private static Button Choice(string text, string note)
        {
            var head = new TextBlock
            {
                Text = text,
                FontFamily = new FontFamily(S.BodyFont),
                FontSize = 14,
                FontWeight = FontWeights.SemiBold,
                Foreground = new SolidColorBrush(S.TextPrimary),
                TextWrapping = TextWrapping.Wrap,
            };
            var small = S.Body(note, S.TextSecondary, 12);
            small.Margin = new Thickness(0, 2, 0, 0);
            var words = new StackPanel();
            words.Children.Add(head);
            words.Children.Add(small);
            return S.ChoiceButton(words);
        }
    }
}
