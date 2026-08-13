#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def cover_crop(image: Image.Image, width: int, height: int) -> Image.Image:
    ratio = max(width / image.width, height / image.height)
    resized = image.resize(
        (round(image.width * ratio), round(image.height * ratio)),
        Image.Resampling.LANCZOS,
    )
    left = (resized.width - width) // 2
    top = (resized.height - height) // 2
    return resized.crop((left, top, left + width, top + height))


def contain_fit(
    image: Image.Image,
    width: int,
    height: int,
    background: tuple[int, int, int, int],
) -> Image.Image:
    source = image.convert('RGBA')
    ratio = min(width / source.width, height / source.height)
    resized = source.resize(
        (max(1, round(source.width * ratio)), max(1, round(source.height * ratio))),
        Image.Resampling.LANCZOS,
    )
    canvas = Image.new('RGBA', (width, height), background)
    left = (width - resized.width) // 2
    top = (height - resized.height) // 2
    canvas.alpha_composite(resized, (left, top))
    return canvas


def deterministic_lineart(photo_panel: Image.Image) -> Image.Image:
    gray = ImageOps.grayscale(photo_panel)
    gray = ImageOps.autocontrast(gray.filter(ImageFilter.MedianFilter(5)))
    edges = gray.filter(ImageFilter.GaussianBlur(0.8)).filter(ImageFilter.FIND_EDGES)
    edges = ImageOps.autocontrast(edges)
    alpha = edges.point(lambda value: 210 if value > 42 else 0)
    paper = Image.new('RGBA', photo_panel.size, (247, 239, 222, 255))
    brown = Image.new('RGBA', photo_panel.size, (91, 66, 53, 0))
    brown.putalpha(alpha)
    paper.alpha_composite(brown)
    return paper


def ease(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return 0.5 - 0.5 * math.cos(math.pi * value)


def pull_progress(index: int, total: int, timing: dict[str, float]) -> float:
    position = index / max(1, total - 1)
    if position < timing['closed_end']:
        return 0.0
    if position < timing['pull_end']:
        span = timing['pull_end'] - timing['closed_end']
        return ease((position - timing['closed_end']) / span)
    if position < timing['open_end']:
        return 1.0
    if position < timing['return_end']:
        span = timing['return_end'] - timing['open_end']
        return 1.0 - ease((position - timing['open_end']) / span)
    return 0.0


def font(size: int) -> ImageFont.ImageFont:
    path = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def render_frame(
    photo_panel: Image.Image,
    lineart: Image.Image,
    shell: Image.Image,
    layout: dict,
    progress: float,
    tab_text: str,
) -> Image.Image:
    base_w, base_h = layout['base_canvas']
    canvas = Image.new('RGBA', (base_w, base_h), tuple(layout['background']))
    shell_x, shell_y = layout['shell_position']
    x0, y0, x1, y1 = layout['window']
    win_w, win_h = x1 - x0, y1 - y0
    slot_edge = shell_x + layout['slot_edge_x']
    panel_x = round(slot_edge - win_w + progress * win_w)
    panel_y = shell_y + y0

    ground = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
    ground_draw = ImageDraw.Draw(ground)
    ground_draw.ellipse((35, 930, 1025, 1055), fill=(72, 50, 34, 36))
    canvas.alpha_composite(ground.filter(ImageFilter.GaussianBlur(30)))

    visible_x = max(slot_edge, panel_x)
    source_x = visible_x - panel_x
    visible_w = win_w - source_x
    if visible_w > 0:
        shadow = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
        shadow_draw = ImageDraw.Draw(shadow)
        shadow_draw.rectangle(
            (visible_x + 5, panel_y + 7, visible_x + visible_w + 8, panel_y + win_h + 9),
            fill=(45, 32, 24, round(48 + 26 * progress)),
        )
        canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(9)))
        visible_panel = photo_panel.crop((source_x, 0, win_w, win_h))
        canvas.alpha_composite(visible_panel, (visible_x, panel_y))

    tab = layout['tab']
    tab_left = panel_x + win_w - tab['overlap']
    tab_top = panel_y + win_h // 2 - tab['height'] // 2
    tab_layer = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
    tab_draw = ImageDraw.Draw(tab_layer)
    tab_draw.rounded_rectangle(
        (tab_left, tab_top, tab_left + tab['width'], tab_top + tab['height']),
        tab['radius'],
        fill=tuple(tab['fill']),
        outline=tuple(tab['outline']),
        width=3,
    )
    text = tab_text[:8]
    text_font = font(17 if len(text) <= 4 else 14)
    box = tab_draw.textbbox((0, 0), text, font=text_font)
    text_w, text_h = box[2] - box[0], box[3] - box[1]
    tab_draw.text(
        (tab_left + (tab['width'] - text_w) // 2, tab_top + (tab['height'] - text_h) // 2 - 1),
        text,
        font=text_font,
        fill='white',
    )
    canvas.alpha_composite(tab_layer)

    canvas.alpha_composite(shell, (shell_x, shell_y))

    if progress > 0.015:
        contact = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
        contact_draw = ImageDraw.Draw(contact)
        contact_draw.rectangle(
            (slot_edge - 6, panel_y + 3, slot_edge + 8, panel_y + win_h - 3),
            fill=(48, 31, 23, round(62 + 34 * progress)),
        )
        canvas.alpha_composite(contact.filter(ImageFilter.GaussianBlur(7)))

    moving = Image.new('RGBA', (win_w, win_h), (0, 0, 0, 0))
    moving.alpha_composite(lineart, (round(progress * win_w), 0))
    canvas.alpha_composite(moving, (shell_x + x0, shell_y + y0))

    frame_draw = ImageDraw.Draw(canvas)
    frame_draw.rounded_rectangle(
        (shell_x + x0, shell_y + y0, shell_x + x1, shell_y + y1),
        14,
        outline=(78, 67, 58, 255),
        width=5,
    )
    return canvas


def main() -> int:
    parser = argparse.ArgumentParser(description='Render a source-faithful pull-out magnet video.')
    parser.add_argument('--photo', type=Path, required=True)
    parser.add_argument('--source-lock', type=Path, required=True)
    parser.add_argument('--lineart', type=Path)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--tab-text', default='PULL')
    parser.add_argument('--fps', type=int, default=30)
    parser.add_argument('--duration', type=float, default=5.5)
    parser.add_argument('--width', type=int, default=1080)
    parser.add_argument('--height', type=int, default=1350)
    parser.add_argument('--portrait-mode', choices=('contain', 'cover'), default='contain')
    parser.add_argument('--shell', type=Path)
    parser.add_argument('--shell-report', type=Path)
    parser.add_argument('--layout', type=Path)
    args = parser.parse_args()

    skill_root = Path(__file__).resolve().parent.parent
    shell_path = args.shell or skill_root / 'assets' / 'shell-template.png'
    layout_path = args.layout or skill_root / 'assets' / 'layout.json'
    if not args.photo.is_file():
        raise SystemExit(f'Photo not found: {args.photo}')
    if not args.source_lock.is_file():
        raise SystemExit(f'Source lock not found: {args.source_lock}')
    source_lock = json.loads(args.source_lock.read_text(encoding='utf-8'))
    locked_path = Path(source_lock.get('locked_photo', ''))
    locked_hash = source_lock.get('locked_sha256')
    if source_lock.get('lossless_pixel_copy') is not True:
        raise SystemExit('Source lock does not certify a lossless pixel copy.')
    if not locked_path.is_file() or locked_path.resolve() != args.photo.resolve():
        raise SystemExit('Render photo is not the source-locked original copy.')
    if not locked_hash or sha256(args.photo) != locked_hash:
        raise SystemExit('Render photo hash does not match source-lock.json.')
    if not shell_path.is_file() or not layout_path.is_file():
        raise SystemExit('Required shell-template.png or layout.json is missing.')
    if shutil.which('ffmpeg') is None or shutil.which('ffprobe') is None:
        raise SystemExit('ffmpeg and ffprobe are required.')

    layout = json.loads(layout_path.read_text(encoding='utf-8'))
    tab_style_source = 'layout-default'
    if args.shell_report:
        if not args.shell_report.is_file():
            raise SystemExit(f'Shell report not found: {args.shell_report}')
        shell_report = json.loads(args.shell_report.read_text(encoding='utf-8'))
        tab_fill = shell_report.get('tab_fill')
        tab_outline = shell_report.get('tab_outline')
        if (
            isinstance(tab_fill, list) and len(tab_fill) == 4
            and isinstance(tab_outline, list) and len(tab_outline) == 4
        ):
            layout['tab']['fill'] = tab_fill
            layout['tab']['outline'] = tab_outline
            tab_style_source = 'creative-shell-report'
    args.output_dir.mkdir(parents=True, exist_ok=True)
    source = ImageOps.exif_transpose(Image.open(args.photo)).convert('RGB')
    shell = Image.open(shell_path).convert('RGBA')
    expected_shell_size = tuple(layout.get('shell_size', shell.size))
    if shell.size != expected_shell_size:
        raise SystemExit(
            f'Shell size {shell.size} does not match layout shell_size {expected_shell_size}.'
        )
    x0, y0, x1, y1 = layout['window']
    win_w, win_h = x1 - x0, y1 - y0
    use_portrait_contain = source.height > source.width and args.portrait_mode == 'contain'
    if use_portrait_contain:
        photo_panel = contain_fit(source, win_w, win_h, (250, 246, 238, 255))
        framing_mode = 'portrait-contain'
    else:
        photo_panel = cover_crop(source, win_w, win_h).convert('RGBA')
        framing_mode = 'cover-crop'
    photo_panel_path = args.output_dir / 'photo-panel.png'
    photo_panel.save(photo_panel_path)

    if args.lineart:
        if not args.lineart.is_file():
            raise SystemExit(f'Line art not found: {args.lineart}')
        lineart_source = ImageOps.exif_transpose(Image.open(args.lineart)).convert('RGBA')
        if use_portrait_contain:
            lineart = contain_fit(lineart_source, win_w, win_h, (247, 239, 222, 255))
        else:
            lineart = cover_crop(lineart_source, win_w, win_h)
        lineart_mode = 'provided'
    else:
        lineart = deterministic_lineart(photo_panel)
        lineart_mode = 'deterministic-fallback'
    lineart_path = args.output_dir / 'lineart-panel.png'
    lineart.save(lineart_path)

    total = max(30, round(args.fps * args.duration))
    key_indices = {
        'closed': 0,
        'mid': round(total * 0.275),
        'open': round(total * 0.5),
    }
    frames: dict[str, Path] = {}
    with tempfile.TemporaryDirectory(prefix='pull-magnet-') as temporary:
        frame_dir = Path(temporary)
        for index in range(total):
            progress = pull_progress(index, total, layout['timing'])
            frame = render_frame(photo_panel, lineart, shell, layout, progress, args.tab_text)
            if (args.width, args.height) != frame.size:
                frame = frame.resize((args.width, args.height), Image.Resampling.LANCZOS)
            frame_path = frame_dir / f'frame-{index:04d}.jpg'
            frame.convert('RGB').save(frame_path, quality=94, subsampling=0)
            for name, wanted in key_indices.items():
                if index == wanted:
                    destination = args.output_dir / f'{name}.png'
                    frame.save(destination)
                    frames[name] = destination

        output_video = args.output_dir / 'pull-magnet.mp4'
        subprocess.run(
            [
                'ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(args.fps),
                '-i', str(frame_dir / 'frame-%04d.jpg'), '-c:v', 'libx264',
                '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(output_video),
            ],
            check=True,
        )

    preview = Image.new('RGB', (args.width * 3, args.height), (255, 255, 255))
    for index, name in enumerate(('closed', 'mid', 'open')):
        preview.paste(Image.open(frames[name]).convert('RGB'), (index * args.width, 0))
    preview.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
    preview_path = args.output_dir / 'preview-grid.jpg'
    preview.save(preview_path, quality=92)

    probe = subprocess.run(
        [
            'ffprobe', '-v', 'error', '-show_entries',
            'stream=codec_name,width,height,pix_fmt,r_frame_rate:format=duration,size',
            '-of', 'json', str(output_video),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    base_w, base_h = layout['base_canvas']
    shell_x, shell_y = layout['shell_position']
    slot_abs_x = shell_x + layout['slot_edge_x']
    panel_top = shell_y + y0
    panel_bottom = panel_top + win_h
    open_panel_right = slot_abs_x + win_w
    tab = layout['tab']
    tab_top = panel_top + (win_h - tab['height']) // 2
    tab_bottom = tab_top + tab['height']
    open_tab_right = open_panel_right - tab['overlap'] + tab['width']

    report = {
        'source_photo': str(args.photo.resolve()),
        'source_sha256': sha256(args.photo),
        'source_lock': str(args.source_lock.resolve()),
        'source_lock_verified': True,
        'color_panel_source_locked': True,
        'original_upload_path': source_lock.get('original_path'),
        'original_upload_sha256': source_lock.get('original_sha256'),
        'source_orientation': 'portrait' if source.height > source.width else 'landscape',
        'framing_mode': framing_mode,
        'photo_panel': str(photo_panel_path.resolve()),
        'photo_panel_sha256': sha256(photo_panel_path),
        'lineart_mode': lineart_mode,
        'tab_style_source': tab_style_source,
        'geometry': {
            'direction': 'right',
            'viewport_height': win_h,
            'panel_height': photo_panel.height,
            'slot_opening_height': win_h,
            'tab_overlap_px': layout['tab']['overlap'],
            'shared_panel_tab_transform': True,
            'outer_shell_fixed': True,
            'open_window_blank': True,
            'extra_backing_sheet': False,
            'shell_asset_size': list(shell.size),
            'expected_shell_size': list(expected_shell_size),
            'window_top_y': panel_top,
            'window_bottom_y': panel_bottom,
            'tab_top_y': tab_top,
            'tab_bottom_y': tab_bottom,
            'open_panel_right_x': open_panel_right,
            'open_tab_right_x': open_tab_right,
            'canvas_width': base_w,
            'canvas_height': base_h,
            'panel_within_canvas': (
                panel_top >= 0 and panel_bottom <= base_h and open_panel_right <= base_w
            ),
            'tab_within_panel_height': tab_top >= panel_top and tab_bottom <= panel_bottom,
            'tab_within_canvas': open_tab_right <= base_w and tab_top >= 0 and tab_bottom <= base_h,
        },
        'video_probe': json.loads(probe.stdout),
        'outputs': {
            'closed': str(frames['closed'].resolve()),
            'mid': str(frames['mid'].resolve()),
            'open': str(frames['open'].resolve()),
            'preview': str(preview_path.resolve()),
            'video': str(output_video.resolve()),
        },
    }
    report_path = args.output_dir / 'render-report.json'
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'status': 'rendered', 'report': str(report_path), **report['outputs']}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
