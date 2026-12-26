using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Pipes;
using System.Linq;
using System.Security.AccessControl;
using System.Security.Principal;
using System.Text;
using System.Threading;
using System.Threading.Tasks;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>
    /// The named pipe a chat reaches this AutoCAD through.
    ///
    /// Start = connect: mint a token, open the pipe (current Windows user
    /// only), publish the address file. Stop = disconnect: close the pipe and
    /// delete the file, so no chat can find this AutoCAD any more.
    /// </summary>
    public sealed class BridgeServer : IDisposable
    {
        private const int Listeners = 4;
        /// <summary>How often the jobs of a chat that is gone are looked for (D-165). Settable for tests.</summary>
        internal TimeSpan LostJobsEvery { get; set; } = TimeSpan.FromSeconds(10);
        /// <summary>How often a job left running by a disconnect is looked at (D-177), and one over the limit (D-184).</summary>
        internal TimeSpan LeftJobsEvery { get; set; } = TimeSpan.FromSeconds(1);
        /// <summary>Settable for tests, which cannot wait for twenty minutes.</summary>
        internal Func<DateTime> Clock { get; set; } = () => DateTime.UtcNow;

        private readonly IJobHost _host;
        private readonly Func<HeronConfig> _config;
        private readonly string _acadVersion;
        private readonly string _addinVersion;
        private readonly string _folder;
        private readonly object _gate = new object();
        private CancellationTokenSource? _stop;
        private readonly List<Task> _loops = new List<Task>();
        private Timer? _lostJobs;
        // Disconnected with a job still running: each stays here until that job is ended (D-177).
        private readonly List<BridgeProtocol> _left = new List<BridgeProtocol>();
        private Timer? _leftJobs;
        private RunningObject? _listed;

        public BridgeServer(IJobHost host, Func<HeronConfig> config, string acadVersion, string addinVersion,
            string? folder = null, string? pipeName = null)
        {
            _host = host;
            _config = config;
            _acadVersion = acadVersion;
            _addinVersion = addinVersion;
            _folder = folder ?? DefaultFolder;
            PipeName = pipeName ?? "heron.autocad." + ProcessId;
        }

        public static string DefaultFolder => Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Heron", "autocad", "bridges");

        private static int ProcessId
        {
            get { using (var me = Process.GetCurrentProcess()) return me.Id; }
        }

        public string PipeName { get; }
        public string AddressPath => Path.Combine(_folder, ProcessId + ".json");
        public string? Token { get; private set; }
        public BridgeProtocol? Protocol { get; private set; }

        /// <summary>Handed to every protocol this server starts: see <see cref="BridgeProtocol.BlockedBy"/>.</summary>
        public Func<string?>? BlockedBy { get; set; }

        /// <summary>Handed to every protocol this server starts: see <see cref="BridgeProtocol.CurrentCommand"/>.</summary>
        public Func<string?>? CurrentCommand { get; set; }

        /// <summary>Handed to every protocol this server starts: see <see cref="BridgeProtocol.Counted"/>.</summary>
        public Func<long>? Counted { get; set; }

        /// <summary>Handed to every protocol this server starts: see <see cref="BridgeProtocol.Drawings"/>.</summary>
        public DrawingEvents? Drawings { get; set; }

        /// <summary>
        /// This AutoCAD's Automation object, from the add-in. With it, Start puts
        /// this AutoCAD in Windows' list of running objects under its own process
        /// number, so a chat reaches exactly this one (D-164).
        /// </summary>
        public Func<object?>? Automation { get; set; }

        /// <summary>Told what went wrong when that list refused, for the log. Connecting never fails over it.</summary>
        public Action<string, Exception>? Problem { get; set; }

        public DateTime StartedAt { get; private set; }

        public bool IsRunning
        {
            get { lock (_gate) return _stop != null; }
        }

        /// <param name="stopped">Start with the emergency stop on: it was on when AutoCAD's close was cancelled.</param>
        public void Start(bool stopped = false)
        {
            lock (_gate)
            {
                if (_stop != null) return;
                Token = BridgeIdentity.MintToken();
                StartedAt = DateTime.UtcNow;
                Protocol = new BridgeProtocol(_host, _config, Token, new HeronHold(), Clock);
                Protocol.Info["acadVersion"] = _acadVersion;
                Protocol.Info["addinVersion"] = _addinVersion;
                if (stopped) Protocol.Stop();
                Protocol.BlockedBy = () => LeftAtWork() ?? BlockedBy?.Invoke();
                Protocol.CurrentCommand = CurrentCommand;
                Protocol.Counted = Counted;
                Protocol.Drawings = Drawings;
                _stop = new CancellationTokenSource();
                for (var i = 0; i < Listeners; i++)
                {
                    var protocol = Protocol;
                    var token = _stop.Token;
                    // The pipe is there before the address is written, and each loop starts on a thread of
                    // its own: .NET's worker threads are shared with every other add-in, and while those are
                    // all taken a chat found the address and no pipe behind it (D-164).
                    var first = FirstPipe();
                    _loops.Add(Task.Factory.StartNew(() => Listen(protocol, token, first), CancellationToken.None,
                        TaskCreationOptions.LongRunning, TaskScheduler.Default).Unwrap());
                }
                var serving = Protocol;
                _lostJobs = new Timer(_ => EndLostJobs(serving), null, LostJobsEvery, LostJobsEvery);
                ListInWindows();
                WriteAddress();
            }
        }

        public void Stop()
        {
            CancellationTokenSource? stop;
            RunningObject? listed;
            lock (_gate)
            {
                stop = _stop;
                _stop = null;
                Token = null;
                // The chat's end has no pipe to come by any more: without this the add-in went on as if
                // the job ran, and with Publish off stopped the modeller's own save for good (D-177).
                if (Protocol != null && Protocol.Close())
                {
                    _left.Add(Protocol);
                    if (_leftJobs == null) _leftJobs = new Timer(_ => EndLeftJobs(), null, LeftJobsEvery, LeftJobsEvery);
                }
                Protocol = null;
                _lostJobs?.Dispose();
                _lostJobs = null;
                listed = _listed;
                _listed = null;
            }
            if (stop == null) return;
            try
            {
                listed?.Dispose();
            }
            catch (Exception ex)
            {
                Problem?.Invoke("Take this AutoCAD off Windows' list", ex);
            }
            try
            {
                File.Delete(AddressPath);
            }
            catch (IOException)
            {
            }
            stop.Cancel();
            try
            {
                Task.WaitAll(_loops.ToArray(), TimeSpan.FromSeconds(2));
            }
            catch (AggregateException)
            {
            }
            _loops.Clear();
            stop.Dispose();
        }

        public void Dispose() => Stop();

        /// <summary>On a timer's own thread, where an exception nobody catches would close AutoCAD.</summary>
        private void EndLostJobs(BridgeProtocol serving)
        {
            try
            {
                serving.EndLostJobs();
                // The quiet seconds a job over the limit waits for are looked at one by one (D-184).
                var every = serving.LookSoon ? LeftJobsEvery : LostJobsEvery;
                lock (_gate) _lostJobs?.Change(every, every);
            }
            catch (Exception ex)
            {
                Problem?.Invoke("End the job of a chat that is gone", ex);
            }
        }

        /// <summary>
        /// What AutoCAD still does for a job from before a disconnect, or null: until it is over no job of the
        /// new connection may begin, because the add-in would forget the old one's guard (S21b, D-184).
        /// </summary>
        private string? LeftAtWork()
        {
            BridgeProtocol[] left;
            lock (_gate) left = _left.ToArray();
            return left.Select(protocol => protocol.StillAtIt).FirstOrDefault(what => what != null);
        }

        /// <summary>
        /// On a timer's own thread too. Not while a chat of a new connection has a job running:
        /// the banner must never say "stopped" over a job that is going on.
        /// </summary>
        private void EndLeftJobs()
        {
            BridgeProtocol[] left;
            lock (_gate)
            {
                if (Protocol != null && Protocol.Working) return;
                left = _left.ToArray();
            }
            foreach (var protocol in left)
            {
                try
                {
                    if (!protocol.EndLeftJobs()) continue;
                }
                catch (Exception ex)
                {
                    Problem?.Invoke("End the job a disconnect left running", ex);
                    continue;
                }
                lock (_gate)
                {
                    _left.Remove(protocol);
                    if (_left.Count > 0) continue;
                    _leftJobs?.Dispose();
                    _leftJobs = null;
                }
            }
        }

        private void ListInWindows()
        {
            if (Automation == null) return;
            try
            {
                var automation = Automation();
                if (automation != null) _listed = RunningObject.List(RunningObject.NameFor(ProcessId), automation);
            }
            catch (Exception ex)
            {
                Problem?.Invoke("Put this AutoCAD on Windows' list", ex);
            }
        }

        /// <summary>Does this AutoCAD run as Administrator? A chat that does not cannot reach it (D-164). Null when unknown.</summary>
        private static bool? Elevated()
        {
            try
            {
                using (var me = WindowsIdentity.GetCurrent()) return new WindowsPrincipal(me).IsInRole(WindowsBuiltInRole.Administrator);
            }
            catch (Exception)
            {
                return null;
            }
        }

        private void WriteAddress()
        {
            var json = new StringBuilder();
            json.Append("{\n");
            json.Append("  \"pid\": ").Append(ProcessId).Append(",\n");
            json.Append("  \"pipeName\": \"").Append(PipeName).Append("\",\n");
            json.Append("  \"acadVersion\": \"").Append(_acadVersion).Append("\",\n");
            json.Append("  \"addinVersion\": \"").Append(_addinVersion).Append("\",\n");
            json.Append("  \"protocolVersion\": ").Append(BridgeProtocol.Version).Append(",\n");
            json.Append("  \"token\": \"").Append(Token).Append("\",\n");
            // Which process wrote this, beyond its number: Windows gives the number of an AutoCAD that
            // crashed to another program (D-164). An older server reads none of the three.
            var me = ChatProcess.Of(ProcessId);
            if (me != null) json.Append("  \"processCreated\": ").Append(me.Created).Append(",\n");
            var elevated = Elevated();
            if (elevated.HasValue) json.Append("  \"elevated\": ").Append(elevated.Value ? "true" : "false").Append(",\n");
            if (_listed != null) json.Append("  \"runningObject\": \"").Append(_listed.Name).Append("\",\n");
            json.Append("  \"startedAt\": \"").Append(StartedAt.ToString("o")).Append("\"\n}\n");
            AtomicFile.Write(AddressPath, json.ToString());
        }

        private NamedPipeServerStream CreatePipe()
        {
            var security = new PipeSecurity();
            var me = WindowsIdentity.GetCurrent().User!;
            security.AddAccessRule(new PipeAccessRule(me,
                PipeAccessRights.ReadWrite | PipeAccessRights.CreateNewInstance, AccessControlType.Allow));
#if NETFRAMEWORK
            return new NamedPipeServerStream(PipeName, PipeDirection.InOut, NamedPipeServerStream.MaxAllowedServerInstances,
                PipeTransmissionMode.Byte, PipeOptions.Asynchronous, 0, 0, security);
#else
            return NamedPipeServerStreamAcl.Create(PipeName, PipeDirection.InOut, NamedPipeServerStream.MaxAllowedServerInstances,
                PipeTransmissionMode.Byte, PipeOptions.Asynchronous, 0, 0, security);
#endif
        }

        /// <summary>A pipe for a loop to begin with, or null when Windows refuses now: the loop then tries again.</summary>
        private NamedPipeServerStream? FirstPipe()
        {
            try
            {
                return CreatePipe();
            }
            catch (Exception ex) when (ex is IOException || ex is UnauthorizedAccessException)
            {
                Problem?.Invoke("Open Heron's pipe", ex);
                return null;
            }
        }

        private async Task Listen(BridgeProtocol protocol, CancellationToken stop, NamedPipeServerStream? first)
        {
            while (!stop.IsCancellationRequested)
            {
                NamedPipeServerStream pipe;
                try
                {
                    pipe = first ?? CreatePipe();
                    first = null;
                }
                catch (IOException)
                {
                    await Task.Delay(200).ConfigureAwait(false);
                    continue;
                }

                using (pipe)
                {
                    try
                    {
                        await pipe.WaitForConnectionAsync(stop).ConfigureAwait(false);
                        await Serve(pipe, protocol, stop).ConfigureAwait(false);
                    }
                    catch (OperationCanceledException)
                    {
                        return;
                    }
                    catch (IOException)
                    {
                        // The chat went away mid-line; wait for the next one.
                    }
                    catch (ObjectDisposedException)
                    {
                        return;
                    }
                }
            }
            first?.Dispose(); // disconnected before this loop began
        }

        private static async Task Serve(NamedPipeServerStream pipe, BridgeProtocol protocol, CancellationToken stop)
        {
            var from = ChatProcess.AtOtherEnd(pipe);
            var reader = new StreamReader(pipe, new UTF8Encoding(false), false, 4096, true);
            var writer = new StreamWriter(pipe, new UTF8Encoding(false), 4096, true) { NewLine = "\n", AutoFlush = true };
            while (!stop.IsCancellationRequested && pipe.IsConnected)
            {
                var line = await reader.ReadLineAsync().ConfigureAwait(false);
                if (line == null) return;
                var reply = protocol.Handle(line, from);
                try
                {
                    await writer.WriteLineAsync(reply).ConfigureAwait(false);
                }
                catch (Exception ex) when (ex is IOException || ex is ObjectDisposedException)
                {
                    protocol.Unheard(line, reply); // the chat stopped waiting
                    throw;
                }
            }
        }
    }
}
