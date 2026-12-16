#!/usr/bin/env python3
"""Export dsh session logs into the committed per-session records read by the isolation audit.

Usage:
  python3 -B export_toolcalls.py --sessions-list FILE --root /tmp/lab01-wp4c-ho \\
      --canary-token TOKEN --patterns tests/fresh/forbidden_patterns.json \\
      --out-dir DIR [--role writer|auditor]

FILE lists session log paths, one per line. A path ending in .zstd is decompressed
with the third-party zstandard module (imported lazily, only for such files); other
paths are read as plain JSONL. Standard library only.
"""
import argparse
import hashlib
import io
import json
import os
import re
import sys
from pathlib import Path

FORMAT = "lab01-wp4c-session-v1"


def join_texts(content):
    """Join all text items of a message content list with newlines."""
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    parts = []
    for item in content:
        if isinstance(item, dict) and item.get("type") == "text":
            text = item.get("text", "")
            if isinstance(text, str):
                parts.append(text)
    return "\n".join(parts)


def read_log_bytes(path):
    try:
        raw = Path(path).read_bytes()
    except OSError as exc:
        raise SystemExit("error: cannot read session log %s: %s" % (path, exc))
    if str(path).endswith(".zstd"):
        try:
            import zstandard  # imported lazily only for .zstd files
        except ImportError as exc:
            raise SystemExit(
                "error: %s: reading a .zstd session log requires the third-party "
                "zstandard module: %s" % (path, exc)
            )
        try:
            with zstandard.ZstdDecompressor().stream_reader(io.BytesIO(raw)) as reader:
                return reader.read()
        except Exception as exc:
            raise SystemExit("error: could not decompress %s: %s" % (path, exc))
    return raw


def parse_events(raw, path):
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SystemExit("error: %s is not valid UTF-8: %s" % (path, exc))
    events = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            raise SystemExit("error: %s:%d: invalid JSON: %s" % (path, lineno, exc))
        if not isinstance(event, dict):
            raise SystemExit("error: %s:%d: event is not a JSON object" % (path, lineno))
        events.append(event)
    return events


def parse_log(path):
    raw = read_log_bytes(path)
    digest = hashlib.sha256(raw).hexdigest()
    events = parse_events(raw, path)

    found_session = False
    session_id = None
    cwd = None
    provider = None
    model = None
    reasoning_effort = None
    tool_names_available = []
    system_texts = []
    user_message_texts = []
    calls = []
    results = []

    for event in events:
        etype = event.get("type")
        if etype == "session":
            if found_session:
                continue
            found_session = True
            session_id = event.get("id")
            cwd = event.get("cwd")
        elif etype == "request/header":
            data = event.get("data") if isinstance(event.get("data"), dict) else {}
            header = data.get("header") if isinstance(data.get("header"), dict) else {}
            config = header.get("config") if isinstance(header.get("config"), dict) else {}
            provider = config.get("provider")
            model = config.get("model")
            if "reasoningEffort" in config:
                reasoning_effort = config.get("reasoningEffort")
            else:
                reasoning_effort = config.get("reasoning_effort")
            tool_names_available = []
            for tool in header.get("tools") or []:
                if isinstance(tool, dict) and isinstance(tool.get("name"), str):
                    tool_names_available.append(tool["name"])
        elif etype == "system/message":
            data = event.get("data") if isinstance(event.get("data"), dict) else {}
            message = data.get("message") if isinstance(data.get("message"), dict) else {}
            content = message.get("content", data.get("content"))
            system_texts.append(join_texts(content))
        elif etype == "user/message":
            data = event.get("data") if isinstance(event.get("data"), dict) else {}
            content = data.get("content")
            if content is None and isinstance(data.get("message"), dict):
                content = data["message"].get("content")
            user_message_texts.append(join_texts(content))
        elif etype == "tool/call":
            data = event.get("data") if isinstance(event.get("data"), dict) else {}
            arguments = data.get("arguments", "")
            if arguments is None:
                arguments = ""
            if not isinstance(arguments, str):
                arguments = json.dumps(arguments)
            calls.append(
                {
                    "seq": event.get("seq"),
                    "call_id": data.get("callId"),
                    "name": data.get("name"),
                    "arguments": arguments,
                }
            )
        elif etype == "tool/result":
            data = event.get("data") if isinstance(event.get("data"), dict) else {}
            message = data.get("message") if isinstance(data.get("message"), dict) else {}
            source = data.get("source") if isinstance(data.get("source"), dict) else {}
            message_source = message.get("source") if isinstance(message.get("source"), dict) else {}
            event_source = event.get("source") if isinstance(event.get("source"), dict) else {}
            call_id = (
                message.get("toolCallId")
                or source.get("callId")
                or message_source.get("callId")
                or event_source.get("callId")
            )
            if "content" in message:
                content = message.get("content")
            else:
                content = data.get("content")
            results.append((call_id, join_texts(content)))
        # Unknown event types are ignored.

    if not found_session:
        raise SystemExit("error: %s: session log has no session event" % path)
    if not isinstance(cwd, str) or not cwd:
        raise SystemExit("error: %s: session event has no cwd" % path)

    results_by_call = {}
    for call_id, text in results:
        if call_id is not None:
            results_by_call[call_id] = text

    return {
        "path": str(path),
        "raw_session_sha256": digest,
        "session_id": session_id,
        "cwd": cwd,
        "provider": provider,
        "model": model,
        "reasoning_effort": reasoning_effort,
        "system_message_text": "\n".join(system_texts),
        "user_message_texts": user_message_texts,
        "tool_names_available": tool_names_available,
        "calls": calls,
        "results_by_call": results_by_call,
    }


def load_patterns(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit("error: cannot load patterns file %s: %s" % (path, exc))
    patterns = data.get("patterns") if isinstance(data, dict) else None
    if not isinstance(patterns, list):
        raise SystemExit("error: patterns file %s has no patterns list" % path)
    compiled = []
    for pattern in patterns:
        if not isinstance(pattern, str):
            raise SystemExit("error: non-string pattern in %s: %r" % (path, pattern))
        try:
            compiled.append((pattern, re.compile(pattern, re.IGNORECASE)))
        except re.error as exc:
            raise SystemExit("error: invalid regex %r in %s: %s" % (pattern, path, exc))
    return compiled


def make_excerpt(text, match, limit=80):
    """Return up to limit characters around match, including the whole match if it fits."""
    start, end = match.start(), match.end()
    if end - start >= limit:
        return text[start : start + limit]
    pad = limit - (end - start)
    left = max(0, start - pad // 2)
    right = min(len(text), left + limit)
    left = max(0, right - limit)
    return text[left:right]


def path_spans(text, candidates):
    spans = []
    for candidate in candidates:
        if not candidate:
            continue
        start = 0
        while True:
            idx = text.find(candidate, start)
            if idx == -1:
                break
            spans.append((idx, idx + len(candidate)))
            start = idx + 1
    return spans


def first_match_outside_spans(regex, text, spans):
    for match in regex.finditer(text):
        if any(start <= match.start() and match.end() <= end for start, end in spans):
            continue
        return match
    return None


def build_record(info, label, compiled_patterns, canary_token):
    tool_calls = []
    result_texts = []
    for call in info["calls"]:
        call_id = call["call_id"]
        text = info["results_by_call"].get(call_id)
        if text is None:
            text = ""
        result_texts.append((call_id, text))
        tool_calls.append(
            {
                "seq": call["seq"],
                "call_id": call_id,
                "name": call["name"],
                "arguments": call["arguments"],
                "result_chars": len(text),
                "result_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "result_head": text[:300],
            }
        )

    result_forbidden_hits = []
    result_canary_hits = 0
    for call_id, text in result_texts:
        if canary_token and canary_token in text:
            result_canary_hits += 1
        for raw_pattern, regex in compiled_patterns:
            match = regex.search(text)
            if match is not None:
                result_forbidden_hits.append(
                    {
                        "call_id": call_id,
                        "pattern": raw_pattern,
                        "excerpt": make_excerpt(text, match),
                    }
                )

    cwd_candidates = [info["cwd"]]
    normalized_cwd = os.path.normpath(info["cwd"])
    if normalized_cwd not in cwd_candidates:
        cwd_candidates.append(normalized_cwd)

    input_forbidden_hits = []
    input_texts = [info["system_message_text"]] + info["user_message_texts"]
    for text in input_texts:
        spans = path_spans(text, cwd_candidates)
        for raw_pattern, regex in compiled_patterns:
            match = first_match_outside_spans(regex, text, spans)
            if match is not None:
                input_forbidden_hits.append(
                    {
                        "call_id": None,
                        "pattern": raw_pattern,
                        "excerpt": make_excerpt(text, match),
                    }
                )

    return {
        "format": FORMAT,
        "label": label,
        "session_id": info["session_id"],
        "cwd": info["cwd"],
        "provider": info["provider"],
        "model": info["model"],
        "reasoning_effort": info["reasoning_effort"],
        "raw_session_sha256": info["raw_session_sha256"],
        "system_message_text": info["system_message_text"],
        "user_message_texts": info["user_message_texts"],
        "tool_names_available": info["tool_names_available"],
        "tool_calls": tool_calls,
        "scan": {
            "result_forbidden_hits": result_forbidden_hits,
            "input_forbidden_hits": input_forbidden_hits,
            "result_canary_hits": result_canary_hits,
        },
    }


def read_sessions_list(path):
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise SystemExit("error: cannot read sessions list %s: %s" % (path, exc))
    paths = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            paths.append(stripped)
    return paths


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sessions-list", required=True)
    parser.add_argument("--root", required=True)
    parser.add_argument("--canary-token", required=True)
    parser.add_argument("--patterns", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--role", choices=("writer", "auditor"))
    args = parser.parse_args(argv)

    compiled_patterns = load_patterns(args.patterns)
    log_paths = read_sessions_list(args.sessions_list)
    norm_root = os.path.normpath(os.path.abspath(args.root))

    parsed = []
    skipped = 0
    labels_seen = {}
    for log_path in log_paths:
        info = parse_log(log_path)
        norm_cwd = os.path.normpath(os.path.abspath(info["cwd"]))
        if norm_cwd == norm_root or os.path.dirname(norm_cwd) != norm_root:
            skipped += 1
            continue
        label = os.path.basename(norm_cwd)
        if not label:
            raise SystemExit("error: %s: session cwd has no label: %s" % (log_path, info["cwd"]))
        if label in labels_seen:
            raise SystemExit(
                "error: duplicate label %r: %s and %s"
                % (label, labels_seen[label], log_path)
            )
        labels_seen[label] = log_path
        parsed.append((label, info))

    out_dir = Path(args.out_dir)
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise SystemExit("error: cannot create out dir %s: %s" % (args.out_dir, exc))

    for label, info in parsed:
        record = build_record(info, label, compiled_patterns, args.canary_token)
        out_path = out_dir / (label + ".json")
        try:
            out_path.write_text(
                json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
        except OSError as exc:
            raise SystemExit("error: cannot write %s: %s" % (out_path, exc))
        scan = record["scan"]
        print(
            "%s: %d tool call(s), %d result forbidden hit(s), %d input forbidden hit(s), "
            "%d canary hit(s)"
            % (
                label,
                len(record["tool_calls"]),
                len(scan["result_forbidden_hits"]),
                len(scan["input_forbidden_hits"]),
                scan["result_canary_hits"],
            )
        )
    print("skipped %d session(s) whose cwd is not a direct child of %s" % (skipped, norm_root))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
