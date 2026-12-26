namespace Heron.AutoCAD.Bridge
{
    /// <summary>
    /// Where the "Heron is touching your drawing" card sits: at the top of AutoCAD's own window, in its
    /// middle, as in Heron for Revit (D-189). In Windows' pixels, so it is right on every screen.
    /// </summary>
    public static class BannerPlace
    {
        /// <summary>From the top edge of AutoCAD's window to the card, before the screen's scaling. The same as in Revit.</summary>
        public const double TopMargin = 16;

        /// <summary>
        /// Is that where a window really is? Windows parks a minimised one near -32000: a card centred on that
        /// is on no screen at all.
        /// </summary>
        public static bool OnScreen(int left, int top, int right, int bottom) =>
            right > left && bottom > top && left > -30000 && top > -30000;

        /// <summary>
        /// The card window's left and top for AutoCAD's window. <paramref name="glowPad"/> is the empty frame
        /// round the card, and <paramref name="dpi"/> the scaling of AutoCAD's screen (96 is 100%, 0 is not known).
        /// </summary>
        public static (int Left, int Top) At(int left, int top, int right, int cardWidth, double glowPad, uint dpi)
        {
            var scale = dpi > 0 ? dpi / 96.0 : 1.0;
            return (left + (right - left - cardWidth) / 2, top + (int)System.Math.Round((TopMargin - glowPad) * scale));
        }
    }
}
