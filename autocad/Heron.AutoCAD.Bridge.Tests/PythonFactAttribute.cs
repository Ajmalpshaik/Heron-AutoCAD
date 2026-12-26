namespace Heron.AutoCAD.Bridge.Tests;

/// <summary>
/// A test of the real Python client against the real C# server. With no Python for it, it
/// is reported skipped with the reason: it used to pass without running (D-177). On CI it is
/// never skipped: there a missing Python is a fault in the workflow, and the test fails.
/// </summary>
public sealed class PythonFactAttribute : FactAttribute
{
    public PythonFactAttribute()
    {
        if (Python == null && !OnCi)
            Skip = "Needs Python with Heron's packages: the repo's .venv, or HERON_TEST_PYTHON (with PYTHONPATH at src).";
    }

    private static bool OnCi => string.Equals(Environment.GetEnvironmentVariable("CI"), "true", StringComparison.OrdinalIgnoreCase);

    /// <summary>The Python HERON_TEST_PYTHON names (a worktree has no .venv of its own), or the repo's own .venv; null for none.</summary>
    public static string? Python
    {
        get
        {
            var named = Environment.GetEnvironmentVariable("HERON_TEST_PYTHON");
            if (!string.IsNullOrEmpty(named)) return named;
            var dir = new DirectoryInfo(AppContext.BaseDirectory);
            while (dir != null && !File.Exists(Path.Combine(dir.FullName, "pyproject.toml"))) dir = dir.Parent;
            if (dir == null) return null;
            var python = Path.Combine(dir.FullName, ".venv", "Scripts", "python.exe");
            return File.Exists(python) ? python : null;
        }
    }

    public static string Required =>
        Python ?? throw new InvalidOperationException("No Python for this test: set HERON_TEST_PYTHON (autocad/README.md).");
}
