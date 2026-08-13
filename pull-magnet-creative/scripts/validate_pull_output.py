#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description='Validate deterministic pull-magnet outputs.')
    parser.add_argument('output_dir', type=Path)
    args = parser.parse_args()
    report_path = args.output_dir / 'render-report.json'
    if not report_path.is_file():
        print(json.dumps({'valid': False, 'errors': ['render-report.json is missing']}))
        return 1
    report = json.loads(report_path.read_text(encoding='utf-8'))
    errors: list[str] = []
    creative_report_path = args.output_dir / 'creative-shell-report.json'
    creative_shell_path = args.output_dir / 'creative-shell.png'
    shell_brief_path = args.output_dir / 'shell-brief.json'
    source_lock_path = args.output_dir / 'source-lock.json'
    source_original_path = args.output_dir / 'source-original.png'
    creative_report = None
    brief_valid = False
    if not shell_brief_path.is_file():
        errors.append('shell-brief.json is missing.')
    else:
        brief = json.loads(shell_brief_path.read_text(encoding='utf-8'))
        required_brief_keys = {
            'photo_identity', 'subject', 'setting', 'emotional_tone',
            'design_language', 'palette', 'primary_motif', 'secondary_details',
            'visual_weight', 'literal_elements_to_avoid', 'forbidden_carryover',
            'text_policy',
        }
        brief_valid = required_brief_keys.issubset(brief)
        if not brief_valid:
            errors.append('shell-brief.json is incomplete.')
        elif not isinstance(brief.get('palette'), list) or len(brief['palette']) < 3:
            brief_valid = False
            errors.append('shell-brief.json needs at least three palette colors.')
        elif not isinstance(brief.get('secondary_details'), list) or len(brief['secondary_details']) > 2:
            brief_valid = False
            errors.append('shell-brief.json may contain at most two secondary details.')
    if not creative_report_path.is_file():
        errors.append('creative-shell-report.json is missing.')
    else:
        creative_report = json.loads(creative_report_path.read_text(encoding='utf-8'))
        if creative_report.get('valid') is not True:
            errors.append('Creative shell normalization did not pass.')
        if creative_report.get('alpha_geometry_matches_base') is not True:
            errors.append('Creative shell changed the locked chassis geometry.')
        for key in (
            'transparency_rebuilt_deterministically', 'mechanical_core_locked',
            'window_backing_locked', 'right_exit_locked',
        ):
            if creative_report.get(key) is not True:
                errors.append(f'Creative shell invariant failed: {key}')
        if creative_report.get('output_size') != [560, 670]:
            errors.append('Creative shell is not 560×670 pixels.')
        if creative_report.get('mean_skin_difference', 0) < 24:
            errors.append('Creative shell differs too little from the neutral shell.')
    if not creative_shell_path.is_file():
        errors.append('creative-shell.png is missing.')
    if not source_lock_path.is_file() or not source_original_path.is_file():
        errors.append('The lossless source-photo lock is missing.')
    else:
        source_lock = json.loads(source_lock_path.read_text(encoding='utf-8'))
        if source_lock.get('lossless_pixel_copy') is not True:
            errors.append('The source-photo lock is not lossless.')
        if Path(source_lock.get('locked_photo', '')).resolve() != source_original_path.resolve():
            errors.append('source-lock.json does not point to source-original.png.')
        if source_lock.get('locked_sha256') != sha256(source_original_path):
            errors.append('source-original.png no longer matches its locked hash.')
    geometry = report.get('geometry', {})
    if geometry.get('panel_height') != geometry.get('viewport_height'):
        errors.append('The moving photo panel exceeds or undershoots the viewport height.')
    if geometry.get('tab_overlap_px', 0) < 2:
        errors.append('The pull tab is not visibly joined to the photo panel.')
    for key in ('shared_panel_tab_transform', 'outer_shell_fixed', 'open_window_blank'):
        if geometry.get(key) is not True:
            errors.append(f'Geometry invariant failed: {key}')
    if geometry.get('extra_backing_sheet') is not False:
        errors.append('An unsupported backing sheet was recorded.')
    if geometry.get('shell_asset_size') != geometry.get('expected_shell_size'):
        errors.append('The shell asset size does not match the locked layout size.')
    if geometry.get('panel_within_canvas') is not True:
        errors.append('The pulled photo panel exceeds the output canvas.')
    if geometry.get('tab_within_panel_height') is not True:
        errors.append('The pull tab exceeds the photo panel vertically.')
    if geometry.get('tab_within_canvas') is not True:
        errors.append('The pull tab exceeds the output canvas.')
    if report.get('tab_style_source') != 'creative-shell-report':
        errors.append('The pull tab did not inherit the creative shell palette.')
    if report.get('source_lock_verified') is not True:
        errors.append('The renderer did not verify the source-photo lock.')
    if report.get('color_panel_source_locked') is not True:
        errors.append('The color pull panel was not sourced from the locked original.')

    outputs = report.get('outputs', {})
    dimensions = None
    for key in ('closed', 'mid', 'open'):
        path = Path(outputs.get(key, ''))
        if not path.is_file():
            errors.append(f'Missing state image: {key}')
            continue
        size = Image.open(path).size
        if dimensions is None:
            dimensions = size
        elif size != dimensions:
            errors.append(f'State image dimensions differ: {key}')
    video = Path(outputs.get('video', ''))
    if not video.is_file() or video.stat().st_size == 0:
        errors.append('MP4 output is missing or empty.')

    streams = report.get('video_probe', {}).get('streams', [])
    if not streams:
        errors.append('ffprobe returned no video stream.')
    else:
        stream = streams[0]
        if stream.get('codec_name') != 'h264':
            errors.append('Video codec is not H.264.')
        if stream.get('pix_fmt') != 'yuv420p':
            errors.append('Video pixel format is not yuv420p.')

    result = {
        'valid': not errors,
        'errors': errors,
        'checks': {
            'panel_within_frame': geometry.get('panel_height') == geometry.get('viewport_height'),
            'tab_connected': geometry.get('tab_overlap_px', 0) >= 2,
            'tab_moves_with_panel': geometry.get('shared_panel_tab_transform') is True,
            'outer_shell_fixed': geometry.get('outer_shell_fixed') is True,
            'open_window_blank': geometry.get('open_window_blank') is True,
            'no_extra_backing_sheet': geometry.get('extra_backing_sheet') is False,
            'shell_size_locked': geometry.get('shell_asset_size') == geometry.get('expected_shell_size'),
            'panel_within_canvas': geometry.get('panel_within_canvas') is True,
            'tab_within_panel_height': geometry.get('tab_within_panel_height') is True,
            'tab_within_canvas': geometry.get('tab_within_canvas') is True,
            'creative_shell_present': creative_shell_path.is_file(),
            'creative_shell_brief_complete': brief_valid,
            'creative_shell_geometry_locked': bool(creative_report) and creative_report.get('alpha_geometry_matches_base') is True,
            'creative_shell_alpha_rebuilt': bool(creative_report) and creative_report.get('transparency_rebuilt_deterministically') is True,
            'creative_shell_window_locked': bool(creative_report) and creative_report.get('window_backing_locked') is True,
            'creative_shell_exit_locked': bool(creative_report) and creative_report.get('right_exit_locked') is True,
            'creative_shell_materially_distinct': bool(creative_report) and creative_report.get('mean_skin_difference', 0) >= 24,
            'creative_tab_palette_matched': report.get('tab_style_source') == 'creative-shell-report',
            'source_photo_lossless_locked': source_lock_path.is_file() and source_original_path.is_file() and report.get('source_lock_verified') is True,
            'color_panel_uses_locked_source': report.get('color_panel_source_locked') is True,
            'portrait_preserved': report.get('source_orientation') != 'portrait' or report.get('framing_mode') == 'portrait-contain',
            'video_playable': bool(streams) and video.is_file() and video.stat().st_size > 0,
        },
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['valid'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
