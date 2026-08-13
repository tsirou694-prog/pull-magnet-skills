#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image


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
            'portrait_preserved': report.get('source_orientation') != 'portrait' or report.get('framing_mode') == 'portrait-contain',
            'video_playable': bool(streams) and video.is_file() and video.stat().st_size > 0,
        },
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['valid'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
