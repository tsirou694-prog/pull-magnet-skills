#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageOps


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def pixel_sha256(image: Image.Image) -> str:
    digest = hashlib.sha256()
    digest.update(f'{image.width}x{image.height}:RGB'.encode('ascii'))
    digest.update(image.convert('RGB').tobytes())
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Create a lossless, source-locked photo copy before any generative edits.'
    )
    parser.add_argument('--photo', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()

    if not args.photo.is_file():
        raise SystemExit(f'Source photo not found: {args.photo}')
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with Image.open(args.photo) as opened:
        original_size = list(opened.size)
        normalized = ImageOps.exif_transpose(opened).convert('RGB')

    locked_photo = args.output_dir / 'source-original.png'
    normalized.save(locked_photo, format='PNG', compress_level=4)
    reloaded = Image.open(locked_photo).convert('RGB')
    if pixel_sha256(normalized) != pixel_sha256(reloaded):
        raise SystemExit('Lossless source-photo lock verification failed.')

    report = {
        'valid': True,
        'original_path': str(args.photo.resolve()),
        'original_sha256': sha256(args.photo),
        'original_size': original_size,
        'locked_photo': str(locked_photo.resolve()),
        'locked_sha256': sha256(locked_photo),
        'locked_pixel_sha256': pixel_sha256(reloaded),
        'locked_size': list(reloaded.size),
        'lossless_pixel_copy': True,
        'created_before_generation': True,
    }
    lock_path = args.output_dir / 'source-lock.json'
    lock_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
