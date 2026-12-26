namespace Heron.AutoCAD.Bridge
{
    /// <summary>
    /// The words of the erase question (D-50), kept here so they are tested
    /// offline. Two kinds of question:
    /// <list type="bullet">
    /// <item>the usual one, for a job that erased objects: "Bring them back" or
    /// "Keep them erased";</item>
    /// <item>the whole-change one (D-136), for a job that replaced objects (join,
    /// explode, a circle trimmed or broken into an arc) and that Heron put an UNDO
    /// mark down for: "Undo the whole change" or "Keep the change". Bringing back
    /// only the erased object would leave the old and the new shape on top of
    /// each other, so the default undoes the whole job instead.</item>
    /// </list>
    /// The default (Enter, Esc, closing the box, no answer in time) is always
    /// the first choice: nothing is erased for good without a clear keep.
    /// Neither says "Heron erased": the count holds every erase while the job
    /// ran, the modeller's own too (#302, D-162), and both answers act on all of it.
    /// </summary>
    public sealed class EraseWords
    {
        /// <summary>The answer the plug-in gives for a whole-change question that was not a clear keep.</summary>
        public const string UndoWhole = "undo_whole";

        public string Headline { get; private set; } = "";
        public string DefaultChoice { get; private set; } = "";
        public string DefaultNote { get; private set; } = "";
        public string KeepChoice { get; private set; } = "";
        public string KeepNote { get; private set; } = "";
        public string Note { get; private set; } = "";
        public string Footer { get; private set; } = "";

        /// <param name="count">How many objects were erased while the job ran.</param>
        /// <param name="whole">The job replaced objects and Heron holds its UNDO mark: ask about the whole change.</param>
        /// <param name="settingName">The Settings switch that stops the question.</param>
        /// <param name="kinds">What they are, "1 viewport, 1 polyline" (<see cref="CountedRows.Say"/>); empty when not known.</param>
        public static EraseWords For(int count, bool whole, string settingName, string kinds = "")
        {
            var erased = count == 1 ? "1 object was erased while this job ran." : count + " objects were erased while this job ran.";
            var which = kinds.Length == 0 ? "" : "Erased: " + kinds + ". ";
            var stop = " To stop this question, turn off \"" + settingName + "\" in Settings.";
            if (whole)
            {
                return new EraseWords
                {
                    Headline = "Keep the change, or undo the whole change?",
                    DefaultChoice = "Undo the whole change",
                    DefaultNote = "The drawing goes back exactly as it was before this job, the new shape too. Nothing is left doubled. Anything you did yourself in that time goes back with it.",
                    KeepChoice = "Keep the change",
                    KeepNote = "The new shape stays, and what it replaced stays erased.",
                    Note = erased + " " + which + "Nothing is erased for good until you say so.",
                    Footer = "Esc or closing this window undoes the whole change." + stop,
                };
            }
            return new EraseWords
            {
                Headline = erased,
                DefaultChoice = "Bring them back",
                DefaultNote = "Every one of them comes back as it was, also one you erased yourself in that time. The rest of the job stays.",
                KeepChoice = "Keep them erased",
                KeepNote = "They stay erased, with the rest of the job.",
                Note = which + "Nothing is erased for good until you say so.",
                Footer = "Esc or closing this window brings them back." + stop,
            };
        }
    }
}
