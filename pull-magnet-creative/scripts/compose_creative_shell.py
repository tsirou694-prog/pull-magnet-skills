#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps, ImageStat


HEX_COLOR = re.compile(r"^#?([0-9a-fA-F]{6})$")


def parse_hex(value: object) -> tuple[int, int, int] | None:
    if not isinstance(value, str):
        return None
    match = HEX_COLOR.match(value.strip())
    if not match:
        return None
    raw = match.group(1)
    return tuple(int(raw[index:index + 2], 16) for index in (0, 2, 4))


def luminance(color: tuple[int, int, int]) -> float:
    return 0.2126 * color[0] + 0.7152 * color[1] + 0.0722 * color[2]


def saturation(color: tuple[int, int, int]) -> int:
    return max(color) - min(color)


def mix(
    first: tuple[int, int, int],
    second: tuple[int, int, int],
    amount: float,
) -> tuple[int, int, int]:
    return tuple(round(a * (1 - amount) + b * amount) for a, b in zip(first, second))


def extract_palette(photo: Image.Image, count: int = 6) -> list[tuple[int, int, int]]:
    sample = ImageOps.fit(photo.convert('RGB'), (120, 120), method=Image.Resampling.LANCZOS)
    quantized = sample.quantize(colors=12, method=Image.Quantize.MEDIANCUT).convert('RGB')
    colors = quantized.getcolors(maxcolors=120 * 120) or []
    ranked = [color for _, color in sorted(colors, reverse=True)]
    selected: list[tuple[int, int, int]] = []
    for color in ranked:
        if luminance(color) > 246 or luminance(color) < 18:
            continue
        if all(sum(abs(a - b) for a, b in zip(color, prior)) > 52 for prior in selected):
            selected.append(color)
        if len(selected) >= count:
            break
    if len(selected) < 3:
        selected.extend([(66, 76, 78), (196, 101, 74), (226, 211, 181)])
    return selected[:count]


def palette_from_brief(brief: dict, photo: Image.Image) -> list[tuple[int, int, int]]:
    parsed = [parse_hex(value) for value in brief.get('palette', [])]
    colors = [color for color in parsed if color is not None]
    extracted = extract_palette(photo)
    for color in extracted:
        if all(sum(abs(a - b) for a, b in zip(color, prior)) > 45 for prior in colors):
            colors.append(color)
        if len(colors) >= 5:
            break
    return colors[:5]


def fit_full_canvas(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    source = ImageOps.exif_transpose(image).convert('RGB')
    source_ratio = source.width / source.height
    target_ratio = size[0] / size[1]
    if abs(source_ratio - target_ratio) < 0.08:
        return source.resize(size, Image.Resampling.LANCZOS)
    return ImageOps.fit(source, size, method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))


def recolor_base(
    base: Image.Image,
    palette: list[tuple[int, int, int]],
    layout: dict,
) -> Image.Image:
    ordered = sorted(palette, key=luminance)
    dark = mix(ordered[0], (28, 31, 31), 0.30)
    light = mix(ordered[-1], (250, 246, 237), 0.56)
    accent = max(palette, key=lambda color: saturation(color) * 1.4 + abs(luminance(color) - 130))
    gray = ImageOps.grayscale(base.convert('RGB'))
    recolored = ImageOps.colorize(gray, black=dark, white=light).convert('RGBA')
    recolored.putalpha(base.getchannel('A'))

    overlay = Image.new('RGBA', base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rounded_rectangle((42, 82, 510, 214), 28, fill=(*accent, 112))
    draw.rounded_rectangle((44, 516, 508, 586), 20, fill=(*mix(accent, light, 0.22), 124))
    overlay.putalpha(ImageChops.multiply(overlay.getchannel('A'), base.getchannel('A')))
    recolored = Image.alpha_composite(recolored, overlay)
    return recolored


def candidate_interest_mask(candidate: Image.Image, base_alpha: Image.Image) -> Image.Image:
    rgb = candidate.convert('RGB')
    pixels = []
    for red, green, blue in rgb.getdata():
        sat = max(red, green, blue) - min(red, green, blue)
        lum = (red + green + blue) / 3
        keep = max(0, min(255, round((sat - 14) * 5.2)))
        if lum < 154:
            keep = max(keep, round((154 - lum) * 2.4))
        pixels.append(max(0, min(255, keep)))
    interest = Image.new('L', rgb.size)
    interest.putdata(pixels)
    interest = interest.filter(ImageFilter.GaussianBlur(1.1))
    return ImageChops.multiply(interest, base_alpha)


def protect_mechanics(
    shell: Image.Image,
    base: Image.Image,
    palette: list[tuple[int, int, int]],
    layout: dict,
) -> Image.Image:
    x0, y0, x1, y1 = layout['window']
    slot_edge = layout['slot_edge_x']
    ordered = sorted(palette, key=luminance)
    dark = mix(ordered[0], (35, 33, 31), 0.34)
    light = mix(ordered[-1], (251, 247, 238), 0.70)
    accent = max(palette, key=saturation)

    result = shell.copy()
    draw = ImageDraw.Draw(result)
    # The fixed backing stays blank when the source-derived line art slides out.
    draw.rectangle((x0, y0, slot_edge - 1, y1), fill=(*light, 255))
    draw.rounded_rectangle((x0 - 10, y0 - 10, x1 + 8, y1 + 10), 14, outline=(*dark, 255), width=7)
    draw.line((x1 - 3, y0 - 7, slot_edge + 2, y0 - 7), fill=(*accent, 255), width=6)
    draw.line((x1 - 3, y1 + 7, slot_edge + 2, y1 + 7), fill=(*accent, 255), width=6)

    # The exit alpha comes only from the locked chassis, never from generated pixels.
    exit_box = (slot_edge, max(0, y0 - 18), base.width, min(base.height, y1 + 18))
    result.putalpha(base.getchannel('A'))
    result.paste(result.crop(exit_box), exit_box, base.getchannel('A').crop(exit_box))

    # Reassert the exact chassis alpha and add a restrained outer edge.
    result.putalpha(base.getchannel('A'))
    alpha = base.getchannel('A')
    eroded = alpha.filter(ImageFilter.MinFilter(7))
    edge = ImageChops.subtract(alpha, eroded)
    edge_color = Image.new('RGBA', base.size, (*dark, 0))
    edge_color.putalpha(edge)
    result = Image.alpha_composite(result, edge_color)
    result.putalpha(alpha)
    return result


def skin_difference(shell: Image.Image, base: Image.Image, layout: dict) -> float:
    x0, y0, _, y1 = layout['window']
    slot_edge = layout['slot_edge_x']
    mask = base.getchannel('A').point(lambda value: 255 if value > 32 else 0)
    draw = ImageDraw.Draw(mask)
    draw.rectangle((max(0, x0 - 16), max(0, y0 - 18), base.width, min(base.height, y1 + 18)), fill=0)
    difference = ImageChops.difference(shell.convert('RGB'), base.convert('RGB'))
    return sum(ImageStat.Stat(difference, mask=mask).mean[:3]) / 3


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Compose an opaque creative skin onto the locked pull-magnet chassis.'
    )
    parser.add_argument('--photo', type=Path, required=True)
    parser.add_argument('--brief', type=Path, required=True)
    parser.add_argument('--candidate', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--report', type=Path)
    parser.add_argument('--base-shell', type=Path)
    parser.add_argument('--layout', type=Path)
    parser.add_argument('--min-difference', type=float, default=24.0)
    args = parser.parse_args()

    skill_root = Path(__file__).resolve().parent.parent
    base_path = args.base_shell or skill_root / 'assets' / 'shell-template.png'
    layout_path = args.layout or skill_root / 'assets' / 'layout.json'
    for path, label in ((args.photo, 'Photo'), (args.brief, 'Brief'), (base_path, 'Base shell'), (layout_path, 'Layout')):
        if not path.is_file():
            raise SystemExit(f'{label} not found: {path}')

    layout = json.loads(layout_path.read_text(encoding='utf-8'))
    brief = json.loads(args.brief.read_text(encoding='utf-8'))
    base = Image.open(base_path).convert('RGBA')
    expected_size = tuple(layout['shell_size'])
    if base.size != expected_size:
        raise SystemExit(f'Base shell size {base.size} does not match {expected_size}.')
    photo = ImageOps.exif_transpose(Image.open(args.photo)).convert('RGB')
    palette = palette_from_brief(brief, photo)
    if len(palette) < 3:
        raise SystemExit('Could not derive a usable photo-specific palette.')

    shell = recolor_base(base, palette, layout)
    candidate_used = False
    candidate_mode = None
    candidate_coverage = 0.0
    if args.candidate and args.candidate.is_file():
        raw_candidate = Image.open(args.candidate)
        candidate_mode = raw_candidate.mode
        candidate = fit_full_canvas(raw_candidate, expected_size)
        interest = candidate_interest_mask(candidate, base.getchannel('A'))
        candidate_coverage = ImageStat.Stat(interest).mean[0] / 255
        if candidate_coverage >= 0.035:
            candidate_layer = candidate.convert('RGBA')
            candidate_layer.putalpha(interest.point(lambda value: round(value * 0.92)))
            shell = Image.alpha_composite(shell, candidate_layer)
            candidate_used = True

    shell = protect_mechanics(shell, base, palette, layout)
    difference = skin_difference(shell, base, layout)
    fallback_reason = None
    if candidate_used and difference < args.min_difference:
        fallback_reason = 'candidate-too-similar-to-neutral-shell'
        candidate_used = False
        shell = protect_mechanics(recolor_base(base, palette, layout), base, palette, layout)
        difference = skin_difference(shell, base, layout)
    if difference < args.min_difference:
        raise SystemExit(
            f'Photo-derived creative skin differs too little from the neutral shell: {difference:.2f}.'
        )

    ordered = sorted(palette, key=luminance)
    accent = max(palette, key=saturation)
    tab_outline = mix(ordered[0], (33, 31, 30), 0.30)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    shell.save(args.output)
    report = {
        'valid': True,
        'photo': str(args.photo.resolve()),
        'brief': str(args.brief.resolve()),
        'candidate': str(args.candidate.resolve()) if args.candidate and args.candidate.is_file() else None,
        'candidate_input_mode': candidate_mode,
        'candidate_used': candidate_used,
        'candidate_foreground_coverage': round(candidate_coverage, 4),
        'skin_strategy': 'generated-opaque-skin' if candidate_used else 'deterministic-photo-derived-fallback',
        'fallback_used': not candidate_used,
        'fallback_reason': fallback_reason if not candidate_used else None,
        'transparency_rebuilt_deterministically': True,
        'mechanical_core_locked': True,
        'window_backing_locked': True,
        'right_exit_locked': True,
        'alpha_geometry_matches_base': True,
        'output': str(args.output.resolve()),
        'output_size': list(shell.size),
        'palette': ['#%02X%02X%02X' % color for color in palette],
        'tab_fill': list(accent) + [255],
        'tab_outline': list(tab_outline) + [255],
        'mean_skin_difference': round(difference, 3),
    }
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
