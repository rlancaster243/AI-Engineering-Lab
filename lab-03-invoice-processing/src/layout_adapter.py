#!/usr/bin/env python3
"""Layout detection and normalization adapter for Lab 03 L03-LAYOUTS.

Detects printed invoice layout and normalizes to the WP-1 template before
calling extractor.extract(). Reads no external files and does not validate,
recompute, or correct any printed value.
"""

from pathlib import Path
import re
import sys

_SRC_DIR = str(Path(__file__).resolve().parent)
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

import extractor  # noqa: E402

WP1_HEADER_ORDER = (
    "Invoice ID:", "Vendor ID:", "Vendor:", "Invoice Date:", "Currency:",
)
WP1_TRAILER_LABELS = ("Subtotal:", "Tax:", "Total:")
WP1_SPLIT_LABELS = WP1_HEADER_ORDER + WP1_TRAILER_LABELS
WP1_ALL_LABELS = WP1_HEADER_ORDER + ("Line Items:",) + WP1_TRAILER_LABELS
LABEL_TO_FIELD = {
    "Invoice ID:": "invoice_id",
    "Vendor ID:": "vendor_id",
    "Vendor:": "vendor_name",
    "Invoice Date:": "invoice_date",
    "Currency:": "currency",
    "Line Items:": "line_items",
    "Subtotal:": "subtotal",
    "Tax:": "tax",
    "Total:": "total",
}
CANONICAL_LOWER = {label.lower(): label for label in WP1_ALL_LABELS}
SYNONYM_MAP = {
    "invoice no:": "Invoice ID:",
    "invoice number:": "Invoice ID:",
    "vendor no:": "Vendor ID:",
    "vendor number:": "Vendor ID:",
    "supplier:": "Vendor:",
    "supplier id:": "Vendor ID:",
    "date:": "Invoice Date:",
    "inv date:": "Invoice Date:",
    "items:": "Line Items:",
    "line item:": "Line Items:",
    "sub-total:": "Subtotal:",
    "sub total:": "Subtotal:",
    "amount due:": "Total:",
    "total due:": "Total:",
    "balance due:": "Total:",
}

_ALL_KEYS = sorted(set(CANONICAL_LOWER) | set(SYNONYM_MAP), key=len, reverse=True)
_LABEL_ALT = "|".join(re.escape(k) for k in _ALL_KEYS)
_CANON_ALT = "|".join(re.escape(k) for k in WP1_SPLIT_LABELS)
_CANON_TOKEN_RE = re.compile(rf"(?:^|\s{{2,}})({_CANON_ALT})")
_LINE_PREFIX_RE = re.compile(rf"^({_LABEL_ALT})(.*)$", re.IGNORECASE)
_PAGE_FOOTER_RE = re.compile(r"^\s*page\s+\d+\s+of\s+\d+\s*$", re.IGNORECASE)
_CONTINUED_RE = re.compile(r"^\s*continued\s+on\s+next\s+page\s*$", re.IGNORECASE)
_SPACE_HEADER_RE = re.compile(r"\bdescription\b.*\bamount\b", re.IGNORECASE)
_MMDDYYYY_RE = re.compile(r"\b(\d{2})/(\d{2})/(\d{4})\b")
_MONEY_FMT_RE = re.compile(
    r"(?:\$[0-9][0-9,]*\.[0-9]{2}|[0-9]{1,3}(?:,[0-9]{3})+\.[0-9]{2})"
)
_PLAIN_MONEY_RE = re.compile(r"^\$?([0-9]+\.[0-9]{2})$")
_LEADING_ZERO_THOUSANDS_RE = re.compile(r"^\$?0,([0-9]{3})\.([0-9]{2})$")
_THOUSANDS_MONEY_RE = re.compile(r"^\$?([1-9][0-9]{0,2}(?:,[0-9]{3})+)\.([0-9]{2})$")
_PIPE_ROW_RE = re.compile(r"\s\|\s")
_WP1_PREFIXES = frozenset(WP1_ALL_LABELS)


def _unknown_record(text) -> dict:
    rec = extractor.extract(text if isinstance(text, str) else None, None)
    missing = rec.get("missing")
    if not isinstance(missing, list):
        missing = []
        rec["missing"] = missing
    missing.append({"field": "layout", "reason": "unknown layout"})
    return rec


def _has_synonym_or_lowercase_label(lines: list[str]) -> bool:
    for line in lines:
        m = _LINE_PREFIX_RE.match(line.strip())
        if not m:
            continue
        raw = m.group(1)
        low = raw.lower()
        if low in SYNONYM_MAP or (low in CANONICAL_LOWER and raw != CANONICAL_LOWER[low]):
            return True
    return False


def _find_space_header_idx(lines: list[str]) -> int | None:
    for idx, line in enumerate(lines):
        if "|" in line:
            continue
        if _SPACE_HEADER_RE.search(line) and len(re.split(r"\s{2,}", line.strip())) >= 3:
            return idx
    return None


def _has_lay5_formats(lines: list[str]) -> bool:
    in_items = False
    for line in lines:
        s = line.strip()
        if s == "Line Items:":
            in_items = True
            continue
        if s.startswith("Invoice Date:"):
            if _MMDDYYYY_RE.fullmatch(s[len("Invoice Date:"):].strip()):
                return True
            continue
        matched = next((p for p in WP1_TRAILER_LABELS if s.startswith(p)), None)
        if matched is not None:
            in_items = False
            if _MONEY_FMT_RE.fullmatch(s[len(matched):].strip()):
                return True
            continue
        if in_items and _PIPE_ROW_RE.search(line):
            parts = [p.strip() for p in line.split(" | ")]
            if len(parts) == 5 and (
                _MONEY_FMT_RE.fullmatch(parts[3]) or _MONEY_FMT_RE.fullmatch(parts[4])
            ):
                return True
    return False


def _wp1_header_order(lines: list[str]) -> list[str]:
    order: list[str] = []
    for line in lines:
        for p in WP1_HEADER_ORDER:
            if line.startswith(p) and p not in order:
                order.append(p)
                break
    return order


def _has_all_wp1_labels_and_pipes(lines: list[str]) -> bool:
    present: set[str] = set()
    has_pipe = False
    for line in lines:
        s = line.strip()
        for p in WP1_ALL_LABELS:
            if s.startswith(p):
                present.add(p)
                break
        if _PIPE_ROW_RE.search(line):
            has_pipe = True
    return has_pipe and all(label in present for label in WP1_ALL_LABELS)


def _has_complete_wp1_skeleton(lines: list[str]) -> bool:
    present: set[str] = set()
    for line in lines:
        for label in WP1_ALL_LABELS:
            if line.startswith(label):
                present.add(label)
                break
    return all(label in present for label in WP1_ALL_LABELS)


def _detect_candidate(text: str) -> str:
    """Detect candidate layout id from printed invoice text only."""
    lines = text.splitlines()
    if any(_PAGE_FOOTER_RE.match(ln) or _CONTINUED_RE.match(ln) for ln in lines):
        return "LAY-6"
    if any(len(_CANON_TOKEN_RE.findall(ln)) >= 2 for ln in lines):
        return "LAY-4"
    if _has_synonym_or_lowercase_label(lines):
        return "LAY-2"
    if _find_space_header_idx(lines) is not None and not any(ln.strip() == "Line Items:" for ln in lines):
        return "LAY-3"
    if _has_lay5_formats(lines):
        return "LAY-5"
    if _has_all_wp1_labels_and_pipes(lines):
        return "WP-1" if tuple(_wp1_header_order(lines)) == WP1_HEADER_ORDER else "LAY-1"
    return "unknown"


def _normalize_lay6(lines: list[str]) -> tuple[list[str], list[dict[str, str]]]:
    out: list[str] = []
    extra: list[dict[str, str]] = []
    seen_title = seen_items = False
    seen_hdrs: dict[str, str] = {}
    seen_trailers: dict[str, str] = {}
    for line in lines:
        s = line.strip()
        if not s or _PAGE_FOOTER_RE.match(s) or _CONTINUED_RE.match(s):
            continue
        if s == "INVOICE":
            if not seen_title:
                seen_title = True
                out.append(line)
            continue
        if s == "Line Items:":
            if not seen_items:
                seen_items = True
                out.append(line)
            continue
        hdr = next((p for p in WP1_HEADER_ORDER if line.startswith(p)), None)
        if hdr is not None:
            val = line[len(hdr):].strip()
            if hdr not in seen_hdrs:
                seen_hdrs[hdr] = val
                out.append(line)
            elif val != seen_hdrs[hdr]:
                extra.append({"field": LABEL_TO_FIELD[hdr], "reason": "conflicting repeated header"})
            continue
        trl = next((p for p in WP1_TRAILER_LABELS if line.startswith(p)), None)
        if trl is not None:
            val = line[len(trl):].strip()
            if trl not in seen_trailers:
                seen_trailers[trl] = val
                out.append(line)
            elif val != seen_trailers[trl]:
                extra.append({"field": LABEL_TO_FIELD[trl], "reason": "conflicting repeated label"})
            continue
        out.append(line)
    return out, extra


def _normalize_lay4(lines: list[str]) -> tuple[list[str], list[dict[str, str]]]:
    out: list[str] = []
    for line in lines:
        matches = list(_CANON_TOKEN_RE.finditer(line))
        if len(matches) < 2:
            out.append(line)
            continue
        starts = [m.start(1) for m in matches]
        if starts[0] > 0 and line[:starts[0]].strip():
            out.append(line[:starts[0]].strip())
        for i, st in enumerate(starts):
            end = starts[i + 1] if i + 1 < len(starts) else len(line)
            seg = line[st:end].strip()
            if seg:
                out.append(seg)
    extra: list[dict[str, str]] = []
    seen: set[str] = set()
    for line in out:
        for label in WP1_ALL_LABELS:
            if line.startswith(label):
                if label in seen:
                    extra.append({"field": LABEL_TO_FIELD[label], "reason": "duplicate label"})
                else:
                    seen.add(label)
                break
    return out, extra


def _normalize_lay2(lines: list[str]) -> tuple[list[str], list[dict[str, str]]]:
    out: list[str] = []
    extra: list[dict[str, str]] = []
    seen: set[str] = set()
    for line in lines:
        m = _LINE_PREFIX_RE.match(line.strip())
        if not m:
            out.append(line)
            continue
        low, rest = m.group(1).lower(), m.group(2).strip()
        canon = SYNONYM_MAP.get(low) or CANONICAL_LOWER.get(low)
        if canon is None:
            out.append(line)
            continue
        if canon in seen:
            extra.append({"field": LABEL_TO_FIELD[canon], "reason": "duplicate label"})
        else:
            seen.add(canon)
        out.append(f"{canon} {rest}" if rest else canon)
    return out, extra


def _duplicate_label_entries(lines: list[str]) -> list[dict[str, str]]:
    extra: list[dict[str, str]] = []
    seen: set[str] = set()
    for line in lines:
        s = line.strip()
        for label in WP1_ALL_LABELS:
            if s.startswith(label):
                if label in seen:
                    extra.append({"field": LABEL_TO_FIELD[label], "reason": "duplicate label"})
                else:
                    seen.add(label)
                break
    return extra


def _is_lay3_money(token: str) -> bool:
    return bool(extractor.MONEY_RE.fullmatch(token) or _MONEY_FMT_RE.fullmatch(token))


def _rewrite_lay3_post_subtotal(line: str) -> str:
    fs = line.strip()
    if not fs or "|" in fs or any(fs.startswith(p) for p in _WP1_PREFIXES):
        return line
    cols = [p.strip() for p in re.split(r"\s{2,}", fs) if p.strip()]
    if len(cols) == 5 and extractor.INT_RE.fullmatch(cols[0]):
        return line
    if len(cols) >= 2 and extractor.INT_RE.fullmatch(cols[0]):
        return " | ".join(cols)
    if len(cols) == 5 and any(_is_lay3_money(c) for c in cols):
        return " | ".join(cols)
    if len(cols) == 1:
        tokens = fs.split()
        if (
            len(tokens) >= 3
            and extractor.INT_RE.fullmatch(tokens[0])
            and _is_lay3_money(tokens[-1])
            and _is_lay3_money(tokens[-2])
        ):
            return " | ".join(tokens)
    return line


def _normalize_lay3(lines: list[str]) -> tuple[list[str], list[dict[str, str]]]:
    hdr_idx = _find_space_header_idx(lines)
    if hdr_idx is None:
        return lines, _duplicate_label_entries(lines)
    out = list(lines[:hdr_idx]) + ["Line Items:"]
    extra: list[dict[str, str]] = []
    for idx in range(hdr_idx + 1, len(lines)):
        s = lines[idx].strip()
        if not s:
            continue
        if any(s.startswith(p) for p in _WP1_PREFIXES):
            seen_subtotal = False
            for follow in lines[idx:]:
                fs = follow.strip()
                if seen_subtotal:
                    out.append(_rewrite_lay3_post_subtotal(follow))
                else:
                    out.append(follow)
                    if fs.startswith("Subtotal:"):
                        seen_subtotal = True
            if not s.startswith("Subtotal:"):
                for follow in lines[idx + 1 :]:
                    fs = follow.strip()
                    if not fs:
                        continue
                    if fs.startswith("Subtotal:"):
                        break
                    if not any(fs.startswith(p) for p in _WP1_PREFIXES):
                        extra.append({"field": "line_items", "reason": "line item after label line"})
            break
        out.append(" | ".join(p.strip() for p in re.split(r"\s{2,}", s) if p.strip()))
    extra.extend(_duplicate_label_entries(out))
    return out, extra


def _clean_money(token: str) -> str:
    val = token.strip()
    m_plain = _PLAIN_MONEY_RE.fullmatch(val)
    if m_plain:
        return m_plain.group(1)
    m_zero = _LEADING_ZERO_THOUSANDS_RE.fullmatch(val)
    if m_zero:
        # The fixtures print a leading "0," group because every WP-1 value is below 1000.00.
        # Drop that group and the zero padding in the next group, for example "0,018.90" -> "18.90".
        digits = m_zero.group(1).lstrip("0") or "0"
        return f"{digits}.{m_zero.group(2)}"
    m_thou = _THOUSANDS_MONEY_RE.fullmatch(val)
    if m_thou:
        digits = m_thou.group(1).replace(",", "")
        return f"{digits}.{m_thou.group(2)}"
    return val


def _normalize_lay5(lines: list[str]) -> tuple[list[str], list[dict[str, str]]]:
    out: list[str] = []
    in_items = False
    after_trailer = False
    for line in lines:
        s = line.strip()
        if s == "Line Items:":
            in_items = True
            out.append(line)
            continue
        if s.startswith("Invoice Date:"):
            m = _MMDDYYYY_RE.fullmatch(s[len("Invoice Date:"):].strip())
            out.append(f"Invoice Date: {m.group(3)}-{m.group(1)}-{m.group(2)}" if m else line)
            continue
        matched = next((p for p in WP1_TRAILER_LABELS if s.startswith(p)), None)
        if matched is not None:
            in_items = False
            after_trailer = True
            out.append(f"{matched} {_clean_money(s[len(matched):])}")
            continue
        if (in_items or after_trailer) and _PIPE_ROW_RE.search(line):
            parts = [p.strip() for p in line.split(" | ")]
            if len(parts) == 5:
                parts[3], parts[4] = _clean_money(parts[3]), _clean_money(parts[4])
                out.append(" | ".join(parts))
                continue
        out.append(line)
    return out, _duplicate_label_entries(out)


_NORMALIZERS = {
    "LAY-6": _normalize_lay6,
    "LAY-4": _normalize_lay4,
    "LAY-2": _normalize_lay2,
    "LAY-3": _normalize_lay3,
    "LAY-5": _normalize_lay5,
}


def _resolve_layout(text) -> tuple[str, list[str] | None, list[dict[str, str]]]:
    """Detect candidate layout, normalize if needed, and verify WP-1 skeleton."""
    if not isinstance(text, str):
        return ("unknown", None, [])
    candidate = _detect_candidate(text)
    if candidate == "unknown":
        return ("unknown", None, [])
    if candidate in ("WP-1", "LAY-1"):
        return (candidate, None, [])
    norm_lines, extra_missing = _NORMALIZERS[candidate](text.splitlines())
    if not _has_complete_wp1_skeleton(norm_lines):
        return ("unknown", None, [])
    return (candidate, norm_lines, extra_missing)


def detect_layout(text: str) -> str:
    """Detect layout id from printed invoice text only."""
    if not isinstance(text, str):
        return "unknown"
    try:
        layout_id, _, _ = _resolve_layout(text)
        return layout_id
    except Exception:
        return "unknown"


def adapt(text: str) -> tuple[str, dict]:
    """Detect layout and return (layout_id, wp2_record). Never raises."""
    if not isinstance(text, str):
        return ("unknown", _unknown_record(text))
    try:
        layout_id, norm_lines, extra_missing = _resolve_layout(text)
        if layout_id == "unknown":
            return ("unknown", _unknown_record(text))
        if norm_lines is None:
            return (layout_id, extractor.extract(text, None))
        rec = extractor.extract("\n".join(norm_lines), None)
        if extra_missing:
            missing = rec.get("missing")
            if not isinstance(missing, list):
                missing = []
                rec["missing"] = missing
            missing.extend(extra_missing)
        return (layout_id, rec)
    except Exception:
        return ("unknown", _unknown_record(text))
