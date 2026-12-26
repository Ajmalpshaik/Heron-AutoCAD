using System;
using System.Collections.Generic;

namespace Heron.AutoCAD.Bridge
{
    /// <summary>
    /// What of the modeller's doing counts as work in the drawing, for "undo Heron's last change" (D-54): a
    /// command that only looks, or that only writes a file, changes nothing an undo could take from him.
    ///
    /// Autodesk's help on UNDO says that it has no effect on the commands that open, close or save a drawing
    /// or a window, show information, change the display, regenerate, or export. Only commands of those kinds
    /// are on the list: any other one counts as his work, also when he pressed Esc, because it may have
    /// changed something first. A wrong refusal costs a Ctrl+Z; a wrong undo costs his work.
    ///
    /// Such a command can still be a step in AutoCAD's undo list. Heron's UNDO mark does not care; one step
    /// back does, so it is told apart from nothing at all (<see cref="JobChanges.LookedBefore"/>).
    /// </summary>
    public static class DrawingWork
    {
        private static readonly HashSet<string> Looks = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            // The display.
            "ZOOM", "PAN", "RTPAN", "RTZOOM", "REDRAW", "REDRAWALL", "REGEN", "REGENALL", "HIDE", "VSCURRENT", "SHADEMODE",
            "3DORBIT", "3DFORBIT", "3DCORBIT", "3DORBITCTR", "3DPAN", "3DZOOM", "3DDISTANCE", "3DSWIVEL", "3DWALK", "3DFLY",
            "NAVSWHEEL", "NAVVCUBE", "NAVBAR", "NAVSMOTION", "VIEWPLAY", "VIEWGO", "MSPACE", "PSPACE", "VPMAX", "VPMIN",
            "LAYOUT_CONTROL", "MODEL", // a click on a tab
            "ISOLATEOBJECTS", "HIDEOBJECTS", "UNISOLATEOBJECTS",
            // Information, and what is only picked or put on the clipboard.
            "DIST", "ID", "AREA", "LIST", "DBLIST", "MEASUREGEOM", "MASSPROP", "STATUS", "TIME", "HELP", "ABOUT", "TEXTSCR",
            "GRAPHSCR", "PROPERTIES", "PROPERTIESCLOSE", "SELECT", "QSELECT", "SELECTSIMILAR", "AI_SELALL", "COPYCLIP",
            // Windows and files.
            "SYSWINDOWS", "TOOLPALETTES", "TOOLPALETTESCLOSE", "CLEANSCREENON", "CLEANSCREENOFF", "COMMANDLINE", "COMMANDLINEHIDE",
            "NEW", "QNEW", "OPEN", "SAVE", "QSAVE", "SAVEAS", "PLOT", "PREVIEW", "PUBLISH", "EXPORT", "EXPORTPDF",
        };

        // Settings kept in the drawing that a ribbon list or a palette sets with no command of its own.
        // Not the ones AutoCAD sets itself while it shows another tab (UCS, annotation scale, extents).
        private static readonly HashSet<string> Settings = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            "CLAYER", "CECOLOR", "CELTYPE", "CELTSCALE", "CELWEIGHT", "CETRANSPARENCY", "CPLOTSTYLE", "TEXTSTYLE", "TEXTSIZE",
            "CMLSTYLE", "CMLJUST", "CMLSCALE", "CTABLESTYLE", "CMLEADERSTYLE", "LTSCALE", "PSLTSCALE", "MSLTSCALE", "PLINEWID",
            "INSUNITS", "INSBASE", "LUNITS", "LUPREC", "AUNITS", "AUPREC", "ANGBASE", "ANGDIR", "MEASUREMENT", "PDMODE", "PDSIZE",
            "FILLMODE", "MIRRTEXT", "ELEVATION", "THICKNESS",
        };

        /// <summary>
        /// Does this command, as AutoCAD names it, change nothing in the drawing? Heron's own buttons are
        /// commands too, and none of them does.
        /// </summary>
        public static bool OnlyLooks(string? command)
        {
            var name = PublishGuard.Plain(command);
            return Looks.Contains(name) || name.StartsWith("HERON", StringComparison.Ordinal);
        }

        /// <summary>UNDO in any form: Heron's own mark, and going back to it, are no work of a job.</summary>
        public static bool IsUndo(string? command)
        {
            var name = PublishGuard.Plain(command);
            return name == "UNDO" || name == "U";
        }

        /// <summary>Is this a setting of the drawing that a modeller sets, with or without a command?</summary>
        public static bool IsSetting(string? variable)
        {
            var name = (variable ?? "").Trim();
            return Settings.Contains(name) || name.StartsWith("DIM", StringComparison.OrdinalIgnoreCase);
        }
    }
}
