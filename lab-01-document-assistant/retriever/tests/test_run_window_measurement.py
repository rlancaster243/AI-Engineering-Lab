"""Tests for retriever/run_window_measurement.py, written from lab01-wp4b-contract.md.

Standard library only. No network. The real model is never loaded or run:
model-directory modes use a fake LocalOnnxEmbedder patched into the driver
module, and offline modes use recorded vectors from a tiny synthetic store.
"""

import builtins
import contextlib
import copy
import hashlib
import io
import json
import math
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parents[2]
for _subdir in ("retriever", "store", "embedder", "eval"):
    _path = str(_LAB_DIR / _subdir)
    if _path not in sys.path:
        sys.path.insert(0, _path)

import harness  # noqa: E402  (import after sys.path setup)
import retriever  # noqa: E402
import store  # noqa: E402

DRIVER_PATH = _LAB_DIR / "retriever" / "run_window_measurement.py"
PREREG_PATH = _LAB_DIR / "docs" / "engineering" / "wp4b-preregistration.md"
PR4_RESULTS_PATH = (
    _LAB_DIR / "retriever" / "output" / "pg43-chapters-1-5.results.json"
)

# Clarification items 1-3 of lab01-wp4b-contract.md.
RULE_BULLET_PREFIXES = (
    "- Window size:",
    "- How the ranks merge:",
    "- Final ranking:",
)
ARTIFACT_FILENAMES = {
    "results": "wp4b.results.json",
    "tally": "wp4b.tally.txt",
    "report": "wp4b.report.md",
    "heldout_vectors": "wp4b.heldout-query-vectors.jsonl",
}
EXPECTED_REGENERATE_COMMANDS = [
    "python3 -B lab-01-document-assistant/retriever/"
    "run_window_measurement.py --model-dir DIR --out NEWDIR",
    "python3 -B lab-01-document-assistant/retriever/"
    "run_window_measurement.py --offline --out NEWDIR --vectors "
    "lab-01-document-assistant/retriever/output/wp4b/"
    "wp4b.heldout-query-vectors.jsonl",
    "diff -r NEWDIR lab-01-document-assistant/retriever/output/wp4b",
    "python3 -B lab-01-document-assistant/retriever/"
    "run_window_measurement.py --offline --check",
    "python3 -B lab-01-document-assistant/retriever/"
    "run_window_measurement.py --model-dir DIR --check",
]

SEEN_IDS = [f"Q{i:02d}" for i in range(1, 21)]
SEEN_ANSWERABLE = SEEN_IDS[:16]
HELDOUT_IDS = [f"H{i:02d}" for i in range(1, 31)]
ALL_IDS = SEEN_IDS + HELDOUT_IDS
DIM = 3 * len(ALL_IDS)
EMBEDDER_INFO = {
    "model_id": "fake/tiny-embedder",
    "revision": "deadbeef",
    "dim": DIM,
    "max_tokens": 100,
    "pooling": "mean",
    "normalized": True,
    "weights_sha256": hashlib.sha256(b"tiny-weights").hexdigest(),
    "tokenizer_sha256": hashlib.sha256(b"tiny-tokenizer").hexdigest(),
}


def _sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _round9(value):
    return float(f"{value:.9g}")


def rule_text_variants(prereg_path=PREREG_PATH):
    """Return the three WM-1 bullets of the prereg as (raw, marker-stripped).

    The three bullets are copied verbatim, joined with a newline.  Both the
    full Markdown bullet lines (with the leading "- ") and their text without
    the bullet marker are returned so the tests can accept either rendering
    while still requiring the exact verbatim text of all three bullets in
    order.
    """
    lines = Path(prereg_path).read_text(encoding="utf-8").splitlines()
    bullets = []
    for prefix in RULE_BULLET_PREFIXES:
        matches = [
            line
            for line in lines
            if line.startswith(prefix) or line.lstrip().startswith(prefix)
        ]
        if len(matches) != 1:
            raise AssertionError(
                f"expected exactly one WM-1 bullet starting {prefix!r} in "
                f"{prereg_path}, found {matches!r}"
            )
        bullets.append(matches[0].rstrip("\r"))
    raw = "\n".join(bullets)
    stripped_lines = []
    for line in bullets:
        marker = line.find("- ")
        stripped_lines.append(line[marker + 2 :] if marker != -1 else line)
    stripped = "\n".join(stripped_lines)
    return raw, stripped


def expected_rule_texts(prereg_path=PREREG_PATH):
    raw, stripped = rule_text_variants(prereg_path)
    return (raw,) if raw == stripped else (raw, stripped)


def _path_matches(path, target_abs):
    try:
        value = os.fspath(path)
    except TypeError:
        return False
    if isinstance(value, bytes):
        value = os.fsdecode(value)
    return os.path.abspath(value) == target_abs


@contextlib.contextmanager
def patch_io_primitives(driver_module, on_open=None, on_rename=None):
    """Patch file-open and file-rename primitives during a driver call.

    ``on_open(path, mode)`` is called before opening; ``on_rename(src, dst,
    opname)`` before renaming.  Either callback may raise OSError to inject a
    write failure.  Both builtins/io/os primitives and any same-object names
    imported into the driver module are patched.
    """
    real_builtin_open = builtins.open
    real_io_open = io.open
    real_os_open = os.open
    real_os_replace = os.replace
    real_os_rename = os.rename

    def make_open(real):
        def wrapper(file, *args, **kwargs):
            mode = args[0] if args else kwargs.get("mode", "r")
            if on_open is not None:
                on_open(file, mode)
            return real(file, *args, **kwargs)

        return wrapper

    def make_rename(real, opname):
        def wrapper(src, dst, *args, **kwargs):
            if on_rename is not None:
                on_rename(src, dst, opname)
            return real(src, dst, *args, **kwargs)

        return wrapper

    wrappers = {
        "builtin_open": make_open(real_builtin_open),
        "io_open": make_open(real_io_open),
        "os_open": make_open(real_os_open),
        "os_replace": make_rename(real_os_replace, "replace"),
        "os_rename": make_rename(real_os_rename, "rename"),
    }
    saved = []
    targets = [
        (builtins, "open", real_builtin_open, wrappers["builtin_open"]),
        (io, "open", real_io_open, wrappers["io_open"]),
        (os, "open", real_os_open, wrappers["os_open"]),
        (os, "replace", real_os_replace, wrappers["os_replace"]),
        (os, "rename", real_os_rename, wrappers["os_rename"]),
    ]
    real_by_name = {
        "builtin_open": real_builtin_open,
        "io_open": real_io_open,
        "os_open": real_os_open,
        "os_replace": real_os_replace,
        "os_rename": real_os_rename,
    }
    for name, value in list(vars(driver_module).items()):
        for key, real in real_by_name.items():
            if value is real:
                targets.append((driver_module, name, real, wrappers[key]))
                break
    try:
        for obj, name, _real, wrapper in targets:
            if hasattr(obj, name):
                saved.append((obj, name, getattr(obj, name)))
                setattr(obj, name, wrapper)
        yield
    finally:
        for obj, name, old_value in reversed(saved):
            setattr(obj, name, old_value)


@contextlib.contextmanager
def inject_write_error(driver_module, target_path, stage):
    """Inject an OSError while writing/renaming one artifact path.

    stage="temp_write" fails when the temporary ``<name>.tmp`` file is
    created/written (or renamed into existence); stage="rename" fails when
    the final artifact path is renamed into place.
    """
    target_abs = os.path.abspath(os.fspath(target_path))
    tmp_abs = target_abs + ".tmp"

    def on_open(path, mode):
        if _path_matches(path, tmp_abs):
            raise OSError("injected failure while writing temporary file")

    def on_rename(src, dst, opname):
        dst_abs = os.path.abspath(os.fsdecode(dst) if isinstance(dst, bytes) else dst)
        if stage == "temp_write" and dst_abs == tmp_abs:
            raise OSError("injected failure while creating temporary file")
        if stage == "rename" and dst_abs == target_abs:
            raise OSError("injected failure while renaming artifact into place")

    if stage not in ("temp_write", "rename"):
        raise AssertionError(f"unknown injection stage {stage!r}")
    with patch_io_primitives(
        driver_module,
        on_open=on_open if stage == "temp_write" else None,
        on_rename=on_rename,
    ):
        yield


@contextlib.contextmanager
def record_artifact_renames(driver_module, out_dir, events):
    """Record the final renames of the four WP-4b artifacts in ``out_dir``."""
    out_abs = os.path.abspath(os.fspath(out_dir))
    final_by_abs = {
        os.path.join(out_abs, name): key
        for key, name in ARTIFACT_FILENAMES.items()
    }

    def on_rename(src, dst, opname):
        dst_text = os.fsdecode(dst) if isinstance(dst, bytes) else os.fspath(dst)
        dst_abs = os.path.abspath(dst_text)
        key = final_by_abs.get(dst_abs)
        if key is not None:
            existing = {
                name
                for other in ARTIFACT_FILENAMES.values()
                for name in [other]
                if os.path.exists(os.path.join(out_abs, other))
            }
            events.append(
                {
                    "key": key,
                    "dst": os.path.basename(dst_abs),
                    "op": opname,
                    "final_already_present": existing,
                }
            )

    with patch_io_primitives(driver_module, on_rename=on_rename):
        yield


def require_driver(test_case):
    if not DRIVER_PATH.is_file():
        test_case.fail(
            f"IMPLEMENTATION MISSING: {DRIVER_PATH} does not exist yet "
            "(w14 owns retriever/run_window_measurement.py)"
        )
    try:
        import run_window_measurement
    except Exception as exc:  # noqa: BLE001 - report clearly
        test_case.fail(f"cannot import retriever/run_window_measurement.py: {exc}")
    return run_window_measurement


def require_heldout(test_case):
    try:
        import heldout
    except Exception as exc:  # noqa: BLE001
        test_case.fail(f"cannot import eval/heldout.py: {exc}")
    return heldout


# ---------------------------------------------------------------------------
# Synthetic workspace


def _scenario_kinds(scenario):
    if scenario == "fail":
        seen_kinds = {
            "Q01": "hit", "Q02": "hit", "Q03": "hit", "Q04": "hit",
            "Q05": "miss", "Q06": "rise", "Q07": "rise", "Q08": "miss",
            "Q09": "hit", "Q10": "miss", "Q11": "miss", "Q12": "hit",
            "Q13": "rise", "Q14": "hit", "Q15": "miss", "Q16": "miss",
        }
        heldout_kinds = {}
        for i in range(1, 31):
            qid = f"H{i:02d}"
            if i <= 10:
                heldout_kinds[qid] = "hit"
            elif i <= 15:
                heldout_kinds[qid] = "rise"
            elif i <= 17:
                heldout_kinds[qid] = "drop"
            else:
                heldout_kinds[qid] = "miss"
    elif scenario == "pass":
        seen_kinds = {
            "Q01": "hit", "Q02": "hit", "Q03": "hit", "Q04": "hit",
            "Q05": "miss", "Q06": "rise", "Q07": "rise", "Q08": "miss",
            "Q09": "hit", "Q10": "rise", "Q11": "rise", "Q12": "hit",
            "Q13": "rise", "Q14": "hit", "Q15": "hit", "Q16": "miss",
        }
        heldout_kinds = {}
        for i in range(1, 31):
            qid = f"H{i:02d}"
            if i <= 15:
                heldout_kinds[qid] = "hit"
            elif i <= 23:
                heldout_kinds[qid] = "rise"
            else:
                heldout_kinds[qid] = "miss"
    else:
        raise AssertionError(f"unknown scenario {scenario!r}")
    return seen_kinds, heldout_kinds


EXPECTED_COUNTS = {
    "fail": {
        "seen_baseline_hits": 7,
        "seen_window_hits": 10,
        "heldout_baseline_hits": 12,
        "heldout_window_hits": 15,
        "predictions": {
            "Q06": True, "Q07": True, "Q10": False, "Q11": False,
            "Q13": True, "Q05": True, "Q08": True, "Q04": True,
            "Q14": True,
            "seen_tally_9_11": True,
            "seen_bar_reached": True,
            "heldout_baseline_rate": False,
            "heldout_window_ge_baseline": True,
            "heldout_window_lt_23": True,
        },
    },
    "pass": {
        "seen_baseline_hits": 8,
        "seen_window_hits": 13,
        "heldout_baseline_hits": 15,
        "heldout_window_hits": 23,
        "predictions": {
            "Q06": True, "Q07": True, "Q10": True, "Q11": True,
            "Q13": True, "Q05": True, "Q08": True, "Q04": True,
            "Q14": True,
            "seen_tally_9_11": False,
            "seen_bar_reached": False,
            "heldout_baseline_rate": True,
            "heldout_window_ge_baseline": True,
            "heldout_window_lt_23": False,
        },
    },
}


def make_workspace(base, scenario):
    base = Path(base)
    base.mkdir(parents=True, exist_ok=True)
    seen_kinds, heldout_kinds = _scenario_kinds(scenario)
    coords = {
        qid: (3 * index, 3 * index + 1, 3 * index + 2)
        for index, qid in enumerate(ALL_IDS)
    }

    def coord_vector(qid, main=0.0, gold=0.0, block=0.0):
        vector = [0.0] * DIM
        main_i, gold_i, block_i = coords[qid]
        vector[main_i] = float(main)
        vector[gold_i] = float(gold)
        vector[block_i] = float(block)
        return vector

    def query_vector(qid, kind):
        if kind == "drop":
            return coord_vector(qid, main=1.0, block=0.5)
        return coord_vector(qid, main=1.0)

    records = []
    section_counter = [0]
    line_counter = [1]
    gold_records = {}

    def new_section():
        section_counter[0] += 1
        number = section_counter[0]
        return number, f"Section {number}"

    def add_record(qid, vector, ordinal, section, text):
        line_start = line_counter[0]
        line_end = line_start + 1
        line_counter[0] += 2
        record_id = f"syn:{section[0]:02d}:{ordinal:03d}"
        record = {
            "id": record_id,
            "source_id": "syn",
            "source": "synthetic.txt",
            "section": {"number": section[0], "title": section[1]},
            "ordinal": ordinal,
            "line_start": line_start,
            "line_end": line_end,
            "text": text,
            "text_sha256": _sha256_text(text),
            "word_count": len(text.split()),
            "tokens": len(text.split()),
            "vector": vector,
        }
        records.append(record)
        return record

    def build_question_chunks(qid, kind):
        gold_text = f"Gold passage text for {qid}."
        if kind == "hit":
            section = new_section()
            gold_records[qid] = add_record(
                qid, coord_vector(qid, main=1.0), 1, section, gold_text
            )
        elif kind == "miss":
            section = new_section()
            gold_records[qid] = add_record(
                qid, coord_vector(qid, gold=1.0), 1, section, gold_text
            )
            for _k in range(1, 5):
                add_record(
                    qid, coord_vector(qid, main=1.0), 1,
                    new_section(), f"Chunk blocker for {qid} #{_k} text.",
                )
        elif kind == "rise":
            section = new_section()
            gold_records[qid] = add_record(
                qid, coord_vector(qid, gold=1.0), 1, section, gold_text
            )
            add_record(
                qid, coord_vector(qid, main=1.0), 2,
                section, f"Chunk neighbour for {qid} text.",
            )
            for k in range(1, 4):
                blk_section = new_section()
                add_record(
                    qid, coord_vector(qid, main=1.0), 1,
                    blk_section, f"Chunk blocker {k} for {qid} text.",
                )
                add_record(
                    qid, coord_vector(qid, main=-1.0), 2,
                    blk_section, f"Chunk partner {k} for {qid} text.",
                )
        elif kind == "drop":
            section = new_section()
            gold_records[qid] = add_record(
                qid, coord_vector(qid, main=1.0), 1, section, gold_text
            )
            add_record(
                qid, coord_vector(qid, main=-1.0), 2,
                section, f"Chunk neighbour for {qid} text.",
            )
            for k in range(1, 5):
                add_record(
                    qid, coord_vector(qid, block=1.0), 1,
                    new_section(), f"Chunk blocker {k} for {qid} text.",
                )
        else:
            raise AssertionError(f"unknown kind {kind!r}")

    for qid in SEEN_ANSWERABLE:
        build_question_chunks(qid, seen_kinds[qid])
    for qid in HELDOUT_IDS:
        build_question_chunks(qid, heldout_kinds[qid])

    store_dir = base / "tiny.store"
    store.write_store(str(store_dir), records, EMBEDDER_INFO)
    manifest = json.loads(
        (store_dir / "manifest.json").read_text(encoding="utf-8")
    )

    seen_questions = []
    seen_vector_items = []
    for qid in SEEN_IDS:
        answerable = qid in SEEN_ANSWERABLE
        if answerable:
            kind = seen_kinds[qid]
            question_text = f"Synthetic question {qid}?"
            gold = gold_records[qid]
            gold_passage = {
                "book": "Tiny synthetic",
                "chapter": 1,
                "paragraph_in_chapter": int(qid[1:]),
                "line_start": gold["line_start"],
                "line_end": gold["line_end"],
                "text": gold["text"],
            }
            question = {
                "id": qid,
                "answerable": True,
                "question": question_text,
                "gold_passage": gold_passage,
            }
        else:
            kind = "unanswerable"
            question_text = f"Synthetic unanswerable {qid}?"
            question = {
                "id": qid,
                "answerable": False,
                "question": question_text,
                "gold_passage": None,
            }
        seen_questions.append(question)
        seen_vector_items.append(
            (qid, question_text, query_vector(qid, kind))
        )
    seen_test_set = {
        "test_set_id": "synthetic-seen-set",
        "work_packet": "WP-4",
        "questions": seen_questions,
    }
    seen_set_path = base / "test-set.json"
    seen_bytes = (
        json.dumps(seen_test_set, indent=1, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    seen_set_path.write_bytes(seen_bytes)

    heldout_questions = []
    heldout_vector_items = []
    for qid in HELDOUT_IDS:
        kind = heldout_kinds[qid]
        question_text = f"Synthetic heldout question {qid}?"
        gold = gold_records[qid]
        gold_passage = {
            "book": "Tiny synthetic",
            "chapter": 1,
            "paragraph_in_chapter": int(qid[1:]),
            "line_start": gold["line_start"],
            "line_end": gold["line_end"],
            "text": gold["text"],
        }
        question = {
            "id": qid,
            "answerable": True,
            "question": question_text,
            "gold_passage": gold_passage,
            "gold_chunk_id": gold["id"],
        }
        heldout_questions.append(question)
        heldout_vector_items.append(
            (qid, question_text, query_vector(qid, kind))
        )
    heldout_test_set = {
        "test_set_id": "synthetic-heldout-set",
        "work_packet": "WP-4",
        "questions": heldout_questions,
    }
    heldout_set_path = base / "test-set-heldout.json"
    heldout_bytes = (
        json.dumps(heldout_test_set, indent=1, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    heldout_set_path.write_bytes(heldout_bytes)

    seen_vectors_path = base / "seen.query-vectors.jsonl"
    retriever.write_query_vectors(str(seen_vectors_path), seen_vector_items)
    heldout_vectors_path = base / "heldout-query-vectors.jsonl"
    retriever.write_query_vectors(
        str(heldout_vectors_path), heldout_vector_items
    )

    model_vectors = {}
    for record in records:
        model_vectors[record["text"]] = list(record["vector"])
    for qid, question_text, vector in seen_vector_items:
        model_vectors[question_text] = list(vector)
    for qid, question_text, vector in heldout_vector_items:
        model_vectors[question_text] = list(vector)

    fake_model_dir = base / "fake-model"
    fake_model_dir.mkdir()
    pr4_ref_dir = base / "pr4-reference"
    pr4_ref_dir.mkdir()
    prereg_path = base / "wp4b-preregistration.md"
    prereg_path.write_bytes(PREREG_PATH.read_bytes())

    return {
        "base": base,
        "scenario": scenario,
        "store_dir": store_dir,
        "seen_set_path": seen_set_path,
        "heldout_set_path": heldout_set_path,
        "seen_vectors_path": seen_vectors_path,
        "heldout_vectors_path": heldout_vectors_path,
        "seen_bytes": seen_bytes,
        "heldout_bytes": heldout_bytes,
        "seen_test_set": seen_test_set,
        "heldout_test_set": heldout_test_set,
        "seen_vector_items": seen_vector_items,
        "heldout_vector_items": heldout_vector_items,
        "manifest": manifest,
        "records": records,
        "model_vectors": model_vectors,
        "fake_model_dir": fake_model_dir,
        "pr4_ref_dir": pr4_ref_dir,
        "prereg_path": prereg_path,
        "baseline_results_path": base / "pr4-baseline.results.json",
        "coords": coords,
    }


def write_seen_perturbed_mapping(workspace):
    """Fake model vectors for seen questions: close to recorded but not equal."""
    mapping = dict(workspace["model_vectors"])
    for qid, question_text, vector in workspace["seen_vector_items"]:
        perturbed = list(vector)
        gold_index = workspace["coords"][qid][1]
        perturbed[gold_index] = 0.0005
        mapping[question_text] = perturbed
    return mapping


# ---------------------------------------------------------------------------
# Driver option discovery and monkeypatching helpers


def _collect_option_help(driver_module):
    options = {}
    parser_func = getattr(driver_module, "_build_parser", None)
    if callable(parser_func):
        try:
            parser = parser_func()
            for action in parser._actions:
                for option in action.option_strings:
                    options[option] = action.help or ""
        except Exception:  # noqa: BLE001 - fall back to source scan
            options = {}
    if not options:
        try:
            source = Path(driver_module.__file__).read_text(encoding="utf-8")
        except OSError:
            source = ""
        for line in source.splitlines():
            for option in re.findall(r'["\'](--[A-Za-z0-9_-]+)["\']', line):
                options.setdefault(option, line.strip())
    return options


def discover_flags(driver_module):
    options = _collect_option_help(driver_module)

    def exact(candidates):
        for candidate in candidates:
            if candidate in options:
                return candidate
        return None

    def find(predicate):
        for option, help_text in options.items():
            if predicate(option.lower(), (help_text or "").lower()):
                return option
        return None

    store_flag = exact(
        ["--store", "--store-dir", "--store-path", "--store_dir"]
    ) or find(
        lambda o, h: "store" in o and "result" not in o and "baseline" not in o
    )
    seen_flag = exact(
        [
            "--seen-set",
            "--seen-test-set",
            "--seen",
            "--test-set",
            "--seen_set",
        ]
    ) or find(
        lambda o, h: "seen" in o
        and "vector" not in o
        and "query" not in o
        and "held" not in o
    )
    heldout_flag = exact(
        ["--heldout-set", "--held-out-set", "--heldout", "--held-out"]
    ) or find(
        lambda o, h: ("heldout" in o or "held-out" in o or "held_out" in o)
        and "vector" not in o
        and "query" not in o
    )
    seen_vectors_flag = exact(
        [
            "--seen-vectors",
            "--seen-query-vectors",
            "--seen-vector-file",
            "--recorded-query-vectors",
            "--query-vectors",
        ]
    ) or find(
        lambda o, h: ("seen" in o or "recorded" in o)
        and ("vector" in o or "query" in o)
        and "held" not in o
    )
    heldout_vectors_flag = exact(["--vectors"]) or find(
        lambda o, h: ("vector" in o or "query" in o)
        and ("heldout" in o or "held-out" in o or "held_out" in o)
        and "seen" not in o
    )
    out_flag = exact(
        ["--out", "--out-dir", "--outdir", "--output-dir", "--output_dir"]
    )
    if seen_vectors_flag is None:
        for option in options:
            low = option.lower()
            if (
                option != heldout_vectors_flag
                and option not in {store_flag, seen_flag, heldout_flag, out_flag}
                and ("vector" in low or "query" in low)
            ):
                seen_vectors_flag = option
                break
    prereg_flag = exact(
        ["--prereg", "--prereg-path", "--preregistration", "--prereg-file"]
    ) or find(lambda o, h: "prereg" in o or "pre-reg" in o)
    protected = {
        store_flag,
        seen_flag,
        heldout_flag,
        seen_vectors_flag,
        heldout_vectors_flag,
        out_flag,
        prereg_flag,
        "--model-dir",
        "--offline",
        "--check",
    }
    baseline_flag = None
    for option, help_text in options.items():
        if option in protected:
            continue
        low = option.lower()
        help_low = (help_text or "").lower()
        if "vector" in low:
            continue
        if (
            "baseline" in low
            or "pr4" in low
            or "pr-4" in low
            or "reference" in low
            or "baseline" in help_low
            or "pr #4" in help_low
            or "pr4" in help_low
        ):
            baseline_flag = option
            break
    return {
        "store": store_flag,
        "seen_set": seen_flag,
        "heldout_set": heldout_flag,
        "seen_vectors": seen_vectors_flag,
        "heldout_vectors": heldout_vectors_flag,
        "out": out_flag,
        "prereg": prereg_flag,
        "baseline": baseline_flag,
    }


@contextlib.contextmanager
def patch_driver_defaults(
    driver_module, workspace, out_dir=None, baseline_results_path=None
):
    changes = []
    for name, value in list(vars(driver_module).items()):
        if not isinstance(value, str):
            continue
        new_value = None
        if "test-set-heldout.json" in value:
            new_value = str(workspace["heldout_set_path"])
        elif "test-set.json" in value:
            new_value = str(workspace["seen_set_path"])
        elif "pg43-chapters-1-5.store" in value or value.endswith(".store"):
            new_value = str(workspace["store_dir"])
        elif "query-vectors.jsonl" in value and "wp4b" not in value:
            new_value = str(workspace["seen_vectors_path"])
        elif "wp4b-preregistration.md" in value and workspace.get(
            "prereg_path"
        ):
            new_value = str(workspace["prereg_path"])
        elif baseline_results_path and (
            "pg43-chapters-1-5.results.json" in value
            or (
                (
                    "pr4" in name.lower()
                    or "baseline" in name.lower()
                    or "reference" in name.lower()
                )
                and value.endswith(".results.json")
            )
        ):
            new_value = str(baseline_results_path)
        elif out_dir is not None and (
            "output/wp4b" in value.replace("\\", "/")
            or (
                "out_dir" in name.lower()
                and "wp4b" in value
            )
        ):
            new_value = str(out_dir)
        if new_value is not None and new_value != value:
            changes.append((name, value))
            setattr(driver_module, name, new_value)
    if baseline_results_path:
        # A driver that keeps a PR #4 output *directory* constant: put the
        # synthetic baseline under the conventional file name in a temp dir.
        target_name = "pg43-chapters-1-5.results.json"
        ref_file = workspace["pr4_ref_dir"] / target_name
        if not ref_file.exists():
            ref_file.write_text(
                Path(baseline_results_path).read_text(encoding="utf-8"),
                encoding="utf-8",
            )
        seen_copy = workspace["pr4_ref_dir"] / "pg43-chapters-1-5.query-vectors.jsonl"
        if not seen_copy.exists():
            seen_copy.write_bytes(workspace["seen_vectors_path"].read_bytes())
        for name, value in list(vars(driver_module).items()):
            if not isinstance(value, str):
                continue
            low_name = name.lower()
            normalized_value = value.replace("\\", "/").rstrip("/")
            if (
                not value.endswith(".json")
                and "wp4b" not in normalized_value
                and (
                    (
                        "pr4" in low_name
                        or "baseline" in low_name
                        or "reference" in low_name
                    )
                    and ("output" in normalized_value or normalized_value.endswith("output"))
                    or normalized_value.endswith("retriever/output")
                )
            ):
                changes.append((name, value))
                setattr(driver_module, name, str(workspace["pr4_ref_dir"]))
    try:
        yield
    finally:
        for name, old_value in reversed(changes):
            setattr(driver_module, name, old_value)


def make_fake_model_class(mapping, info=EMBEDDER_INFO, calls=None):
    if calls is None:
        calls = []

    class FakeLocalOnnxEmbedder:
        def __init__(self, model_dir=None, *args, **kwargs):
            self.model_dir = (
                os.fspath(model_dir) if model_dir is not None else None
            )
            self.model_id = info["model_id"]
            self.revision = info["revision"]
            self.dim = info["dim"]
            self.max_tokens = info["max_tokens"]
            self.pooling = info["pooling"]
            self.normalized = info["normalized"]
            self.weights_sha256 = info["weights_sha256"]
            self.tokenizer_sha256 = info["tokenizer_sha256"]

        def info(self):
            return dict(info)

        def embed(self, text):
            calls.append(text)
            if text not in mapping:
                raise AssertionError(
                    f"fake model asked to embed unexpected text {text!r}"
                )
            return list(mapping[text])

    FakeLocalOnnxEmbedder.calls = calls
    return FakeLocalOnnxEmbedder


@contextlib.contextmanager
def patch_fake_local_onnx(driver_module, fake_class):
    import embedder as embedder_module

    targets = [(embedder_module, "LocalOnnxEmbedder")]
    real_class = embedder_module.LocalOnnxEmbedder
    for name, value in list(vars(driver_module).items()):
        if value is real_class:
            targets.append((driver_module, name))
    saved = []
    for target_obj, name in targets:
        if hasattr(target_obj, name):
            saved.append((target_obj, name, getattr(target_obj, name)))
            setattr(target_obj, name, fake_class)
    try:
        yield
    finally:
        for target_obj, name, old_value in reversed(saved):
            setattr(target_obj, name, old_value)


def call_driver_main(driver_module, argv):
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = driver_module.main(list(argv))
        except SystemExit as exc:
            if isinstance(exc.code, int):
                code = exc.code
            elif exc.code is None:
                code = 0
            else:
                code = 1
    if code is None:
        code = 0
    return code, out.getvalue(), err.getvalue()


def build_args(
    workspace,
    flags,
    out_dir,
    mode,
    check=False,
    use_vectors=True,
    baseline_results_path=None,
):
    args = []
    if flags.get("store"):
        args += [flags["store"], str(workspace["store_dir"])]
    if flags.get("seen_set"):
        args += [flags["seen_set"], str(workspace["seen_set_path"])]
    if flags.get("heldout_set"):
        args += [flags["heldout_set"], str(workspace["heldout_set_path"])]
    if flags.get("seen_vectors"):
        args += [flags["seen_vectors"], str(workspace["seen_vectors_path"])]
    if flags.get("out"):
        args += [flags["out"], str(out_dir)]
    if flags.get("prereg") and workspace.get("prereg_path"):
        args += [flags["prereg"], str(workspace["prereg_path"])]
    if baseline_results_path and flags.get("baseline"):
        args += [flags["baseline"], str(baseline_results_path)]
    if use_vectors and flags.get("heldout_vectors"):
        args += [
            flags["heldout_vectors"],
            str(workspace["heldout_vectors_path"]),
        ]
    if mode == "offline":
        args.append("--offline")
    elif mode == "model":
        args += ["--model-dir", str(workspace["fake_model_dir"])]
    else:
        raise AssertionError(f"unknown mode {mode!r}")
    if check:
        args.append("--check")
    return args


def run_driver(
    driver_module,
    workspace,
    flags,
    out_dir,
    mode,
    check=False,
    use_vectors=True,
    baseline_results_path=None,
    fake_class=None,
):
    argv = build_args(
        workspace,
        flags,
        out_dir,
        mode,
        check=check,
        use_vectors=use_vectors,
        baseline_results_path=baseline_results_path,
    )
    with contextlib.ExitStack() as stack:
        stack.enter_context(
            patch_driver_defaults(
                driver_module,
                workspace,
                out_dir=out_dir,
                baseline_results_path=baseline_results_path,
            )
        )
        if fake_class is not None:
            stack.enter_context(
                patch_fake_local_onnx(driver_module, fake_class)
            )
        return call_driver_main(driver_module, argv)


def artifact_paths(out_dir):
    out_dir = Path(out_dir)
    return {
        "results": out_dir / "wp4b.results.json",
        "tally": out_dir / "wp4b.tally.txt",
        "report": out_dir / "wp4b.report.md",
        "heldout_vectors": out_dir / "wp4b.heldout-query-vectors.jsonl",
    }


def snapshot_tree(root):
    root = Path(root)
    snapshot = {}
    if not root.exists():
        return snapshot
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if path.is_dir():
            snapshot[rel + "/"] = "dir"
        else:
            snapshot[rel] = _sha256_bytes(path.read_bytes())
    return snapshot


def ensure_baseline_reference(workspace, out_dir):
    results_path = artifact_paths(out_dir)["results"]
    results = json.loads(results_path.read_text(encoding="utf-8"))
    baseline = results["seen"]["baseline"]
    workspace["baseline_results_path"].write_text(
        harness.dump_results(baseline), encoding="utf-8"
    )
    ref_file = workspace["pr4_ref_dir"] / "pg43-chapters-1-5.results.json"
    ref_file.write_text(harness.dump_results(baseline), encoding="utf-8")
    seen_copy = (
        workspace["pr4_ref_dir"] / "pg43-chapters-1-5.query-vectors.jsonl"
    )
    seen_copy.write_bytes(workspace["seen_vectors_path"].read_bytes())


def walk_values(obj):
    if isinstance(obj, dict):
        for value in obj.values():
            yield from walk_values(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from walk_values(value)
    else:
        yield obj


def find_rule_text(meta):
    candidates = [
        value
        for value in walk_values(meta)
        if isinstance(value, str) and len(value) >= 60
    ]
    for candidate in candidates:
        low = candidate.lower()
        if "window" in low or "ordinal" in low or "wm-1" in low:
            return candidate
    return None


# ---------------------------------------------------------------------------
# Tests


class DriverAtomicWriteTests(unittest.TestCase):
    """Clarification item 1: all-or-nothing artifact writes."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self.driver = require_driver(self)
        self.flags = discover_flags(self.driver)
        self.workspace = make_workspace(self.base / "atomic-ws", "fail")

    def _run(self, out_dir, mode, io_ctx=None, fake_class=None):
        argv = build_args(
            self.workspace,
            self.flags,
            out_dir,
            mode,
            check=False,
            use_vectors=True,
        )
        with contextlib.ExitStack() as stack:
            stack.enter_context(
                patch_driver_defaults(
                    self.driver,
                    self.workspace,
                    out_dir=out_dir,
                )
            )
            if fake_class is not None:
                stack.enter_context(
                    patch_fake_local_onnx(self.driver, fake_class)
                )
            if io_ctx is not None:
                stack.enter_context(io_ctx)
            return call_driver_main(self.driver, argv)

    def _fake(self, mode):
        if mode == "model":
            return make_fake_model_class(self.workspace["model_vectors"])
        return None

    def test_injected_oserror_on_each_write_leaves_dir_unchanged_and_rerun_allowed(self):
        for mode in ("offline", "model"):
            for stage in ("temp_write", "rename"):
                for artifact in ("heldout_vectors", "tally", "report", "results"):
                    label = f"{mode}-{stage}-{artifact}"
                    with self.subTest(case=label):
                        out_dir = self.workspace["base"] / f"inject-{label}"
                        out_dir.mkdir()
                        sentinel = out_dir / "existing-marker.txt"
                        sentinel.write_text("keep me\n", encoding="utf-8")
                        before = snapshot_tree(out_dir)
                        target = artifact_paths(out_dir)[artifact]
                        ctx = inject_write_error(
                            self.driver, target, stage
                        )
                        code, out, err = self._run(
                            out_dir,
                            mode,
                            io_ctx=ctx,
                            fake_class=self._fake(mode),
                        )
                        self.assertEqual(
                            code,
                            3,
                            msg=f"{label}: injected OSError must exit 3: "
                            f"stdout={out!r} stderr={err!r}",
                        )
                        self.assertNotIn("Traceback", out + err)
                        self.assertTrue(
                            (out + err).strip(),
                            msg=f"{label}: the error must be printed",
                        )
                        self.assertEqual(
                            snapshot_tree(out_dir),
                            before,
                            msg=f"{label}: failed write must leave the "
                            "output directory exactly as before",
                        )
                        self.assertFalse(
                            (out_dir / "wp4b.results.json").exists(),
                            msg=f"{label}: results.json must not exist",
                        )
                        self.assertFalse(
                            any(
                                path.name.endswith(".tmp")
                                for path in out_dir.iterdir()
                            ),
                            msg=f"{label}: .tmp files must be removed",
                        )
                        # The once-guard keys on results.json, which is absent,
                        # so a rerun into the same directory must be allowed.
                        code2, out2, err2 = self._run(
                            out_dir,
                            mode,
                            fake_class=self._fake(mode),
                        )
                        self.assertEqual(
                            code2,
                            1,
                            msg=f"{label}: rerun after failed write must be "
                            f"allowed (exit 1 for the fail scenario): "
                            f"stdout={out2!r} stderr={err2!r}",
                        )
                        self.assertNotIn("Traceback", out2 + err2)
                        self.assertEqual(
                            sorted(path.name for path in out_dir.iterdir()),
                            sorted(
                                ["existing-marker.txt"]
                                + list(ARTIFACT_FILENAMES.values())
                            ),
                        )

    def test_success_leaves_complete_set_and_results_renamed_last(self):
        for mode in ("offline", "model"):
            with self.subTest(mode=mode):
                out_dir = self.workspace["base"] / f"success-{mode}"
                out_dir.mkdir()
                sentinel = out_dir / "existing-marker.txt"
                sentinel.write_text("pre-existing file\n", encoding="utf-8")
                events = []
                ctx = record_artifact_renames(
                    self.driver, out_dir, events
                )
                code, out, err = self._run(
                    out_dir,
                    mode,
                    io_ctx=ctx,
                    fake_class=self._fake(mode),
                )
                self.assertEqual(
                    code,
                    1,
                    msg=f"{mode}: stdout={out!r} stderr={err!r}",
                )
                self.assertNotIn("Traceback", out + err)
                # With the pre-existing marker plus the four documented
                # artifacts, the output directory holds the complete five-file
                # set and no .tmp leftovers.
                self.assertEqual(
                    sorted(path.name for path in out_dir.iterdir()),
                    sorted(
                        ["existing-marker.txt"]
                        + list(ARTIFACT_FILENAMES.values())
                    ),
                )
                self.assertFalse(
                    any(
                        path.name.endswith(".tmp")
                        for path in out_dir.iterdir()
                    )
                )
                self.assertEqual(
                    len(events),
                    4,
                    msg=f"expected four final artifact renames, got {events!r}",
                )
                self.assertEqual(
                    [event["key"] for event in events].count("results"),
                    1,
                    msg="results.json must be renamed exactly once",
                )
                self.assertEqual(
                    {event["key"] for event in events},
                    set(ARTIFACT_FILENAMES),
                    msg="each artifact must be renamed into place",
                )
                self.assertEqual(
                    events[-1]["key"],
                    "results",
                    msg="wp4b.results.json must be renamed LAST",
                )
                other_names = set(ARTIFACT_FILENAMES.values()) - {
                    "wp4b.results.json"
                }
                self.assertTrue(
                    other_names <= events[-1]["final_already_present"],
                    msg="all other artifacts must already be in place before "
                    "results.json is renamed",
                )

    def test_failure_in_new_out_dir_leaves_no_partial_set_and_rerun_allowed(self):
        out_dir = self.workspace["base"] / "new-out-failure"
        self.assertFalse(out_dir.exists())
        ctx = inject_write_error(
            self.driver,
            artifact_paths(out_dir)["results"],
            "rename",
        )
        code, out, err = self._run(out_dir, "offline", io_ctx=ctx)
        self.assertEqual(
            code,
            3,
            msg=f"injected OSError must exit 3: stdout={out!r} stderr={err!r}",
        )
        self.assertNotIn("Traceback", out + err)
        self.assertTrue((out + err).strip())
        if out_dir.exists():
            self.assertEqual(
                list(out_dir.iterdir()),
                [],
                msg="no partial artifact or .tmp may remain in a new out dir",
            )
        code2, out2, err2 = self._run(out_dir, "offline")
        self.assertEqual(
            code2,
            1,
            msg=f"rerun into the same directory must be allowed: "
            f"stdout={out2!r} stderr={err2!r}",
        )
        self.assertNotIn("Traceback", out2 + err2)
        self.assertEqual(
            sorted(path.name for path in out_dir.iterdir()),
            sorted(ARTIFACT_FILENAMES.values()),
        )


class DriverOfflineTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self.driver = require_driver(self)
        self.heldout = require_heldout(self)
        self.flags = discover_flags(self.driver)
        self.workspace = make_workspace(self.base / "ws", "fail")
        self.assertTrue(
            self.flags.get("out"), "driver must accept --out per the contract"
        )
        self.assertTrue(
            self.flags.get("heldout_vectors"),
            "driver must accept --vectors for the held-out vectors",
        )

    def _produce(self, workspace=None, name="out", mode="offline", scenario=None):
        workspace = workspace or self.workspace
        out_dir = workspace["base"] / name
        code, out, err = run_driver(
            self.driver,
            workspace,
            self.flags,
            out_dir,
            mode,
            check=False,
            use_vectors=True,
        )
        return out_dir, code, out, err

    def _check(self, workspace, out_dir):
        ensure_baseline_reference(workspace, out_dir)
        before = snapshot_tree(workspace["base"])
        code, out, err = run_driver(
            self.driver,
            workspace,
            self.flags,
            out_dir,
            "offline",
            check=True,
            use_vectors=False,
            baseline_results_path=workspace["baseline_results_path"],
        )
        after = snapshot_tree(workspace["base"])
        return code, out, err, before, after

    def test_offline_regeneration_artifacts_and_failing_exit_code(self):
        workspace = self.workspace
        inputs_before = {
            name: (workspace["base"] / name).read_bytes()
            for name in (
                "test-set.json",
                "test-set-heldout.json",
                "seen.query-vectors.jsonl",
                "heldout-query-vectors.jsonl",
            )
        }
        store_before = snapshot_tree(workspace["store_dir"])
        out_dir, code, stdout, stderr = self._produce()
        self.assertEqual(
            code, 1,
            msg=f"scenario fail must exit 1: stdout={stdout!r} stderr={stderr!r}",
        )
        self.assertNotIn("Traceback", stdout + stderr)
        paths = artifact_paths(out_dir)
        self.assertTrue(out_dir.is_dir())
        for name, path in paths.items():
            with self.subTest(artifact=name):
                self.assertTrue(path.is_file(), msg=f"missing {path}")
                self.assertGreater(path.stat().st_size, 0)
        self.assertEqual(
            sorted(p.name for p in out_dir.iterdir()),
            sorted(
                [
                    "wp4b.results.json",
                    "wp4b.tally.txt",
                    "wp4b.report.md",
                    "wp4b.heldout-query-vectors.jsonl",
                ]
            ),
        )

        # Inputs and store are read-only.
        for name, data in inputs_before.items():
            self.assertEqual((workspace["base"] / name).read_bytes(), data)
        self.assertEqual(snapshot_tree(workspace["store_dir"]), store_before)

        results = json.loads(paths["results"].read_text(encoding="utf-8"))
        self.assertIn("format", results)
        self.assertIsInstance(results["format"], str)
        self.assertIsInstance(results.get("meta"), dict)
        self.assertEqual(set(results["seen"].keys()), {"baseline", "window"})
        self.assertEqual(set(results["heldout"].keys()), {"baseline", "window"})

        seen_baseline = results["seen"]["baseline"]
        seen_window = results["seen"]["window"]
        heldout_baseline = results["heldout"]["baseline"]
        heldout_window = results["heldout"]["window"]
        self.assertEqual(seen_baseline["format"], harness.RESULTS_FORMAT)
        self.assertEqual(seen_window["format"], harness.RESULTS_FORMAT)
        self.assertEqual(seen_baseline["k"], 4)
        self.assertEqual(seen_baseline["display_k"], 20)
        self.assertEqual(seen_window["k"], 4)
        self.assertEqual(seen_window["display_k"], 20)
        self.assertEqual(harness.check_consistent(seen_baseline), [])
        self.assertEqual(harness.check_consistent(seen_window), [])
        self.assertEqual(seen_baseline["test_set_id"], "synthetic-seen-set")
        self.assertEqual(seen_window["test_set_id"], "synthetic-seen-set")

        self.assertEqual(
            heldout_baseline["format"], self.heldout.RESULTS_FORMAT
        )
        self.assertEqual(heldout_window["format"], self.heldout.RESULTS_FORMAT)
        self.assertEqual(heldout_baseline["k"], 4)
        self.assertEqual(heldout_baseline["display_k"], 20)
        self.assertEqual(heldout_window["k"], 4)
        self.assertEqual(heldout_window["display_k"], 20)
        self.assertEqual(
            self.heldout.check_set_consistent(heldout_baseline), []
        )
        self.assertEqual(self.heldout.check_set_consistent(heldout_window), [])
        self.assertEqual(
            heldout_baseline["test_set_id"], "synthetic-heldout-set"
        )
        self.assertEqual(heldout_window["test_set_id"], "synthetic-heldout-set")

        expected = EXPECTED_COUNTS["fail"]
        self.assertEqual(
            seen_baseline["tally"]["hits"],
            expected["seen_baseline_hits"],
            msg=f"seen baseline hits: {seen_baseline['tally']}",
        )
        self.assertEqual(
            seen_window["tally"]["hits"],
            expected["seen_window_hits"],
            msg=f"seen window hits: {seen_window['tally']}",
        )
        self.assertEqual(seen_window["tally"]["verdict"], "FAIL")
        self.assertEqual(
            heldout_baseline["tally"]["hits"],
            expected["heldout_baseline_hits"],
        )
        self.assertEqual(
            heldout_window["tally"]["hits"],
            expected["heldout_window_hits"],
        )
        self.assertEqual(len(heldout_window["questions"]), 30)
        self.assertEqual(len(seen_window["questions"]), 20)

        # Meta carries ids, hashes, embedder info, rule text and k/display_k.
        meta = results["meta"]
        meta_strings = {
            value for value in walk_values(meta) if isinstance(value, str)
        }
        manifest = workspace["manifest"]
        expected_strings = {
            _sha256_bytes(workspace["seen_bytes"]),
            _sha256_bytes(workspace["heldout_bytes"]),
            manifest["records_sha256"],
            EMBEDDER_INFO["model_id"],
            EMBEDDER_INFO["revision"],
            _sha256_bytes(workspace["prereg_path"].read_bytes()),
            "synthetic-seen-set",
            "synthetic-heldout-set",
        }
        expected_strings.discard(None)
        missing = expected_strings - meta_strings
        self.assertFalse(
            missing, msg=f"meta is missing expected values: {missing}"
        )
        meta_values = list(walk_values(meta))
        self.assertIn(4, meta_values)
        self.assertIn(20, meta_values)
        rule_text = meta.get("rule_text")
        self.assertIsInstance(
            rule_text, str, msg=f"meta.rule_text missing: {meta!r}"
        )
        self.assertIn(
            rule_text,
            expected_rule_texts(workspace["prereg_path"]),
            msg="meta.rule_text must be the three WM-1 bullets of the prereg "
            "read at run time, joined with a newline",
        )
        prereg_sha = _sha256_bytes(workspace["prereg_path"].read_bytes())
        self.assertIn(
            prereg_sha,
            meta_strings,
            msg="meta must record the sha256 of the prereg file",
        )
        self.assertEqual(
            meta.get("prereg_sha256", prereg_sha),
            prereg_sha,
            msg="meta prereg sha256 does not match the prereg file",
        )

        # Held-out query vectors artifact: 30 vectors for the held-out texts.
        recorded = retriever.load_query_vectors(str(paths["heldout_vectors"]))
        self.assertEqual(len(recorded), 30)
        for question in workspace["heldout_test_set"]["questions"]:
            self.assertIn(question["question"], recorded)

        # Tally text is non-empty and newline-terminated.
        tally_text = paths["tally"].read_text(encoding="utf-8")
        self.assertTrue(tally_text.strip())
        report_text = paths["report"].read_text(encoding="utf-8")
        self.assertTrue(report_text.strip())

    def test_rule_text_is_read_from_prereg_at_runtime_three_bullets(self):
        workspace = make_workspace(self.base / "runtime-prereg", "fail")
        prereg_path = workspace["prereg_path"]
        lines = prereg_path.read_text(encoding="utf-8").splitlines()
        marked = []
        for line in lines:
            if any(
                line.startswith(prefix) or line.lstrip().startswith(prefix)
                for prefix in RULE_BULLET_PREFIXES
            ):
                line = line + " [synthetic runtime marker]"
            marked.append(line)
        prereg_path.write_text("\n".join(marked) + "\n", encoding="utf-8")
        out_dir, code, out, err = self._produce(
            workspace=workspace, name="runtime-prereg-out"
        )
        self.assertEqual(
            code, 1, msg=f"stdout={out!r} stderr={err!r}"
        )
        paths = artifact_paths(out_dir)
        results = json.loads(paths["results"].read_text(encoding="utf-8"))
        meta = results["meta"]
        rule_text = meta.get("rule_text")
        self.assertIsInstance(rule_text, str)
        expected = expected_rule_texts(prereg_path)
        self.assertIn(
            rule_text,
            expected,
            msg="meta.rule_text must be the three WM-1 bullets of the "
            "prereg file read at run time, joined with a newline",
        )
        self.assertIn("[synthetic runtime marker]", rule_text)
        self.assertNotIn(
            rule_text,
            expected_rule_texts(PREREG_PATH),
            msg="meta.rule_text must not be hard-coded from the repository "
            "prereg when --prereg points elsewhere",
        )
        prereg_sha = _sha256_bytes(prereg_path.read_bytes())
        self.assertIn(
            prereg_sha,
            [value for value in walk_values(meta) if isinstance(value, str)],
            msg="meta must record the sha256 of the prereg file read",
        )
        report = paths["report"].read_text(encoding="utf-8")
        self.assertIn(
            rule_text,
            report,
            msg="the report must contain the exact rule text copied from the "
            "prereg",
        )

    def test_offline_byte_identical_regeneration_in_new_out_dirs(self):
        workspace = self.workspace
        out1, code1, stdout1, stderr1 = self._produce(name="out1")
        self.assertEqual(
            code1, 1, msg=f"stdout={stdout1!r} stderr={stderr1!r}"
        )
        first = {
            name: path.read_bytes()
            for name, path in artifact_paths(out1).items()
        }
        out2, code2, stdout2, stderr2 = self._produce(name="out2")
        self.assertEqual(
            code2, 1, msg=f"stdout={stdout2!r} stderr={stderr2!r}"
        )
        second = {
            name: path.read_bytes()
            for name, path in artifact_paths(out2).items()
        }
        self.assertEqual(second, first)

    def test_offline_passing_scenario_exits_0(self):
        workspace = make_workspace(self.base / "pass", "pass")
        out_dir, code, stdout, stderr = self._produce(workspace=workspace)
        self.assertEqual(
            code, 0,
            msg=f"scenario pass must exit 0: stdout={stdout!r} stderr={stderr!r}",
        )
        self.assertNotIn("Traceback", stdout + stderr)
        results = json.loads(
            artifact_paths(out_dir)["results"].read_text(encoding="utf-8")
        )
        self.assertEqual(
            results["seen"]["window"]["tally"]["hits"],
            EXPECTED_COUNTS["pass"]["seen_window_hits"],
        )
        self.assertEqual(results["seen"]["window"]["tally"]["verdict"], "PASS")
        self.assertEqual(
            results["seen"]["baseline"]["tally"]["hits"],
            EXPECTED_COUNTS["pass"]["seen_baseline_hits"],
        )
        report = artifact_paths(out_dir)["report"].read_text(encoding="utf-8")
        self.assertIn("VERDICT: PASS", report)

    def test_once_guard_exit_5_offline_and_model_and_no_writes(self):
        workspace = self.workspace
        out_dir, code, stdout, stderr = self._produce(name="guarded")
        self.assertEqual(
            code, 1, msg=f"stdout={stdout!r} stderr={stderr!r}"
        )
        before = snapshot_tree(workspace["base"])

        # Offline run into the directory that already has results -> refusal.
        code, out, err = run_driver(
            self.driver,
            workspace,
            self.flags,
            out_dir,
            "offline",
            use_vectors=True,
        )
        self.assertEqual(
            code, 5,
            msg=f"offline once-guard: code={code} stdout={out!r} stderr={err!r}",
        )
        self.assertNotIn("Traceback", out + err)
        self.assertIn("the scored run is committed already", (out + err).lower())
        self.assertEqual(snapshot_tree(workspace["base"]), before)

        # Model run into the same directory -> refusal; the fake embedder
        # must not be used to embed anything.
        calls = []
        fake = make_fake_model_class(workspace["model_vectors"], calls=calls)
        code, out, err = run_driver(
            self.driver,
            workspace,
            self.flags,
            out_dir,
            "model",
            fake_class=fake,
        )
        self.assertEqual(
            code, 5,
            msg=f"model once-guard: code={code} stdout={out!r} stderr={err!r}",
        )
        self.assertNotIn("Traceback", out + err)
        self.assertIn("the scored run is committed already", (out + err).lower())
        self.assertEqual(calls, [])
        self.assertEqual(snapshot_tree(workspace["base"]), before)

        # A different new --out directory is allowed.
        new_out = workspace["base"] / "different-out"
        code, out, err = run_driver(
            self.driver,
            workspace,
            self.flags,
            new_out,
            "offline",
            use_vectors=True,
        )
        self.assertEqual(
            code, 1,
            msg=f"different --out must be allowed: code={code} "
            f"stdout={out!r} stderr={err!r}",
        )
        self.assertTrue(artifact_paths(new_out)["results"].is_file())

    def test_offline_check_passes_and_writes_nothing(self):
        workspace = self.workspace
        out_dir, code, stdout, stderr = self._produce(name="checked")
        self.assertEqual(
            code, 1, msg=f"stdout={stdout!r} stderr={stderr!r}"
        )
        code, out, err, before, after = self._check(workspace, out_dir)
        self.assertEqual(
            code, 0,
            msg=f"--offline --check: stdout={out!r} stderr={err!r}",
        )
        self.assertNotIn("Traceback", out + err)
        self.assertEqual(after, before, msg="--offline --check must not write")

    def test_offline_check_tamper_results_exits_1(self):
        workspace = self.workspace
        out_dir, code, stdout, stderr = self._produce(name="tamper-results")
        self.assertEqual(code, 1, msg=stdout + stderr)
        ensure_baseline_reference(workspace, out_dir)
        paths = artifact_paths(out_dir)
        original = paths["results"].read_bytes()
        try:
            results = json.loads(original.decode("utf-8"))
            results["heldout"]["window"]["questions"][0]["ranking"][0][
                "score"
            ] += 0.25
            paths["results"].write_text(
                harness.dump_results(results), encoding="utf-8"
            )
            before = snapshot_tree(workspace["base"])
            code, out, err = run_driver(
                self.driver,
                workspace,
                self.flags,
                out_dir,
                "offline",
                check=True,
                use_vectors=False,
                baseline_results_path=workspace["baseline_results_path"],
            )
            self.assertEqual(
                code, 1,
                msg=f"tampered results must exit 1: stdout={out!r} stderr={err!r}",
            )
            self.assertNotIn("Traceback", out + err)
            self.assertTrue((out + err).strip())
            self.assertEqual(snapshot_tree(workspace["base"]), before)
        finally:
            paths["results"].write_bytes(original)

    def test_offline_check_tamper_tally_exits_1(self):
        workspace = self.workspace
        out_dir, code, stdout, stderr = self._produce(name="tamper-tally")
        self.assertEqual(code, 1, msg=stdout + stderr)
        ensure_baseline_reference(workspace, out_dir)
        paths = artifact_paths(out_dir)
        original = paths["tally"].read_bytes()
        try:
            paths["tally"].write_bytes(original + b"TAMPERED\n")
            before = snapshot_tree(workspace["base"])
            code, out, err = run_driver(
                self.driver,
                workspace,
                self.flags,
                out_dir,
                "offline",
                check=True,
                use_vectors=False,
                baseline_results_path=workspace["baseline_results_path"],
            )
            self.assertEqual(
                code, 1,
                msg=f"tampered tally must exit 1: stdout={out!r} stderr={err!r}",
            )
            self.assertNotIn("Traceback", out + err)
            self.assertTrue((out + err).strip())
            self.assertEqual(snapshot_tree(workspace["base"]), before)
        finally:
            paths["tally"].write_bytes(original)

    def test_offline_check_tamper_report_exits_1(self):
        workspace = self.workspace
        out_dir, code, stdout, stderr = self._produce(name="tamper-report")
        self.assertEqual(code, 1, msg=stdout + stderr)
        ensure_baseline_reference(workspace, out_dir)
        paths = artifact_paths(out_dir)
        original = paths["report"].read_bytes()
        try:
            paths["report"].write_bytes(original + b"TAMPERED\n")
            before = snapshot_tree(workspace["base"])
            code, out, err = run_driver(
                self.driver,
                workspace,
                self.flags,
                out_dir,
                "offline",
                check=True,
                use_vectors=False,
                baseline_results_path=workspace["baseline_results_path"],
            )
            self.assertEqual(
                code, 1,
                msg=f"tampered report must exit 1: stdout={out!r} stderr={err!r}",
            )
            self.assertNotIn("Traceback", out + err)
            self.assertTrue((out + err).strip())
            self.assertEqual(snapshot_tree(workspace["base"]), before)
        finally:
            paths["report"].write_bytes(original)

    def test_offline_check_tamper_heldout_vectors_exits_1(self):
        workspace = self.workspace
        out_dir, code, stdout, stderr = self._produce(name="tamper-vectors")
        self.assertEqual(code, 1, msg=stdout + stderr)
        ensure_baseline_reference(workspace, out_dir)
        paths = artifact_paths(out_dir)
        original = paths["heldout_vectors"].read_bytes()
        try:
            lines = [
                json.loads(line)
                for line in original.decode("utf-8").splitlines()
                if line.strip()
            ]
            self.assertTrue(lines)
            lines[0]["vector"] = [-x for x in lines[0]["vector"]]
            paths["heldout_vectors"].write_text(
                "".join(
                    json.dumps(line, sort_keys=True, ensure_ascii=False) + "\n"
                    for line in lines
                ),
                encoding="utf-8",
            )
            before = snapshot_tree(workspace["base"])
            code, out, err = run_driver(
                self.driver,
                workspace,
                self.flags,
                out_dir,
                "offline",
                check=True,
                use_vectors=False,
                baseline_results_path=workspace["baseline_results_path"],
            )
            self.assertEqual(
                code, 1,
                msg=f"tampered vectors must exit 1: stdout={out!r} stderr={err!r}",
            )
            self.assertNotIn("Traceback", out + err)
            self.assertTrue((out + err).strip())
            self.assertEqual(snapshot_tree(workspace["base"]), before)
        finally:
            paths["heldout_vectors"].write_bytes(original)

    def test_offline_check_tamper_heldout_question_text_exits_1(self):
        workspace = self.workspace
        out_dir, code, stdout, stderr = self._produce(name="tamper-question")
        self.assertEqual(code, 1, msg=stdout + stderr)
        ensure_baseline_reference(workspace, out_dir)
        heldout_path = workspace["heldout_set_path"]
        original = heldout_path.read_bytes()
        try:
            data = json.loads(original.decode("utf-8"))
            data["questions"][0]["question"] += " (tampered)"
            heldout_path.write_text(
                json.dumps(data, indent=1, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            before = snapshot_tree(workspace["base"])
            code, out, err = run_driver(
                self.driver,
                workspace,
                self.flags,
                out_dir,
                "offline",
                check=True,
                use_vectors=False,
                baseline_results_path=workspace["baseline_results_path"],
            )
            self.assertEqual(
                code, 1,
                msg=f"tampered held-out question text must exit 1: "
                f"stdout={out!r} stderr={err!r}",
            )
            self.assertNotIn("Traceback", out + err)
            self.assertTrue((out + err).strip())
            self.assertEqual(snapshot_tree(workspace["base"]), before)
        finally:
            heldout_path.write_bytes(original)

    def test_offline_check_tamper_baseline_reference_exits_1(self):
        workspace = self.workspace
        out_dir, code, stdout, stderr = self._produce(name="tamper-baseline")
        self.assertEqual(code, 1, msg=stdout + stderr)
        ensure_baseline_reference(workspace, out_dir)
        baseline_path = workspace["baseline_results_path"]
        original = baseline_path.read_bytes()
        try:
            baseline = json.loads(original.decode("utf-8"))
            baseline["questions"][0]["ranking"][0]["id"] = "different:id"
            baseline_path.write_text(
                harness.dump_results(baseline), encoding="utf-8"
            )
            # Also update the PR #4 directory copy when a flag is not used.
            ref_file = (
                workspace["pr4_ref_dir"]
                / "pg43-chapters-1-5.results.json"
            )
            if ref_file.exists():
                ref_file.write_text(
                    harness.dump_results(baseline), encoding="utf-8"
                )
            before = snapshot_tree(workspace["base"])
            code, out, err = run_driver(
                self.driver,
                workspace,
                self.flags,
                out_dir,
                "offline",
                check=True,
                use_vectors=False,
                baseline_results_path=baseline_path,
            )
            self.assertEqual(
                code, 1,
                msg=f"tampered baseline reference must exit 1: "
                f"stdout={out!r} stderr={err!r}",
            )
            self.assertNotIn("Traceback", out + err)
            self.assertTrue((out + err).strip())
            self.assertEqual(snapshot_tree(workspace["base"]), before)
        finally:
            baseline_path.write_bytes(original)
            ref_file = (
                workspace["pr4_ref_dir"]
                / "pg43-chapters-1-5.results.json"
            )
            if ref_file.exists():
                ref_file.write_bytes(original)

    def test_offline_check_missing_artifact_exits_4(self):
        workspace = self.workspace
        out_dir, code, stdout, stderr = self._produce(name="missing-artifact")
        self.assertEqual(code, 1, msg=stdout + stderr)
        ensure_baseline_reference(workspace, out_dir)
        paths = artifact_paths(out_dir)
        saved = {name: path.read_bytes() for name, path in paths.items()}
        for name in ("results", "tally", "report", "heldout_vectors"):
            with self.subTest(artifact=name):
                paths[name].unlink()
                try:
                    before = snapshot_tree(workspace["base"])
                    code, out, err = run_driver(
                        self.driver,
                        workspace,
                        self.flags,
                        out_dir,
                        "offline",
                        check=True,
                        use_vectors=False,
                        baseline_results_path=workspace[
                            "baseline_results_path"
                        ],
                    )
                    self.assertEqual(
                        code, 4,
                        msg=f"missing {name} must exit 4: "
                        f"stdout={out!r} stderr={err!r}",
                    )
                    self.assertNotIn("Traceback", out + err)
                    self.assertTrue((out + err).strip())
                    self.assertEqual(snapshot_tree(workspace["base"]), before)
                finally:
                    paths[name].write_bytes(saved[name])

    def test_missing_input_vector_file_exits_4_without_writing(self):
        workspace = self.workspace
        out_dir = workspace["base"] / "missing-input"
        argv = build_args(
            workspace,
            self.flags,
            out_dir,
            "offline",
            check=False,
            use_vectors=False,
        )
        argv += [
            self.flags["heldout_vectors"],
            str(workspace["base"] / "does-not-exist.jsonl"),
        ]
        with patch_driver_defaults(
            self.driver, workspace, out_dir=out_dir
        ):
            code, out, err = call_driver_main(self.driver, argv)
        self.assertEqual(
            code, 4,
            msg=f"missing input vectors must exit 4: stdout={out!r} stderr={err!r}",
        )
        self.assertNotIn("Traceback", out + err)
        self.assertTrue((out + err).strip())
        for path in artifact_paths(out_dir).values():
            self.assertFalse(path.exists())

    def test_usage_errors_exit_2(self):
        workspace = self.workspace
        fake_calls = []
        fake = make_fake_model_class(workspace["model_vectors"], calls=fake_calls)
        base_args = build_args(
            workspace,
            self.flags,
            workspace["base"] / "usage-out",
            "offline",
            use_vectors=True,
        )
        # Drop the offline flag from the base args for cases that need it.
        base_no_mode = list(base_args)
        if "--offline" in base_no_mode:
            base_no_mode.remove("--offline")
        cases = [
            [],
            base_no_mode + ["--check"],
            base_no_mode
            + ["--offline", "--model-dir", str(workspace["fake_model_dir"])],
            base_no_mode + ["--model-dir"],
            base_no_mode + ["--offline", "--unknown-option"],
        ]
        with patch_fake_local_onnx(self.driver, fake):
            for args in cases:
                with self.subTest(args=args):
                    with patch_driver_defaults(self.driver, workspace):
                        code, out, err = call_driver_main(self.driver, args)
                    self.assertEqual(
                        code, 2,
                        msg=f"usage error expected 2: args={args!r} "
                        f"stdout={out!r} stderr={err!r}",
                    )
                    self.assertNotIn("Traceback", out + err)
        self.assertEqual(fake_calls, [])
        self.assertFalse((workspace["base"] / "usage-out").exists())

    def test_model_dir_scored_run_with_fake_embedder(self):
        workspace = make_workspace(self.base / "modelpass", "pass")
        # Offline artifacts to compare against.
        offline_dir = workspace["base"] / "offline-out"
        code, out, err = run_driver(
            self.driver,
            workspace,
            self.flags,
            offline_dir,
            "offline",
            use_vectors=True,
        )
        self.assertEqual(code, 0, msg=f"stdout={out!r} stderr={err!r}")
        offline_results = json.loads(
            artifact_paths(offline_dir)["results"].read_text(encoding="utf-8")
        )

        # Perturb seen vectors above the cosine threshold: the driver must
        # check them but score the seen set with the RECORDED vectors.
        perturbed_mapping = write_seen_perturbed_mapping(workspace)
        calls = []
        fake = make_fake_model_class(perturbed_mapping, calls=calls)
        model_dir = workspace["base"] / "model-out"
        code, out, err = run_driver(
            self.driver,
            workspace,
            self.flags,
            model_dir,
            "model",
            fake_class=fake,
        )
        self.assertEqual(
            code, 0,
            msg=f"model-dir scored run failed: stdout={out!r} stderr={err!r}",
        )
        self.assertNotIn("Traceback", out + err)
        paths = artifact_paths(model_dir)
        for name, path in paths.items():
            with self.subTest(artifact=name):
                self.assertTrue(path.is_file(), msg=f"missing {name}")

        model_results = json.loads(
            paths["results"].read_text(encoding="utf-8")
        )
        for section in ("seen", "heldout"):
            for ranker in ("baseline", "window"):
                with self.subTest(section=section, ranker=ranker):
                    self.assertEqual(
                        model_results[section][ranker]["questions"],
                        offline_results[section][ranker]["questions"],
                    )
                    self.assertEqual(
                        model_results[section][ranker]["tally"],
                        offline_results[section][ranker]["tally"],
                    )

        # Held-out vectors written by the model run equal the held-out
        # question vectors for all 30 questions (verbatim, no prefix).
        recorded = retriever.load_query_vectors(str(paths["heldout_vectors"]))
        self.assertEqual(len(recorded), 30)
        for qid, question_text, vector in workspace["heldout_vector_items"]:
            with self.subTest(heldout_question=qid):
                self.assertIn(question_text, recorded)
                self.assertEqual(recorded[question_text], vector)

        # Both sets' question texts were embedded verbatim (no prefix).
        embedded_set = set(calls)
        for question in workspace["seen_test_set"]["questions"]:
            self.assertIn(question["question"], embedded_set)
        for question in workspace["heldout_test_set"]["questions"]:
            self.assertIn(question["question"], embedded_set)

    def test_model_dir_seen_cosine_failure_exits_3_without_writing(self):
        workspace = self.workspace
        mapping = dict(workspace["model_vectors"])
        # Negate one seen question vector: cosine with the recorded vector
        # is -1, below vector_check.COSINE_MIN.
        seen_question = workspace["seen_vector_items"][0]
        mapping[seen_question[1]] = [-x for x in seen_question[2]]
        calls = []
        fake = make_fake_model_class(mapping, calls=calls)
        model_dir = workspace["base"] / "cosine-fail-out"
        code, out, err = run_driver(
            self.driver,
            workspace,
            self.flags,
            model_dir,
            "model",
            fake_class=fake,
        )
        self.assertEqual(
            code, 3,
            msg=f"seen cosine failure must exit 3: stdout={out!r} stderr={err!r}",
        )
        self.assertNotIn("Traceback", out + err)
        self.assertTrue((out + err).strip())
        for path in artifact_paths(model_dir).values():
            self.assertFalse(
                path.exists(), msg=f"must write nothing on exit 3: {path}"
            )

    def test_model_dir_check_with_fake_embedder_exits_0_and_writes_nothing(self):
        workspace = self.workspace
        out_dir, code, stdout, stderr = self._produce(name="model-check-out")
        self.assertEqual(code, 1, msg=stdout + stderr)
        ensure_baseline_reference(workspace, out_dir)
        calls = []
        fake = make_fake_model_class(workspace["model_vectors"], calls=calls)
        before = snapshot_tree(workspace["base"])
        code, out, err = run_driver(
            self.driver,
            workspace,
            self.flags,
            out_dir,
            "model",
            check=True,
            use_vectors=False,
            baseline_results_path=workspace["baseline_results_path"],
            fake_class=fake,
        )
        self.assertEqual(
            code, 0,
            msg=f"model-dir --check must exit 0: stdout={out!r} stderr={err!r}",
        )
        self.assertNotIn("Traceback", out + err)
        self.assertEqual(snapshot_tree(workspace["base"]), before)
        embedded_set = set(calls)
        for question in workspace["heldout_test_set"]["questions"]:
            self.assertIn(question["question"], embedded_set)


    def test_offline_check_tamper_heldout_vector_question_text_exits_1(self):
        workspace = self.workspace
        out_dir, code, stdout, stderr = self._produce(name="tamper-vector-text")
        self.assertEqual(code, 1, msg=stdout + stderr)
        ensure_baseline_reference(workspace, out_dir)
        paths = artifact_paths(out_dir)
        original = paths["heldout_vectors"].read_bytes()
        try:
            lines = [
                json.loads(line)
                for line in original.decode("utf-8").splitlines()
                if line.strip()
            ]
            self.assertTrue(lines)
            new_text = lines[0]["question"] + " (tampered)"
            lines[0]["question"] = new_text
            lines[0]["question_sha256"] = _sha256_text(new_text)
            paths["heldout_vectors"].write_text(
                "".join(
                    json.dumps(line, sort_keys=True, ensure_ascii=False) + "\n"
                    for line in lines
                ),
                encoding="utf-8",
            )
            before = snapshot_tree(workspace["base"])
            code, out, err = run_driver(
                self.driver,
                workspace,
                self.flags,
                out_dir,
                "offline",
                check=True,
                use_vectors=False,
                baseline_results_path=workspace["baseline_results_path"],
            )
            self.assertEqual(
                code,
                1,
                msg=f"tampered held-out vector question text must exit 1: "
                f"stdout={out!r} stderr={err!r}",
            )
            self.assertNotIn("Traceback", out + err)
            self.assertTrue((out + err).strip())
            self.assertEqual(snapshot_tree(workspace["base"]), before)
        finally:
            paths["heldout_vectors"].write_bytes(original)

    def test_offline_check_tamper_meta_exits_1_and_reports_key(self):
        workspace = self.workspace
        out_dir, code, stdout, stderr = self._produce(name="tamper-meta")
        self.assertEqual(code, 1, msg=stdout + stderr)
        ensure_baseline_reference(workspace, out_dir)
        paths = artifact_paths(out_dir)
        original = paths["results"].read_bytes()
        try:
            results = json.loads(original.decode("utf-8"))
            self.assertIn("store_manifest_sha256", results["meta"])
            results["meta"]["store_manifest_sha256"] = "0" * 64
            paths["results"].write_text(
                harness.dump_results(results), encoding="utf-8"
            )
            before = snapshot_tree(workspace["base"])
            code, out, err = run_driver(
                self.driver,
                workspace,
                self.flags,
                out_dir,
                "offline",
                check=True,
                use_vectors=False,
                baseline_results_path=workspace["baseline_results_path"],
            )
            self.assertEqual(
                code,
                1,
                msg=f"tampered meta must exit 1: stdout={out!r} stderr={err!r}",
            )
            self.assertNotIn("Traceback", out + err)
            self.assertIn(
                "store_manifest_sha256",
                out + err,
                msg="the meta mismatch must name the tampered meta key",
            )
            self.assertEqual(snapshot_tree(workspace["base"]), before)
        finally:
            paths["results"].write_bytes(original)

    def test_offline_check_tamper_heldout_ranking_rank_reports_consistency(self):
        workspace = self.workspace
        out_dir, code, stdout, stderr = self._produce(name="tamper-rank")
        self.assertEqual(code, 1, msg=stdout + stderr)
        ensure_baseline_reference(workspace, out_dir)
        paths = artifact_paths(out_dir)
        original = paths["results"].read_bytes()
        try:
            results = json.loads(original.decode("utf-8"))
            results["heldout"]["window"]["questions"][0]["ranking"][0][
                "rank"
            ] = 99
            paths["results"].write_text(
                harness.dump_results(results), encoding="utf-8"
            )
            before = snapshot_tree(workspace["base"])
            code, out, err = run_driver(
                self.driver,
                workspace,
                self.flags,
                out_dir,
                "offline",
                check=True,
                use_vectors=False,
                baseline_results_path=workspace["baseline_results_path"],
            )
            self.assertEqual(
                code,
                1,
                msg=f"tampered ranking rank must exit 1: "
                f"stdout={out!r} stderr={err!r}",
            )
            self.assertNotIn("Traceback", out + err)
            self.assertIn(
                "ranks must be",
                out + err,
                msg="check_set_consistent must report the bad ranking rank",
            )
            self.assertEqual(snapshot_tree(workspace["base"]), before)
        finally:
            paths["results"].write_bytes(original)


PRED_SEEN_QIDS = ("Q04", "Q05", "Q06", "Q07", "Q08", "Q10", "Q11", "Q13", "Q14")
PRED_DEFAULT_WINDOW_HITS = {
    "Q04": True,
    "Q05": False,
    "Q06": True,
    "Q07": True,
    "Q08": False,
    "Q10": False,
    "Q11": False,
    "Q13": True,
    "Q14": True,
}
PRED_DEFAULT_BASELINE_HITS = {
    "Q04": True,
    "Q05": False,
    "Q06": False,
    "Q07": False,
    "Q08": False,
    "Q10": False,
    "Q11": False,
    "Q13": False,
    "Q14": True,
}


def make_prediction_results(
    seen_window_hits=10,
    heldout_baseline_hits=15,
    heldout_window_hits=15,
    heldout_n=30,
    seen_window_q_hits=None,
):
    """Minimal results dict accepted by prediction_rows for boundary tests."""
    window_hits = dict(PRED_DEFAULT_WINDOW_HITS)
    if seen_window_q_hits is not None:
        window_hits.update(seen_window_q_hits)

    def question_entry(qid, hit):
        return {
            "id": qid,
            "hit": bool(hit),
            "gold_rank": 1 if hit else None,
        }

    seen_baseline_questions = [
        question_entry(qid, PRED_DEFAULT_BASELINE_HITS[qid])
        for qid in PRED_SEEN_QIDS
    ]
    seen_window_questions = [
        question_entry(qid, window_hits[qid]) for qid in PRED_SEEN_QIDS
    ]
    baseline_rate = (
        _round9(heldout_baseline_hits / heldout_n) if heldout_n else 0.0
    )
    window_rate = (
        _round9(heldout_window_hits / heldout_n) if heldout_n else 0.0
    )
    info_bar = (3 * heldout_n + 3) // 4

    def heldout_tally(hits, rate):
        return {
            "n": heldout_n,
            "hits": hits,
            "hit_rate": rate,
            "mrr": 0.0,
            "mrr_display": 0.0,
            "info_bar": info_bar,
            "info_verdict": "AT OR ABOVE" if hits >= info_bar else "BELOW",
        }

    return {
        "seen": {
            "baseline": {
                "questions": seen_baseline_questions,
                "tally": {"n": 16, "hits": 7},
            },
            "window": {
                "questions": seen_window_questions,
                "tally": {"n": 16, "hits": seen_window_hits},
            },
        },
        "heldout": {
            "baseline": {
                "questions": [],
                "tally": heldout_tally(heldout_baseline_hits, baseline_rate),
            },
            "window": {
                "questions": [],
                "tally": heldout_tally(heldout_window_hits, window_rate),
            },
        },
    }


def find_prediction_row(rows, prefix):
    matches = [
        row
        for row in rows
        if isinstance(row.get("claim"), str) and row["claim"].startswith(prefix)
    ]
    if len(matches) != 1:
        raise AssertionError(
            f"expected exactly one prediction row starting {prefix!r}, got "
            f"{[row.get('claim') for row in rows]!r}"
        )
    return matches[0]


class DriverPredictionBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.driver = require_driver(self)

    def _rows(self, **kwargs):
        return self.driver.prediction_rows(make_prediction_results(**kwargs))

    def test_seen_tally_prediction_boundaries_9_through_11_inclusive(self):
        prefix = "Seen-set WM-1 tally is 9 to 11 hits"
        for hits, expected in (
            (8, False),
            (9, True),
            (10, True),
            (11, True),
            (12, False),
            (13, False),
        ):
            with self.subTest(window_hits=hits):
                row = find_prediction_row(
                    self._rows(seen_window_hits=hits), prefix
                )
                self.assertIs(row["held"], expected)
                self.assertIn(str(hits), row["observed"])

    def test_seen_bar_not_reached_prediction_boundary_at_12(self):
        prefix = "Seen-set bar of 12 of 16 is NOT reached"
        for hits, expected in ((11, True), (12, False), (13, False)):
            with self.subTest(window_hits=hits):
                row = find_prediction_row(
                    self._rows(seen_window_hits=hits), prefix
                )
                self.assertIs(row["held"], expected)
                self.assertIn(str(hits), row["observed"])

    def test_heldout_baseline_rate_prediction_boundaries_inclusive(self):
        prefix = (
            "Held-out baseline hit rate is between 0.41 and 0.71 inclusive"
        )
        for baseline_hits, expected in (
            (40, False),
            (41, True),
            (71, True),
            (72, False),
        ):
            with self.subTest(baseline_hits_of_100=baseline_hits):
                row = find_prediction_row(
                    self._rows(
                        heldout_baseline_hits=baseline_hits,
                        heldout_n=100,
                    ),
                    prefix,
                )
                self.assertIs(row["held"], expected)

    def test_heldout_window_ge_baseline_and_info_line_boundaries(self):
        ge_prefix = (
            "Held-out WM-1 hit count is at least the baseline hit count"
        )
        info_prefix = "Held-out WM-1 hits are below"
        cases = (
            (15, 14, False, True),
            (15, 15, True, True),
            (15, 16, True, True),
            (15, 21, True, True),
            (15, 22, True, True),
            (15, 23, True, False),
            (15, 30, True, False),
        )
        for baseline_hits, window_hits, expected_ge, expected_lt in cases:
            with self.subTest(
                baseline_hits=baseline_hits, window_hits=window_hits
            ):
                rows = self._rows(
                    heldout_baseline_hits=baseline_hits,
                    heldout_window_hits=window_hits,
                )
                ge_row = find_prediction_row(rows, ge_prefix)
                info_row = find_prediction_row(rows, info_prefix)
                self.assertIs(ge_row["held"], expected_ge)
                self.assertIs(info_row["held"], expected_lt)
                self.assertIn(f"{window_hits}/", info_row["observed"])
                self.assertIn("below 23 of 30", info_row["claim"])


class DriverReportTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self.driver = require_driver(self)
        self.flags = discover_flags(self.driver)

    def _report_and_results(self, scenario, name):
        workspace = make_workspace(self.base / name, scenario)
        out_dir = workspace["base"] / "out"
        code, out, err = run_driver(
            self.driver,
            workspace,
            self.flags,
            out_dir,
            "offline",
            use_vectors=True,
        )
        expected_code = 1 if scenario == "fail" else 0
        self.assertEqual(
            code,
            expected_code,
            msg=f"{scenario}: stdout={out!r} stderr={err!r}",
        )
        results = json.loads(
            artifact_paths(out_dir)["results"].read_text(encoding="utf-8")
        )
        report = artifact_paths(out_dir)["report"].read_text(encoding="utf-8")
        return workspace, results, report

    def _check_report(self, scenario, workspace, results, report):
        expected = EXPECTED_COUNTS[scenario]
        first_line = next(
            line for line in report.splitlines() if line.strip()
        )
        verdict_word = "PASS" if scenario == "pass" else "FAIL"
        self.assertIn("VERDICT:", first_line)
        self.assertIn(verdict_word, first_line)
        baseline_hits = expected["seen_baseline_hits"]
        window_hits = expected["seen_window_hits"]

        seen_heading = (
            "Seen set (the original 16 answerable questions; Q17 to Q20 unscored)"
        )
        held_heading = "Held-out set (30 questions, reported on its own)"
        pred_heading = "Predictions (pre-registered in wp4b-preregistration.md)"
        regen_heading = "How to regenerate"
        indices = {}
        for key, heading in (
            ("seen", seen_heading),
            ("held", held_heading),
            ("pred", pred_heading),
            ("regen", regen_heading),
        ):
            indices[key] = report.find(heading)
            self.assertNotEqual(
                indices[key], -1, msg=f"report lacks heading {heading!r}"
            )
        self.assertLess(indices["seen"], indices["held"])
        self.assertLess(indices["held"], indices["pred"])
        self.assertLess(indices["pred"], indices["regen"])

        # The verdict header uses the baseline hits from the results, not a
        # hard-coded 9 of 16.
        header = report[: indices["seen"]]
        self.assertRegex(
            header,
            rf"\b{baseline_hits}\s*(?:of|/)\s*16\b",
            msg=f"header must show baseline hits {baseline_hits} of 16; "
            f"header={header!r}",
        )
        self.assertNotIn("9 of 16", header)
        self.assertNotIn("9/16", header)

        seen_section = report[indices["seen"] : indices["held"]]
        for qid in [f"Q{i:02d}" for i in range(1, 17)]:
            self.assertIn(qid, seen_section)
        self.assertNotIn("H01", seen_section)
        held_section = report[indices["held"] : indices["pred"]]
        for qid in HELDOUT_IDS:
            self.assertIn(qid, held_section)
        self.assertNotIn("Q01", held_section)
        # Totals: hit_rate@4 and MRR for both rankers are in each section.
        for section, key in (
            (seen_section, "seen"),
            (held_section, "heldout"),
        ):
            for ranker in ("baseline", "window"):
                tally = results[key][ranker]["tally"]
                if key == "seen":
                    metrics = (
                        ("hits", tally["hits"], 1e-6),
                        ("hit_rate", tally["hit_rate_at_k"], 5e-4),
                        ("mrr", tally["mrr_at_k"], 5e-4),
                    )
                else:
                    metrics = (
                        ("hits", tally["hits"], 1e-6),
                        ("hit_rate", tally["hit_rate"], 5e-4),
                        ("mrr", tally["mrr"], 5e-4),
                    )
                numbers = [
                    float(token)
                    for token in re.findall(
                        r"-?\d+(?:\.\d+)?(?:e-?\d+)?", section
                    )
                ]
                for label, value, tolerance in metrics:
                    with self.subTest(
                        section=key, ranker=ranker, metric=label
                    ):
                        self.assertTrue(
                            any(
                                abs(number - value) <= tolerance
                                for number in numbers
                            ),
                            msg=f"{label}={value!r} not found in {key} "
                            f"section ({ranker})",
                        )
        if scenario == "fail":
            self.assertIn("BELOW", held_section)
        else:
            self.assertIn("AT OR ABOVE", held_section)

        pred_section = report[indices["pred"] : indices["regen"]]
        pred_lines = pred_section.splitlines()

        def find_line(groups, label, exclude_groups=()):
            matches = []
            for line in pred_lines:
                low = line.lower()
                if all(any(token in low for token in group) for group in groups) and not any(
                    any(token in low for token in group)
                    for group in exclude_groups
                ):
                    matches.append(line)
            self.assertTrue(
                matches,
                msg=f"no prediction row found for {label}; "
                f"section={pred_section!r}",
            )
            return matches[0]

        per_question = {
            "Q06": ["q06"],
            "Q07": ["q07"],
            "Q10": ["q10"],
            "Q11": ["q11"],
            "Q13": ["q13"],
            "Q05": ["q05"],
            "Q08": ["q08"],
            "Q04": ["q04"],
            "Q14": ["q14"],
        }
        baseline_must_show = {"Q06", "Q07", "Q10", "Q11", "Q13"}
        for qid, tokens in per_question.items():
            line = find_line([[token] for token in tokens], qid)
            held = expected["predictions"][qid]
            if held:
                self.assertIn("HELD", line, msg=f"{qid} row should be HELD: {line}")
                self.assertNotIn("DID NOT HOLD", line)
            else:
                self.assertIn(
                    "DID NOT HOLD",
                    line,
                    msg=f"{qid} row should be DID NOT HOLD: {line}",
                )
            question_result = next(
                q
                for q in results["seen"]["window"]["questions"]
                if q["id"] == qid
            )
            outcome = "HIT" if question_result["hit"] else "MISS"
            self.assertIn(outcome, line, msg=f"{qid} row lacks {outcome}: {line}")
            if qid in baseline_must_show:
                self.assertIn(
                    "baseline",
                    line.lower(),
                    msg=f"{qid} row must show the baseline outcome: {line}",
                )

        tally_line = find_line(
            [["tally", "seen"], ["9", "11"]], "seen tally 9-11"
        )
        expected_held = expected["predictions"]["seen_tally_9_11"]
        if expected_held:
            self.assertIn("HELD", tally_line)
            self.assertNotIn("DID NOT HOLD", tally_line)
        else:
            self.assertIn("DID NOT HOLD", tally_line)
        self.assertIn(str(window_hits), tally_line)

        bar_line = find_line(
            [["bar"], ["reached", "12"]], "seen bar reached"
        )
        expected_held = expected["predictions"]["seen_bar_reached"]
        if expected_held:
            self.assertIn("HELD", bar_line)
            self.assertNotIn("DID NOT HOLD", bar_line)
        else:
            self.assertIn("DID NOT HOLD", bar_line)
        self.assertIn(str(window_hits), bar_line)

        rate_line = find_line(
            [
                ["held-out", "heldout"],
                ["baseline"],
                ["hit rate", "hit_rate"],
                ["0.41"],
                ["0.71"],
            ],
            "held-out baseline hit rate",
        )
        expected_held = expected["predictions"]["heldout_baseline_rate"]
        if expected_held:
            self.assertIn("HELD", rate_line)
            self.assertNotIn("DID NOT HOLD", rate_line)
        else:
            self.assertIn("DID NOT HOLD", rate_line)
        observed_rate = _round9(
            expected["heldout_baseline_hits"] / 30
        )
        rate_tokens = (
            str(observed_rate),
            f"{observed_rate:.1f}",
            f"{expected['heldout_baseline_hits']}/30",
        )
        self.assertTrue(
            any(token in rate_line for token in rate_tokens),
            msg=f"held-out baseline rate row lacks observed value: {rate_line}",
        )

        ge_line = find_line(
            [
                ["held-out", "heldout"],
                ["baseline"],
                [">=", "at least", "window"],
                [str(expected["heldout_window_hits"])],
            ],
            "held-out window >= baseline",
        )
        expected_held = expected["predictions"]["heldout_window_ge_baseline"]
        if expected_held:
            self.assertIn("HELD", ge_line)
            self.assertNotIn("DID NOT HOLD", ge_line)
        else:
            self.assertIn("DID NOT HOLD", ge_line)
        self.assertIn(
            str(expected["heldout_baseline_hits"]),
            ge_line,
            msg=f"row lacks baseline held-out hits: {ge_line}",
        )

        lt_line = find_line(
            [
                ["held-out", "heldout"],
                ["window"],
                ["< 23", "23"],
            ],
            "held-out window < 23",
            exclude_groups=(("baseline",), ("at least", ">=")),
        )
        expected_held = expected["predictions"]["heldout_window_lt_23"]
        if expected_held:
            self.assertIn("HELD", lt_line)
            self.assertNotIn("DID NOT HOLD", lt_line)
        else:
            self.assertIn("DID NOT HOLD", lt_line)

        # Rule text: the three WM-1 bullets of the prereg copied verbatim,
        # in meta and in the report after the regenerate section.
        meta = results["meta"]
        rule_text = meta.get("rule_text")
        self.assertIsInstance(
            rule_text, str, msg=f"meta.rule_text missing: {meta!r}"
        )
        self.assertIn(
            rule_text,
            expected_rule_texts(workspace["prereg_path"]),
            msg="meta.rule_text must be the three WM-1 bullets of the prereg "
            "joined with a newline",
        )
        regen_tail = report[indices["regen"] :]
        self.assertIn(
            rule_text,
            regen_tail,
            msg="the report must contain the exact three-bullet rule text "
            "after the How to regenerate section",
        )
        # Clarification item 2: the How to regenerate section prints exactly
        # these commands, in this order, independent of the output directory.
        command_lines = [
            line.strip()
            for line in regen_tail.splitlines()
            if line.strip().startswith(("python3 -B ", "diff -r "))
        ]
        self.assertEqual(
            command_lines,
            EXPECTED_REGENERATE_COMMANDS,
            msg=f"How to regenerate commands differ from the contract: "
            f"{command_lines!r}",
        )

    def test_regenerate_commands_exact_and_independent_of_out_dir(self):
        workspace = make_workspace(self.base / "ws-commands", "fail")
        reports = []
        for name in ("out-a", "out-b"):
            out_dir = workspace["base"] / name
            code, out, err = run_driver(
                self.driver,
                workspace,
                self.flags,
                out_dir,
                "offline",
                use_vectors=True,
            )
            self.assertEqual(code, 1, msg=f"stdout={out!r} stderr={err!r}")
            reports.append(
                artifact_paths(out_dir)["report"].read_text(encoding="utf-8")
            )
        self.assertEqual(reports[0], reports[1])
        report = reports[0]
        start = report.find("How to regenerate")
        self.assertNotEqual(start, -1)
        section = report[start:]
        command_lines = [
            line.strip()
            for line in section.splitlines()
            if line.strip().startswith(("python3 -B ", "diff -r "))
        ]
        self.assertEqual(command_lines, EXPECTED_REGENERATE_COMMANDS)
        # The commands name NEWDIR and the committed output directory, never
        # the concrete temporary output directory used for this run.
        self.assertIn("NEWDIR", section)
        self.assertIn(
            "lab-01-document-assistant/retriever/output/wp4b", section
        )
        self.assertNotIn(str(workspace["base"]), section)
        self.assertNotIn("out-a", section)
        self.assertNotIn("out-b", section)

    def test_report_order_and_all_prediction_rows_fail_scenario(self):
        workspace, results, report = self._report_and_results("fail", "ws-fail")
        self._check_report("fail", workspace, results, report)

    def test_report_order_and_all_prediction_rows_pass_scenario(self):
        workspace, results, report = self._report_and_results("pass", "ws-pass")
        self._check_report("pass", workspace, results, report)


if __name__ == "__main__":
    unittest.main()
