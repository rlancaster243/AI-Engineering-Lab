#!/usr/bin/env python3
"""Deterministic stdlib PNG renderer for Lab 03 WP-4 invoice fixtures.

Renders plain-text invoices to 8-bit grayscale PNG images using a built-in 5x7
bitmap font and only the Python standard library (hashlib, struct, zlib).
"""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import zlib

DEFAULT_LAB_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_VERSION = "1"
PACKET = "L0205-W4-L03-WP4"
RENDER_TOOL = "src/render_fixtures.py (stdlib PNG)"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

GLYPH_W = 5
GLYPH_H = 7
SCALE = 2
GLYPH_SPACING = 1
MARGIN = 20
LINE_HEIGHT = 18
BG_BYTE = 255
FG_BYTE = 0

SETTINGS = {
    "font": "builtin-5x7-ascii",
    "glyph_width": GLYPH_W,
    "glyph_height": GLYPH_H,
    "scale": SCALE,
    "glyph_spacing_px": GLYPH_SPACING,
    "margin_px": MARGIN,
    "line_height_px": LINE_HEIGHT,
    "background": "white",
    "foreground": "black",
    "unknown_glyph": "hollow-box",
    "png_color_type": "grayscale-8bit",
}

# Each glyph is 7 rows encoded as 14 hex chars (5 low bits per row, MSB = left).
_HOLLOW_BOX = "1F11111111111F"
_FONT_HEX = {
    " ": "00000000000000", "!": "04040404040004", '"': "0A0A0A00000000",
    "#": "0A0A1F0A1F0A0A", "$": "040F140E051E04", "%": "18190204081303",
    "&": "0C12140815120D", "'": "06040800000000", "(": "02040808080402",
    ")": "08040202020408", "*": "0004150E150400", "+": "0004041F040400",
    ",": "000000000C0408", "-": "0000001F000000", ".": "00000000000C0C",
    "/": "00010204081000", "0": "0E11131519110E", "1": "040C040404040E",
    "2": "0E11010204081F", "3": "1F02040201110E", "4": "02060A121F0202",
    "5": "1F101E0101110E", "6": "0608101E11110E", "7": "1F010204080808",
    "8": "0E11110E11110E", "9": "0E11110F01020C", ":": "000C0C000C0C00",
    ";": "000C0C000C0408", "<": "02040810080402", "=": "00001F001F0000",
    ">": "08040201020408", "?": "0E110102040004", "@": "0E11010D15150E",
    "A": "0E11111F111111", "B": "1E11111E11111E", "C": "0E11101010110E",
    "D": "1C12111111121C", "E": "1F10101E10101F", "F": "1F10101E101010",
    "G": "0E11101711110F", "H": "1111111F111111", "I": "0E04040404040E",
    "J": "0702020202120C", "K": "11121418141211", "L": "1010101010101F",
    "M": "111B1515111111", "N": "11111915131111", "O": "0E11111111110E",
    "P": "1E11111E101010", "Q": "0E11111115120D", "R": "1E11111E141211",
    "S": "0F10100E01011E", "T": "1F040404040404", "U": "1111111111110E",
    "V": "11111111110A04", "W": "11111115151B11", "X": "11110A040A1111",
    "Y": "1111110A040404", "Z": "1F01020408101F", "[": "0E08080808080E",
    "\\": "00100804020100", "]": "0E02020202020E", "^": "040A1100000000",
    "_": "0000000000001F", "`": "08040200000000", "a": "00000E010F110F",
    "b": "1010161911111E", "c": "00000E1010110E", "d": "01010D1311110F",
    "e": "00000E111F100E", "f": "0609081C080808", "g": "000F11110F010E",
    "h": "10101619111111", "i": "04000C0404040E", "j": "0200060202120C",
    "k": "10101214181412", "l": "0C04040404040E", "m": "00001A15151111",
    "n": "00001619111111", "o": "00000E1111110E", "p": "00001E111E1010",
    "q": "00000D130F0101", "r": "00001619101010", "s": "00000E100E011E",
    "t": "08081C08080906", "u": "0000111111130D", "v": "00001111110A04",
    "w": "0000111115150A", "x": "0000110A040A11", "y": "000011110F010E",
    "z": "00001F0204081F", "{": "02040408040402", "|": "04040404040404",
    "}": "08040402040408", "~": "00000815020000",
}

_FONT = {ch: bytes.fromhex(hx) for ch, hx in _FONT_HEX.items()}
_UNKNOWN_ROWS = bytes.fromhex(_HOLLOW_BOX)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def encode_png_gray(width: int, height: int, pixels: bytearray) -> bytes:
    """Encode an 8-bit grayscale buffer into a deterministic PNG with no metadata."""
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    raw = bytearray()
    for y in range(height):
        raw.append(0)  # filter type 0 (None)
        start = y * width
        raw.extend(pixels[start:start + width])
    compressed = zlib.compress(bytes(raw), level=9)
    return (
        PNG_MAGIC
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", compressed)
        + _png_chunk(b"IEND", b"")
    )


def render_text_to_png(text: str) -> tuple[bytes, int, int]:
    """Render text into a deterministic grayscale PNG. Returns (png_bytes, width, height)."""
    lines = text.splitlines()
    if not lines:
        lines = [""]
    max_cols = max(len(line) for line in lines)
    glyph_px_w = GLYPH_W * SCALE
    advance_x = glyph_px_w + GLYPH_SPACING
    text_w = max(1, max_cols * glyph_px_w + max(0, max_cols - 1) * GLYPH_SPACING)
    width = 2 * MARGIN + text_w
    height = 2 * MARGIN + len(lines) * LINE_HEIGHT
    pixels = bytearray([BG_BYTE]) * (width * height)

    for line_idx, line in enumerate(lines):
        base_y = MARGIN + line_idx * LINE_HEIGHT
        for col_idx, ch in enumerate(line):
            rows = _FONT.get(ch, _UNKNOWN_ROWS)
            base_x = MARGIN + col_idx * advance_x
            for gy in range(GLYPH_H):
                bits = rows[gy]
                for gx in range(GLYPH_W):
                    if bits & (1 << (GLYPH_W - 1 - gx)):
                        px0 = base_x + gx * SCALE
                        py0 = base_y + gy * SCALE
                        for sy in range(SCALE):
                            row_off = (py0 + sy) * width
                            for sx in range(SCALE):
                                pixels[row_off + px0 + sx] = FG_BYTE

    return encode_png_gray(width, height, pixels), width, height


def _list_invoice_files(lab_root: Path) -> list[Path]:
    corpus_dir = lab_root / "corpus" / "invoices"
    return sorted(p for p in corpus_dir.iterdir() if p.is_file() and p.suffix == ".txt")


def render_all(lab_root: Path, out_images_dir: Path) -> tuple[dict, dict[str, str]]:
    """Render all invoice text files to out_images_dir. Returns (manifest, sha_map)."""
    files = _list_invoice_files(lab_root)
    out_images_dir.mkdir(parents=True, exist_ok=True)
    entries: list[dict] = []
    sha_map: dict[str, str] = {}
    for path in files:
        inv_id = path.stem
        raw_text = path.read_bytes()
        text = raw_text.decode("utf-8")
        png_bytes, width, height = render_text_to_png(text)
        img_name = f"{inv_id}.png"
        (out_images_dir / img_name).write_bytes(png_bytes)
        img_sha = _sha256_bytes(png_bytes)
        sha_map[inv_id] = img_sha
        entries.append(
            {
                "invoice_id": inv_id,
                "text_file": f"corpus/invoices/{path.name}",
                "text_sha256": _sha256_bytes(raw_text),
                "image_file": f"fixtures/images/{img_name}",
                "image_sha256": img_sha,
                "width": width,
                "height": height,
            }
        )
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "packet": PACKET,
        "render_tool": RENDER_TOOL,
        "settings": dict(SETTINGS),
        "images": entries,
    }
    return manifest, sha_map


def check_fixtures(lab_root: Path) -> int:
    manifest_path = lab_root / "fixtures" / "manifest.json"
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
            fresh1, sha1 = render_all(lab_root, Path(tmp1))
            _, sha2 = render_all(lab_root, Path(tmp2))
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: cannot render invoices under {lab_root}: {exc}")
        return 1

    two_identical = sha1 == sha2
    expected_by_id: dict[str, dict] = {}
    duplicate_ids: list[str] = []
    for entry in manifest["images"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("invoice_id"), str):
            print("error: manifest contains invalid image entry")
            return 1
        inv_id = entry["invoice_id"]
        if inv_id in expected_by_id:
            duplicate_ids.append(inv_id)
        expected_by_id[inv_id] = entry

    fresh_by_id = {e["invoice_id"]: e for e in fresh1["images"]}
    all_ids = sorted(set(expected_by_id) | set(fresh_by_id))
    match_count = 0
    mismatches: list[str] = []
    for inv_id in all_ids:
        exp = expected_by_id.get(inv_id)
        got = fresh_by_id.get(inv_id)
        if (
            exp is not None
            and got is not None
            and inv_id not in duplicate_ids
            and exp.get("text_sha256") == got["text_sha256"]
            and exp.get("image_sha256") == got["image_sha256"]
            and exp.get("width") == got["width"]
            and exp.get("height") == got["height"]
        ):
            match_count += 1
        else:
            mismatches.append(inv_id)

    mm_text = ", ".join(mismatches) if mismatches else "none"
    print(f"fixtures: images={len(fresh_by_id)} match={match_count} mismatch_ids: {mm_text}")
    print(f"fixtures: two_renders_identical={'yes' if two_identical else 'no'}")
    ok = (
        not duplicate_ids
        and not mismatches
        and two_identical
        and len(expected_by_id) == len(fresh_by_id) == 32
    )
    return 0 if ok else 1


def check_disk_fixtures(lab_root: Path) -> int:
    """Verify on-disk PNG fixtures against fixtures/manifest.json without writing."""
    manifest_path = lab_root / "fixtures" / "manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"error: cannot read manifest {manifest_path}: {exc}")
        return 1
    if not isinstance(manifest, dict) or not isinstance(manifest.get("images"), list):
        print(f"error: invalid manifest structure in {manifest_path}")
        return 1

    images_dir = lab_root / "fixtures" / "images"
    seen_ids: set[str] = set()
    duplicate_ids: list[str] = []
    match_count = 0
    mismatches: list[str] = []

    for entry in manifest["images"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("invoice_id"), str):
            print("error: manifest contains invalid image entry")
            return 1
        inv_id = entry["invoice_id"]
        if inv_id in seen_ids:
            duplicate_ids.append(inv_id)
            mismatches.append(inv_id)
            continue
        seen_ids.add(inv_id)

        exp_sha = entry.get("image_sha256")
        if not isinstance(exp_sha, str) or not exp_sha:
            mismatches.append(inv_id)
            continue

        img_path = images_dir / f"{inv_id}.png"
        try:
            if img_path.is_symlink() or not img_path.is_file():
                mismatches.append(inv_id)
                continue
            raw = img_path.read_bytes()
        except OSError:
            mismatches.append(inv_id)
            continue

        if raw.startswith(PNG_MAGIC) and _sha256_bytes(raw) == exp_sha:
            match_count += 1
        else:
            mismatches.append(inv_id)

    total = len(manifest["images"])
    mm_text = ", ".join(mismatches) if mismatches else "none"
    print(f"fixtures disk: images={total} match={match_count} mismatch_ids: {mm_text}")
    ok = not duplicate_ids and not mismatches and len(seen_ids) == 32
    return 0 if ok else 1


def write_fixtures(lab_root: Path) -> int:
    images_dir = lab_root / "fixtures" / "images"
    manifest_path = lab_root / "fixtures" / "manifest.json"
    try:
        manifest, _ = render_all(lab_root, images_dir)
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: failed to render fixtures: {exc}", file=sys.stderr)
        return 1
    print(f"fixtures: rendered={len(manifest['images'])} manifest={manifest_path}")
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
        "--check",
        action="store_true",
        help="Render to a temp directory and compare sha256 values with fixtures/manifest.json.",
    )
    parser.add_argument(
        "--check-disk",
        action="store_true",
        help="Verify on-disk fixtures/images/*.png against fixtures/manifest.json without writing.",
    )
    args = parser.parse_args(argv)
    if args.check and args.check_disk:
        c1 = check_fixtures(args.lab_root)
        c2 = check_disk_fixtures(args.lab_root)
        return 0 if (c1 == 0 and c2 == 0) else 1
    if args.check:
        return check_fixtures(args.lab_root)
    if args.check_disk:
        return check_disk_fixtures(args.lab_root)
    return write_fixtures(args.lab_root)


if __name__ == "__main__":
    raise SystemExit(main())
