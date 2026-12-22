#!/usr/bin/env python3
"""Deterministic stdlib PNG renderer for Lab 03 LAY-7 degraded invoice images.

Starts from the clean 8-bit grayscale PNG produced by ``src/render_fixtures.py``
for each WP-1 corpus invoice and deterministically produces three degraded
variants (``rotated``, ``low_contrast``, ``light_noise``) per invoice (96 PNGs).
Uses only the Python standard library.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import struct
import sys
import tempfile
import zlib

SRC_DIR = Path(__file__).resolve().parent
DEFAULT_LAB_ROOT = SRC_DIR.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import render_fixtures

SCHEMA_VERSION = "1"
PACKET = "L03-LAY7-IMAGES"
RENDER_TOOL = "src/render_lay7_images.py (stdlib PNG)"
DEFAULT_SEED = 20261222
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

VARIANT_NAMES = ("light_noise", "low_contrast", "rotated")

ROTATION_MIN_ABS = 1.5
ROTATION_MAX_ABS = 3.0
LOW_CONTRAST_FG = 110
LOW_CONTRAST_BG = 215
LOW_CONTRAST_SPAN = LOW_CONTRAST_BG - LOW_CONTRAST_FG  # 105
NOISE_MIN = -28
NOISE_MAX = 28
SPECKLE_PROB = 0.008

VARIANT_SPECS = {
    "rotated": {
        "angle_deg_ranges": [[-3.0, -1.5], [1.5, 3.0]],
        "interpolation": "bilinear",
        "canvas": "expanded_white_255",
    },
    "low_contrast": {
        "foreground_byte": LOW_CONTRAST_FG,
        "background_byte": LOW_CONTRAST_BG,
        "span": LOW_CONTRAST_SPAN,
    },
    "light_noise": {
        "noise_min": NOISE_MIN,
        "noise_max": NOISE_MAX,
        "speckle_prob": SPECKLE_PROB,
        "speckle_values": [0, 255],
    },
}


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _make_rng(seed: int, invoice_id: str, variant: str) -> random.Random:
    digest = hashlib.sha256(f"{seed}:{invoice_id}:{variant}".encode("utf-8")).digest()
    return random.Random(int.from_bytes(digest, "big"))


def decode_png_gray(png_bytes: bytes) -> tuple[int, int, bytearray]:
    """Decode an 8-bit grayscale filter-0 PNG into (width, height, pixels)."""
    if not png_bytes.startswith(PNG_MAGIC):
        raise ValueError("invalid PNG signature")

    pos = len(PNG_MAGIC)
    width = 0
    height = 0
    saw_ihdr = False
    saw_iend = False
    idat_parts: list[bytes] = []

    while pos < len(png_bytes):
        if pos + 8 > len(png_bytes):
            raise ValueError("truncated PNG chunk header")
        length = struct.unpack(">I", png_bytes[pos:pos + 4])[0]
        chunk_type = png_bytes[pos + 4:pos + 8]
        data_start = pos + 8
        data_end = data_start + length
        crc_end = data_end + 4
        if crc_end > len(png_bytes):
            raise ValueError(f"truncated PNG chunk {chunk_type!r}")
        chunk_data = png_bytes[data_start:data_end]
        expected_crc = struct.unpack(">I", png_bytes[data_end:crc_end])[0]
        actual_crc = zlib.crc32(chunk_type + chunk_data) & 0xFFFFFFFF
        if actual_crc != expected_crc:
            raise ValueError(f"CRC mismatch in PNG chunk {chunk_type!r}")
        pos = crc_end

        if chunk_type == b"IHDR":
            if length != 13:
                raise ValueError(f"unexpected IHDR length: {length}")
            w, h, bit_depth, color_type, comp, filt, interlace = struct.unpack(
                ">IIBBBBB", chunk_data
            )
            if bit_depth != 8 or color_type != 0 or comp != 0 or filt != 0 or interlace != 0:
                raise ValueError(
                    f"unsupported PNG format: bit_depth={bit_depth} color_type={color_type} "
                    f"comp={comp} filt={filt} interlace={interlace}"
                )
            width = w
            height = h
            saw_ihdr = True
        elif chunk_type == b"IDAT":
            idat_parts.append(chunk_data)
        elif chunk_type == b"IEND":
            saw_iend = True
            break

    if not saw_ihdr or not saw_iend or not idat_parts:
        raise ValueError("incomplete PNG stream")

    raw = zlib.decompress(b"".join(idat_parts))
    stride = width + 1
    expected_len = height * stride
    if len(raw) != expected_len:
        raise ValueError(f"unexpected decompressed size {len(raw)} != {expected_len}")

    pixels = bytearray(width * height)
    for y in range(height):
        row_start = y * stride
        if raw[row_start] != 0:
            raise ValueError(f"unsupported PNG row filter byte {raw[row_start]} at row {y}")
        dst_start = y * width
        pixels[dst_start:dst_start + width] = raw[row_start + 1:row_start + stride]

    return width, height, pixels


def _pick_rotation_angle(seed: int, invoice_id: str) -> float:
    rng = _make_rng(seed, invoice_id, "rotated")
    sign = -1.0 if rng.random() < 0.5 else 1.0
    mag = rng.uniform(ROTATION_MIN_ABS, ROTATION_MAX_ABS)
    angle = round(sign * mag, 2)
    if abs(angle) < ROTATION_MIN_ABS:
        angle = round(sign * ROTATION_MIN_ABS, 2)
    elif abs(angle) > ROTATION_MAX_ABS:
        angle = round(sign * ROTATION_MAX_ABS, 2)
    return angle


def apply_rotated(
    width: int,
    height: int,
    pixels: bytearray,
    angle_deg: float,
) -> tuple[int, int, bytearray]:
    """Rotate 8-bit grayscale image around its center on an expanded white canvas."""
    theta = math.radians(angle_deg)
    cos_t = math.cos(theta)
    sin_t = math.sin(theta)
    abs_c = abs(cos_t)
    abs_s = abs(sin_t)

    new_w = math.ceil(width * abs_c + height * abs_s)
    new_h = math.ceil(width * abs_s + height * abs_c)
    out = bytearray([255]) * (new_w * new_h)

    src_cx = (width - 1) / 2.0
    src_cy = (height - 1) / 2.0
    dst_cx = (new_w - 1) / 2.0
    dst_cy = (new_h - 1) / 2.0

    max_sx = width - 1
    max_sy = height - 1
    floor = math.floor

    for dy in range(new_h):
        ry = dy - dst_cy
        s_ry_c = sin_t * ry + src_cx
        c_ry_c = cos_t * ry + src_cy
        row_off = dy * new_w
        for dx in range(new_w):
            rx = dx - dst_cx
            sx = cos_t * rx + s_ry_c
            sy = -sin_t * rx + c_ry_c
            if 0.0 <= sx <= max_sx and 0.0 <= sy <= max_sy:
                x0 = floor(sx)
                y0 = floor(sy)
                x1 = x0 + 1 if x0 < max_sx else x0
                y1 = y0 + 1 if y0 < max_sy else y0
                fx = sx - x0
                fy = sy - y0
                ifx = 1.0 - fx
                off0 = y0 * width
                off1 = y1 * width
                top = pixels[off0 + x0] * ifx + pixels[off0 + x1] * fx
                bot = pixels[off1 + x0] * ifx + pixels[off1 + x1] * fx
                val = int(round(top * (1.0 - fy) + bot * fy))
                if val < 0:
                    val = 0
                elif val > 255:
                    val = 255
                out[row_off + dx] = val

    return new_w, new_h, out


def apply_low_contrast(width: int, height: int, pixels: bytearray) -> tuple[int, int, bytearray]:
    """Remap grayscale [0, 255] linearly into [110, 215]."""
    lut = bytes(
        max(0, min(255, int(round(LOW_CONTRAST_FG + (i / 255.0) * LOW_CONTRAST_SPAN))))
        for i in range(256)
    )
    out = bytearray(pixels.translate(lut))
    return width, height, out


def apply_light_noise(
    width: int,
    height: int,
    pixels: bytearray,
    rng: random.Random,
) -> tuple[int, int, bytearray]:
    """Add uniform [-28, +28] noise and sparse 0.008 salt-and-pepper speckles."""
    out = bytearray(len(pixels))
    rand = rng.random
    randint = rng.randint
    half_prob = SPECKLE_PROB / 2.0
    for i, p in enumerate(pixels):
        r = rand()
        if r < SPECKLE_PROB:
            out[i] = 0 if r < half_prob else 255
        else:
            v = p + randint(NOISE_MIN, NOISE_MAX)
            if v < 0:
                out[i] = 0
            elif v > 255:
                out[i] = 255
            else:
                out[i] = v
    return width, height, out


def render_variant_png(
    clean_w: int,
    clean_h: int,
    clean_pixels: bytearray,
    invoice_id: str,
    variant: str,
    seed: int = DEFAULT_SEED,
) -> tuple[bytes, int, int, dict]:
    """Render one LAY-7 variant from decoded clean pixels."""
    if variant == "rotated":
        angle_deg = _pick_rotation_angle(seed, invoice_id)
        w, h, pix = apply_rotated(clean_w, clean_h, clean_pixels, angle_deg)
        params = {"angle_deg": angle_deg}
    elif variant == "low_contrast":
        w, h, pix = apply_low_contrast(clean_w, clean_h, clean_pixels)
        params = {
            "foreground_byte": LOW_CONTRAST_FG,
            "background_byte": LOW_CONTRAST_BG,
            "span": LOW_CONTRAST_SPAN,
        }
    elif variant == "light_noise":
        rng = _make_rng(seed, invoice_id, variant)
        w, h, pix = apply_light_noise(clean_w, clean_h, clean_pixels, rng)
        params = {
            "noise_min": NOISE_MIN,
            "noise_max": NOISE_MAX,
            "speckle_prob": SPECKLE_PROB,
        }
    else:
        raise ValueError(f"unknown LAY-7 variant: {variant!r}")

    png_bytes = render_fixtures.encode_png_gray(w, h, pix)
    return png_bytes, w, h, params


def _list_invoice_files(lab_root: Path) -> list[Path]:
    corpus_dir = lab_root / "corpus" / "invoices"
    return sorted(p for p in corpus_dir.iterdir() if p.is_file() and p.suffix == ".txt")


def render_all(
    lab_root: Path,
    out_images_dir: Path,
    seed: int = DEFAULT_SEED,
) -> tuple[dict, dict[str, str]]:
    """Render all 96 LAY-7 PNGs to ``out_images_dir``. Returns (manifest, sha_map)."""
    files = _list_invoice_files(lab_root)
    out_images_dir.mkdir(parents=True, exist_ok=True)
    entries: list[dict] = []
    sha_map: dict[str, str] = {}

    for path in files:
        inv_id = path.stem
        raw_text = path.read_bytes()
        text = raw_text.decode("utf-8")
        text_sha = _sha256_bytes(raw_text)
        clean_png, _, _ = render_fixtures.render_text_to_png(text)
        clean_w, clean_h, clean_pixels = decode_png_gray(clean_png)

        for variant in sorted(VARIANT_NAMES):
            image_id = f"{inv_id}__{variant}"
            file_name = f"{image_id}.png"
            png_bytes, w, h, params = render_variant_png(
                clean_w, clean_h, clean_pixels, inv_id, variant, seed=seed
            )
            (out_images_dir / file_name).write_bytes(png_bytes)
            img_sha = _sha256_bytes(png_bytes)
            sha_map[image_id] = img_sha
            entries.append(
                {
                    "image_id": image_id,
                    "invoice_id": inv_id,
                    "variant": variant,
                    "file_name": file_name,
                    "image_file": f"fixtures/images/lay7/{file_name}",
                    "text_file": f"corpus/invoices/{path.name}",
                    "text_sha256": text_sha,
                    "image_sha256": img_sha,
                    "width": w,
                    "height": h,
                    "params": params,
                }
            )

    entries.sort(key=lambda e: (e["invoice_id"], e["variant"]))
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "packet": PACKET,
        "render_tool": RENDER_TOOL,
        "seed": seed,
        "variants": dict(VARIANT_SPECS),
        "images": entries,
    }
    return manifest, sha_map


_TOP_LEVEL_KEYS = ("schema_version", "packet", "render_tool", "seed", "variants")
_ENTRY_KEYS = (
    "image_id",
    "invoice_id",
    "variant",
    "file_name",
    "image_file",
    "text_file",
    "text_sha256",
    "image_sha256",
    "width",
    "height",
    "params",
)


def _exact_equal(a, b) -> bool:
    if type(a) is bool or type(b) is bool:
        return type(a) is type(b) and a == b
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(_exact_equal(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_exact_equal(x, y) for x, y in zip(a, b))
    return type(a) is type(b) and a == b


def _compare_manifest_schema(
    manifest: dict, fresh: dict
) -> tuple[list[str], list[str], list[str], int, list[str]]:
    """Compare manifest top-level and entry fields against a fresh render."""
    top_mismatches = [
        k for k in _TOP_LEVEL_KEYS
        if k not in manifest or not _exact_equal(manifest[k], fresh[k])
    ]
    expected_by_id: dict[str, dict] = {}
    duplicate_ids: list[str] = []
    seen_files: set[str] = set()
    duplicate_files: list[str] = []
    for entry in manifest["images"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("image_id"), str):
            return top_mismatches, ["<invalid>"], [], 0, ["<invalid>"]
        img_id = entry["image_id"]
        if img_id in expected_by_id:
            duplicate_ids.append(img_id)
        expected_by_id[img_id] = entry
        fname = entry.get("file_name")
        if isinstance(fname, str):
            if fname in seen_files:
                duplicate_files.append(fname)
            seen_files.add(fname)

    fresh_by_id = {e["image_id"]: e for e in fresh["images"]}
    all_ids = sorted(set(expected_by_id) | set(fresh_by_id))
    match_count = 0
    mismatches: list[str] = []
    for img_id in all_ids:
        exp = expected_by_id.get(img_id)
        got = fresh_by_id.get(img_id)
        if (
            exp is not None
            and got is not None
            and img_id not in duplicate_ids
            and exp.get("file_name") not in duplicate_files
            and all(k in exp and _exact_equal(exp[k], got[k]) for k in _ENTRY_KEYS)
        ):
            match_count += 1
        else:
            mismatches.append(img_id)
    return top_mismatches, duplicate_ids, duplicate_files, match_count, mismatches


def check_lay7_fixtures(lab_root: Path, seed: int = DEFAULT_SEED) -> int:
    """Render all 96 images twice to temp dirs and compare against lay7-manifest.json."""
    manifest_path = lab_root / "fixtures" / "lay7-manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"error: cannot read manifest {manifest_path}: {exc}")
        return 1
    if not isinstance(manifest, dict) or not isinstance(manifest.get("images"), list):
        print(f"error: invalid manifest structure in {manifest_path}")
        return 1

    try:
        with tempfile.TemporaryDirectory() as tmp1, tempfile.TemporaryDirectory() as tmp2:
            fresh1, sha1 = render_all(lab_root, Path(tmp1), seed=seed)
            _, sha2 = render_all(lab_root, Path(tmp2), seed=seed)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"error: cannot render LAY-7 images under {lab_root}: {exc}")
        return 1

    two_identical = sha1 == sha2
    top_mismatches, duplicate_ids, duplicate_files, match_count, mismatches = (
        _compare_manifest_schema(manifest, fresh1)
    )
    seed_match = "seed" not in top_mismatches

    mm_text = ", ".join(mismatches) if mismatches else "none"
    print(f"lay7 fixtures: images={len(fresh1['images'])} match={match_count} mismatch_ids: {mm_text}")
    print(f"lay7 fixtures: seed_match={'yes' if seed_match else 'no'} two_renders_identical={'yes' if two_identical else 'no'}")
    if top_mismatches:
        print(f"lay7 fixtures: top_level_mismatch: {', '.join(top_mismatches)}")
    if duplicate_files:
        print(f"lay7 fixtures: duplicate_file_names: {', '.join(duplicate_files)}")
    ok = (
        not top_mismatches
        and not duplicate_ids
        and not duplicate_files
        and not mismatches
        and two_identical
        and len(manifest["images"]) == len(fresh1["images"]) == 96
    )
    return 0 if ok else 1


def check_disk_lay7_fixtures(lab_root: Path, seed: int = DEFAULT_SEED) -> int:
    """Verify all 96 on-disk LAY-7 PNGs against lay7-manifest.json without writing."""
    images_dir = lab_root / "fixtures" / "images" / "lay7"
    if images_dir.is_symlink():
        print(f"error: refusing symlinked lay7 directory {images_dir}")
        return 1

    manifest_path = lab_root / "fixtures" / "lay7-manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"error: cannot read manifest {manifest_path}: {exc}")
        return 1
    if not isinstance(manifest, dict) or not isinstance(manifest.get("images"), list):
        print(f"error: invalid manifest structure in {manifest_path}")
        return 1

    seen_ids: set[str] = set()
    match_count = 0
    mismatches: list[str] = []

    for entry in manifest["images"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("image_id"), str):
            print("error: manifest contains invalid image entry")
            return 1
        img_id = entry["image_id"]
        if img_id in seen_ids:
            mismatches.append(img_id)
            continue
        seen_ids.add(img_id)

        file_name = entry.get("file_name")
        exp_sha = entry.get("image_sha256")
        if not isinstance(file_name, str) or not file_name or not isinstance(exp_sha, str) or not exp_sha:
            mismatches.append(img_id)
            continue

        img_path = images_dir / file_name
        try:
            if img_path.is_symlink() or not img_path.is_file():
                mismatches.append(img_id)
                continue
            raw = img_path.read_bytes()
        except OSError:
            mismatches.append(img_id)
            continue

        if raw.startswith(PNG_MAGIC) and _sha256_bytes(raw) == exp_sha:
            match_count += 1
        else:
            mismatches.append(img_id)

    total = len(manifest["images"])
    mm_text = ", ".join(mismatches) if mismatches else "none"
    print(f"lay7 disk: images={total} match={match_count} mismatch_ids: {mm_text}")
    if mismatches or len(seen_ids) != 96:
        return 1

    try:
        with tempfile.TemporaryDirectory() as tmp:
            fresh, _ = render_all(lab_root, Path(tmp), seed=seed)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"error: cannot render LAY-7 images under {lab_root}: {exc}")
        return 1

    top_mismatches, duplicate_ids, duplicate_files, _, schema_mismatches = (
        _compare_manifest_schema(manifest, fresh)
    )
    if top_mismatches:
        print(f"lay7 disk: top_level_mismatch: {', '.join(top_mismatches)}")
    if duplicate_files:
        print(f"lay7 disk: duplicate_file_names: {', '.join(duplicate_files)}")
    if schema_mismatches:
        print(f"lay7 disk: schema_mismatch_ids: {', '.join(schema_mismatches)}")
    ok = (
        not top_mismatches
        and not duplicate_ids
        and not duplicate_files
        and not schema_mismatches
        and not mismatches
        and len(seen_ids) == 96
    )
    return 0 if ok else 1


def write_lay7_fixtures(lab_root: Path, seed: int = DEFAULT_SEED) -> int:
    images_dir = lab_root / "fixtures" / "images" / "lay7"
    if images_dir.is_symlink():
        print(f"error: refusing symlinked lay7 directory {images_dir}", file=sys.stderr)
        return 1
    manifest_path = lab_root / "fixtures" / "lay7-manifest.json"
    try:
        manifest, _ = render_all(lab_root, images_dir, seed=seed)
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"error: failed to render LAY-7 fixtures: {exc}", file=sys.stderr)
        return 1
    print(f"lay7 fixtures: rendered={len(manifest['images'])} seed={seed} manifest={manifest_path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--lab-root",
        type=Path,
        default=DEFAULT_LAB_ROOT,
        help="Path to the lab-03-invoice-processing directory.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
        help=f"Deterministic integer seed (default: {DEFAULT_SEED}).",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Render all 96 images twice to temp dirs and compare against fixtures/lay7-manifest.json.",
    )
    parser.add_argument(
        "--check-disk",
        action="store_true",
        help="Verify on-disk fixtures/images/lay7/*.png against fixtures/lay7-manifest.json without writing.",
    )
    args = parser.parse_args(argv)
    if args.check and args.check_disk:
        c1 = check_lay7_fixtures(args.lab_root, seed=args.seed)
        c2 = check_disk_lay7_fixtures(args.lab_root, seed=args.seed)
        return 0 if (c1 == 0 and c2 == 0) else 1
    if args.check:
        return check_lay7_fixtures(args.lab_root, seed=args.seed)
    if args.check_disk:
        return check_disk_lay7_fixtures(args.lab_root, seed=args.seed)
    return write_lay7_fixtures(args.lab_root, seed=args.seed)


if __name__ == "__main__":
    raise SystemExit(main())
