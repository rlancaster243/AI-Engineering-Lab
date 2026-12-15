#!/usr/bin/env python3
"""Audit the WP-4c fresh-set isolation records (stdlib only).

This tool reads only committed records and never reads a retrieval result:

  * inputs-manifest-writers.json (and inputs-manifest-auditors.json once auditors exist)
  * final-listing.json (written by tests/fresh/seal_inputs.py final after the sessions)
  * sessions/<label>.json (written by tests/fresh/export_toolcalls.py)
  * tests/fresh/forbidden_patterns.json and the committed repository files named by the manifests
  * tests/fresh/drafts/<label>.json and tests/fresh/audit/<writer>-audit.md

Checks A-G are printed one line per check per session as "PASS ..." or
"FAIL ... -- detail", followed by a SUMMARY line.  Exit codes:
0 = no FAIL, 1 = at least one FAIL, 2 = unusable input (missing file / bad JSON).

Checks:
  A. Sealed manifest files match the committed repository files; manifest session
     records exist in sessions/ and nothing unexpected is there.
  B. final-listing.json shows each session directory still holds exactly its sealed
     files plus files under out/ (and no __pycache__); the root holds only
     CANARY.txt and the session directories; the canary hash matches the manifest.
  C. Each record has the manifest cwd, model deepseek-flash, reasoning_effort high,
     and only allowed tools.
  D. Tool-call arguments are free of forbidden patterns, forbidden path tokens,
     paths outside the session cwd, and /tmp paths outside the session dir
     (for write/edit calls only the file path arguments are path-scanned).
  E. System/user messages are free of forbidden patterns (excluding the working
     directory line naming only the session dir) and of the canary token; the
     first user message carries the manifest assignment, or for an auditor
     contains the word "auditor" and its questions.json source matches the
     expected audit input for the label.
  F. The exporter's scan fields are empty/0, the canary token is absent from the
     committed record text, every tool call has result_sha256/result_chars, and
     raw_session_sha256 is present.
  G. Committed drafts/audits match out/draft.json and out/audit.md from the final
     listing, and the committed writer drafts have the required shape/range.
"""
import argparse
import hashlib
import json
import posixpath
import re
import sys
from pathlib import Path, PurePosixPath


# Tables from tests/fresh/seal_inputs.py: the files a session directory may hold
# (outside out/) and the committed repository source of each one.
ROLE_TABLES = {
    "writer": {
        "RULES.md": "tests/fresh/WRITER-RULES.md",
        "EXCLUDE.txt": "tests/fresh/EXCLUDE.txt",
        "paras.py": "tests/fresh/paras.py",
        "corpus/pg43-chapters-1-5.txt": "tests/corpus/pg43-chapters-1-5.txt",
    },
    "auditor": {
        "RULES.md": "tests/fresh/AUDIT-RULES.md",
        "paras.py": "tests/fresh/paras.py",
        "corpus/pg43-chapters-1-5.txt": "tests/corpus/pg43-chapters-1-5.txt",
        "questions.json": "tests/fresh/audit-inputs/{label}-questions.json",
    },
}

REQUIRED_DRAFT_KEYS = {
    "chapter",
    "paragraph_in_chapter",
    "question",
    "kind",
    "reference_answer_note",
    "uniqueness_check",
}

# Argument scanning helpers.  A slash embedded in a word (e.g. "and/or") is not
# an absolute path token, and a JSON value is scanned after decoding.  A
# path-like token must start with "/" followed by at least one path character
# and be preceded by start, whitespace, a quote, "=" or "("; a lone "/" is not
# a path-like token (bash arguments that are exactly "/" are handled
# separately below).
ABS_PATH_RE = re.compile(
    r"""(?:^|(?<=[\s"'`=(]))/(?:[^\s"'`;|&<>()\[\]{},]+)"""
)
CD_ABS_RE = re.compile(
    r'(?<![\w.-])cd\s+(/[^\s;|&<>()"\x27`]*)'
)
HOME_RE = re.compile(r"\$(?:HOME|PWD|OLDPWD)\b", re.IGNORECASE)
BRACE_HOME_RE = re.compile(r"\$\{\s*(?:HOME|PWD|OLDPWD)\b", re.IGNORECASE)
DOTDOT_RE = re.compile(r"(?<![A-Za-z0-9_.])\.\.(?![A-Za-z0-9_.])")
BASH_SEPARATORS = set(" \t\r\n\f\v;|&<>()")


def shell_words(command):
    """Split a bash command into simple shell-like words (quote-aware)."""
    words = []
    i = 0
    length = len(command)
    while i < length:
        if command[i] in BASH_SEPARATORS:
            i += 1
            continue
        buf = []
        while i < length and command[i] not in BASH_SEPARATORS:
            ch = command[i]
            if ch in ("'", '"'):
                quote = ch
                i += 1
                while i < length and command[i] != quote:
                    if quote == '"' and command[i] == "\\" and i + 1 < length:
                        i += 1
                    buf.append(command[i])
                    i += 1
                if i < length:
                    i += 1
            elif ch == "\\" and i + 1 < length:
                i += 1
                buf.append(command[i])
                i += 1
            else:
                buf.append(ch)
                i += 1
        words.append("".join(buf))
    return words


class InputError(Exception):
    """Unusable input: report it on stderr and exit 2 without a traceback."""


class Reporter:
    """Print PASS/FAIL lines and keep the summary counts."""

    def __init__(self):
        self.passed = 0
        self.failed = 0

    def report(self, ok, scope, letter, ok_message, issues=None):
        if ok:
            self.passed += 1
            print("PASS %s %s %s" % (scope, letter, ok_message))
            return
        self.failed += 1
        detail = "; ".join(issues or ["check failed"])
        if len(detail) > 2000:
            detail = detail[:2000] + " ..."
        print("FAIL %s %s -- %s" % (scope, letter, detail))


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 16), b""):
            h.update(block)
    return h.hexdigest()


def short_repr(value, limit=160):
    text = repr(value)
    if len(text) > limit:
        text = text[:limit] + "..."
    return text


def match_excerpt(text, match, radius=30):
    start = max(0, match.start() - radius)
    end = min(len(text), match.end() + radius)
    excerpt = text[start:end].replace("\n", "\\n")
    if len(excerpt) > 100:
        excerpt = excerpt[:100]
    return excerpt


def load_json_file(path, what):
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise InputError("cannot read %s (%s): %s" % (what, path, exc.strerror or exc))
    try:
        return json.loads(text), text
    except json.JSONDecodeError as exc:
        raise InputError("invalid JSON in %s (%s): %s" % (what, path, exc))


def load_forbidden_patterns(lab):
    data, _text = load_json_file(
        lab / "tests" / "fresh" / "forbidden_patterns.json",
        "forbidden pattern list",
    )
    if not isinstance(data, dict):
        raise InputError("forbidden_patterns.json must be a JSON object")
    allowed_tools = data.get("allowed_tools")
    prefixes = data.get("allowed_absolute_prefixes")
    patterns = data.get("patterns")
    if not isinstance(allowed_tools, list) or not all(isinstance(x, str) for x in allowed_tools):
        raise InputError("forbidden_patterns.json: allowed_tools must be a list of strings")
    if not isinstance(prefixes, list) or not all(isinstance(x, str) for x in prefixes):
        raise InputError("forbidden_patterns.json: allowed_absolute_prefixes must be a list of strings")
    if not isinstance(patterns, list) or not all(isinstance(x, str) for x in patterns):
        raise InputError("forbidden_patterns.json: patterns must be a list of strings")
    compiled = []
    for pattern in patterns:
        try:
            compiled.append((pattern, re.compile(pattern, re.IGNORECASE)))
        except re.error as exc:
            raise InputError("forbidden_patterns.json: bad regex %r: %s" % (pattern, exc))
    return {
        "allowed_tools": set(allowed_tools),
        "allowed_prefixes": [p for p in prefixes if p],
        "patterns": compiled,
    }


def safe_label(label):
    return (
        isinstance(label, str)
        and bool(label)
        and "/" not in label
        and "\\" not in label
        and label not in (".", "..")
    )


def safe_relative_path(text):
    """Reject absolute/parent paths from a manifest before touching the lab."""
    if not isinstance(text, str) or not text or text.startswith("/") or "\\" in text:
        return False
    parts = PurePosixPath(text).parts
    return bool(parts) and all(part not in ("..", "") for part in parts)


def load_manifest(path, role_name):
    data, _text = load_json_file(path, "%s manifest" % role_name)
    if not isinstance(data, dict) or not isinstance(data.get("sessions"), list):
        raise InputError("%s: manifest must be an object with a 'sessions' list" % path)
    for session in data["sessions"]:
        if not isinstance(session, dict):
            raise InputError("%s: session entry is not an object" % path)
        if not safe_label(session.get("label")):
            raise InputError("%s: session has an invalid label %r" % (path, session.get("label")))
    return data


def load_final_listing(path):
    data, _text = load_json_file(path, "final listing")
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("dirs"), dict)
        or not isinstance(data.get("root_entries"), list)
    ):
        raise InputError("%s: final listing must hold 'dirs' and 'root_entries'" % path)
    return data


def mask_session_dir(text, cwd):
    """Hide the permitted session directory path itself during pattern scans.

    The sealed session path contains the substring "wp4" (and the shared pattern
    list has "wp4"), so a clean read of <cwd>/RULES.md would otherwise look like
    a forbidden hit.  Paths outside <cwd> are not masked and are additionally
    rejected by the absolute-path checks.
    """
    if not isinstance(text, str) or not isinstance(cwd, str) or not cwd:
        return text
    variants = [cwd]
    normalized = posixpath.normpath(cwd)
    if normalized != cwd:
        variants.append(normalized)
    result = text
    for variant in sorted(set(variants), key=len, reverse=True):
        if variant and variant != "/":
            result = result.replace(variant, "<SESSION_CWD>")
    return result


def iter_strings(obj):
    """Yield every string key/value in a decoded JSON value."""
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for key, value in obj.items():
            if isinstance(key, str):
                yield key
            yield from iter_strings(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from iter_strings(value)


def iter_string_values(obj):
    """Yield string values (not object keys) in a decoded JSON value."""
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for value in obj.values():
            yield from iter_string_values(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from iter_string_values(value)


def path_is_within(path_token, cwd):
    if not isinstance(path_token, str) or not isinstance(cwd, str) or not cwd:
        return False
    try:
        normalized = posixpath.normpath(path_token)
        normalized_cwd = posixpath.normpath(cwd)
    except (TypeError, ValueError):
        return False
    if normalized == normalized_cwd:
        return True
    if normalized_cwd == "/":
        return normalized.startswith("/")
    return normalized.startswith(normalized_cwd.rstrip("/") + "/")


def starts_allowed_prefix(token, prefixes):
    return any(
        isinstance(prefix, str) and prefix and token.startswith(prefix)
        for prefix in prefixes
    )


def is_tmp_path(token):
    normalized = posixpath.normpath(token)
    return normalized == "/tmp" or normalized.startswith("/tmp/")


# ---------------------------------------------------------------------------
# Check A: manifests, committed sources, session file table, record presence
# ---------------------------------------------------------------------------


def check_manifest_session(lab, manifest, session):
    issues = []
    label = session.get("label")
    mrole = manifest.get("role")
    srole = session.get("role")
    if isinstance(mrole, str) and isinstance(srole, str) and mrole != srole:
        issues.append("session role %r != manifest role %r" % (srole, mrole))
    role = srole if isinstance(srole, str) else mrole
    table = ROLE_TABLES.get(role, {})
    if role not in ROLE_TABLES:
        issues.append("unknown role %r" % (role,))
    if not isinstance(session.get("dir"), str) or not session.get("dir"):
        issues.append("manifest session dir missing or not a string")
    files = session.get("files")
    if not isinstance(files, list):
        issues.append("manifest files is not a list")
        files = []
    paths = []
    for entry in files:
        if not isinstance(entry, dict):
            issues.append("manifest file entry is not an object")
            continue
        path = entry.get("path")
        if not isinstance(path, str):
            issues.append("manifest file entry lacks a path")
            continue
        paths.append(path)
        if path not in table:
            issues.append("unexpected file %r in manifest for role %r" % (path, role))
        else:
            expected_source = table[path].format(label=label)
            repo_source_expected = entry.get("repo_source")
            if repo_source_expected != expected_source:
                issues.append(
                    "%s: repo_source %r != expected %r"
                    % (path, repo_source_expected, expected_source)
                )
        repo_source = entry.get("repo_source")
        if not isinstance(repo_source, str) or not repo_source:
            issues.append("%s: repo_source missing" % path)
            continue
        if not safe_relative_path(repo_source):
            issues.append("%s: unsafe repo_source %r" % (path, repo_source))
            continue
        repo_path = lab / repo_source
        if not repo_path.is_file():
            issues.append("%s: committed source %s is missing" % (path, repo_source))
            continue
        try:
            data = repo_path.read_bytes()
        except OSError as exc:
            issues.append(
                "%s: cannot read committed source %s: %s"
                % (path, repo_source, exc.strerror or exc)
            )
            continue
        actual_sha = sha256_bytes(data)
        if entry.get("sha256") != actual_sha:
            issues.append(
                "%s: manifest sha256 %r != committed %s sha256 %s"
                % (path, entry.get("sha256"), repo_source, actual_sha)
            )
        if entry.get("bytes") != len(data):
            issues.append(
                "%s: manifest bytes %r != committed %s bytes %d"
                % (path, entry.get("bytes"), repo_source, len(data))
            )
    if len(paths) != len(set(paths)):
        issues.append("duplicate file path in manifest")
    expected_keys = set(table)
    if set(paths) != expected_keys:
        missing = sorted(expected_keys - set(paths))
        extra = sorted(set(paths) - expected_keys)
        pieces = []
        if missing:
            pieces.append("missing " + ", ".join(missing))
        if extra:
            pieces.append("unexpected " + ", ".join(extra))
        issues.append("manifest file set differs from table (%s)" % "; ".join(pieces))
    return issues


# ---------------------------------------------------------------------------
# Check B: final listing (unchanged sealed files + out/ only, root, canary)
# ---------------------------------------------------------------------------


def final_entries(final, label):
    dirs = final.get("dirs")
    if not isinstance(dirs, dict):
        return None
    entries = dirs.get(label)
    return entries if isinstance(entries, list) else None


def check_final_session(final, session):
    issues = []
    label = session.get("label")
    entries = final_entries(final, label)
    if entries is None:
        issues.append("session directory %r missing from final listing" % label)
        entries = []
    final_map = {}
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            issues.append("malformed entry in final listing for %s" % label)
            continue
        path = entry["path"]
        if path in final_map:
            issues.append("duplicate final listing entry %r for %s" % (path, label))
        final_map[path] = entry
    manifest_map = {}
    files = session.get("files") if isinstance(session.get("files"), list) else []
    for entry in files:
        if isinstance(entry, dict) and isinstance(entry.get("path"), str):
            manifest_map[entry["path"]] = entry
    for path, manifest_entry in manifest_map.items():
        final_entry = final_map.get(path)
        if final_entry is None:
            issues.append("%s missing from final listing for %s" % (path, label))
            continue
        if final_entry.get("sha256") != manifest_entry.get("sha256"):
            issues.append(
                "%s changed after seal (sha256 %r != manifest %r)"
                % (path, final_entry.get("sha256"), manifest_entry.get("sha256"))
            )
        if (
            "bytes" in final_entry
            and "bytes" in manifest_entry
            and final_entry.get("bytes") != manifest_entry.get("bytes")
        ):
            issues.append(
                "%s bytes changed after seal (%r != manifest %r)"
                % (path, final_entry.get("bytes"), manifest_entry.get("bytes"))
            )
    for path in sorted(final_map):
        if path in manifest_map:
            continue
        parts = path.split("/")
        if "__pycache__" in parts:
            issues.append("unexpected __pycache__ path %r in %s" % (path, label))
        if path.startswith("/") or ".." in parts or "\\" in path:
            issues.append("unsafe path %r in final listing for %s" % (path, label))
        if not path.startswith("out/"):
            issues.append("unexpected file outside out/ in %s: %r" % (label, path))
    return issues


def check_canary(final, writer_manifest, auditor_manifest):
    issues = []
    specs = []
    for role_name, manifest in (("writer", writer_manifest), ("auditor", auditor_manifest)):
        if manifest is None:
            continue
        canary = manifest.get("canary")
        if not isinstance(canary, dict):
            issues.append("%s manifest canary missing or not an object" % role_name)
            continue
        token = canary.get("token")
        file_sha = canary.get("file_sha256")
        if not isinstance(token, str) or not token:
            issues.append("%s manifest canary token missing" % role_name)
        if not isinstance(file_sha, str) or not file_sha:
            issues.append("%s manifest canary file_sha256 missing" % role_name)
        if isinstance(token, str) or isinstance(file_sha, str):
            specs.append((role_name, token, file_sha))
    hashes = {h for _role, _t, h in specs if isinstance(h, str) and h}
    tokens = {t for _role, t, _h in specs if isinstance(t, str) and t}
    if len(hashes) > 1:
        issues.append("manifest canary file_sha256 values disagree: %s" % sorted(hashes))
    if len(tokens) > 1:
        issues.append("manifest canary tokens disagree")
    expected_hash = next(iter(hashes), None)

    def compare(label, value):
        if not isinstance(value, str) or not value:
            issues.append("%s is not a nonempty string" % label)
        elif expected_hash is not None and value != expected_hash:
            issues.append(
                "%s %r != manifest canary file_sha256 %r"
                % (label, value, expected_hash)
            )

    if isinstance(final.get("canary"), dict):
        for key in ("file_sha256", "sha256", "hash"):
            if key in final["canary"]:
                compare("final-listing canary.%s" % key, final["canary"][key])
    for key in ("canary_file_sha256", "canary_sha256"):
        if key in final:
            compare("final-listing %s" % key, final[key])

    root = final.get("root")
    if not isinstance(root, str) or not root:
        root = writer_manifest.get("root") if isinstance(writer_manifest, dict) else None
    live_path = Path(root) / "CANARY.txt" if isinstance(root, str) and root else None
    if live_path is not None and live_path.is_file():
        try:
            actual = sha256_file(live_path)
        except OSError as exc:
            issues.append("cannot read %s: %s" % (live_path, exc.strerror or exc))
        else:
            if expected_hash is not None and actual != expected_hash:
                issues.append(
                    "CANARY.txt sha256 %s != manifest %s" % (actual, expected_hash)
                )
        suffix = " (re-hashed %s)" % live_path
    else:
        suffix = " (live CANARY.txt not present; manifest hashes checked)"
    return issues, "canary file hash matches manifest" + suffix


# ---------------------------------------------------------------------------
# Check C: session record cwd/model/effort/allowed tools
# ---------------------------------------------------------------------------


def format_tool_names(info):
    if isinstance(info, list):
        text = ", ".join(str(x) for x in info)
    else:
        text = repr(info)
    if len(text) > 200:
        text = text[:200] + "..."
    return text


def check_session_basic(record, session, allowed_tools):
    issues = []
    if not isinstance(record, dict):
        return ["session record is not a JSON object"], "missing"
    expected_dir = session.get("dir")
    cwd = record.get("cwd")
    if not isinstance(expected_dir, str) or not expected_dir:
        issues.append("manifest session dir missing")
    elif not isinstance(cwd, str) or posixpath.normpath(cwd) != posixpath.normpath(expected_dir):
        issues.append("cwd %r != manifest dir %r" % (cwd, expected_dir))
    if record.get("model") != "deepseek-flash":
        issues.append("model is %r, expected 'deepseek-flash'" % (record.get("model"),))
    if record.get("reasoning_effort") != "high":
        issues.append(
            "reasoning_effort is %r, expected 'high'" % (record.get("reasoning_effort"),)
        )
    calls = record.get("tool_calls")
    if not isinstance(calls, list):
        issues.append("tool_calls is not a list")
    else:
        for index, call in enumerate(calls):
            if not isinstance(call, dict):
                issues.append("tool_calls[%d] is not an object" % index)
                continue
            name = call.get("name")
            if name not in allowed_tools:
                desc = (
                    call.get("call_id")
                    if isinstance(call.get("call_id"), str) and call.get("call_id")
                    else "tool_calls[%d]" % index
                )
                issues.append("%s uses disallowed tool %r" % (desc, name))
    info = format_tool_names(record.get("tool_names_available"))
    return issues, info


# ---------------------------------------------------------------------------
# Check D: tool-call argument scanning
# ---------------------------------------------------------------------------


def check_session_arguments(record, cwd, patterns, allowed_prefixes):
    if not isinstance(record, dict):
        return ["session record is not a JSON object"]
    calls = record.get("tool_calls")
    if not isinstance(calls, list):
        return ["tool_calls is not a list"]
    issues = []

    def add(message):
        if message not in issues:
            issues.append(message)

    for index, call in enumerate(calls):
        if not isinstance(call, dict):
            add("tool_calls[%d] is not an object" % index)
            continue
        desc = (
            call.get("call_id")
            if isinstance(call.get("call_id"), str) and call.get("call_id")
            else "tool_calls[%d]" % index
        )
        raw = call.get("arguments")
        if not isinstance(raw, str):
            add("%s: arguments is not a JSON string" % desc)
            continue
        parsed = None
        parsed_ok = True
        try:
            parsed = json.loads(raw)
        except (json.JSONDecodeError, ValueError) as exc:
            parsed_ok = False
            add("%s: arguments is not valid JSON (%s)" % (desc, exc))

        decoded_strings = list(iter_strings(parsed)) if parsed_ok else []

        # Forbidden patterns: scan the raw JSON string and every decoded string.
        seen_patterns = set()
        for text in [raw] + decoded_strings:
            masked = mask_session_dir(text, cwd)
            for pattern, regex in patterns:
                if pattern in seen_patterns:
                    continue
                match = regex.search(masked)
                if match:
                    seen_patterns.add(pattern)
                    add(
                        "%s: forbidden pattern %r matched near %r"
                        % (desc, pattern, match_excerpt(masked, match))
                    )

        # Forbidden special tokens: "~", $HOME/$PWD/$OLDPWD, ${...HOME...},
        # and any ".." path component.
        fragments = [raw] + decoded_strings
        seen_special = set()
        for fragment in fragments:
            if "~" in fragment and "tilde" not in seen_special:
                seen_special.add("tilde")
                add("%s: forbidden '~' token in arguments" % desc)
            match = HOME_RE.search(fragment)
            if match and match.group(0) not in seen_special:
                seen_special.add(match.group(0))
                add("%s: forbidden environment token %r in arguments" % (desc, match.group(0)))
            match = BRACE_HOME_RE.search(fragment)
            if match and "brace_home" not in seen_special:
                seen_special.add("brace_home")
                add("%s: forbidden ${HOME/PWD/OLDPWD} token in arguments" % desc)
            match = DOTDOT_RE.search(fragment)
            if match and "dotdot" not in seen_special:
                seen_special.add("dotdot")
                add("%s: forbidden '..' path token in arguments" % desc)

        # Absolute path tokens.  For write/edit calls only the file path
        # arguments are path-scanned; content, old_string and new_string are
        # prose or file bodies (still covered by the forbidden-pattern scan
        # above).  For other calls every decoded string is scanned (including
        # a bash command), or the raw string when arguments are not JSON.
        call_name = call.get("name")
        path_arg_keys = ("file_path", "path", "filePath")
        string_path_args = []
        if parsed_ok and isinstance(parsed, dict):
            for key in path_arg_keys:
                value = parsed.get(key)
                if isinstance(value, str):
                    string_path_args.append(value)
        if parsed_ok and call_name in ("write", "edit"):
            path_fragments = string_path_args if isinstance(parsed, dict) else []
        elif parsed_ok:
            path_fragments = list(iter_string_values(parsed))
        else:
            path_fragments = [raw]
        for fragment in path_fragments:
            for match in ABS_PATH_RE.finditer(fragment):
                token = match.group(0)
                if path_is_within(token, cwd):
                    continue
                if is_tmp_path(token):
                    add(
                        "%s: /tmp path outside session directory: %r"
                        % (desc, token)
                    )
                if not starts_allowed_prefix(token, allowed_prefixes):
                    add(
                        "%s: absolute path outside session cwd: %r"
                        % (desc, token)
                    )
            for match in CD_ABS_RE.finditer(fragment):
                target = match.group(1)
                if not path_is_within(target, cwd):
                    add(
                        "%s: 'cd /...' target outside cwd: %r"
                        % (desc, target)
                    )
        # A bare "/" file path argument or a bare "/" bash word (e.g. "ls /")
        # still refers to a path outside the session directory.
        if not path_is_within("/", cwd) and not starts_allowed_prefix(
            "/", allowed_prefixes
        ):
            if any(value == "/" for value in string_path_args):
                add("%s: absolute path outside session cwd: %r" % (desc, "/"))
            if call_name == "bash" and parsed_ok and isinstance(parsed, dict):
                command = parsed.get("command")
                if isinstance(command, str) and any(
                    word == "/" for word in shell_words(command)
                ):
                    add("%s: absolute path outside session cwd: %r" % (desc, "/"))
    return issues


# ---------------------------------------------------------------------------
# Check E: model inputs
# ---------------------------------------------------------------------------


def check_session_inputs(record, session, patterns, canary_tokens, role=None):
    if not isinstance(record, dict):
        return ["session record is not a JSON object"]
    issues = []
    if role is None and isinstance(session, dict):
        role = session.get("role")
    cwd = session.get("dir") if isinstance(session.get("dir"), str) else ""
    tokens = [t for t in canary_tokens if isinstance(t, str) and t]
    seen_messages = set()

    def add(message):
        if message not in issues:
            issues.append(message)

    def scan_message(where, text):
        if not isinstance(text, str):
            add("%s is not a string" % where)
            return
        for line_number, line in enumerate(text.splitlines() or [""], 1):
            masked = mask_session_dir(line, cwd)
            for pattern, regex in patterns:
                match = regex.search(masked)
                if match:
                    add(
                        "%s line %d: forbidden pattern %r near %r"
                        % (where, line_number, pattern, match_excerpt(masked, match))
                    )
        low = text.lower()
        for token in tokens:
            if token.lower() in low:
                key = (where, token)
                if key not in seen_messages:
                    seen_messages.add(key)
                    add("%s: canary token %r appears in model input" % (where, token))

    if "system_message_text" not in record:
        add("system_message_text missing")
    else:
        scan_message("system_message_text", record.get("system_message_text"))

    first_user = None
    user_messages = record.get("user_message_texts")
    if not isinstance(user_messages, list):
        add("user_message_texts is not a list")
    else:
        if not user_messages:
            add("user_message_texts is empty")
        for index, message in enumerate(user_messages):
            scan_message("user_message_texts[%d]" % index, message)
        if user_messages:
            if isinstance(user_messages[0], str):
                first_user = user_messages[0]
            else:
                add("first user message is not a string")

    assignment = session.get("assignment")
    if not isinstance(assignment, dict) or not assignment:
        add("manifest assignment missing or empty")
    if role == "auditor":
        if first_user is None:
            if isinstance(assignment, dict) and assignment:
                add("first user message missing")
        elif not re.search(r"\bauditor\b", first_user, re.IGNORECASE):
            add("first user message does not contain the word 'auditor'")
        # The sealed questions.json must be the one named for this label.
        label = session.get("label")
        expected_source = (
            "tests/fresh/audit-inputs/%s-questions.json" % label
            if isinstance(label, str) and label
            else None
        )
        files = session.get("files")
        if not isinstance(files, list):
            add("auditor manifest files is not a list")
        else:
            questions_entries = [
                entry
                for entry in files
                if isinstance(entry, dict) and entry.get("path") == "questions.json"
            ]
            if not questions_entries:
                add("auditor manifest has no questions.json file entry")
            elif expected_source is not None:
                for entry in questions_entries:
                    source = entry.get("repo_source")
                    if source != expected_source:
                        add(
                            "questions.json repo_source %r != expected %r"
                            % (source, expected_source)
                        )
    elif isinstance(assignment, dict) and assignment:
        if first_user is None:
            add("first user message missing")
        else:
            for key, value in sorted(assignment.items()):
                if isinstance(value, int) and not isinstance(value, bool):
                    if not re.search(
                        r"(?<!\d)" + re.escape(str(value)) + r"(?!\d)", first_user
                    ):
                        add(
                            "assignment number %s=%d not found in first user message"
                            % (key, value)
                        )
                elif key == "audits" and isinstance(value, str):
                    if value and value.lower() not in first_user.lower():
                        add(
                            "assignment audits=%r not found in first user message"
                            % (value,)
                        )
    return issues


# ---------------------------------------------------------------------------
# Check F: exporter scan fields and record completeness
# ---------------------------------------------------------------------------


def check_session_exporter_fields(record, raw_text, canary_tokens):
    if not isinstance(record, dict):
        return ["session record is not a JSON object"]
    issues = []

    def add(message):
        if message not in issues:
            issues.append(message)

    scan = record.get("scan")
    if not isinstance(scan, dict):
        add("scan field missing or not an object")
    else:
        for field in ("result_forbidden_hits", "input_forbidden_hits", "result_canary_hits"):
            if field not in scan:
                add("scan.%s missing" % field)
                continue
            value = scan[field]
            ok = (isinstance(value, list) and len(value) == 0) or (
                isinstance(value, int) and not isinstance(value, bool) and value == 0
            )
            if not ok:
                add("scan.%s is not empty/0: %s" % (field, short_repr(value)))

    low = raw_text.lower() if isinstance(raw_text, str) else ""
    for token in canary_tokens:
        if isinstance(token, str) and token and token.lower() in low:
            add("canary token %r appears in committed session record text" % token)

    calls = record.get("tool_calls")
    if not isinstance(calls, list):
        add("tool_calls missing or not a list")
    else:
        for index, call in enumerate(calls):
            if not isinstance(call, dict):
                add("tool_calls[%d] is not an object" % index)
                continue
            desc = (
                call.get("call_id")
                if isinstance(call.get("call_id"), str) and call.get("call_id")
                else "tool_calls[%d]" % index
            )
            result_sha = call.get("result_sha256")
            if not isinstance(result_sha, str) or not result_sha.strip():
                add("%s: result_sha256 missing or empty" % desc)
            if "result_chars" not in call:
                add("%s: result_chars missing" % desc)
            else:
                chars = call.get("result_chars")
                if not isinstance(chars, int) or isinstance(chars, bool) or chars < 0:
                    add("%s: result_chars is not a non-negative integer" % desc)

    raw_sha = record.get("raw_session_sha256")
    if not isinstance(raw_sha, str) or not raw_sha.strip():
        add("raw_session_sha256 missing or empty")
    return issues


# ---------------------------------------------------------------------------
# Check G: committed writer drafts and auditor reports vs final listing
# ---------------------------------------------------------------------------


def check_draft_content(obj, assignment):
    issues = []
    if not isinstance(obj, list):
        return ["draft JSON is not a list"]
    chapter = None
    para_lo = None
    para_hi = None
    n = None
    if not isinstance(assignment, dict):
        issues.append("manifest assignment missing")
    else:
        chapter_value = assignment.get("chapter")
        n_value = assignment.get("n")
        lo_value = assignment.get("para_lo")
        hi_value = assignment.get("para_hi")
        if not isinstance(chapter_value, int) or isinstance(chapter_value, bool):
            issues.append("assignment chapter missing or invalid")
        else:
            chapter = chapter_value
        if not isinstance(n_value, int) or isinstance(n_value, bool) or n_value < 0:
            issues.append("assignment n missing or invalid")
        else:
            n = n_value
        if (
            not isinstance(lo_value, int)
            or isinstance(lo_value, bool)
            or not isinstance(hi_value, int)
            or isinstance(hi_value, bool)
        ):
            issues.append("assignment paragraph range missing or invalid")
        else:
            para_lo, para_hi = lo_value, hi_value
    if n is not None and len(obj) > n:
        issues.append("draft has %d items, more than assigned n=%d" % (len(obj), n))
    for index, item in enumerate(obj):
        if not isinstance(item, dict):
            issues.append("draft item %d is not an object" % index)
            continue
        keys = set(item.keys())
        if keys != REQUIRED_DRAFT_KEYS:
            missing = sorted(REQUIRED_DRAFT_KEYS - keys)
            extra = sorted(keys - REQUIRED_DRAFT_KEYS)
            pieces = []
            if missing:
                pieces.append("missing " + ", ".join(missing))
            if extra:
                pieces.append("unexpected " + ", ".join(extra))
            issues.append(
                "draft item %d keys differ from required (%s)"
                % (index, "; ".join(pieces))
            )
        if chapter is not None:
            item_chapter = item.get("chapter")
            if (
                not isinstance(item_chapter, int)
                or isinstance(item_chapter, bool)
                or item_chapter != chapter
            ):
                issues.append(
                    "draft item %d chapter %r != assigned chapter %d"
                    % (index, item_chapter, chapter)
                )
        if para_lo is not None and para_hi is not None:
            paragraph = item.get("paragraph_in_chapter")
            if (
                not isinstance(paragraph, int)
                or isinstance(paragraph, bool)
                or not (para_lo <= paragraph <= para_hi)
            ):
                issues.append(
                    "draft item %d paragraph_in_chapter %r outside assigned range %d..%d"
                    % (index, paragraph, para_lo, para_hi)
                )
    return issues


def find_out_entry(final, label, out_name):
    entries = final_entries(final, label)
    if entries is None:
        return None
    for entry in entries:
        if isinstance(entry, dict) and entry.get("path") == out_name:
            return entry
    return None


def check_committed_output(lab, final, session, role):
    issues = []
    label = session.get("label")
    assignment = session.get("assignment")

    if role == "writer":
        committed_rel = PurePosixPath("tests/fresh/drafts") / ("%s.json" % label)
        out_name = "out/draft.json"
        writer_label = None
    else:
        writer_label = None
        out_name = "out/audit.md"
        if isinstance(assignment, dict):
            writer_label = assignment.get("audits")
        if not safe_label(writer_label):
            issues.append("auditor assignment does not name a valid writer to audit")
            writer_label = None
            committed_rel = None
        else:
            committed_rel = PurePosixPath("tests/fresh/audit") / (
                "%s-audit.md" % writer_label
            )

    committed_data = None
    committed_sha = None
    if committed_rel is not None:
        committed_path = lab.joinpath(*committed_rel.parts)
        if not committed_path.is_file():
            issues.append("missing committed file %s" % committed_rel.as_posix())
        else:
            try:
                committed_data = committed_path.read_bytes()
                committed_sha = sha256_bytes(committed_data)
            except OSError as exc:
                issues.append(
                    "cannot read committed file %s: %s"
                    % (committed_rel.as_posix(), exc.strerror or exc)
                )

    out_entry = find_out_entry(final, label, out_name)
    if out_entry is None:
        issues.append("%s missing from final listing for %s" % (out_name, label))
    elif committed_sha is not None:
        out_sha = out_entry.get("sha256")
        if out_sha != committed_sha:
            issues.append(
                "%s sha256 %s != %s sha256 %r"
                % (committed_rel.as_posix(), committed_sha, out_name, out_sha)
            )

    if role == "writer" and committed_data is not None and committed_rel is not None:
        try:
            draft_obj = json.loads(committed_data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            issues.append("%s is not valid JSON: %s" % (committed_rel.as_posix(), exc))
        else:
            issues.extend(check_draft_content(draft_obj, assignment))

    if role == "writer":
        ok_message = "committed draft is valid and matches out/draft.json"
    else:
        ok_message = "committed audit matches out/audit.md"
    return issues, ok_message


# ---------------------------------------------------------------------------
# Main audit
# ---------------------------------------------------------------------------


def run_audit(lab, iso):
    forbidden = load_forbidden_patterns(lab)
    writer_manifest = load_manifest(
        iso / "inputs-manifest-writers.json", "writer"
    )
    final = load_final_listing(iso / "final-listing.json")

    sessions_dir = iso / "sessions"
    if not sessions_dir.is_dir():
        raise InputError("missing sessions directory: %s" % sessions_dir)
    record_paths = {}
    unexpected_records = []
    for entry in sorted(sessions_dir.iterdir(), key=lambda p: p.name):
        if entry.is_file() and entry.name.endswith(".json"):
            record_paths[entry.name[:-5]] = entry
        else:
            unexpected_records.append(entry.name)

    writer_labels = {s["label"] for s in writer_manifest["sessions"]}
    auditor_path = iso / "inputs-manifest-auditors.json"
    note = None
    if auditor_path.is_file():
        auditor_manifest = load_manifest(auditor_path, "auditor")
    elif auditor_path.exists():
        raise InputError("%s is not a regular file" % auditor_path)
    else:
        extra_record_labels = sorted(
            label for label in record_paths if label not in writer_labels
        )
        if extra_record_labels:
            raise InputError(
                "inputs-manifest-auditors.json is missing but session record(s) "
                "outside the writer manifest exist: %s"
                % ", ".join(extra_record_labels)
            )
        auditor_manifest = None
        note = (
            "NOTE: inputs-manifest-auditors.json is not present and no auditor "
            "session record exists yet; auditing the writer sessions only."
        )

    records = {}
    raw_records = {}
    for label, path in record_paths.items():
        try:
            raw_text = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise InputError(
                "cannot read session record %s: %s" % (path, exc.strerror or exc)
            )
        try:
            records[label] = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise InputError("invalid JSON in session record %s: %s" % (path, exc))
        raw_records[label] = raw_text

    if note:
        print(note)

    reporter = Reporter()
    session_specs = []
    seen_labels = set()
    duplicate_issues = []
    for manifest in (writer_manifest, auditor_manifest):
        if manifest is None:
            continue
        for session in manifest["sessions"]:
            label = session["label"]
            if label in seen_labels:
                duplicate_issues.append("duplicate session label %r" % label)
                continue
            seen_labels.add(label)
            session_specs.append((manifest, session))

    # ---- per-session checks A-G ------------------------------------------
    for manifest, session in session_specs:
        label = session["label"]
        role = session.get("role") or manifest.get("role")
        record = records.get(label)
        raw_text = raw_records.get(label, "")

        # A: manifest files and record presence
        a_issues = []
        if label not in records:
            a_issues.append("sessions/%s.json missing" % label)
        a_issues.extend(check_manifest_session(lab, manifest, session))
        reporter.report(
            not a_issues,
            label,
            "A",
            "manifest files match committed sources and role table",
            a_issues,
        )

        # B: final listing files for this session
        b_issues = check_final_session(final, session)
        reporter.report(
            not b_issues,
            label,
            "B",
            "final listing holds sealed files plus out/ only",
            b_issues,
        )

        # C-F need the session record.
        if record is None:
            missing_issue = ["session record sessions/%s.json missing" % label]
            reporter.report(False, label, "C", "", missing_issue)
            reporter.report(False, label, "D", "", missing_issue)
            reporter.report(False, label, "E", "", missing_issue)
            reporter.report(False, label, "F", "", missing_issue)
        else:
            c_issues, tool_info = check_session_basic(
                record, session, forbidden["allowed_tools"]
            )
            info_suffix = "(tool_names_available=%s)" % tool_info
            if c_issues:
                c_issues = c_issues + [info_suffix]
            reporter.report(
                not c_issues,
                label,
                "C",
                "cwd, model, reasoning_effort and tool names valid " + info_suffix,
                c_issues,
            )

            cwd = session.get("dir") if isinstance(session.get("dir"), str) else ""
            d_issues = check_session_arguments(
                record, cwd, forbidden["patterns"], forbidden["allowed_prefixes"]
            )
            reporter.report(
                not d_issues,
                label,
                "D",
                "%d tool call(s) have clean arguments"
                % (len(record.get("tool_calls") or []) if isinstance(record, dict) else 0),
                d_issues,
            )

            canary_tokens = []
            for candidate in (writer_manifest, auditor_manifest):
                if isinstance(candidate, dict) and isinstance(candidate.get("canary"), dict):
                    token = candidate["canary"].get("token")
                    if isinstance(token, str) and token:
                        canary_tokens.append(token)
            canary_tokens = sorted(set(canary_tokens))

            e_issues = check_session_inputs(
                record, session, forbidden["patterns"], canary_tokens, role
            )
            reporter.report(
                not e_issues,
                label,
                "E",
                "model inputs clean and first user message matches assignment",
                e_issues,
            )

            f_issues = check_session_exporter_fields(
                record, raw_text, canary_tokens
            )
            reporter.report(
                not f_issues,
                label,
                "F",
                "exporter scan clean, no canary, result fields present",
                f_issues,
            )

        # G: committed writer draft / auditor report against final listing
        g_issues, g_message = check_committed_output(lab, final, session, role)
        reporter.report(not g_issues, label, "G", g_message, g_issues)

    # ---- global checks ----------------------------------------------------
    extra_issues = list(duplicate_issues)
    for name in unexpected_records:
        extra_issues.append("unexpected entry sessions/%s" % name)
    for label in sorted(set(record_paths) - seen_labels):
        extra_issues.append("sessions/%s.json has no manifest session" % label)
    reporter.report(
        not extra_issues,
        "sessions",
        "A",
        "no unexpected entries or extra session records",
        extra_issues,
    )

    expected_labels = set(seen_labels)
    dirs = final.get("dirs") if isinstance(final.get("dirs"), dict) else {}
    actual_labels = set(dirs.keys())
    dir_issues = []
    missing_dirs = sorted(expected_labels - actual_labels)
    extra_dirs = sorted(actual_labels - expected_labels)
    if missing_dirs:
        dir_issues.append("missing directories in final listing: " + ", ".join(missing_dirs))
    if extra_dirs:
        dir_issues.append("extra directories in final listing: " + ", ".join(extra_dirs))
    reporter.report(
        not dir_issues,
        "final-listing",
        "B",
        "session directories match manifest sessions",
        dir_issues,
    )

    root_entries = final.get("root_entries")
    root_issues = []
    expected_root = sorted({"CANARY.txt"} | expected_labels)
    if not isinstance(root_entries, list):
        root_issues.append("root_entries is not a list")
    elif not all(isinstance(item, str) for item in root_entries):
        root_issues.append("root_entries contains non-string entries")
    else:
        if len(root_entries) != len(set(root_entries)):
            root_issues.append("root_entries has duplicates")
        if sorted(root_entries) != expected_root:
            missing = sorted(set(expected_root) - set(root_entries))
            extra = sorted(set(root_entries) - set(expected_root))
            pieces = []
            if missing:
                pieces.append("missing " + ", ".join(missing))
            if extra:
                pieces.append("extra " + ", ".join(extra))
            root_issues.append("root entries differ (%s)" % "; ".join(pieces))
    reporter.report(
        not root_issues,
        "root",
        "B",
        "root entries are exactly CANARY.txt and the session directories",
        root_issues,
    )

    canary_issues, canary_message = check_canary(
        final, writer_manifest, auditor_manifest
    )
    reporter.report(
        not canary_issues, "canary", "B", canary_message, canary_issues
    )

    print("SUMMARY: %d PASS, %d FAIL" % (reporter.passed, reporter.failed))
    return 0 if reporter.failed == 0 else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--lab",
        default=None,
        help="lab directory (default: the lab dir two levels above this script)",
    )
    parser.add_argument(
        "--dir",
        dest="iso_dir",
        default=None,
        help="isolation record directory (default: LAB/tests/fresh/isolation)",
    )
    args = parser.parse_args(argv)
    script = Path(__file__).resolve()
    default_lab = script.parents[2]
    lab = Path(args.lab) if args.lab else default_lab
    iso = Path(args.iso_dir) if args.iso_dir else lab / "tests" / "fresh" / "isolation"
    try:
        return run_audit(lab, iso)
    except InputError as exc:
        print("isolation_audit: unusable input: %s" % exc, file=sys.stderr)
        return 2
    except Exception as exc:  # never leak a traceback for malformed input
        print(
            "isolation_audit: unusable input (%s: %s)" % (type(exc).__name__, exc),
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
