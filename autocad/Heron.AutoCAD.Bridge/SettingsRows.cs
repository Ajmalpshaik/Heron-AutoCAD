namespace Heron.AutoCAD.Bridge
{
    /// <summary>What a switch in Settings is doing. OnNoEffect: Admin or Publish on while Changes is off.</summary>
    public enum SwitchState { Off, On, OnNoEffect, Held }

    /// <summary>
    /// One row of the Settings window (D-44, D-170): the switch, its state and
    /// every word on it, from the settings the bridge itself obeys. Words only:
    /// it reads nothing from a file and can turn nothing on or off (D-59).
    /// </summary>
    public sealed class SettingsRow
    {
        public SettingsRow(Padlock padlock, SwitchState state, string line)
        {
            Padlock = padlock;
            State = state;
            Line = line;
        }

        public Padlock Padlock { get; }
        public SwitchState State { get; }
        /// <summary>The one short line under the name.</summary>
        public string Line { get; }

        public string Name => SettingsRows.Name(Padlock);
        public bool On => State == SwitchState.On || State == SwitchState.OnNoEffect;
        /// <summary>The word on the button.</summary>
        public string Word => State == SwitchState.Held ? "HELD" : On ? "ON" : "OFF";

        /// <summary>What a screen reader says for the button: which switch, and its state.</summary>
        public string Spoken
        {
            get
            {
                switch (State)
                {
                    case SwitchState.Held: return Name + ", held off";
                    case SwitchState.OnNoEffect: return Name + ", ON, no effect while Changes is off";
                    default: return Name + ", " + Word;
                }
            }
        }

        public string ToolTip => State == SwitchState.Held
            ? "A Windows policy on this PC holds " + Name + " off. Only the PC's administrator can lift it."
            : "Click to turn " + Name + (On ? " off" : " on");

        public bool Same(SettingsRow? other) =>
            other != null && other.Padlock == Padlock && other.State == State && other.Line == Line;
    }

    /// <summary>The words of the Settings window, and the rule for each switch's state.</summary>
    public static class SettingsRows
    {
        public const string EraseQuestionName = "Ask before keeping erased objects";
        /// <summary>The words for a padlock a Windows policy holds off (D-60).</summary>
        public const string HeldLine = "A Windows policy on this PC holds this off.";
        public const string NoEffectLine = "On, but it does nothing until Changes is on.";
        public const string NeedsChanges = "Admin and Publish work only while Changes is on.";
        /// <summary>The erase question is not named: it comes back on (D-123).</summary>
        public const string BackToOff = "Changes, Admin, Publish and Ask to Keep go back to OFF when AutoCAD closes.";
        public const string MakeDefault = "Make this my default";
        /// <summary>The same with its own Alt letter.</summary>
        public const string MakeDefaultAccessName = "Make this my _default";
        public const string MakeDefaultTip =
            "Every AutoCAD you start will have the switches as they are now. Windows asks for an administrator's yes.";
        public const string IsDefaultTip = "The switches are at your default.";
        public const string DefaultRefused = "Your default was not changed: Windows did not get a yes.";

        /// <summary>How the switches will stand at the next start; <paramref name="saved"/> is null when no default was made.</summary>
        public static string NextStart(StartSwitches? saved) =>
            saved == null ? BackToOff : "At every AutoCAD start: " + saved.Words + ".";

        public static bool CanSave(StartSwitches now, StartSwitches? saved) => !now.Same(saved ?? StartSwitches.Safe);

        /// <summary>Close's own Alt letter; C is Changes.</summary>
        public const string CloseAccessName = "C_lose";

        public static string Name(Padlock padlock)
        {
            switch (padlock)
            {
                case Padlock.AskToKeep: return "Ask to Keep";
                case Padlock.EraseQuestion: return EraseQuestionName;
                default: return padlock.ToString();
            }
        }

        /// <summary>The name with an underscore before its Alt letter. Each letter is used once in the window.</summary>
        public static string AccessName(Padlock padlock)
        {
            switch (padlock)
            {
                case Padlock.AskToKeep: return "Ask to _Keep";
                case Padlock.EraseQuestion: return "Ask before keeping _erased objects";
                default: return "_" + padlock;
            }
        }

        public static bool IsOn(Padlock padlock, HeronConfig config)
        {
            switch (padlock)
            {
                case Padlock.Changes: return config.WriteEnabled;
                case Padlock.Publish: return config.PublishEnabled;
                case Padlock.Admin: return config.AdminEnabled;
                case Padlock.EraseQuestion: return config.AskBeforeErasing;
                default: return config.AskBeforeKeeping;
            }
        }

        /// <param name="keepingTheRest">The modeller answered "keep the rest of this job" and that still holds.</param>
        /// <param name="saved">The modeller's own default (D-193), or null.</param>
        public static SettingsRow For(Padlock padlock, HeronConfig config, bool keepingTheRest, StartSwitches? saved = null)
        {
            if (config.Held.Holds(padlock)) return new SettingsRow(padlock, SwitchState.Held, HeldLine);
            var on = IsOn(padlock, config);
            // The gate asks for Changes first (Permissions.Refusal), so these two do nothing without it.
            if (on && !config.WriteEnabled && (padlock == Padlock.Admin || padlock == Padlock.Publish))
                return new SettingsRow(padlock, SwitchState.OnNoEffect, NoEffectLine);
            return new SettingsRow(padlock, on ? SwitchState.On : SwitchState.Off, Line(padlock, on, config, keepingTheRest, saved));
        }

        /// <summary>
        /// The error line. It says the state read back, never "as it was"
        /// unread: a step after the switch can fail once the switch has moved.
        /// </summary>
        public static string Problem(Padlock padlock, bool before, bool after, string message)
        {
            var state = after ? "ON" : "OFF";
            return (before == after
                ? "Could not change " + Name(padlock) + ": it is still " + state + ". "
                : Name(padlock) + " is now " + state + ", but a step after it failed. ") + message;
        }

        // "Lets Heron ...": true beside OFF as well as ON.
        private static string Line(Padlock padlock, bool on, HeronConfig config, bool keepingTheRest, StartSwitches? saved)
        {
            switch (padlock)
            {
                case Padlock.Changes:
                    return "Lets Heron draw, move, change and delete.";
                case Padlock.Admin:
                    return "Lets Heron run commands, AutoLISP and system variables.";
                case Padlock.Publish:
                    return "Lets Heron save, export and plot.";
                case Padlock.EraseQuestion:
                    if (on) return "After a job erases anything: bring it back, or keep it erased?";
                    if (saved != null)
                        return "What a job erases stays erased, without asking. "
                            + (saved.EraseQuestion ? "On again at the next AutoCAD start." : "Off at every start: your default.");
                    if (config.EraseQuestionOffByPolicy)
                        return "What a job erases stays erased, without asking. This PC's administrator setting starts it off.";
                    return config.Held.EraseQuestionOff
                        ? "What a job erases stays erased, without asking. Off at every start on this PC."
                        : "What a job erases stays erased, without asking. On again at the next AutoCAD start.";
                default:
                    return on && keepingTheRest
                        ? "Keeping the rest of this job without asking."
                        : "Shows each change first: Keep it or Discard it.";
            }
        }
    }
}
