using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>
    /// One request line in, one reply line out. No pipes and no AutoCAD here,
    /// so every rule the bridge enforces is tested offline.
    ///
    /// Ops: ping, info, release, begin, unheard, end, ask_keep, send_quiet, run, changes,
    /// ask_erase, since_last, dialogs, expect_dialog, drawings. Every
    /// op needs the session token. begin is where the hold and the padlocks are
    /// checked; send_quiet and run only work inside the job begin allowed.
    /// </summary>
    public sealed class BridgeProtocol
    {
        public const int Version = 1;

        /// <summary>
        /// The longest line of drawing input send_quiet types (#45, D-98). Ping
        /// says it, so the server sends a batch in fewer, longer pieces than
        /// over COM (600); a longer line is refused and nothing is typed. Below
        /// the 2,000 characters that worked all day over COM (known limits §3).
        /// </summary>
        public const int QuietLineLimit = 1500;
        public static readonly TimeSpan KeepGrantIdle = TimeSpan.FromMinutes(10);

        private readonly IJobHost _host;
        private readonly Func<HeronConfig> _config;
        private readonly string _token;
        private readonly HeronHold _hold;

        /// <summary>Which chat holds this AutoCAD - for "Free this AutoCAD".</summary>
        public HeronHold Hold => _hold;
        private readonly Func<DateTime> _clock;
        private readonly object _grantGate = new object();
        private string? _grantConversation;
        private readonly Dictionary<string, RunningJob> _running = new Dictionary<string, RunningJob>();
        private DateTime _grantLast;

        /// <summary>
        /// After a disconnect, AutoCAD must be in no command for this long before the jobs left
        /// running are ended (D-177). Their chat is still there, and what it had already sent can
        /// come in pieces: the save guard stays on over the gaps between them. The same is asked
        /// before a job nothing was heard of for too long is ended (D-184).
        /// </summary>
        public static readonly TimeSpan LeftQuiet = TimeSpan.FromSeconds(3);

        /// <summary>
        /// Two looks further apart than this say nothing of the time between them: the PC slept, or nobody
        /// looked. More than the ten seconds between two looks of the server.
        /// </summary>
        private static readonly TimeSpan MostBetweenLooks = TimeSpan.FromSeconds(15);

        private bool _closed;             // under _running, as is all below
        private DateTime? _quietSince;    // after Close
        private DateTime? _stillSince;    // a job is over the limit, no command and nothing drawn since
        private DateTime _lookedAt;
        private long _countedThen;
        // Jobs ended here without their end: when that comes after all, it is not told again.
        private readonly Queue<string> _endedHere = new Queue<string>();
        private const int MostEndedHere = 50;

        public BridgeProtocol(IJobHost host, Func<HeronConfig> config, string token, HeronHold hold, Func<DateTime> clock)
        {
            _host = host;
            _config = config;
            _token = token;
            _hold = hold;
            _clock = clock;
        }

        private volatile bool _stopped;

        /// <summary>
        /// The modeller's emergency stop (HERONSTOP). Sticky until they lift it:
        /// no new job, no drawing input, no plug-in operation and no named button
        /// for a box (expect_dialog, #210) for the job
        /// already running, which stops at its next request. Ending a job,
        /// Keep or Discard and the erase question still answer, so a stopped
        /// job can still be put back. Answered on the pipe thread, never waits
        /// for AutoCAD.
        /// </summary>
        public bool Stopped => _stopped;

        public void Stop() => _stopped = true;

        /// <summary>
        /// Something the modeller is doing in AutoCAD that no new job may start
        /// under: the palette's Undo waiting for AutoCAD to run it (D-68). The
        /// sentence for the chat, or null. Asked at begin only, on the pipe thread.
        /// </summary>
        public Func<string?>? BlockedBy { get; set; }

        /// <summary>
        /// What an operation of the plug-in is still doing in AutoCAD for a job, in the words of a refusal, or
        /// null. The add-in knows one job at a time, so no other may begin meanwhile (S21b, D-184).
        /// </summary>
        public string? StillAtIt
        {
            get
            {
                lock (_running)
                    return _running.Values.Where(job => job.Runs > 0).Select(job => Texts.StillAtIt(job.Summary)).FirstOrDefault();
            }
        }

        /// <summary>
        /// The command the active drawing is in, from the add-in's command
        /// tracker (<see cref="CommandTracker"/>), or null when it is in none.
        /// Read on the pipe thread, never waits for AutoCAD; ping reports it,
        /// so a busy answer from the server can name it (#47). Not set: ping
        /// leaves it out, as an older plug-in does.
        /// </summary>
        public Func<string?>? CurrentCommand { get; set; }

        /// <summary>
        /// A number that goes up when anything is drawn or changed during a job
        /// (<see cref="JobChanges.Counted"/>). Not set: only commands say that AutoCAD is at work.
        /// </summary>
        public Func<long>? Counted { get; set; }

        public void Resume() => _stopped = false;

        /// <summary>
        /// What happened to the drawings in this AutoCAD, from the add-in's
        /// document events (#48): the drawings op reports it, and send_quiet
        /// refuses input once another drawing came to the front during the job.
        /// Not set: the drawings op says it does not know, as before.
        /// </summary>
        public DrawingEvents? Drawings { get; set; }

        /// <summary>Set by the server so info can report it.</summary>
        public Dictionary<string, object> Info { get; } = new Dictionary<string, object>();

        /// <summary>True while a "keep the rest of this job" grant stands (the ribbon shows it).</summary>
        public bool KeepGrantActive
        {
            get
            {
                lock (_grantGate) return _grantConversation != null && _clock() - _grantLast < KeepGrantIdle;
            }
        }

        public void ClearKeepGrant()
        {
            lock (_grantGate) _grantConversation = null;
        }

        /// <param name="from">
        /// The process at the other end of the pipe, as Windows says it (D-165).
        /// Null when it does not: the hold then frees itself by time only.
        /// </param>
        public string Handle(string line, ChatProcess? from = null)
        {
            JsonDocument doc;
            try
            {
                doc = JsonDocument.Parse(line);
            }
            catch (JsonException)
            {
                return Refuse("BadRequest", Texts.BadRequest);
            }

            using (doc)
            {
                var root = doc.RootElement;
                if (root.ValueKind != JsonValueKind.Object) return Refuse("BadRequest", Texts.BadRequest);
                var op = Str(root, "op");
                if (!BridgeIdentity.TokenEquals(_token, Str(root, "token"))) return Refuse("Session", Texts.WrongSession);
                var conversation = Str(root, "conversation");

                if (_stopped && (op == "begin" || op == "send_quiet" || op == "run" || op == "expect_dialog"))
                    return Refuse("Stopped", Texts.Stopped);

                try
                {
                    switch (op)
                    {
                        case "ping":
                            // With its job named, a chat says that a long one goes on (D-184).
                            Running(root, conversation);
                            return Ok(w =>
                            {
                                w.WriteNumber("protocolVersion", Version);
                                w.WriteBoolean("stopped", _stopped);
                                WritePadlocks(w, _config());
                                if (CurrentCommand != null) w.WriteString("command", RunningCommand());
                                w.WriteNumber("quietLimit", QuietLineLimit);
                                WriteHold(w, _hold.Look(conversation, _clock()));
                            });
                        case "info":
                            return Ok(w =>
                            {
                                w.WriteNumber("protocolVersion", Version);
                                foreach (var pair in Info) w.WriteString(pair.Key, pair.Value?.ToString());
                            });
                        case "release":
                            // Only the asking chat's own hold, and not under its own running job (#343).
                            var released = _hold.Release(conversation, _clock());
                            return Ok(w =>
                            {
                                w.WriteBoolean("released", released);
                                WriteHold(w, _hold.Look(conversation, _clock()));
                            });
                        case "begin":
                            return Begin(root, conversation, from);
                        case "unheard":
                            return Unheard(root, conversation);
                        case "end":
                            return End(root, conversation);
                        case "ask_keep":
                            return AskKeep(root, conversation, from);
                        case "send_quiet":
                            return SendQuiet(root, conversation);
                        case "run":
                            return Run(root, conversation, from);
                        case "changes":
                            return Changes(root, conversation);
                        case "ask_erase":
                            return AskErase(root, conversation, from);
                        case "since_last":
                            return SinceLast(root, conversation);
                        case "dialogs":
                            return Dialogs(root, conversation);
                        case "expect_dialog":
                            return ExpectDialog(root, conversation);
                        case "drawings":
                            return DrawingsSince(root);
                        default:
                            return Refuse("BadRequest", Texts.UnknownOp(op));
                    }
                }
                catch (Exception ex)
                {
                    return Refuse("Error", "Heron in AutoCAD hit an error: " + ex.Message + " " + Texts.NothingSent);
                }
            }
        }

        private string? RunningCommand()
        {
            try
            {
                var command = CurrentCommand?.Invoke();
                return string.IsNullOrWhiteSpace(command) ? null : command;
            }
            catch (Exception)
            {
                return null; // a ping always answers; the command is a nicety
            }
        }

        private string Begin(JsonElement root, string conversation, ChatProcess? from)
        {
            if (!RiskNames.TryParse(Str(root, "risk"), out var risk)) return Refuse("Level", Texts.UnknownRisk);
            var blocked = BlockedBy?.Invoke();
            if (blocked != null) return Refuse("Busy", blocked);
            if (!_hold.TryTake(conversation, _clock(), from)) return RefuseInUse(conversation);
            var atIt = StillAtIt;
            if (atIt != null) return Refuse("Busy", atIt);
            EndLostJobs(from, conversation);
            var config = _config();
            var refusal = Permissions.Refusal(risk, config);
            if (refusal != null) return Refuse(refusal.RefusedBy, refusal.Message);

            // Told up front, so the server puts an UNDO mark down only for a
            // job that will be asked about, and asks only then.
            bool askToKeep;
            lock (_grantGate)
            {
                var granted = _grantConversation == conversation && _clock() - _grantLast < KeepGrantIdle;
                askToKeep = config.AskBeforeKeeping && !granted;
            }

            var job = new JobInfo
            {
                Job = Str(root, "job"),
                Tool = Str(root, "tool"),
                Risk = risk,
                Summary = Str(root, "summary"),
                Drawing = Str(root, "drawing"),
                Conversation = conversation,
                AskToKeep = askToKeep,
            };
            var began = _clock();
            _hold.JobBegan(conversation, job.Job, began);
            var running = new RunningJob(conversation, risk, job.Drawing, Drawings?.Seq ?? 0, job.Summary, began, from) { AskToKeep = askToKeep };
            lock (_running)
            {
                if (_closed) return Refuse("Session", Texts.WrongSession); // disconnected while this was on its way
                _running[job.Job] = running;
            }
            try
            {
                _host.Begin(job);
            }
            catch (Exception)
            {
                // The banner is something to see, not a gate: a drawing glitch
                // must not stop a job the padlocks allowed.
            }
            finally
            {
                running.Begun = true;
            }
            var seq = Drawings?.Seq;
            return Ok(w =>
            {
                w.WriteBoolean("askToKeep", askToKeep);
                // Where the drawing log stood at begin, so a long job can ask later
                // whether another drawing came to the front since (#165).
                if (seq.HasValue) w.WriteNumber("drawingSeq", seq.Value);
            });
        }

        /// <summary>
        /// End the jobs whose end never comes. Until one is ended, the add-in goes on as if Heron were
        /// working, and with Publish off it stops the modeller's own save (D-165).
        ///
        /// At once: a job whose chat is gone (closed, or killed) or stopped waiting for begin, and an
        /// earlier job of a chat that begins the next. After <see cref="HeronHold.MostJob"/>: any job
        /// nothing was heard of for that long (D-184). A server older than that decision sends no end
        /// for a call its chat stopped, and is there itself, so nobody could see that such a job is over.
        ///
        /// Only once AutoCAD is in no command and no AutoLISP: what a chat typed before it was killed
        /// runs on without it, and the watch must stay on it until then. A job ended by time alone also
        /// waits for <see cref="LeftQuiet"/>, counted from when it was over the limit, in which nothing was
        /// drawn either: it may be working still, in pieces, or over COM. Each job is looked at by itself:
        /// one that goes on holds back no other. The server asks every few seconds; begin asks too. Any
        /// thread but AutoCAD's own.
        /// </summary>
        /// <param name="beginner">
        /// The process beginning a job now, if any. A server runs one job at a
        /// time, so an earlier one of its own still listed here lost its end.
        /// </param>
        /// <param name="beginning">Its chat, by which it is known when Windows did not name one of the two processes.</param>
        public int EndLostJobs(ChatProcess? beginner = null, string? beginning = null)
        {
            var now = _clock();
            KeyValuePair<string, RunningJob>[] lost;
            AtWork(now);
            lock (_running)
            {
                var looked = _lookedAt;
                _lookedAt = now;
                if (_running.Count == 0)
                {
                    _stillSince = null;
                    return 0;
                }
                // Kept with the job: it may not be possible to end it yet, and nobody says it again.
                foreach (var job in _running.Values)
                    if (beginner != null && job.From != null ? job.From.Same(beginner) : beginning != null && job.Conversation == beginning)
                        job.Followed = true;
                if (_hold.Pinned || RunningCommand() != null)
                {
                    _stillSince = null;
                    return 0;
                }
                var counted = Counted?.Invoke() ?? 0;
                if (!_running.Values.Any(job => TooLong(job, now))) _stillSince = null;
                else if (_stillSince == null || counted != _countedThen || now - looked > MostBetweenLooks) _stillSince = now;
                _countedThen = counted;
                var still = _stillSince.HasValue && now - _stillSince.Value >= LeftQuiet;
                lost = _running.Where(pair => pair.Value.Begun && (pair.Value.Unheard || pair.Value.Followed
                    || (pair.Value.From != null && _hold.IsGone(pair.Value.From))
                    || (still && TooLong(pair.Value, now)))).ToArray();
                foreach (var pair in lost) TakeOut(pair.Key);
            }
            EndOnHost(lost, "its end never came");
            return lost.Length;
        }

        /// <summary>
        /// A job whose own operation goes on in AutoCAD is at work, whatever its chat says: an older server
        /// says nothing while it waits, and the dialog watch must not give the job up meanwhile.
        /// </summary>
        private void AtWork(DateTime now)
        {
            string[] atWork;
            lock (_running)
            {
                atWork = _running.Where(pair => pair.Value.Runs > 0).Select(pair => pair.Key).ToArray();
                foreach (var job in atWork) _running[job].Seen = now;
            }
            foreach (var job in atWork) GoesOn(job);
        }

        private void GoesOn(string job)
        {
            try
            {
                _host.GoesOn(job);
            }
            catch (Exception)
            {
                // As in End: the banner and the logs are no gate.
            }
        }

        /// <summary>
        /// This job runs no more, and its end, should it still come, is not told again. Both in one lock: an
        /// end that came between them was told twice. Under the lock of the running jobs.
        /// </summary>
        private void TakeOut(string job)
        {
            _running.Remove(job);
            _endedHere.Enqueue(job);
            if (_endedHere.Count > MostEndedHere) _endedHere.Dequeue();
        }

        private static bool TooLong(RunningJob job, DateTime now) => now - job.Seen >= HeronHold.MostJob;

        /// <summary>A job is over the limit and waits for the quiet seconds: look again soon, not in ten seconds.</summary>
        public bool LookSoon
        {
            get
            {
                var now = _clock();
                lock (_running) return _running.Values.Any(job => TooLong(job, now));
            }
        }

        /// <summary>
        /// Nothing of a job is going on in AutoCAD: the plug-in is not working or asking for it, every
        /// begin has reached the add-in (an end before that would leave it on for good), and AutoCAD is
        /// in no command and no AutoLISP. Under the lock of the running jobs.
        /// </summary>
        private bool Idle => !_hold.Pinned && _running.Values.All(job => job.Begun) && RunningCommand() == null;

        /// <summary>A job is running, as far as this connection knows.</summary>
        public bool Working
        {
            get { lock (_running) return _running.Count > 0; }
        }

        /// <summary>
        /// Heron was disconnected: no job begins here any more, and no end can come, because the pipe is
        /// gone. True when jobs were left running; then <see cref="EndLeftJobs"/> until it says true (D-177).
        /// </summary>
        public bool Close()
        {
            lock (_running)
            {
                _closed = true;
                return _running.Count > 0;
            }
        }

        /// <summary>
        /// After <see cref="Close"/>: end the jobs left running, once AutoCAD has been in no command for
        /// <see cref="LeftQuiet"/>. True when none is left. Ask again every second or so, on any thread
        /// but AutoCAD's own.
        /// </summary>
        public bool EndLeftJobs()
        {
            KeyValuePair<string, RunningJob>[] left;
            var now = _clock();
            AtWork(now);
            lock (_running)
            {
                var looked = _lookedAt;
                _lookedAt = now;
                if (_running.Count == 0) return true;
                if (!Idle)
                {
                    _quietSince = null;
                    return false;
                }
                if (_quietSince == null || now - looked > MostBetweenLooks) _quietSince = now;
                if (now - _quietSince.Value < LeftQuiet) return false;
                left = _running.ToArray();
                foreach (var pair in left) TakeOut(pair.Key);
            }
            EndOnHost(left, "disconnected");
            return true;
        }

        /// <summary>
        /// The reply to this line could not be delivered. A begin whose chat stopped waiting is a job that
        /// chat never starts and never ends (D-177): it is ended here, by <see cref="EndLostJobs"/>.
        /// Only a begin that was accepted: a refused one can name a job that is running.
        /// </summary>
        public void Unheard(string line, string reply)
        {
            try
            {
                using (var said = JsonDocument.Parse(reply))
                    if (!said.RootElement.TryGetProperty("ok", out var ok) || ok.ValueKind != JsonValueKind.True) return;
                using (var doc = JsonDocument.Parse(line))
                {
                    var root = doc.RootElement;
                    if (root.ValueKind != JsonValueKind.Object || Str(root, "op") != "begin") return;
                    var running = Running(root, Str(root, "conversation"));
                    if (running != null) running.Unheard = true;
                }
            }
            catch (JsonException)
            {
            }
        }

        /// <summary>
        /// The chat says itself that the answer to its begin never came: it was in the pipe already when the
        /// chat stopped waiting, so writing it did not fail (#421). Ended by the same rule, and like there
        /// not before the begin is over. Not through <see cref="Running"/>: this is no sign of work.
        /// </summary>
        private string Unheard(JsonElement root, string conversation)
        {
            lock (_running)
                if (_running.TryGetValue(Str(root, "job"), out var running) && running.Conversation == conversation)
                    running.Unheard = true;
            EndLostJobs();
            return Ok(null);
        }

        private void EndOnHost(IEnumerable<KeyValuePair<string, RunningJob>> jobs, string outcome)
        {
            foreach (var job in jobs)
            {
                _hold.JobLost(job.Value.Conversation, job.Key); // no job of its chat keeps the hold any more
                TellEnd(new JobEnd
                {
                    Job = job.Key,
                    Ok = false,
                    Lost = true,
                    Outcome = job.Value.TakeBack ? Texts.NotTakenBack : outcome,
                    Summary = job.Value.Summary,
                    Ms = (int)Math.Min(int.MaxValue, Math.Max(0, (_clock() - job.Value.Began).TotalMilliseconds)),
                });
            }
        }

        private void TellEnd(JobEnd end)
        {
            try
            {
                _host.End(end);
            }
            catch (Exception)
            {
                // The banner and the logs are no gate.
            }
        }

        private string RefuseInUse(string conversation) =>
            Refuse("InUse", Texts.InUse(_hold.Look(conversation, _clock())));

        /// <summary>
        /// The server says that a job is over. While the job's own operation still goes on in AutoCAD, it is
        /// not: the server stopped waiting. The end is kept then, and told when the operation comes back
        /// (<see cref="RunOver"/>), so the save guard, the count and the dialog watch stay on until then.
        /// </summary>
        private string End(JsonElement root, string conversation)
        {
            var end = new JobEnd
            {
                Job = Str(root, "job"),
                Ok = root.TryGetProperty("ok", out var ok) && ok.ValueKind == JsonValueKind.True,
                Outcome = Str(root, "outcome"),
                Summary = Str(root, "summary"),
                Ms = root.TryGetProperty("ms", out var ms) && ms.ValueKind == JsonValueKind.Number ? ms.GetInt32() : 0,
                // Only a plain true: an older server sends nothing, and gets no UNDO Back (#206).
                Marked = root.TryGetProperty("marked", out var marked) && marked.ValueKind == JsonValueKind.True,
                Wrote = root.TryGetProperty("wrote", out var wrote) && (wrote.ValueKind == JsonValueKind.True || wrote.ValueKind == JsonValueKind.False)
                    ? wrote.GetBoolean() : (bool?)null,
            };
            bool told;
            lock (_running)
            {
                if (_running.TryGetValue(end.Job, out var running) && running.Runs > 0)
                {
                    if (running.Kept == null) running.Kept = end; // sent twice: the first one counts
                    return Ok(null);
                }
                // Its chat was slow, not gone: the job was ended here already, and is not ended twice (D-184).
                told = !_running.Remove(end.Job) && _endedHere.Contains(end.Job);
            }
            _hold.JobEnded(conversation, end.Job, _clock());
            if (!told) TellEnd(end);
            return Ok(null);
        }

        private string AskKeep(JsonElement root, string conversation, ChatProcess? from)
        {
            // A job that began with the question on is asked, also when the modeller turned it off meanwhile: the
            // server asks one question, so without this what the job erased would be kept unasked (D-50).
            bool promised;
            lock (_running) promised = _running.TryGetValue(Str(root, "job"), out var running) && running.AskToKeep;
            // Not asked, so nothing was zoomed: no undo step stands after the job (D-136).
            if (!promised && !_config().AskBeforeKeeping) return KeepAnswer("keep", false);
            lock (_grantGate)
            {
                if (_grantConversation == conversation && _clock() - _grantLast < KeepGrantIdle)
                {
                    _grantLast = _clock();
                    return KeepAnswer("keep", false);
                }
                _grantConversation = null;
            }

            var handles = new List<string>();
            if (root.TryGetProperty("handles", out var list) && list.ValueKind == JsonValueKind.Array)
                foreach (var item in list.EnumerateArray())
                    if (item.ValueKind == JsonValueKind.String) handles.Add(item.GetString() ?? "");

            var answer = "discard";
            var request = new KeepRequest { Job = Str(root, "job"), Summary = Str(root, "summary"), Handles = handles.ToArray() };
            // Discard goes back to the job's UNDO mark, so no other chat may work here while the question
            // is open, however long the modeller is away (D-165).
            var pinned = _hold.TryPin(conversation, _clock(), from);
            try
            {
                answer = _host.AskKeep(request);
            }
            catch (Exception)
            {
                answer = "discard";
            }
            finally
            {
                if (answer != "keep" && answer != "keep_rest") answer = "discard";
                // Before the hold is let go: from then on the job of a chat that has gone can be ended.
                Answered(root, conversation, answer == "discard");
                if (pinned) _hold.Unpin(_clock());
            }
            // Turned off meanwhile: nothing more is asked anyway, and turned on again it asks from the first job.
            if (answer == "keep_rest" && _config().AskBeforeKeeping)
                lock (_grantGate)
                {
                    _grantConversation = conversation;
                    _grantLast = _clock();
                }
            return KeepAnswer(answer, request.Zoomed);
        }

        /// <summary>
        /// The Keep answer, and whether the question really zoomed (D-136): that
        /// zoom is an undo step after the job, so with no mark the chat's one-step
        /// undo refuses only when it ran. An older plug-in does not say; the
        /// server then takes it as zoomed.
        /// </summary>
        private static string KeepAnswer(string answer, bool zoomed) => Ok(w =>
        {
            w.WriteString("answer", answer);
            w.WriteBoolean("zoomed", zoomed);
        });

        /// <summary>
        /// Drawing input with echo off, so a batch does not flood the command
        /// history. Allowed only inside this chat's running job that may change
        /// the drawing: the padlock check at begin already covered it.
        /// </summary>
        private string SendQuiet(JsonElement root, string conversation)
        {
            var running = Running(root, conversation);
            if (running == null || running.Risk == Risk.Read || running.Risk == Risk.View)
                return Refuse("Job", Texts.NoJob);
            // Another drawing came to the front during the job (#48): typing on
            // would put the input in the wrong drawing. Only an event AutoCAD
            // reported since begin counts, so a missed event never refuses. A
            // Save As of the job's drawing is the same drawing: its new name counts.
            var name = Drawings?.CurrentName(running.Drawing, running.FrontSeq) ?? running.Drawing;
            var front = Drawings?.FrontChangedSince(running.FrontSeq);
            if (front != null && !DrawingNames.Same(front, name))
                return Refuse("Drawing", Texts.DrawingChangedInJob(name, front));
            var lines = new List<string>();
            if (root.TryGetProperty("lines", out var list) && list.ValueKind == JsonValueKind.Array)
                foreach (var item in list.EnumerateArray())
                    if (item.ValueKind == JsonValueKind.String) lines.Add(item.GetString() ?? "");
            foreach (var line in lines)
                if (line.Length > QuietLineLimit) return Refuse("TooLong", Texts.QuietTooLong(QuietLineLimit));
            var typed = _host.SendQuiet(lines.ToArray(), name) ?? QuietAnswer.NotKnown("");
            if (typed.RefusedBy != null) return Refuse(typed.RefusedBy, typed.Message);
            // Typed, or it went wrong part way: either way never typed again over COM.
            if (typed.Unknown) return Ok(w => w.WriteBoolean("unknown", true));
            return Ok(null);
        }

        /// <summary>
        /// The drawing events after number <c>since</c> (#48), for the server's
        /// wrong-drawing guard. Read only, answered on the pipe thread. Any chat
        /// with this session's token may ask: a connected chat can already list
        /// the open drawings over COM.
        /// </summary>
        private string DrawingsSince(JsonElement root)
        {
            var log = Drawings;
            if (log == null) return Ok(w => w.WriteBoolean("known", false));
            long since = 0;
            if (root.TryGetProperty("since", out var given) && given.ValueKind == JsonValueKind.Number && given.TryGetInt64(out var number))
                since = Math.Max(0, number);
            var history = log.Since(since);
            return Ok(w =>
            {
                w.WriteBoolean("known", true);
                w.WriteString("epoch", history.Epoch);
                w.WriteNumber("seq", history.Seq);
                if (history.Active == null) w.WriteNull("active");
                else w.WriteString("active", history.Active);
                w.WriteBoolean("lost", history.Lost);
                w.WriteStartArray("events");
                foreach (var e in history.Events)
                {
                    w.WriteStartObject();
                    w.WriteNumber("seq", e.Seq);
                    w.WriteString("kind", e.Kind);
                    w.WriteString("drawing", e.Drawing);
                    if (e.Was.Length > 0) w.WriteString("was", e.Was);
                    w.WriteString("at", e.At.ToString("HH:mm:ss", System.Globalization.CultureInfo.InvariantCulture));
                    w.WriteEndObject();
                }
                w.WriteEndArray();
            });
        }

        /// <summary>
        /// One of the plug-in's own operations (loft, fillet, super hatch...),
        /// which COM has no call for. Only one on the list, only inside this
        /// chat's running job, and only when the job's level covers it: a read
        /// job can list a solid's faces but never fillet them. The padlock is
        /// checked again, and the one-chat hold is pinned while it runs, so a
        /// long one never lets another chat in half way.
        /// </summary>
        private string Run(JsonElement root, string conversation, ChatProcess? from)
        {
            var running = Running(root, conversation);
            if (running == null) return Refuse("Job", Texts.NoRunJob);
            var operation = Str(root, "operation");
            if (!PluginOperations.TryLevel(operation, out var level)) return Refuse("BadRequest", Texts.UnknownOperation(operation));
            if (running.Risk < level) return Refuse("Job", Texts.NoRunJob);
            // Checked again, not only at begin: a padlock turned off since then holds.
            var refusal = Permissions.Refusal(level, _config());
            if (refusal != null) return Refuse(refusal.RefusedBy, refusal.Message);

            var args = root.TryGetProperty("args", out var given) && given.ValueKind == JsonValueKind.Object ? given.GetRawText() : "{}";
            if (!_hold.TryPin(conversation, _clock(), from)) return RefuseInUse(conversation);
            RunResult result;
            var job = Str(root, "job");
            var began = false;
            try
            {
                lock (_running)
                {
                    // Ended while this was on its way: nothing is begun for it any more.
                    if (running.Kept != null || !_running.TryGetValue(job, out var still) || still != running) return Refuse("Job", Texts.NoRunJob);
                    running.Runs++;
                    began = true;
                }
                result = _host.Run(new RunRequest { Job = job, Operation = operation, Drawing = running.Drawing, Args = args });
            }
            finally
            {
                if (began) RunOver(job, running, conversation);
                _hold.Unpin(_clock());
            }
            if (result == null || !result.Ok)
                return Refuse("Operation", string.IsNullOrWhiteSpace(result?.Message) ? Texts.UnreadableResult : result!.Message);

            JsonDocument parsed;
            try
            {
                parsed = JsonDocument.Parse(result.Json);
            }
            catch (JsonException)
            {
                return Refuse("Operation", Texts.UnreadableResult);
            }
            using (parsed)
            {
                if (parsed.RootElement.ValueKind != JsonValueKind.Object) return Refuse("Operation", Texts.UnreadableResult);
                return Ok(w =>
                {
                    w.WritePropertyName("result");
                    parsed.RootElement.WriteTo(w);
                });
            }
        }

        /// <summary>
        /// An operation of this job came back, whatever way. When the job's end came meanwhile, it is told now;
        /// until it is told the job counts as going on, so that none begins in between.
        /// </summary>
        private void RunOver(string job, RunningJob running, string conversation)
        {
            JobEnd? kept;
            lock (_running)
            {
                running.Seen = _clock(); // AutoCAD was at work for it until now
                kept = running.Runs == 1 ? running.Kept : null;
                if (kept == null)
                {
                    running.Runs--;
                    return;
                }
            }
            _hold.JobEnded(conversation, job, _clock());
            TellEnd(kept);
            lock (_running)
            {
                running.Runs--;
                TakeOut(job);
            }
        }

        /// <summary>
        /// What the job did, counted by the add-in (D-50). Only this chat's
        /// running job: one chat never reads another's.
        /// </summary>
        private string Changes(JsonElement root, string conversation)
        {
            var running = Running(root, conversation);
            if (running == null) return Refuse("Job", Texts.NoRunJob);
            var report = _host.Changes(Str(root, "job"));
            if (report == null) return Ok(w => w.WriteBoolean("counted", false));
            return Ok(w =>
            {
                w.WriteBoolean("counted", true);
                w.WriteNumber("added", report.Added);
                w.WriteNumber("modified", report.Modified);
                w.WriteNumber("erased", report.Erased);
                w.WriteStartArray("erasedHandles");
                foreach (var handle in report.ErasedHandles) w.WriteStringValue(handle);
                w.WriteEndArray();
                // Which objects, by type (D-162). Optional: an older server does not read it.
                if (report.Objects.Length > 0)
                {
                    w.WriteStartArray("objects");
                    foreach (var row in report.Objects) WriteCounted(w, row);
                    w.WriteEndArray();
                }
            });
        }

        private static void WriteCounted(Utf8JsonWriter w, CountedRow row)
        {
            w.WriteStartObject();
            w.WriteString("what", row.What);
            w.WriteString("type", row.Type);
            w.WriteNumber("count", row.Count);
            w.WriteString("during", row.During);
            w.WriteStartArray("handles");
            foreach (var handle in row.Handles) w.WriteStringValue(handle);
            w.WriteEndArray();
            w.WriteEndObject();
        }

        /// <summary>
        /// Anything a job erased is asked about, whatever Ask to Keep says
        /// (D-50): the server cannot let a chat approve its own delete. Only
        /// inside this chat's running job; anything but a clear "keep erased"
        /// brings the objects back. Decided here, not by the server: when the
        /// modeller turned the erase question off in Settings (only their click
        /// can, D-59), they stay erased unasked and the answer says so
        /// ("asked": false), so the chat cannot pass it off as the modeller's yes.
        /// With "whole": true (a job that replaced objects, D-136) the question is
        /// "Keep the change or undo the whole change", nothing is brought back
        /// here, and anything but a clear keep answers "undo_whole": the server
        /// then goes back to its own UNDO mark.
        /// </summary>
        private string AskErase(JsonElement root, string conversation, ChatProcess? from)
        {
            var running = Running(root, conversation);
            if (running == null || running.Risk == Risk.Read || running.Risk == Risk.View) return Refuse("Job", Texts.NoRunJob);
            var report = _host.Changes(Str(root, "job"));
            if (report == null || report.Erased == 0) return Ok(w => { w.WriteString("answer", "nothing_erased"); w.WriteNumber("restored", 0); });
            var config = _config();
            if (!config.AskBeforeErasing)
            {
                return Ok(w =>
                {
                    w.WriteString("answer", "keep_erased");
                    w.WriteBoolean("asked", false);
                    // Who turned it off: the modeller's click, or this PC's administrator key (D-123).
                    w.WriteString("offBy", config.EraseQuestionOffByPolicy ? "policy" : "settings");
                    w.WriteNumber("erased", report.Erased);
                    w.WriteNumber("restored", 0);
                });
            }
            // Only a plain true: an older server sends nothing, and gets the usual question (D-136).
            var whole = root.TryGetProperty("whole", out var wholeFlag) && wholeFlag.ValueKind == JsonValueKind.True;
            EraseAnswer? answer = null;
            var said = whole ? EraseWords.UndoWhole : "restored";
            var pinned = _hold.TryPin(conversation, _clock(), from); // as in AskKeep
            try
            {
                answer = _host.AskErase(new EraseRequest
                {
                    Job = Str(root, "job"), Summary = Str(root, "summary"), Handles = report.AllErasedHandles, Erased = report.AllErased, Whole = whole,
                });
            }
            catch (Exception ex)
            {
                answer = whole
                    ? new EraseAnswer { Answer = EraseWords.UndoWhole, Message = "Heron in AutoCAD could not ask: " + ex.Message }
                    : new EraseAnswer { Answer = "restored", Restored = 0, Message = "Heron in AutoCAD could not ask or put them back: " + ex.Message };
            }
            finally
            {
                // Anything but a clear keep: the objects come back, or (whole) the server undoes the whole job.
                if (answer?.Answer == "keep_erased") said = "keep_erased";
                Answered(root, conversation, said == EraseWords.UndoWhole);
                if (pinned) _hold.Unpin(_clock());
            }
            return Ok(w =>
            {
                w.WriteString("answer", said);
                w.WriteBoolean("asked", true);
                w.WriteNumber("erased", report.Erased);
                w.WriteNumber("restored", said == "restored" ? answer?.Restored ?? 0 : 0);
                if (!string.IsNullOrEmpty(answer?.Message)) w.WriteString("message", answer!.Message);
            });
        }

        /// <summary>For "undo Heron's last change" (D-54): did the modeller change anything since?</summary>
        private string SinceLast(JsonElement root, string conversation)
        {
            var running = Running(root, conversation);
            if (running == null) return Refuse("Job", Texts.NoRunJob);
            var before = _host.ChangedBefore(Str(root, "job"));
            var looked = _host.LookedBefore(Str(root, "job"));
            return Ok(w =>
            {
                w.WriteBoolean("known", before.HasValue);
                w.WriteBoolean("changedSince", before ?? true);
                // Optional: an older server does not read it, and one step back may then be his zoom (#397).
                if (looked.HasValue) w.WriteBoolean("lookedSince", looked.Value);
                // Since D-189 a look of the plug-in locks for reading only. What the server selects over COM still leaves one (D-191).
                w.WriteBoolean("looksLeaveNoStep", true);
            });
        }

        /// <summary>
        /// The boxes AutoCAD showed during this job that the dialog watch
        /// closed (D-66), so the chat is told. Only this chat's running job.
        /// </summary>
        private string Dialogs(JsonElement root, string conversation)
        {
            var running = Running(root, conversation);
            if (running == null) return Refuse("Job", Texts.NoRunJob);
            var notes = _host.Dialogs(Str(root, "job")) ?? new List<DialogNote>();
            return Ok(w =>
            {
                w.WriteStartArray("dialogs");
                foreach (var note in notes)
                {
                    if (note == null) continue;
                    w.WriteStartObject();
                    w.WriteString("title", note.Title);
                    w.WriteString("pressed", note.Pressed);
                    if (note.Closed.HasValue) w.WriteBoolean("closed", note.Closed.Value);
                    else w.WriteNull("closed");
                    if (note.Asked) w.WriteBoolean("asked", true);
                    w.WriteEndObject();
                }
                w.WriteEndArray();
            });
        }

        /// <summary>
        /// An Admin job of this chat names one button for one box it expects
        /// (#101). Any other level is refused: a named button may be Yes or OK.
        /// </summary>
        private string ExpectDialog(JsonElement root, string conversation)
        {
            var running = Running(root, conversation);
            if (running == null) return Refuse("Job", Texts.NoRunJob);
            if (running.Risk != Risk.Admin) return Refuse("Level", Texts.ExpectNeedsAdmin);
            var title = Str(root, "title");
            var button = Str(root, "button");
            if (string.IsNullOrWhiteSpace(title) || string.IsNullOrWhiteSpace(button)) return Refuse("BadRequest", Texts.ExpectNotTaken);
            bool taken;
            try
            {
                taken = _host.ExpectDialog(Str(root, "job"), title, button);
            }
            catch (Exception)
            {
                taken = false;
            }
            return taken ? Ok(null) : Refuse("Expect", Texts.ExpectNotTaken);
        }

        /// <summary>
        /// This chat's running job named in the request, or null: also when its end has come and only its own
        /// operation still goes on. Named: so its chat is at it.
        /// </summary>
        private RunningJob? Running(JsonElement root, string conversation)
        {
            var job = Str(root, "job");
            var now = _clock();
            RunningJob? running;
            lock (_running)
            {
                _running.TryGetValue(job, out running);
                if (running == null || running.Conversation != conversation || running.Kept != null) return null;
                running.Unheard = false; // a chat that names the job heard its begin
                running.Seen = now;
            }
            _hold.JobSeen(conversation, job, now);
            GoesOn(job);
            return running;
        }

        /// <summary>
        /// The modeller answered a question of this job. When he wants it taken back, the server does that
        /// and then sends the end: if the end never comes, nobody can say that it was done (D-184).
        /// </summary>
        private void Answered(JsonElement root, string conversation, bool takeBack)
        {
            var running = Running(root, conversation);
            if (running != null) running.TakeBack = takeBack;
        }

        private sealed class RunningJob
        {
            public RunningJob(string conversation, Risk risk, string drawing, long frontSeq, string summary, DateTime began, ChatProcess? from)
            {
                Conversation = conversation;
                Risk = risk;
                Drawing = drawing;
                FrontSeq = frontSeq;
                Summary = summary;
                Began = began;
                Seen = began;
                From = from;
            }

            public string Conversation { get; }
            public Risk Risk { get; }
            /// <summary>What begin told the server: this job ends with Keep or Discard.</summary>
            public bool AskToKeep { get; set; }
            public string Drawing { get; }
            /// <summary>The newest drawing event when the job began: only what came after counts.</summary>
            public long FrontSeq { get; }
            public string Summary { get; }
            public DateTime Began { get; }
            /// <summary>When its chat last named it, the begin included. Under the lock of the running jobs.</summary>
            public DateTime Seen { get; set; }
            /// <summary>The chat's process, or null when Windows did not say.</summary>
            public ChatProcess? From { get; }
            /// <summary>The add-in was told of it: only then may its end be sent there.</summary>
            public volatile bool Begun;
            /// <summary>Its chat had gone when begin was answered.</summary>
            public volatile bool Unheard;
            /// <summary>Its chat began another job since. Under the lock of the running jobs.</summary>
            public bool Followed { get; set; }
            /// <summary>How many of its own operations are in AutoCAD now. Under the lock of the running jobs.</summary>
            public int Runs { get; set; }
            /// <summary>Its end, which came while one of them went on. Under the lock of the running jobs.</summary>
            public JobEnd? Kept { get; set; }
            /// <summary>The modeller chose Discard or Undo the whole change.</summary>
            public volatile bool TakeBack;
        }

        private static string Str(JsonElement root, string name) =>
            root.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String ? value.GetString() ?? "" : "";

        private static string Refuse(string refusedBy, string message) => Write(w =>
        {
            w.WriteBoolean("ok", false);
            w.WriteString("refusedBy", refusedBy);
            w.WriteString("message", message);
        });

        /// <summary>
        /// Who has this AutoCAD, as the asking chat sees it (D-165): "free",
        /// "yours" or "other". Never which other chat.
        /// </summary>
        private static void WriteHold(Utf8JsonWriter w, HoldLook look)
        {
            w.WriteStartObject("hold");
            w.WriteString("state", look.State);
            if (look.State != HoldLook.Free)
            {
                w.WriteNumber("quietSeconds", (int)look.Quiet.TotalSeconds);
                w.WriteBoolean("working", look.Working);
            }
            w.WriteEndObject();
        }

        /// <summary>
        /// Which padlocks are on and which a Windows policy holds (D-59, D-60),
        /// so a chat can say why a job would be refused before trying it. Read
        /// only: no request can change them.
        /// </summary>
        private static void WritePadlocks(Utf8JsonWriter w, HeronConfig config)
        {
            w.WriteStartObject("padlocks");
            w.WriteBoolean("changes", config.WriteEnabled);
            w.WriteBoolean("publish", config.PublishEnabled);
            w.WriteBoolean("admin", config.AdminEnabled);
            w.WriteBoolean("askToKeep", config.AskBeforeKeeping);
            w.WriteBoolean("eraseQuestion", config.AskBeforeErasing);
            w.WriteEndObject();
            w.WriteStartObject("held");
            w.WriteBoolean("changes", config.Held.Changes);
            w.WriteBoolean("publish", config.Held.Publish);
            w.WriteBoolean("admin", config.Held.Admin);
            w.WriteBoolean("eraseQuestionOff", config.Held.EraseQuestionOff);
            w.WriteEndObject();
        }

        private static string Ok(Action<Utf8JsonWriter>? more) => Write(w =>
        {
            w.WriteBoolean("ok", true);
            more?.Invoke(w);
        });

        private static string Write(Action<Utf8JsonWriter> body)
        {
            using (var stream = new MemoryStream())
            {
                using (var writer = new Utf8JsonWriter(stream))
                {
                    writer.WriteStartObject();
                    body(writer);
                    writer.WriteEndObject();
                }
                return Encoding.UTF8.GetString(stream.ToArray());
            }
        }
    }
}
