#!/usr/bin/env python3
"""WP-6 L03-2 nested threshold-signal detector."""

import argparse
import json
import math
from pathlib import Path

DEFAULT_RESULT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "wp4-result.json"

_RECORD_COMMITTED_TYPES: dict[str, type] = {
    "invoice_id": str,
    "vendor_id": str,
    "vendor_name": str,
    "invoice_date": str,
    "currency": str,
    "line_items": list,
    "subtotal": str,
    "tax": str,
    "total": str,
    "missing": list,
}

_LINE_ITEM_COMMITTED_TYPES: dict[str, type] = {
    "line_no": int,
    "description": str,
    "quantity": int,
    "unit_price": str,
    "amount": str,
}


def _is_candidate_signal_number(value: object) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def _walk_signals(
    value: object,
    path: str,
    out: set[str],
    committed_types: dict[str, type] | None = None,
) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            child_path = f"{path}.{key}"
            if (
                key == "line_items"
                and committed_types is _RECORD_COMMITTED_TYPES
                and isinstance(item, list)
            ):
                for idx, line_item in enumerate(item):
                    _walk_signals(
                        line_item,
                        f"{child_path}[{idx}]",
                        out,
                        _LINE_ITEM_COMMITTED_TYPES if isinstance(line_item, dict) else None,
                    )
                continue
            expected = committed_types.get(key) if committed_types is not None else None
            if expected is not None:
                matches = isinstance(item, expected) and not (
                    expected is int and isinstance(item, bool)
                )
                if matches:
                    if isinstance(item, (dict, list)):
                        _walk_signals(item, child_path, out)
                    continue
            _walk_signals(item, child_path, out)
    elif isinstance(value, list):
        for idx, item in enumerate(value):
            _walk_signals(item, f"{path}[{idx}]", out)
    elif _is_candidate_signal_number(value):
        out.add(path)


def detect_threshold_signals_wp6(
    records: list[dict],
    routed: list[dict],
    nested: bool = True,
) -> dict:
    """Detect unexpected finite numeric values across records and routed items."""
    names: set[str] = set()
    for group_name, items in (("records", records), ("routed", routed)):
        committed = _RECORD_COMMITTED_TYPES if group_name == "records" else None
        for idx, item in enumerate(items):
            base_path = f"{group_name}[{idx}]"
            if nested:
                _walk_signals(item, base_path, names, committed)
            elif isinstance(item, dict):
                for key, value in item.items():
                    if isinstance(value, (dict, list)):
                        continue
                    expected = committed.get(key) if committed is not None else None
                    if expected is not None and isinstance(value, expected) and not (
                        expected is int and isinstance(value, bool)
                    ):
                        continue
                    if _is_candidate_signal_number(value):
                        names.add(f"{base_path}.{key}")
    if not names:
        return {"status": "no per-invoice routing signal on this path"}
    return {"signals": sorted(names), "routing_threshold": None}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--result", type=Path, default=DEFAULT_RESULT_PATH)
    parser.add_argument("--nested", action=argparse.BooleanOptionalAction, default=True)
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.result.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}")
        return 2
    if not isinstance(data, dict):
        print("error: result JSON must be an object")
        return 2
    records = data.get("records")
    routed = data.get("routed")
    if not isinstance(records, list) or not isinstance(routed, list):
        print("error: 'records' and 'routed' must be lists")
        return 2
    result = detect_threshold_signals_wp6(records, routed, nested=args.nested)
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
