---
name: pull-magnet-creative
description: Transform one user-supplied photograph into a photo-specific creative-shell right-pull fridge magnet with a source-faithful line-art closed state, original-photo pull sheet, three preview states, and an H.264 MP4. Use when the user explicitly invokes $pull-magnet-creative or wants the shell palette, material, motif, and collectible identity to respond to the current photograph while preserving reliable pull mechanics. Do not use for manufacturing drawings, websites, generic photo stylization, or multi-photo batches.
---

# Pull Magnet Creative

Create one shareable right-pull magnet from one photo. Keep the mechanical core deterministic and let image generation design only the photo-specific visual skin and line-art interpretation.

## Inputs

- Require one readable local source-photo path.
- Accept optional tab text; default to `PULL`.
- Default portrait sources to `contain`; use `cover` only when the user explicitly requests cropping.
- Default to 1080×1350, 30 fps, and 5.5 seconds.
- Ask a question only when the source photo is missing or unreadable.

## Non-negotiable architecture

- Treat `assets/shell-template.png` as a locked mechanical chassis, not a style to reuse.
- Never ask image generation to solve transparency, window geometry, the right exit, tab connection, or movement.
- Generate an ordinary opaque creative skin. Rebuild Alpha and protected geometry with `scripts/compose_creative_shell.py`.
- Lock a lossless copy of the supplied photo before any image generation. Use that locked copy—and no generated derivative—as the color pull panel.
- Never use an earlier task's shell, generated output, character, location identity, or palette as a reference.
- Never silently return the unchanged neutral shell as a creative result.

## Workflow

1. Before any image generation, lock the uploaded source:

   ```bash
   skill_root="<this Skill directory>"
   python3 "$skill_root/scripts/lock_source_photo.py" \
     --photo "$uploaded_photo_path" \
     --output-dir "$output_dir"
   ```

   From this point onward, set `photo_path="$output_dir/source-original.png"`. Never replace this variable with an image-generation output, a line-art image, a shell candidate, or a reconstructed scene.
2. Inspect `source-original.png` with an image viewer. Identify the subject, photo identity, setting, emotional tone, three to five representative colors, one design language, one primary motif, and at most two secondary details.
3. Read `references/creative-direction.md`. Write `shell-brief.json` using its exact schema. Use hexadecimal palette values and explicitly record forbidden carryover and the text policy.
4. Generate one opaque shell-skin candidate in reference/edit mode using only:
   - the current source photograph;
   - `assets/shell-template.png` as the geometry reference.

   Require a straight-on aligned product skin with no card, tab, hand, scene, cast shadow, text, checkerboard request, or transparency requirement. Translate the photograph into design language; do not reproduce the whole scene on the shell or turn the subject into the shell silhouette.
5. Compose the skin onto the locked mechanical core:

   ```bash
   skill_root="<this Skill directory>"
   python3 "$skill_root/scripts/compose_creative_shell.py" \
     --photo "$photo_path" \
     --brief "$output_dir/shell-brief.json" \
     --candidate "$candidate_skin_path" \
     --output "$output_dir/creative-shell.png" \
     --report "$output_dir/creative-shell-report.json"
   ```

   The candidate may be RGB, RGBA, white-background, or false-checkerboard output. The compositor ignores generated transparency, applies the photo-derived palette underlay, restores the blank window and right exit, and writes the final Alpha deterministically.

   If the candidate is missing or has insufficient foreground coverage, omit `--candidate`; the compositor creates a reported photo-derived fallback skin. This fallback is permitted because it remains source-specific. Do not replace it with the packaged neutral appearance.
6. Inspect `creative-shell.png` before generating the video. Confirm:
   - it belongs to the current photo through palette, hierarchy, material feeling, and motif;
   - it is not a literal miniature scene pasted onto the shell;
   - it feels light or balanced unless the brief explicitly requests bold weight;
   - the blank viewport, open right mouth, guide jaws, and card-free shell remain clear.

   If it is technically valid but aesthetically weak, regenerate the opaque candidate once with a simpler primary motif and lower detail density, then recompose. Do not retry transparency because the model no longer owns Alpha.
7. Frame `source-original.png` exactly as the pull panel will use it. Use image generation in edit/reference mode to create a designed line-art interpretation from that same framed composition. Preserve the principal subject, viewpoint, object count, and major spatial relationships.

   For signs, plaques, storefronts, and labels, follow `text_policy`: leave uncertain text blank, preserve source-derived glyph edges, or typeset only verified wording. Never accept invented or malformed text. Omit `--lineart` later if no generated version is source-faithful; the renderer's deterministic fallback preserves source geometry.
8. Render with the lossless locked photo, composed shell, and shell report so the pull tab inherits the shell palette:

   ```bash
   python3 "$skill_root/scripts/render_pull_magnet.py" \
     --photo "$photo_path" \
     --source-lock "$output_dir/source-lock.json" \
     --lineart "$lineart_path" \
     --shell "$output_dir/creative-shell.png" \
     --shell-report "$output_dir/creative-shell-report.json" \
     --output-dir "$output_dir" \
     --portrait-mode contain \
     --tab-text "$tab_text"
   ```

   Omit `--lineart` when using the deterministic fallback. Omit `--portrait-mode contain` only when an explicit landscape/portrait crop instruction requires `cover`.
9. Inspect `closed.png`, `mid.png`, `open.png`, and `preview-grid.jpg` as one mechanical sequence. Confirm that the tab stays joined to the card, the card never exceeds its height corridor, the open viewport becomes blank, and no extra backing sheet appears. Compare any visible text in the open color panel directly with `source-original.png`; it must match because both use the same pixels.
10. Validate:

   ```bash
   python3 "$skill_root/scripts/validate_pull_output.py" "$output_dir"
   ```

11. Repair and rerender once if validation fails. Do not deliver a failed render.

## Output contract

Deliver:

- `closed.png`
- `mid.png`
- `open.png`
- `source-original.png`
- `source-lock.json`
- `shell-brief.json`
- `creative-shell.png`
- `creative-shell-report.json`
- `preview-grid.jpg`
- `pull-magnet.mp4`
- `render-report.json`

State briefly:

- generated opaque skin or deterministic photo-derived fallback;
- generated line art or deterministic line-art fallback;
- portrait contain or cover crop.

Link the MP4 and preview grid.

## Quality gates

- The color pull panel must use pixels from the supplied photograph.
- The renderer must verify `source-lock.json`; the color card must use the lossless `source-original.png`, never an AI-generated derivative.
- The shell brief must use the current photo and contain no carried-over case identity.
- The creative shell must materially differ from the neutral shell without depending on model-generated Alpha.
- The shell must remain 560×670 pixels and the photo panel 364×238 pixels.
- The blank backing, window, right exit, and Alpha geometry must be reported as locked.
- The tab must inherit the creative palette, visibly touch the photo panel, and move with it.
- The open photo and tab must remain inside the 1080×1350 canvas.
- The open viewport must be blank; no unexplained paper or backing sheet may appear.
- Meaningful source text must be correct or intentionally omitted.
- The result must feel designed and worth sharing, not merely recolored or technically valid.
- The MP4 must be H.264, `yuv420p`, fast-start enabled, and playable.

## Permission boundary

Create local previews and files only. Do not publish, upload, deploy, or share the result externally without a separate explicit request.
