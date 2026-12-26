using System;
using System.IO;
using System.Threading;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>
    /// A PDF published over an earlier one (#334, D-167). AutoCAD's publisher asks
    /// "replace it?" when the file is there, and the dialog watch never says yes, so
    /// it is never let near the old file: it writes the same file name in a new
    /// folder beside it, that file is checked, and only then does it take the old
    /// one's place. Whatever fails, the old PDF is at its path as it was, or the
    /// refusal says where it is. The file name is kept because a PDF's own title
    /// may come from it. No AutoCAD here, so it is tested offline on real files.
    /// </summary>
    public static class PdfSwap
    {
        /// <summary>Windows' own limit on a full path, less its end mark.</summary>
        public const int LongestPath = 259;
        private const int Tries = 8;
        private const string Empty = "wrote an empty file";
        private const string NotPdf = "wrote a file that is not a PDF";

        public sealed class Written
        {
            public Written(bool replaced, long bytes, string? leftover)
            {
                Replaced = replaced;
                Bytes = bytes;
                Leftover = leftover;
            }

            /// <summary>An earlier PDF was at the path, and this one took its place.</summary>
            public bool Replaced { get; }
            public long Bytes { get; }
            /// <summary>What to say when Heron's temporary folder would not go, or null.</summary>
            public string? Leftover { get; }
        }

        /// <summary>
        /// Has <paramref name="publish"/> write a PDF, and answers only when that new PDF
        /// is at <paramref name="target"/>; everything else is a <see cref="RunRefusal"/>.
        /// <paramref name="doubt"/>, asked after publishing, says why the new PDF may not be
        /// whole (a box Heron closed); it then does not replace the old one, but is kept beside it.
        /// </summary>
        public static Written Make(string target, Action<string> publish, Func<string?>? doubt = null)
            => Make(target, publish, doubt, null, 250);

        internal static Written Make(string target, Action<string> publish, Func<string?>? doubt, Action<string, string, string>? swap, int waitMs)
        {
            if (!File.Exists(target)) return First(target, publish, waitMs);

            // Said before any sheet is plotted, not after.
            if ((File.GetAttributes(target) & FileAttributes.ReadOnly) != 0)
                throw new RunRefusal("'" + target + "' is read-only, so it was not replaced. Nothing was published. Take the read-only mark off, or give another name.");
            var name = Path.GetFileName(target);
            var parent = Path.GetDirectoryName(target) ?? "";
            var folder = Path.Combine(parent, "~heron-" + Guid.NewGuid().ToString("N").Substring(0, 8));
            var fresh = Path.Combine(folder, name);
            var spare = Path.Combine(folder, Path.GetFileNameWithoutExtension(target) + " (old).pdf"); // the longest name used there
            if (spare.Length > LongestPath)
                throw new RunRefusal("The path of '" + target + "' is too long for Heron to make the new PDF beside it first. Nothing was published and the PDF there is unchanged. Move that PDF away, or use a shorter folder or name.");
            try
            {
                Directory.CreateDirectory(folder);
            }
            catch (Exception ex) when (IsFileTrouble(ex))
            {
                throw new RunRefusal("Heron could not make a temporary folder in '" + parent + "' (" + ex.Message + "). Nothing was published and the PDF there is unchanged. Give another folder.");
            }

            string? problem;
            var bytes = 0L;
            var before = Stamp(target);
            try
            {
                publish(fresh);
                problem = Fault(fresh, waitMs);
                if (problem != null) problem = "AutoCAD's publisher finished but " + problem + ". Its log (PUBLISH's details) says why. " + Unchanged(target, before);
                else
                {
                    bytes = new FileInfo(fresh).Length;
                    var why = doubt?.Invoke();
                    problem = why != null
                        ? why + " So the new PDF may not be whole. " + Unchanged(target, before) + Keep(fresh, target)
                        : Replace(fresh, target, spare, bytes, before, swap ?? Swap, waitMs);
                }
            }
            catch (Exception ex)
            {
                problem = "Publishing failed: " + ex.Message.TrimEnd('.') + ". " + Unchanged(target, before);
            }

            // The old PDF is still in Heron's folder: it is said there, and the folder stays.
            var stranded = problem != null && File.Exists(spare);
            var left = stranded ? null : Remove(folder, waitMs);
            if (problem != null) throw new RunRefusal(problem + (left == null ? "" : " " + left));
            return new Written(true, bytes, left);
        }

        /// <summary>Nothing at the path yet: AutoCAD writes straight there, as it always did, and the file is checked.</summary>
        private static Written First(string target, Action<string> publish, int waitMs)
        {
            publish(target);
            var fault = Fault(target, waitMs);
            if (fault == null) return new Written(false, new FileInfo(target).Length, null);
            // Nothing was here before, so an empty or half-made file is only this publish's own.
            var junk = fault == Empty || fault == NotPdf;
            var gone = "";
            if (junk) gone = Delete(target) ? " That file was removed." : " Delete that file by hand.";
            throw new RunRefusal("AutoCAD's publisher finished but " + fault + " at '" + target + "'." + gone + " Its log (PUBLISH's details) says why.");
        }

        /// <summary>Null when the new PDF is at the path; else what went wrong, and where both PDFs are.</summary>
        private static string? Replace(string fresh, string target, string spare, long bytes, Tuple<DateTime, long>? before, Action<string, string, string> swap, int waitMs)
        {
            var source = fresh;
            var last = "";
            for (var attempt = 0; attempt < Tries; attempt++)
            {
                if (attempt > 0) Thread.Sleep(waitMs);
                try
                {
                    swap(source, target, spare);
                    if (Stamp(target)?.Item2 == bytes && Fault(target, waitMs) == null) return null;
                    last = "the file now at the path is not the new PDF";
                }
                catch (Exception ex) when (IsFileTrouble(ex))
                {
                    last = ex.Message.TrimEnd('.');
                }
                PutBack(target, spare);
                if (File.Exists(spare)) break; // never swapped again over the only copy of the old PDF
                // A viewer that opened the new PDF by itself, or a virus scan, holds it: its copy is free.
                if (source == fresh) source = Copy(fresh, fresh + ".tmp") ? fresh + ".tmp" : fresh;
            }
            if (!File.Exists(spare))
                return "NOT replaced: '" + target + "' could not be written over (" + last + "). It is most likely open in a PDF viewer: close it there, then publish again. "
                    + Unchanged(target, before) + Keep(fresh, target);
            return "NOT replaced, and the earlier PDF could not be put back (" + last + "). It is safe in '" + spare + "': move it back to '" + target + "' by hand. "
                + (File.Exists(fresh) ? "The new one is '" + fresh + "'." : "The new one is at the path, but look at it first.");
        }

        /// <summary>
        /// The new file takes the old one's place, and the old one goes to <paramref name="spare"/>.
        /// Windows' ReplaceFile first; some network shares do not have it, so two renames after.
        /// </summary>
        private static void Swap(string source, string target, string spare)
        {
            try
            {
                File.Replace(source, target, spare, true);
            }
            catch (Exception ex) when (IsFileTrouble(ex))
            {
                // ReplaceFile can fail with the old file already renamed to the spare name.
                PutBack(target, spare);
                File.Move(target, spare);
                File.Move(source, target);
            }
        }

        private static void PutBack(string target, string spare)
        {
            try
            {
                if (!File.Exists(target) && File.Exists(spare)) File.Move(spare, target);
            }
            catch (Exception ex) when (IsFileTrouble(ex))
            {
                // Tried again after the next attempt; if it never goes back, the refusal says where it is.
            }
        }

        /// <summary>The new PDF, kept beside the old one under a free name: a long publish is not thrown away.</summary>
        private static string Keep(string fresh, string target)
        {
            var stem = Path.Combine(Path.GetDirectoryName(target) ?? "", Path.GetFileNameWithoutExtension(target));
            for (var n = 1; n < 100; n++)
            {
                var beside = stem + (n == 1 ? " (new)" : " (new " + n + ")") + ".pdf";
                if (File.Exists(beside)) continue;
                return Copy(fresh, beside) ? " The new PDF is kept as '" + beside + "'." : " The new PDF could not be kept.";
            }
            return " The new PDF could not be kept.";
        }

        private static bool Copy(string from, string to)
        {
            try
            {
                File.Copy(from, to, false);
                return true;
            }
            catch (Exception ex) when (IsFileTrouble(ex))
            {
                return false;
            }
        }

        private static bool Delete(string path)
        {
            try
            {
                File.Delete(path);
                return true;
            }
            catch (Exception ex) when (IsFileTrouble(ex))
            {
                return false;
            }
        }

        /// <summary>What is wrong with the file as a PDF, or null. A file still being let go is waited for.</summary>
        internal static string? Fault(string path, int waitMs)
        {
            var fault = "";
            for (var attempt = 0; attempt < Tries; attempt++)
            {
                if (attempt > 0) Thread.Sleep(waitMs);
                try
                {
                    if (!File.Exists(path))
                    {
                        fault = "wrote no PDF";
                        continue;
                    }
                    using (var file = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                    {
                        if (file.ReadByte() == '%' && file.ReadByte() == 'P' && file.ReadByte() == 'D' && file.ReadByte() == 'F') return null;
                        fault = file.Length == 0 ? Empty : NotPdf;
                    }
                }
                catch (Exception ex) when (IsFileTrouble(ex))
                {
                    fault = "its PDF could not be read (" + ex.Message.TrimEnd('.') + ")";
                }
            }
            return fault;
        }

        /// <summary>Takes Heron's temporary folder away; what to say when it would not go, or null.</summary>
        private static string? Remove(string folder, int waitMs)
        {
            for (var attempt = 0; attempt < Tries; attempt++)
            {
                if (attempt > 0) Thread.Sleep(waitMs);
                try
                {
                    if (Directory.Exists(folder)) Directory.Delete(folder, true);
                    return null;
                }
                catch (Exception ex) when (IsFileTrouble(ex))
                {
                    // Tried again: a virus scan or a viewer holds a file in it.
                }
            }
            return "Heron's temporary folder '" + folder + "' could not be removed (a file in it is open): delete it by hand.";
        }

        private static string Unchanged(string target, Tuple<DateTime, long>? before) =>
            before != null && Equals(Stamp(target), before)
                ? "The PDF already at '" + target + "' is unchanged."
                : "The PDF already at '" + target + "' is not as it was before: look at it.";

        private static Tuple<DateTime, long>? Stamp(string path)
        {
            try
            {
                var info = new FileInfo(path);
                return info.Exists ? Tuple.Create(info.LastWriteTimeUtc, info.Length) : null;
            }
            catch (Exception ex) when (IsFileTrouble(ex))
            {
                return null;
            }
        }

        private static bool IsFileTrouble(Exception ex) =>
            ex is IOException || ex is UnauthorizedAccessException || ex is NotSupportedException;
    }
}
