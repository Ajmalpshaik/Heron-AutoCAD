namespace Heron.AutoCAD.Bridge
{
    /// <summary>
    /// The name of a data link in the drawing's Data Link Manager. AutoCAD refused
    /// "Heron pumps Sheet1 A1:D6" with InvalidInput at DataLink.Name (row AC7): a
    /// colon is one of the characters it takes in no named object, and every cell
    /// range has one, so no range ever linked. Pure, so it is tested offline.
    /// </summary>
    public static class LinkName
    {
        /// <summary>The characters AutoCAD takes in no name of a named object.</summary>
        public const string NotAllowed = "<>/\\\":;?*|,=`";

        /// <summary>The longest name AutoCAD takes, less room for " (999)".</summary>
        public const int Longest = 245;

        /// <summary>"Heron pumps Sheet1 A1-D6" for pumps, Sheet1, A1:D6.</summary>
        public static string For(string file, string sheet, string range)
        {
            var letters = ("Heron " + file + " " + sheet + " " + range).Trim().ToCharArray();
            for (var i = 0; i < letters.Length; i++)
                if (char.IsControl(letters[i]) || NotAllowed.IndexOf(letters[i]) >= 0) letters[i] = '-';
            var name = new string(letters);
            return name.Length <= Longest ? name : name.Substring(0, Longest).TrimEnd();
        }
    }
}
