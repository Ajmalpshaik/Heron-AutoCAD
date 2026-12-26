using System;
using System.Collections.Generic;
using Heron.AutoCAD.Bridge;
using AcApp = Autodesk.AutoCAD.ApplicationServices.Application;

namespace Heron.AutoCAD.Addin
{
    /// <summary>
    /// What a job looks like inside AutoCAD: the banner from begin, the
    /// command-line line from end, the Keep or Discard box, and the plug-in's
    /// own operations (PluginRunner). Called on pipe threads; anything that
    /// touches AutoCAD goes through IdleQueue.
    /// </summary>
    internal sealed class AcadJobHost : IJobHost
    {
        // Longer than the box's own deadline (it closes as Discard first), shorter
        // than the server's wait, so a question can never outlive its chat.
        private static readonly TimeSpan KeepWait = HeronKeepQuestion.Deadline + TimeSpan.FromSeconds(30);
        // How long an operation may wait for AutoCAD to be free. Not started by
        // then, it never runs; once started it runs to the end (the server
        // waits longer, and says "outcome unknown" if even that runs out).
        private static readonly TimeSpan RunStartWait = TimeSpan.FromSeconds(30);
        // How long quiet input waits for AutoCAD to get to it. Not started by
        // then, it is abandoned and never typed; the server waits longer (#48).
        private static readonly TimeSpan QuietStartWait = TimeSpan.FromSeconds(10);
        private readonly HeronActivityBanner _banner;
        private readonly Func<HeronConfig> _config;
        // A read leaves no undo step, so one Ctrl+Z still undoes the last change.
        private readonly UndoPause _undo = new UndoPause(UndoSwitch.Pause, UndoSwitch.Resume);

        public AcadJobHost(HeronActivityBanner banner, Func<HeronConfig> config)
        {
            _banner = banner;
            _config = config;
        }

        /// <summary>No save, plot or export inside a job while Publish is off (HeronApplication vetoes).</summary>
        public static PublishGuard Guard { get; } = new PublishGuard(() => DateTime.UtcNow);

        /// <summary>What the running job really did, from AutoCAD's own events (ChangeWatch feeds it).</summary>
        public static JobChanges Counter { get; } = new JobChanges();

        /// <summary>Heron's recent change jobs, for the palette's Activity tab (D-68).</summary>
        public static ActivityLog Activity { get; } = new ActivityLog();

        /// <summary>What happened to the drawings, as AutoCAD said it (DrawingWatch feeds it, #48).</summary>
        public static DrawingEvents Drawings { get; } = new DrawingEvents();

        public void Begin(JobInfo job)
        {
            HeronLog.Write("begin " + job.Tool + " (" + job.Risk + ") on " + job.Drawing);
            Guard.Begin(job.Job, job.Risk);
            Counter.Begin(job.Job, job.Risk, job.Conversation, ChangeWatch.ActiveId, job.Tool);
            _undo.Begin(job);
            // Every window open now is the modeller's: the watch never touches it (D-66).
            DialogGuard.Begin(job.Job);
            Activity.Begin(job, DateTime.Now);
            if (_config().ActivityBanner) _banner.Begin(job);
        }

        public void GoesOn(string job)
        {
            DialogGuard.Watch.GoesOn(job);
            Activity.GoesOn(job);
            _banner.GoesOn(job);
        }

        public void End(JobEnd end)
        {
            HeronLog.Write("end " + end.Job + " " + end.Outcome + " " + end.Ms + " ms");
            Guard.End(end.Job);
            Counter.End(end.Job, end);
            DialogGuard.End(end.Job);
            Activity.End(end, Counter.Read(end.Job));
            // Before the reply, so the next job never starts with recording off.
            _undo.End(end.Job);
            _banner.End(end);
            var seconds = (end.Ms / 1000.0).ToString("0.0");
            string line;
            if (end.Outcome == "discarded") line = "Heron: " + end.Summary + ". Discarded, nothing was kept.";
            else if (end.Ok) line = "Heron: " + end.Summary + ". Done in " + seconds + " s";
            else line = "Heron: " + end.Summary + ". Stopped (" + end.Outcome + ") after " + seconds + " s";
            IdleQueue.Post(() => AcApp.DocumentManager.MdiActiveDocument?.Editor.WriteMessage("\n" + line + "\n"));
        }

        public string AskKeep(KeepRequest request)
        {
            // Heron's own question: the dialog watch keeps its hands off it.
            DialogGuard.Watch.Pause();
            bool asked;
            string answer;
            try
            {
                asked = IdleQueue.TryInvoke(() =>
                {
                    var doc = AcApp.DocumentManager.MdiActiveDocument;
                    // Only what is really selected is counted (#234, D-132). A
                    // throw here used to end this work, and the job was then
                    // discarded without the question being asked.
                    var count = 0;
                    var zoomed = false;
                    if (doc != null)
                    {
                        try
                        {
                            var shown = Showing.SelectAndZoom(doc, request.Handles);
                            count = shown.Count;
                            zoomed = shown.Zoomed;
                        }
                        catch (Exception ex)
                        {
                            // Cannot tell whether the zoom ran before the throw: take it as run.
                            zoomed = true;
                            HeronLog.Error("Keep question: select and zoom", ex);
                        }
                    }
                    // That zoom is an undo step after the job: an unmarked one-step Undo would undo it (D-130).
                    // Only a zoom that really ran counts (D-136): nothing selectable, or a refused select, is none.
                    request.Zoomed = zoomed;
                    Activity.ShownForKeep(request.Job, zoomed);
                    return HeronKeepQuestion.Ask(request.Summary, count);
                }, KeepWait, out answer);
            }
            finally
            {
                DialogGuard.Watch.Resume();
            }
            // No answer in time, or the box failed: only a clear "keep" keeps.
            return asked ? answer : "discard";
        }

        public QuietAnswer SendQuiet(string[] lines, string drawing)
        {
            HeronLog.Write("quiet input: " + lines.Length + " line(s)");
            // On the main thread, in order. Typed input, not a loaded file, so
            // SECURELOAD does not apply; echoCommand=false keeps the command
            // history clean (live check, 2026-10-26). Waited for, so the chat
            // is told the truth: typed, or why not (#48).
            var started = IdleQueue.TryInvoke(() =>
            {
                var doc = AcApp.DocumentManager.MdiActiveDocument;
                // Checked again when AutoCAD gets to it: a switch since the
                // request must not put the job's input in another drawing.
                if (doc == null || !DrawingNames.Same(doc.Name, drawing))
                {
                    var front = doc?.Name ?? "";
                    HeronLog.Write("quiet input not typed: " + (front.Length > 0 ? front : "no drawing") + " is in front, the job is in " + drawing);
                    return QuietAnswer.Refused("Drawing", Texts.DrawingChangedInJob(drawing, front));
                }
                var sent = 0;
                try
                {
                    foreach (var line in lines)
                    {
                        doc.SendStringToExecute(line + "\n", true, false, false);
                        sent++;
                    }
                }
                catch (System.Exception ex)
                {
                    HeronLog.Error("Quiet input", ex);
                    if (sent == 0) return QuietAnswer.Refused("Error", "Heron in AutoCAD could not type the input: " + ex.Message + " " + Texts.NothingSent);
                    return QuietAnswer.NotKnown(ex.Message);
                }
                // Typed input runs when AutoCAD next reads its input: make sure it goes
                // round its message loop, rather than wait for a mouse move (D-157).
                IdleQueue.Nudge();
                return QuietAnswer.Typed;
            }, QuietStartWait, out var answer);
            if (started && answer != null) return answer;
            // Not started in time: abandoned, so it is never typed later (OneShotWork).
            return QuietAnswer.Refused("NotStarted", Texts.QuietNotStarted((int)QuietStartWait.TotalSeconds, CommandWatch.Current));
        }

        public ChangeReport? Changes(string job) => Counter.Read(job);

        public bool? ChangedBefore(string job) => Counter.ChangedBefore(job);

        public bool? LookedBefore(string job) => Counter.LookedBefore(job);

        public IReadOnlyList<DialogNote> Dialogs(string job) => DialogGuard.Watch.Notes(job);

        public bool ExpectDialog(string job, string title, string button) => DialogGuard.Watch.Expect(job, title, button);

        public EraseAnswer AskErase(EraseRequest request)
        {
            DialogGuard.Watch.Pause();
            bool asked;
            EraseAnswer? answer;
            try
            {
                // What they are, so the modeller can tell their own erase from the job's (D-162).
                var kinds = CountedRows.Say(Counter.Read(request.Job)?.Objects ?? new CountedRow[0], "erased");
                asked = IdleQueue.TryInvoke(() =>
                {
                    var choice = HeronEraseQuestion.Ask(request.Summary, request.Handles.Length, request.Whole, kinds);
                    if (choice == "keep_erased") return new EraseAnswer { Answer = "keep_erased" };
                    // A replace job (D-136): the server goes back to its UNDO mark. Bringing the
                    // erased objects back here would leave the old shape on top of the new one.
                    if (request.Whole) return new EraseAnswer { Answer = EraseWords.UndoWhole };
                    var back = HeronEraseQuestion.Restore(request.Erased);
                    // What did not come back, and why, goes in the message every server already passes on.
                    return new EraseAnswer { Answer = "restored", Restored = back.Back, Message = back.Message };
                }, KeepWait, out answer);
            }
            finally
            {
                DialogGuard.Watch.Resume();
            }
            if (asked && answer != null)
            {
                // Brought back after the job: the palette's one-step Undo would now be that restore (#244).
                if (answer.Answer == "restored") Activity.BroughtBack(request.Job);
                return answer;
            }
            // A replace job that could not be asked: the server undoes the whole job (D-136). Never
            // queue a restore here: one that ran after the undo, or after an undo that failed,
            // could leave the old shape on top of the new one.
            if (request.Whole) return new EraseAnswer { Answer = EraseWords.UndoWhole, Message = "Heron could not show the question in time." };
            Activity.BroughtBack(request.Job);
            // Could not even ask: put them back, on the main thread, as soon as AutoCAD is free.
            // The drawings are looked up then, not now: one may be closed by that time.
            IdleQueue.Post(() => HeronEraseQuestion.Restore(request.Erased));
            return new EraseAnswer { Answer = "restored", Message = "Heron could not show the question in time, so it is bringing them back." };
        }

        public RunResult Run(RunRequest request)
        {
            var started = IdleQueue.TryInvoke(() => PluginRunner.Run(request), RunStartWait, out var result);
            return started && result != null ? result : RunResult.Failed(Texts.NotStarted((int)RunStartWait.TotalSeconds, CommandWatch.Current));
        }
    }
}
