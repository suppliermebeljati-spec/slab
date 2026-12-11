# -*- coding: utf-8 -*-
"""
PREPARE HD IMAGES v3.2 (TURBO PARALLEL) — SUAR SLAB SULTAN FURNITURE
- Skip otomatis jika file sudah .webp dan beresolusi 1200x800 px (hemat waktu 99% saat restart).
- Menggunakan multi-threading (semua core CPU) untuk konversi gambar baru.
- Mengkarantina file rusak/0-byte ke folder `images/_corrupt/`.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import os
from pathlib import Path
import shutil
from PIL import Image, ImageEnhance

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def process_single_image(p: Path, corrupt_dir: Path, target_w: int, target_h: int, quality: int) -> str:
    if p.stat().st_size == 0:
        corrupt_dir.mkdir(exist_ok=True)
        shutil.move(str(p), str(corrupt_dir / p.name))
        return "corrupt"

    try:
        with Image.open(p) as im:
            w, h = im.size
            # Skip instan jika sudah WebP 1200x800
            if p.suffix.lower() == ".webp" and w == target_w and h == target_h:
                return "skipped"

            im = im.convert("RGB")
            target_ratio = target_w / target_h
            cur_ratio = w / h

            if cur_ratio > target_ratio:
                new_w = int(h * target_ratio)
                left = (w - new_w) // 2
                im = im.crop((left, 0, left + new_w, h))
            elif cur_ratio < target_ratio:
                new_h = int(w / target_ratio)
                top = (h - new_h) // 2
                im = im.crop((0, top, w, top + new_h))

            im = im.resize((target_w, target_h), Image.Resampling.BILINEAR)
            im = ImageEnhance.Sharpness(im).enhance(1.05)

            out_webp = p.with_suffix(".webp")
            im.save(out_webp, format="WEBP", quality=quality, method=4)
            if out_webp != p and p.exists():
                p.unlink()
            return "converted"
    except Exception:
        corrupt_dir.mkdir(exist_ok=True)
        if p.exists():
            shutil.move(str(p), str(corrupt_dir / p.name))
        return "corrupt"


def process_images(images_dir: Path, target_w: int = 1200, target_h: int = 800, quality: int = 85) -> None:
    if not images_dir.exists():
        print(f"[ERROR] Folder tidak ditemukan: {images_dir}")
        return

    corrupt_dir = images_dir / "_corrupt"
    files = [p for p in images_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS]
    if not files:
        print("[OK] Tidak ada gambar baru di folder images/.")
        return

    workers = min(8, (os.cpu_count() or 4))
    stats = {"converted": 0, "skipped": 0, "corrupt": 0}

    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(process_single_image, p, corrupt_dir, target_w, target_h, quality) for p in files]
        for fut in as_completed(futures):
            res = fut.result()
            stats[res] = stats.get(res, 0) + 1

    print(
        f"[TURBO HD] Baru dikonversi: {stats['converted']} | Sudah HD (skip): {stats['skipped']} | Rusak: {stats['corrupt']}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Turbo Parallel Image Optimizer 1200x800 WebP")
    parser.add_argument("--images-dir", default="images")
    parser.add_argument("--width", type=int, default=1200)
    parser.add_argument("--height", type=int, default=800)
    parser.add_argument("--quality", type=int, default=85)
    args = parser.parse_args()
    process_images(Path(args.images_dir), target_w=args.width, target_h=args.height, quality=args.quality)