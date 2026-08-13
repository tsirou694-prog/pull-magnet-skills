# Physical contract

Treat every item below as pass/fail.

## Source correspondence

- The extracted color panel is a direct crop of the supplied photograph.
- A portrait source uses contain-fit with neutral side margins by default; do not cut off its top or bottom merely to fill the landscape viewport.
- The line art shows the same principal subjects, crop, viewpoint, object count, and large boundaries.
- Generated color approximations cannot replace source pixels.

## Fixed geometry

- The packaged shell asset is exactly 560×670 pixels.
- The locked viewport is 364×238 pixels.
- The outer shell and viewport do not translate or deform.
- The moving panel height equals the viewport height.
- The moving panel does not cross the top or bottom of the magnet frame.
- Only the portion beyond the right slot is visible outside the shell.
- The open photo and tab remain inside the 1080×1350 output canvas.

## Tab connection

- The tab overlaps the photo panel edge by at least two pixels.
- The tab and panel use the same horizontal translation value.
- The 82-pixel-high tab remains vertically centered inside the 238-pixel-high panel.
- No independent tab motion, gap, long neck, or connector rod is allowed.

## State logic

- Closed: line art fills the viewport and only the tab is externally actionable.
- Mid-pull: line art exits to the right while blank backing appears from the left.
- Open: the viewport is fully blank and the original color panel is fully exposed to the right.
- Return: all layers retrace the same geometry without jumps.

## Shadow logic

- Use a narrow contact shadow at the slot edge.
- Apply a restrained shadow only beneath the exposed photo portion.
- Do not render a full rectangular backing shadow or a second paper layer.

## Forbidden artifacts

- ticket paper
- perforated border
- lower backing sheet
- oversized paper frame
- connector rod
- generated fake tab
- residual rectangular backing from a removed fake tab
- any moving element above or below the frame

When any item fails, repair and rerender before delivery.
