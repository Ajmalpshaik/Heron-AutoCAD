# 3D and render

What to ask for in 3D, and how to get a drawing ready to render. All of it needs **Changes**, except looking.

> [!NOTE]
> Most 3D tools and most of the render set-up were seen working, **in AutoCAD 2027 only**. How a finished render then looks was
> not checked. Try them in a test drawing first.
> [What was checked](../NEEDS-CHECKING.md)

---

## Make 3D

| You want | Say |
|---|---|
| a solid from an outline | *"Extrude this outline 200 up."* |
| holes in it | *"Cut the four bolt holes out."* |
| a simple solid | *"A cylinder 300 high, 100 diameter, at 0,0."* |
| a duct run | *"The 600 x 400 supply duct along these points, with bends."* |
| a pipe spool | *"A 4 inch spool, flange to flange, two elbows, and the cut lengths."* |
| a wall or a bund | *"A wall 200 wide and 1200 high inside this outline."* |
| a weight or volume | *"What is the volume of this solid?"* |

A solid stands on its base: a cylinder 300 high at level 0 goes from 0 to 300.

## Look at it

> Show it from the south-west with hidden lines, and give me a picture.

Looking needs no padlock. To go back: *"Back to plan view, 2D wireframe."*

## From 3D back to a drawing

| You want | Say |
|---|---|
| front, top and side views | *"Make flat views of this spool beside it."* |
| a section | *"Cut a section through these two points and put it on the right."* |

With two points, a section looks to the **left** when you walk from the first point to the second. Say so if you want the other side.

## Get ready to render

**Heron sets the render up. You press Render.** Heron never starts a render itself.

1. **Materials.** *"Make a concrete material and put it on the floor."*
2. **Camera.** *"A camera in the corner of the room, 1600 high, looking at the window, 24 mm lens."*
3. **Light.** *"Sun for Doha, 21 June, 10 in the morning"*, or *"Put a warm light over the table."*
4. **Brightness.** *"The picture is too dark. Change the exposure."*
5. **Quality** (since 1.11.0). *"Set the render quality to good."*
6. **Save the drawing**, then press **Render** in AutoCAD.

> [!TIP]
> - A picture from Heron (a preview) is **not** a render: it shows no sun and no shadows.
> - A material looks flat? Tell Claude the real size of its texture, for example *"the texture is 1200 mm wide"*.
> - You choose the picture's size in pixels yourself, in AutoCAD's Render Presets Manager.

<details>
<summary><b>For power users: the tools behind this</b></summary>

<br>

Every shape and option, with examples you can copy: [10 - Complex geometry, annotation and 3D](../10-geometry-annotation-3d.md). Each tool
in plain words: [3D, lights and rendering set-up](../tools/3d-lights-and-rendering-set-up.md) in the tool catalogue.

</details>

---

**Next:** [What Heron cannot do](what-heron-cannot-do.md) · [All guides](../README.md)
