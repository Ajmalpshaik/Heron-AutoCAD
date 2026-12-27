"""The Settings window's text can be read, and it remembers nothing but its place (D-170, #353).

The words, the states and the place are tested in the bridge tests (SettingsWindowTests.cs).
Here the colours are read from the add-in's own source, so a changed shade is measured again.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

AUTOCAD = Path(__file__).resolve().parents[1] / "autocad"
ADDIN = AUTOCAD / "Heron.AutoCAD.Addin"
STYLE = (ADDIN / "HeronWindowStyle.cs").read_text(encoding="utf-8")
SETTINGS = (ADDIN / "HeronSettingsWindow.cs").read_text(encoding="utf-8")

BRAND = {
    name: tuple(int(part, 16) for part in rgb)
    for name, *rgb in re.findall(
        r"Color (\w+) = Color\.FromRgb\(0x(\w\w), 0x(\w\w), 0x(\w\w)\)",
        (ADDIN / "HeronBrand.cs").read_text(encoding="utf-8"),
    )
}


def _shade(name: str) -> tuple[str, float]:
    """A HeronWindowStyle colour: the brand colour it is, and how solid."""
    found = re.search(rf"Color {name} = HeronBrand\.(?:At\(HeronBrand\.(\w+), 0x(\w\w)\)|(\w+));", STYLE)
    assert found, f"{name} is no longer written the way this test reads it"
    seen_through, alpha, solid = found.groups()
    return (solid, 1.0) if solid else (seen_through, int(alpha, 16) / 255)


def _over(front, alpha: float, back):
    return tuple(f * alpha + b * (1 - alpha) for f, b in zip(front, back, strict=True))


def _light(rgb) -> float:
    parts = [v / 255 for v in rgb]
    parts = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in parts]
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


def _ratio(one, two) -> float:
    low, high = sorted((_light(one), _light(two)))
    return (high + 0.05) / (low + 0.05)


def test_the_measure_itself():
    assert _ratio((0, 0, 0), (255, 255, 255)) == pytest.approx(21)


@pytest.mark.parametrize("ground", ["Ink", "Surface"])
@pytest.mark.parametrize("text", ["TextPrimary", "TextSecondary", "TextMuted", "WarnColour", "DangerColour"])
def test_text_on_a_heron_window_is_at_least_4_5_to_1(text, ground):
    name, alpha = _shade(text)
    back = BRAND[ground]
    assert _ratio(_over(BRAND[name], alpha, back), back) >= 4.5


@pytest.mark.parametrize("fill", ["AccentColour", "SafeColour", "WarnColour", "DangerColour"])
def test_a_lit_button_is_readable_at_rest_under_the_mouse_and_held_down(fill):
    template = STYLE[STYLE.index("ControlTemplate SolidButtonTemplate"):]
    template = template[: template.index("return template;")]
    opacities = [float(v) for v in re.findall(r"UIElement\.OpacityProperty, ([\d.]+)", template)]
    assert len(opacities) == 2
    ink = BRAND["Ink"]
    for opacity in (1.0, *opacities):
        assert _ratio(_over(BRAND[_shade(fill)[0]], opacity, ink), ink) >= 4.5, opacity


def test_held_is_not_faded_and_every_button_shows_the_keyboard():
    assert "Opacity" not in SETTINGS, "HELD at 60 per cent was 4.0 to 1"
    # Lit, outlined and flat: each has the orange ring, as WPF's own black dashes cannot be seen on Ink.
    assert STYLE.count("FocusVisualStyle = FocusRing(") == 3


def test_a_press_keeps_the_row_it_pressed():
    """Rebuilding the rows threw the keyboard and the screen reader off the switch."""
    assert "Children.Clear()" not in SETTINGS


def test_settings_remembers_its_place_and_no_switch():
    """D-59, D-73, D-123: the padlocks and the two questions live in AutoCAD's memory only."""
    assert "WindowPlaceFile.SettingsWindowPath" in SETTINGS
    placer = (ADDIN / "HeronWindowPlacer.cs").read_text(encoding="utf-8")
    place = (AUTOCAD / "Heron.AutoCAD.Bridge" / "WindowPlace.cs").read_text(encoding="utf-8")
    for source in (placer, place):
        for word in ("Padlock", "HeronConfig", "WriteEnabled", "AskBefore"):
            assert word not in source
    for source in (SETTINGS, placer):
        assert not re.search(r"\bFile\.|Registry|StreamWriter", source)
    # The window never asks AutoCAD to keep its size and place too: two memories would disagree.
    assert "shell.Window, false)" in SETTINGS


def test_only_the_button_saves_a_default_and_windows_asks_first():
    """D-193: a default for the switches is written in one place, with an administrator's yes."""
    writers = [path.name for path in AUTOCAD.rglob("*.cs")
               if "RegArguments(" in path.read_text(encoding="utf-8") and ".Tests" not in str(path)]
    assert sorted(writers) == ["HeronActions.cs", "StartSwitches.cs"]
    actions = (ADDIN / "HeronActions.cs").read_text(encoding="utf-8")
    assert 'Verb = "runas"' in actions and "Environment.SystemDirectory" in actions
    callers = [path.name for path in ADDIN.rglob("*.cs") if "HeronActions.MakeDefault(" in path.read_text(encoding="utf-8")]
    assert callers == ["HeronSettingsWindow.cs"]


def test_every_padlock_picture_is_there():
    pictures = set(re.findall(r'new Setting\(Padlock\.\w+, "(\w+)", "(\w+)"', SETTINGS))
    assert len(pictures) == 4  # the two questions share theirs
    for pair in pictures:
        for name in pair:
            assert (ADDIN / "Resources" / f"{name}.png").is_file(), name
