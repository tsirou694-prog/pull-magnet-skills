# Creative direction

## Core principle

Translate the photograph into a product design language. Do not turn the photographed subject into the product silhouette and do not paste a miniature copy of the scene onto the shell.

Keep these responsibilities separate:

- Image generation: art direction, surface color, material, motif, and line-art interpretation.
- Deterministic scripts: shell size, alpha, blank backing, window, exit, guide jaws, tab connection, movement, and video encoding.

## Shell brief

Write one `shell-brief.json` per source photo. Use hexadecimal colors so the compositor can consume the palette.

```json
{
  "photo_identity": "what makes this photograph recognizably itself",
  "subject": "main subject",
  "setting": "scene type",
  "emotional_tone": "one concise emotional direction",
  "design_language": "how the source becomes a collectible object language",
  "palette": ["#RRGGBB", "#RRGGBB", "#RRGGBB", "#RRGGBB"],
  "primary_motif": "one source-derived motif",
  "secondary_details": ["zero to two supporting details"],
  "visual_weight": "light | balanced | bold",
  "literal_elements_to_avoid": ["elements that must not be copied literally"],
  "forbidden_carryover": ["identities, motifs, and palettes from prior tasks"],
  "text_policy": "blank-signage | source-edge-patch | verified-typeset"
}
```

Use one primary motif and no more than two secondary details. Prefer a clear hierarchy and generous quiet areas. Avoid heavy ornamental accumulation.

## Opaque skin prompt contract

Use the current photograph and `assets/shell-template.png` as the only visual references. Generate an aligned, front-facing product skin, not a finished transparent cutout.

Require:

- a straight-on 2D product view aligned to the reference chassis;
- an ordinary opaque image; a solid studio background is allowed;
- the same central window position and right-side pull direction;
- no card, pull sheet, tab, hand, fridge, tabletop, cast shadow, text, or scene background;
- one primary motif, restrained secondary details, and a material treatment suited to the brief;
- no checkerboard request and no requirement for Alpha transparency.

The generated image may suggest a custom outer personality, but it must not move the window, fill the exit, or alter the pull direction. The compositor discards generated alpha and rebuilds the mechanical chassis deterministically.

## Line-art prompt contract

Use the supplied photograph as the only scene reference. Keep the same framed crop, viewpoint, principal subject, object count, and large spatial divisions. Simplify micro-detail into confident editorial contours without inventing a new scene.

Do not ask the image model to rewrite signs, plaques, labels, storefronts, or other meaningful text. Use the brief's `text_policy`:

- `blank-signage`: leave the sign area intentionally blank when the wording is uncertain.
- `source-edge-patch`: preserve source-derived glyph edges without asking the model to redraw them.
- `verified-typeset`: typeset only wording that is confidently readable and has been verified against the source.

Never deliver invented, reversed, or malformed text.

## Three-level completion path

1. Use a generated opaque skin when it aligns and has meaningful foreground coverage.
2. If the generated skin is weak, compose a restrained photo-derived palette skin and retain one motif through color rhythm rather than literal illustration.
3. If no candidate is available, use the deterministic photo-derived skin. This remains a creative, source-specific shell and must be reported as a fallback; never substitute the packaged neutral appearance unchanged.

## Review

Reject a result that is merely a technically recolored template. Confirm that the palette, hierarchy, material feeling, and motif belong to the current photograph. Also reject novelty that makes the object heavy, closes the exit, weakens the tab connection, or introduces identity from an earlier task.
