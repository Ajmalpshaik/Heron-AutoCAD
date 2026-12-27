using System;
using System.Collections.Generic;
using System.Security.Principal;
using System.Text.RegularExpressions;
using Microsoft.Win32;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>
    /// How the five switches stand when AutoCAD starts (D-193). Everyone starts
    /// with <see cref="Safe"/> until they press "Make this my default" in
    /// Settings; then this Windows user's own choice is read once, at the start
    /// of each AutoCAD.
    ///
    /// It is kept in HKLM, which only an administrator can write: Windows asks
    /// before it is saved. A file, or this user's own part of the registry, could
    /// be written by any program the modeller runs, an AI chat included, and
    /// that would turn a padlock on without a click (D-59). Anything there that
    /// is not exactly what <see cref="Text"/> writes counts as nothing saved.
    /// </summary>
    public sealed class StartSwitches
    {
        /// <summary>Every padlock off, Ask to Keep off, the erase question on.</summary>
        public static readonly StartSwitches Safe = new StartSwitches(false, false, false, false, true);

        public const string KeyPath = @"SOFTWARE\Heron\AutoCAD\StartSwitches";

        private static readonly Regex Written = new Regex(
            @"\AChanges=([01]),Admin=([01]),Publish=([01]),AskToKeep=([01]),EraseQuestion=([01])\z", RegexOptions.CultureInvariant);

        private static readonly Regex UserId = new Regex(@"\AS-1-[0-9]+(-[0-9]+)+\z", RegexOptions.CultureInvariant);

        public StartSwitches(bool changes, bool admin, bool publish, bool askToKeep, bool eraseQuestion)
        {
            Changes = changes;
            Admin = admin;
            Publish = publish;
            AskToKeep = askToKeep;
            EraseQuestion = eraseQuestion;
        }

        public bool Changes { get; }
        public bool Admin { get; }
        public bool Publish { get; }
        public bool AskToKeep { get; }
        public bool EraseQuestion { get; }

        /// <summary>The switches as they stand now. One that a policy holds off reads off.</summary>
        public static StartSwitches From(HeronConfig config) => new StartSwitches(
            config.WriteEnabled, config.AdminEnabled, config.PublishEnabled, config.AskBeforeKeeping, config.AskBeforeErasing);

        public bool Same(StartSwitches? other) => other != null && other.Text == Text;

        /// <summary>What is saved: every switch by name, in this order, with no space in it.</summary>
        public string Text => "Changes=" + Digit(Changes) + ",Admin=" + Digit(Admin) + ",Publish=" + Digit(Publish)
            + ",AskToKeep=" + Digit(AskToKeep) + ",EraseQuestion=" + Digit(EraseQuestion);

        /// <summary>The choice in a saved value; null for anything that <see cref="Text"/> did not write.</summary>
        public static StartSwitches? Parse(object? value)
        {
            var match = value is string text ? Written.Match(text) : Match.Empty;
            if (!match.Success) return null;
            bool On(int group) => match.Groups[group].Value == "1";
            return new StartSwitches(On(1), On(2), On(3), On(4), On(5));
        }

        /// <summary>This Windows user's saved choice, or null: none, or one that cannot be read. Never throws.</summary>
        public static StartSwitches? Saved()
        {
            try
            {
                // The 64-bit view, as the policy (D-60).
                using (var machine = RegistryKey.OpenBaseKey(RegistryHive.LocalMachine, RegistryView.Registry64))
                using (var key = machine.OpenSubKey(KeyPath, false))
                    return Parse(key?.GetValue(User(), null, RegistryValueOptions.DoNotExpandEnvironmentNames));
            }
            catch (Exception)
            {
                return null;
            }
        }

        /// <summary>The Windows user AutoCAD runs as: another user of this PC keeps their own start.</summary>
        public static string User()
        {
            using (var me = WindowsIdentity.GetCurrent()) return me.User!.Value;
        }

        /// <summary>
        /// What Windows' own reg.exe is asked, as administrator. One command, so Windows asks once, and
        /// no file in between that another program could change while Windows is asking.
        /// The normal start is saved by taking the value away.
        /// </summary>
        public static string RegArguments(string user, StartSwitches switches)
        {
            if (!UserId.IsMatch(user)) throw new ArgumentException("Not a Windows user's number: " + user, nameof(user));
            var value = "\"HKLM\\" + KeyPath + "\" /v " + user;
            return switches.Same(Safe)
                ? "delete " + value + " /f /reg:64"
                : "add " + value + " /t REG_SZ /d " + switches.Text + " /f /reg:64";
        }

        /// <summary>"Changes, Admin and Publish ON; Ask to Keep and the erase question OFF".</summary>
        public string Words
        {
            get
            {
                var on = new List<string>();
                var off = new List<string>();
                (Changes ? on : off).Add("Changes");
                (Admin ? on : off).Add("Admin");
                (Publish ? on : off).Add("Publish");
                (AskToKeep ? on : off).Add("Ask to Keep");
                (EraseQuestion ? on : off).Add("the erase question");
                if (on.Count == 0) return "every switch OFF";
                return off.Count == 0 ? "every switch ON" : List(on) + " ON; " + List(off) + " OFF";
            }
        }

        private static string List(List<string> names) => names.Count == 1
            ? names[0]
            : string.Join(", ", names.GetRange(0, names.Count - 1)) + " and " + names[names.Count - 1];

        private static string Digit(bool on) => on ? "1" : "0";
    }
}
