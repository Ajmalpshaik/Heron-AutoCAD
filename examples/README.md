# Examples

Two things: a settings file that connects Claude Desktop to Heron, and sentences you can say to Claude.

---

## `claude_desktop_config.json`: connect Claude Desktop by hand

> [!NOTE]
> **Installed Heron with the setup program? You do not need this file.** The setup connects Claude itself:
> [INSTALL, section 5](../docs/INSTALL.md#5-connect-claude). The file here is for a Heron built from its source
> ([SETUP](../docs/SETUP.md)).

1. Quit Claude Desktop completely: right-click its icon in the system tray and choose Quit. Closing the window is not enough.
2. Open `claude_desktop_config.json` in Claude's data folder. It is in `%LOCALAPPDATA%\Claude-Data\<package>` for the Microsoft
   Store app, and in `%APPDATA%\Claude` for the older installer. Make the file if it is not there. Keep a copy of it first.
3. Copy the `autocad` entry from the [example](claude_desktop_config.json) into it. Do you have other MCP servers there? Put
   `autocad` next to them, inside `mcpServers`. Do not replace the file.
4. Change the path to the folder where **your** copy of the project is. **Double every backslash**: in this kind of file, `\` must be
   written as `\\`.
5. Start Claude Desktop again.

## Things to ask Claude

These are examples of plain sentences, not commands to learn. Press **Heron** in AutoCAD first. The padlock you need is next to
each group.

**Look at the drawing** (no padlock)

> Check the AutoCAD connection and tell me what's open.

> What's in this drawing? Give me a summary by layer and entity type.

> What layers does this drawing use?

> Find every text that says FFL and tell me where it is.

> How many door blocks are in this drawing, and what are their tag numbers?

> Total the length of everything on layer M-PIPE-CWS.

> What's the overall size of this drawing?

**Draw** (Changes)

> Draw a 5000 x 3000 rectangle at the origin on a new layer A-WALL, in red.

> Put a 600 diameter circle at the centre of that rectangle.

> Label it "PUMP ROOM" in 200 high text above the rectangle.

> Dimension the rectangle's width, with the text 600 below it.

**Edit** (Changes)

> I've selected some objects in AutoCAD. Move them 1200 to the right.

> Put everything on layer OLD-STUFF onto layer ARCHIVE instead, and make it grey.

> Offset that polyline 100 inwards to give me a wall thickness.

> Array 8 of those bolts evenly around the circle at 2500,2500.

**Clean up** (Changes and Admin)

> Purge the unused blocks and layers.

**Save and print** (Changes and Publish)

> Save the drawing.

> Export this to PDF as plan.pdf, next to the drawing.

---

**Next:** [First use](../docs/guides/first-use.md) · [Buttons and padlocks](../docs/guides/buttons-and-padlocks.md) · [Help](../docs/TROUBLESHOOTING.md)
