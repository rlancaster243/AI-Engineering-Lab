#!/usr/bin/env python3
"""Fake OCR adapter for Lab 03 WP-2.

Reads a single plain-text invoice file as UTF-8 and returns its text.
Calls no OCR service and performs no network access.
"""

from pathlib import Path


def fake_ocr(path: str | Path) -> str:
    """Read one invoice text file as UTF-8 and return its text."""
    return Path(path).read_text(encoding="utf-8")
