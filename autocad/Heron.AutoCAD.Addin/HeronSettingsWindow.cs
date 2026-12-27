using System;
using System.Linq;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Automation.Peers;
using System.Windows.Controls;
using System.Windows.Interop;
using System.Windows.Media;
using System.Windows.Threading;
using Heron.AutoCAD.Bridge;
using AcApp = Autodesk.AutoCAD.ApplicationServices.Application;
using S = Heron.AutoCAD.Addin.HeronWindowStyle;

namespace Heron.AutoCAD.Addin
{
    /// <summary>
    /// Heron's Settings window (D-44), drawn as Heron for Revit's (D-45): the
    /// five switches, each with its padlock picture, its name, one short line
    /// and the state as its own button - ON lit (Error for a padlock, Success
    /// for Ask to Keep and the erase question, Warning for one that does
    /// nothing until Changes is on), OFF quiet.
    ///
    /// It decides nothing. Pressing a state runs the switch's own toggle
    /// (HeronActions.TogglePadlock): the same question on the way to the risky
    /// side, the same padlocks in memory (D-59). Then every row is brought up to
    /// date from the settings read back, because one answer can change another
    /// switch's line. A padlock a Windows policy holds (D-60) shows HELD and
    /// cannot be pressed. The words are Bridge/SettingsRows.cs.
    ///
    /// It remembers one thing in a file: where the modeller left it (D-170). "Make
    /// this my default" keeps the switches for the next starts, where only an
    /// administrator can write (D-193).
    /// </summary>
    internal static class HeronSettingsWindow
    {
        public const string Title = "Settings";

        private const double CardWidth = 520;

        /// <summary>A policy, or the end of "keep the rest of this job", can change a row while the window is open.</summary>
        private static readonly TimeSpan LookAgain = TimeSpan.FromSeconds(1);

        private sealed class Setting
        {
            public Setting(Padlock padlock, string onIcon, string offIcon, bool onIsSafe)
            {
                Padlock = padlock;
                OnIcon = onIcon;
                OffIcon = offIcon;
                OnIsSafe = onIsSafe;
            }

            public Padlock Padlock { get; }
            public string OnIcon { get; }
            public string OffIcon { get; }
            public bool OnIsSafe { get; }
        }

        // The same order as Heron for Revit's Settings window; the erase
        // question (D-50, AutoCAD only) last, under Ask to Keep.
        private static readonly Setting[] Settings =
        {
            new Setting(Padlock.Changes, "WriteUnlocked", "WriteLocked", false),
            new Setting(Padlock.Admin, "AdminUnlocked", "AdminLocked", false),
            new Setting(Padlock.Publish, "PublishUnlocked", "PublishLocked", false),
            new Setting(Padlock.AskToKeep, "KeepAsking", "KeepNotAsking", true),
            new Setting(Padlock.EraseQuestion, "KeepAsking", "KeepNotAsking", true),
        };

        /// <summary>Main thread only. Shows the window until it is closed.</summary>
        public static void Show()
        {
            S.Shell? shell = null;
            var problem = S.Body("", S.DangerColour, 12);
            problem.Margin = new Thickness(S.Gutter + 2, 10, S.Gutter, 0);
            problem.Visibility = Visibility.Collapsed;
#if !NET47
            AutomationProperties.SetLiveSetting(problem, AutomationLiveSetting.Assertive);
#endif
            var close = S.GhostButton("Close");
            close.Content = new AccessText { Text = SettingsRows.CloseAccessName };
            AutomationProperties.SetName(close, "Close");
            close.IsCancel = true;
            close.Click += (s, e) => shell!.Close();

            var rows = Settings.Select(setting => new Row(setting)).ToArray();
            var saved = StartSwitches.Saved();
            var nextStart = S.Body(SettingsRows.NextStart(saved), S.TextMuted, 12);
            nextStart.Margin = new Thickness(S.Gutter + 2, 0, S.Gutter, 0);
            var makeDefault = S.GhostButton(SettingsRows.MakeDefault);
            makeDefault.Content = new AccessText { Text = SettingsRows.MakeDefaultAccessName };
            makeDefault.HorizontalAlignment = HorizontalAlignment.Left;
            ToolTipService.SetShowOnDisabled(makeDefault, true);
            AutomationProperties.SetName(makeDefault, SettingsRows.MakeDefault);

            void Refresh()
            {
                var config = HeronApplication.LoadConfig();
                var rest = HeronApplication.Server?.Protocol?.KeepGrantActive == true;
                foreach (var row in rows)
                {
                    var hadKeyboard = row.State.IsKeyboardFocused;
                    row.Show(SettingsRows.For(row.Setting.Padlock, config, rest, saved));
                    // A policy took the switch the keyboard was on: Close is always there.
                    if (hadKeyboard && !row.State.IsEnabled) close.Focus();
                }
                var can = SettingsRows.CanSave(StartSwitches.From(config), saved);
                if (!can && makeDefault.IsKeyboardFocused) close.Focus();
                makeDefault.IsEnabled = can;
                makeDefault.Foreground = new SolidColorBrush(can ? S.TextPrimary : S.TextMuted);
                makeDefault.ToolTip = can ? SettingsRows.MakeDefaultTip : SettingsRows.IsDefaultTip;
                nextStart.Text = SettingsRows.NextStart(saved);
            }

            void Complain(string words)
            {
                problem.Text = words;
                problem.Visibility = Visibility.Visible;
#if !NET47
                // UI Automation's live regions came with .NET Framework 4.7.1.
                UIElementAutomationPeer.CreatePeerForElement(problem)?.RaiseAutomationEvent(AutomationEvents.LiveRegionChanged);
#endif
            }

            makeDefault.Click += (s, e) =>
            {
                string? wrong;
                try { wrong = HeronActions.MakeDefault(StartSwitches.From(HeronApplication.LoadConfig())); }
                catch (Exception ex)
                {
                    HeronLog.Error("Make this my default", ex);
                    wrong = "Your default was not saved. " + ex.Message;
                }
                saved = StartSwitches.Saved();
                if (wrong == null) problem.Visibility = Visibility.Collapsed;
                else Complain(wrong);
                Refresh();
                shell!.Window.Activate();
                close.Focus();
            };

            void Press(Row row)
            {
                var padlock = row.Setting.Padlock;
                var before = SettingsRows.IsOn(padlock, HeronApplication.LoadConfig());
                try
                {
                    HeronActions.TogglePadlock(padlock, new WindowInteropHelper(shell!.Window).Handle);
                    problem.Visibility = Visibility.Collapsed;
                }
                catch (Exception ex)
                {
                    HeronLog.Error("Settings " + SettingsRows.Name(padlock), ex);
                    Complain(SettingsRows.Problem(padlock, before, SettingsRows.IsOn(padlock, HeronApplication.LoadConfig()), ex.Message));
                }
                Refresh();
                // The question took the keyboard: put it back on the switch that asked.
                shell!.Window.Activate();
                if (row.State.IsEnabled) row.State.Focus();
                else close.Focus();
            }

            var list = new StackPanel();
            foreach (var row in rows)
            {
                if (row != rows[0]) list.Children.Add(new Border { Height = 1, Background = new SolidColorBrush(HeronBrand.At(HeronBrand.Mist, 0x14)) });
                list.Children.Add(row.Element);
                row.State.Click += (s, e) => Press(row);
            }
            Refresh();

            var card = new Border
            {
                Margin = new Thickness(S.Gutter, 16, S.Gutter, 0),
                Padding = new Thickness(14, 4, 14, 4),
                CornerRadius = new CornerRadius(10),
                Background = new SolidColorBrush(S.InsetColour),
                BorderThickness = new Thickness(1),
                BorderBrush = new SolidColorBrush(HeronBrand.At(HeronBrand.Mist, 0x1E)),
                Child = list,
            };
            var note = S.Body(SettingsRows.NeedsChanges, S.TextMuted, 12);
            note.Margin = new Thickness(S.Gutter + 2, 12, S.Gutter, 0);

            var body = new StackPanel();
            body.Children.Add(card);
            body.Children.Add(problem);
            body.Children.Add(note);
            body.Children.Add(nextStart);
            close.HorizontalAlignment = HorizontalAlignment.Right;
            var buttons = new Grid();
            buttons.Children.Add(makeDefault);
            buttons.Children.Add(close);

            shell = S.Build(Title, CardWidth, S.WithFooter(body, S.Footer(buttons)), S.AccentColour, () => shell!.Close());
            // Close has the keyboard first: a stray Enter changes nothing. Tab goes to Changes.
            shell.KeyboardOn(close);
            HeronWindowPlacer.Attach(shell, AcApp.MainWindow.Handle, WindowPlaceFile.SettingsWindowPath);

            var look = new DispatcherTimer { Interval = LookAgain };
            look.Tick += (s, e) =>
            {
                try { Refresh(); }
                catch (Exception ex)
                {
                    look.Stop();
                    HeronLog.Error("Settings could not look again", ex);
                }
            };
            shell.Window.Loaded += (s, e) => look.Start();
            shell.Window.Closed += (s, e) => look.Stop();
            AcApp.ShowModalWindow(AcApp.MainWindow.Handle, shell.Window, false);
        }

        /// <summary>
        /// One switch. Made once and brought up to date in place, so the keyboard
        /// and a screen reader stay on the switch that was pressed.
        /// </summary>
        private sealed class Row
        {
            private const int PictureSize = 32;
            private readonly Image _picture;
            private readonly TextBlock _line;
            private SettingsRow? _shown;

            public Row(Setting setting)
            {
                Setting = setting;
                _picture = new Image { Width = PictureSize, Height = PictureSize, Margin = new Thickness(0, 0, 12, 0), VerticalAlignment = VerticalAlignment.Center };
                RenderOptions.SetBitmapScalingMode(_picture, BitmapScalingMode.HighQuality);

                // THE STATE IS THE BUTTON. One size for ON, OFF and HELD, lit or not.
                State = S.GhostButton("");
                State.Width = 72;
                State.Height = 34;
                State.Padding = new Thickness(8, 0, 8, 1);
                State.Margin = new Thickness(12, 0, 0, 0);
                State.VerticalAlignment = VerticalAlignment.Center;
                ToolTipService.SetShowOnDisabled(State, true);

                _line = S.Body("", S.TextSecondary, 12);
                var words = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
                words.Children.Add(Name(setting.Padlock, State));
                words.Children.Add(_line);

                var row = new Grid { Margin = new Thickness(0, 9, 0, 9) };
                row.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
                row.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
                row.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
                Grid.SetColumn(_picture, 0);
                Grid.SetColumn(words, 1);
                Grid.SetColumn(State, 2);
                row.Children.Add(_picture);
                row.Children.Add(words);
                row.Children.Add(State);
                Element = row;
            }

            public Setting Setting { get; }
            public UIElement Element { get; }
            public Button State { get; }

            public void Show(SettingsRow row)
            {
                if (row.Same(_shown)) return;
                var said = _shown?.Spoken;
                _shown = row;

                // Twice the size, for a screen at 200 per cent.
                _picture.Source = IconLoader.Sized(row.On ? Setting.OnIcon : Setting.OffIcon, PictureSize * 2);
                _line.Text = row.Line;
                _line.Foreground = new SolidColorBrush(row.State == SwitchState.OnNoEffect ? S.WarnColour : S.TextSecondary);
                State.Content = row.Word;
                S.Light(State, !row.On ? (Color?)null
                    : row.State == SwitchState.OnNoEffect ? S.WarnColour
                    : Setting.OnIsSafe ? S.SafeColour : S.DangerColour);
                State.IsEnabled = row.State != SwitchState.Held;
                State.ToolTip = row.ToolTip;

                AutomationProperties.SetName(State, row.Spoken);
                AutomationProperties.SetHelpText(State, row.Line);
                if (said != null && said != row.Spoken)
                    UIElementAutomationPeer.FromElement(State)?.RaisePropertyChangedEvent(AutomationElementIdentifiers.NameProperty, said, row.Spoken);
            }

            /// <summary>The name, whose Alt letter presses the button - and so asks first, like a click.</summary>
            private static UIElement Name(Padlock padlock, Button button)
            {
                var text = new FrameworkElementFactory(typeof(ContentPresenter));
                text.SetValue(ContentPresenter.RecognizesAccessKeyProperty, true);
                return new Label
                {
                    Content = SettingsRows.AccessName(padlock),
                    Target = button,
                    Template = new ControlTemplate(typeof(Label)) { VisualTree = text },
                    Padding = new Thickness(0),
                    FontFamily = new FontFamily(S.BodyFont),
                    FontSize = 14,
                    FontWeight = FontWeights.SemiBold,
                    Foreground = new SolidColorBrush(S.TextPrimary),
                };
            }
        }
    }
}
