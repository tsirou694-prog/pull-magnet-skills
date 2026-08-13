---
name: pull-magnet-precise
description: Transform one user-supplied photograph into a source-faithful fixed-layout right-pull fridge magnet with a matching line-art closed state, original-photo pull sheet, closed/mid/open previews, deterministic mechanical validation, and an MP4 animation. Use when the user explicitly invokes $pull-magnet-precise or prioritizes correspondence, stable geometry, and repeatable output. Do not use for manufacturing drawings, websites, generic photo stylization, or multi-photo batches.
---

# Pull Magnet Precise

Create one mechanically coherent pull-magnet video. Treat source fidelity and the physical contract as must-pass requirements rather than aesthetic suggestions.

## Inputs to collect

- Require one local source-photo path.
- Accept optional tab text; default to `PULL`.
- Accept optional portrait handling; default to `contain` so a vertical photo remains complete inside the landscape window. Use `cover` only when the user explicitly requests a tighter crop.
- Default to 1080×1350, 30 fps, and 5.5 seconds.
- Ask a question only when the source photo is missing or unreadable.

## Workflow

1. Inspect the source photo and normalize orientation. For portrait sources, preserve the complete image with `portrait-contain`; do not silently crop the head, feet, or major context. For landscape sources, use one cover crop that protects the main subject.
2. Read `references/physical-contract.md` before generating or rendering anything.
3. Create the line art from the same normalized crop in image-generation edit/reference mode. Require the same principal subjects, crop, perspective, and spatial relationships. Do not add, remove, or relocate objects.
4. Compare the line art and source visually. Reject it if the subject identity, count, viewpoint, or large boundaries differ. Retry once. If the second attempt still differs, omit `--lineart` and use the deterministic fallback.
5. Use `assets/shell-template.png` unchanged. It is the approved neutral coral-and-turquoise enamel camera shell. Do not reuse a prior task's themed shell or generate a replacement for this version.
6. Set `skill_root` to this Skill directory. Run:

   ```bash
   python3 "$skill_root/scripts/render_pull_magnet.py" \
     --photo "$photo_path" \
     --lineart "$lineart_path" \
     --output-dir "$output_dir" \
     --portrait-mode contain \
     --tab-text "$tab_text"
   ```

   Omit `--lineart` when the generated line art fails correspondence.
7. Inspect `closed.png`, `mid.png`, `open.png`, and `preview-grid.jpg`. Check every item in `references/physical-contract.md` as pass or fail.
8. Run:

   ```bash
   python3 "$skill_root/scripts/validate_pull_output.py" "$output_dir"
   ```

9. Stop and repair when any must-pass check fails. Do not trade a structural failure for a more decorative result.

## Output contract

Deliver:

- `closed.png`
- `mid.png`
- `open.png`
- `preview-grid.jpg`
- `pull-magnet.mp4`
- `render-report.json`

Report whether each physical acceptance check passed. State whether generated line art or deterministic fallback was used. Link the MP4 and preview grid.

## Quality checks

### Domain rules

- Encode H.264 MP4 with `yuv420p` and fast-start metadata.
- Verify dimensions, frame rate, duration, and a non-empty playable video stream.

### Must-pass acceptance checks

- Use the original photo crop for the color panel; never regenerate it.
- Preserve a portrait source in full with neutral side margins unless the user explicitly requests `cover` cropping.
- Keep the outer shell and viewport fixed.
- Keep the moving panel exactly the viewport height and within the frame vertically.
- Require the packaged shell to remain exactly 560×670 pixels.
- Use the locked 364×238-pixel photo panel. Keep its open-state right edge and the connected tab inside the 1080×1350 canvas.
- Keep the 82-pixel-high tab vertically centered within the 238-pixel-high panel.
- Attach the tab directly to the photo edge with at least two pixels of overlap and one shared transform.
- Reveal blank backing as the line art exits; the fully open viewport must be blank.
- Allow only a narrow slot-contact shadow and a restrained exposed-photo shadow.
- Reject ticket paper, perforated borders, lower backing sheets, oversized paper frames, connector rods, fake tabs, and residual rectangular appendages.

## Permission boundary

Create local previews and files only. Do not install, publish, upload, deploy, or share the result externally without a separate explicit request.
