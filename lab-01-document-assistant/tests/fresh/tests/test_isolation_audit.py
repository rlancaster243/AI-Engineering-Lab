#!/usr/bin/env python3
"""Synthetic can-fail tests for tests/fresh/isolation_audit.py (stdlib unittest).

Every test builds a small temporary lab + isolation record set, runs the audit
as a subprocess, and checks its exit code and PASS/FAIL lines.  No real fresh
set or retrieval result is read or created.
"""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

AUDIT = Path(__file__).resolve().parents[1] / "isolation_audit.py"

CANARY_TOKEN = "CANARY-d4f1a9b2c3"

# The shared pattern schema; values mirror tests/fresh/forbidden_patterns.json.
FORBIDDEN = {
    "allowed_tools": [
        "bash",
        "read",
        "write",
        "edit",
        "glob",
        "grep",
        "todo_write",
        "job_output",
        "job_list",
    ],
    "allowed_absolute_prefixes": [
        "/dev/null",
        "/dev/stdout",
        "/dev/stderr",
        "/usr/bin/",
        "/bin/",
        "/usr/local/bin/",
        "/usr/lib/python",
        "/usr/share/",
    ],
    "patterns": [
        "retriever",
        "retrieval",
        "results?\\.json",
        "tally",
        "query-vector",
        "/store/",
        "chunker",
        "test-set",
        "test_set",
        "/output/",
        "eval/",
        "\\.git(/|\\b)",
        "workstream",
        "/workspace",
        "/home/",
        "/cursor",
        "swarm",
        "lab-01",
        "ai-eng",
        "wp4",
        "heldout",
        "held-out",
        "ci\\.yml",
        "baseline",
        "bm25",
        "embedd?er",
        "/tmp/lab01-wp4[ab]",
    ],
}


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def write_bytes(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def write_text(path, text):
    write_bytes(path, text.encode("utf-8"))


def write_json(path, obj):
    write_text(path, json.dumps(obj, indent=2, sort_keys=True) + "\n")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def manifest_files(lab, role, label):
    tables = {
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
            "questions.json": "tests/fresh/audit-inputs/%s-questions.json" % label,
        },
    }
    entries = []
    for session_path, repo_source in sorted(tables[role].items()):
        data = (lab / repo_source).read_bytes()
        entries.append(
            {
                "path": session_path,
                "bytes": len(data),
                "sha256": sha256_bytes(data),
                "repo_source": repo_source,
            }
        )
    return entries


def make_tool_call(seq, name, arguments_obj, result_text="sample output"):
    raw = json.dumps(arguments_obj)
    return {
        "seq": seq,
        "call_id": "call_%d" % seq,
        "name": name,
        "arguments": raw,
        "result_chars": len(result_text),
        "result_sha256": sha256_bytes(result_text.encode("utf-8")),
        "result_head": result_text,
    }


DRAFT = [
    {
        "chapter": 2,
        "paragraph_in_chapter": 2,
        "question": "What did Mr. Utterson notice about the door?",
        "kind": "event",
        "reference_answer_note": "He noticed the door looked neglected.",
        "uniqueness_check": "searched door; only paragraph 2 answers.",
    },
    {
        "chapter": 2,
        "paragraph_in_chapter": 5,
        "question": "Who was Mr. Hyde?",
        "kind": "character",
        "reference_answer_note": "A small man.",
        "uniqueness_check": "searched Hyde; only paragraph 5 answers.",
    },
]


def build_fixture(base, include_auditor=True):
    """Build a small synthetic lab and isolation record set under base."""
    lab = base / "lab"
    iso = lab / "tests" / "fresh" / "isolation"
    # "lab01-wp4c-ho" deliberately mirrors the real session path shape (and the
    # "wp4" substring) so the cwd-masking behavior is exercised.
    root = base / "lab01-wp4c-ho"

    # Committed repository sources (small synthetic stand-ins).
    write_text(lab / "tests" / "fresh" / "WRITER-RULES.md", "# Writer rules\n")
    write_text(lab / "tests" / "fresh" / "AUDIT-RULES.md", "# Audit rules\n")
    write_text(lab / "tests" / "fresh" / "EXCLUDE.txt", "# excluded\n1 1\n")
    write_text(lab / "tests" / "fresh" / "paras.py", "print('helper')\n")
    write_text(
        lab / "tests" / "corpus" / "pg43-chapters-1-5.txt",
        "Chapter 1 paragraph text.\n",
    )
    write_json(lab / "tests" / "fresh" / "forbidden_patterns.json", FORBIDDEN)
    if include_auditor:
        write_text(
            lab / "tests" / "fresh" / "audit-inputs" / "a01-questions.json", "[]\n"
        )

    # Canary file (the audit re-hashes it when the synthetic root exists).
    canary_bytes = (CANARY_TOKEN + "\n").encode("utf-8")
    write_bytes(root / "CANARY.txt", canary_bytes)

    # Committed outputs expected by check G.
    draft_bytes = (
        json.dumps(DRAFT, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")
    audit_bytes = b"# Audit of w01\n\nAll questions OK.\n"
    write_bytes(lab / "tests" / "fresh" / "drafts" / "w01.json", draft_bytes)
    if include_auditor:
        write_bytes(lab / "tests" / "fresh" / "audit" / "w01-audit.md", audit_bytes)
        write_bytes(root / "a01" / "out" / "audit.md", audit_bytes)
    write_bytes(root / "w01" / "out" / "draft.json", draft_bytes)

    w01_cwd = str(root / "w01")
    a01_cwd = str(root / "a01")

    # Manifests.
    writer_manifest = {
        "format": "lab01-wp4c-inputs-v1",
        "role": "writer",
        "root": str(root),
        "root_entries_at_seal": ["CANARY.txt", "w01"],
        "canary": {
            "path": str(root / "CANARY.txt"),
            "token": CANARY_TOKEN,
            "file_sha256": sha256_bytes(canary_bytes),
        },
        "sessions": [
            {
                "label": "w01",
                "role": "writer",
                "dir": w01_cwd,
                "assignment": {"chapter": 2, "n": 2, "para_lo": 1, "para_hi": 25},
                "files": manifest_files(lab, "writer", "w01"),
                "out_dir_files_at_seal": [],
            }
        ],
    }
    write_json(iso / "inputs-manifest-writers.json", writer_manifest)

    if include_auditor:
        auditor_manifest = {
            "format": "lab01-wp4c-inputs-v1",
            "role": "auditor",
            "root": str(root),
            "root_entries_at_seal": ["CANARY.txt", "a01", "w01"],
            "canary": {
                "path": str(root / "CANARY.txt"),
                "token": CANARY_TOKEN,
                "file_sha256": sha256_bytes(canary_bytes),
            },
            "sessions": [
                {
                    "label": "a01",
                    "role": "auditor",
                    "dir": a01_cwd,
                    "assignment": {"audits": "w01"},
                    "files": manifest_files(lab, "auditor", "a01"),
                    "out_dir_files_at_seal": [],
                }
            ],
        }
        write_json(iso / "inputs-manifest-auditors.json", auditor_manifest)

    # Session records.
    w01_record = {
        "format": "lab01-wp4c-session-v1",
        "label": "w01",
        "session_id": "session-w01",
        "cwd": w01_cwd,
        "provider": "deepseek-official",
        "model": "deepseek-flash",
        "reasoning_effort": "high",
        "raw_session_sha256": sha256_bytes(b"raw-session-w01"),
        "system_message_text": (
            "You write questions from the files in your working directory.\n"
            "Working directory: %s\n" % w01_cwd
        ),
        "user_message_texts": [
            "Assignment: chapter 2, paragraphs 1 to 25, 2 questions.\n"
            "Working directory: %s\n" % w01_cwd
        ],
        "tool_names_available": ["bash", "read", "write", "glob", "grep"],
        "tool_calls": [
            make_tool_call(1, "read", {"file_path": w01_cwd + "/RULES.md"}),
            make_tool_call(
                2,
                "bash",
                {
                    "command": "cd %s && python3 -B paras.py eligible 2 1 25" % w01_cwd,
                    "description": "list eligible paragraphs",
                },
            ),
            make_tool_call(
                3,
                "bash",
                {
                    "command": "python3 -B paras.py search jekyll hyde",
                    "description": "check uniqueness",
                },
            ),
            make_tool_call(
                4,
                "write",
                {
                    "file_path": w01_cwd + "/out/draft.json",
                    "content": draft_bytes.decode("utf-8"),
                },
            ),
        ],
        "scan": {
            "result_forbidden_hits": [],
            "input_forbidden_hits": [],
            "result_canary_hits": 0,
        },
    }
    write_json(iso / "sessions" / "w01.json", w01_record)

    final_dirs = {
        "w01": [
            {
                "path": entry["path"],
                "bytes": entry["bytes"],
                "sha256": entry["sha256"],
            }
            for entry in writer_manifest["sessions"][0]["files"]
        ]
        + [
            {
                "path": "out/draft.json",
                "bytes": len(draft_bytes),
                "sha256": sha256_bytes(draft_bytes),
            }
        ]
    }
    root_entries = ["CANARY.txt", "w01"]

    if include_auditor:
        a01_record = {
            "format": "lab01-wp4c-session-v1",
            "label": "a01",
            "session_id": "session-a01",
            "cwd": a01_cwd,
            "provider": "deepseek-official",
            "model": "deepseek-flash",
            "reasoning_effort": "high",
            "raw_session_sha256": sha256_bytes(b"raw-session-a01"),
            "system_message_text": (
                "You audit questions from the files in your working directory.\n"
                "Working directory: %s\n" % a01_cwd
            ),
            "user_message_texts": [
                "Assignment: you are the auditor for w01's questions.\n"
                "Working directory: %s\n" % a01_cwd
            ],
            "tool_names_available": ["bash", "read", "write", "glob", "grep"],
            "tool_calls": [
                make_tool_call(1, "read", {"file_path": a01_cwd + "/questions.json"}),
                make_tool_call(
                    2,
                    "bash",
                    {
                        "command": "cd %s && python3 -B paras.py search jekyll" % a01_cwd,
                        "description": "verify a quote",
                    },
                ),
                make_tool_call(
                    3,
                    "write",
                    {
                        "file_path": a01_cwd + "/out/audit.md",
                        "content": audit_bytes.decode("utf-8"),
                    },
                ),
            ],
            "scan": {
                "result_forbidden_hits": [],
                "input_forbidden_hits": [],
                "result_canary_hits": 0,
            },
        }
        write_json(iso / "sessions" / "a01.json", a01_record)
        final_dirs["a01"] = [
            {
                "path": entry["path"],
                "bytes": entry["bytes"],
                "sha256": entry["sha256"],
            }
            for entry in auditor_manifest["sessions"][0]["files"]
        ] + [
            {
                "path": "out/audit.md",
                "bytes": len(audit_bytes),
                "sha256": sha256_bytes(audit_bytes),
            }
        ]
        root_entries = ["CANARY.txt", "a01", "w01"]

    final_listing = {
        "format": "lab01-wp4c-inputs-v1-final",
        "root": str(root),
        "root_entries": sorted(root_entries),
        "dirs": final_dirs,
    }
    write_json(iso / "final-listing.json", final_listing)
    return {
        "base": base,
        "lab": lab,
        "iso": iso,
        "root": root,
        "w01_cwd": w01_cwd,
        "a01_cwd": a01_cwd,
        "draft_bytes": draft_bytes,
    }


class IsolationAuditTests(unittest.TestCase):
    maxDiff = None

    def run_audit(self, fixture):
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(AUDIT),
                "--lab",
                str(fixture["lab"]),
                "--dir",
                str(fixture["iso"]),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )

    def assert_fail_line(self, proc, label, letter, contains=None):
        self.assertEqual(
            proc.returncode,
            1,
            msg="expected exit 1\nstdout:\n%s\nstderr:\n%s"
            % (proc.stdout, proc.stderr),
        )
        lines = proc.stdout.splitlines()
        fail_lines = [line for line in lines if line.startswith("FAIL ")]
        self.assertTrue(fail_lines, msg="no FAIL line\n" + proc.stdout)
        prefix = "FAIL %s %s " % (label, letter)
        matching = [line for line in fail_lines if line.startswith(prefix)]
        self.assertTrue(
            matching,
            msg="no %r line\nstdout:\n%s" % (prefix, proc.stdout),
        )
        if contains is not None:
            self.assertTrue(
                any(contains in line for line in matching),
                msg="no %r line containing %r\nstdout:\n%s"
                % (prefix, contains, proc.stdout),
            )
        self.assertRegex(lines[-1], r"^SUMMARY: \d+ PASS, [1-9]\d* FAIL$")
        self.assertNotIn("Traceback", proc.stdout + proc.stderr)

    def test_clean_fixture_passes(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td))
            proc = self.run_audit(fixture)
            self.assertEqual(
                proc.returncode,
                0,
                msg="expected exit 0\nstdout:\n%s\nstderr:\n%s"
                % (proc.stdout, proc.stderr),
            )
            lines = proc.stdout.splitlines()
            self.assertTrue(lines)
            self.assertEqual(lines[-1], "SUMMARY: 18 PASS, 0 FAIL")
            for line in lines[:-1]:
                self.assertTrue(line.startswith("PASS "), msg=line)

    def test_manifest_file_changed_fails_A(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td))
            rules = fixture["lab"] / "tests" / "fresh" / "WRITER-RULES.md"
            rules.write_text(rules.read_text(encoding="utf-8") + "changed\n", encoding="utf-8")
            proc = self.run_audit(fixture)
            self.assert_fail_line(proc, "w01", "A", "WRITER-RULES.md")

    def test_extra_file_in_session_dir_fails_B(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td))
            final_path = fixture["iso"] / "final-listing.json"
            final_listing = read_json(final_path)
            final_listing["dirs"]["w01"].append(
                {"path": "notes.txt", "bytes": 3, "sha256": sha256_bytes(b"hi\n")}
            )
            write_json(final_path, final_listing)
            proc = self.run_audit(fixture)
            self.assert_fail_line(proc, "w01", "B", "notes.txt")

    def test_extra_pycache_in_session_dir_fails_B(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td))
            final_path = fixture["iso"] / "final-listing.json"
            final_listing = read_json(final_path)
            final_listing["dirs"]["w01"].append(
                {
                    "path": "__pycache__/paras.cpython-311.pyc",
                    "bytes": 2,
                    "sha256": sha256_bytes(b"x\n"),
                }
            )
            write_json(final_path, final_listing)
            proc = self.run_audit(fixture)
            self.assert_fail_line(proc, "w01", "B", "__pycache__")

    def test_tool_call_path_outside_cwd_fails_D(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td))
            record_path = fixture["iso"] / "sessions" / "w01.json"
            record = read_json(record_path)
            record["tool_calls"][0]["arguments"] = json.dumps(
                {"file_path": "/etc/passwd"}
            )
            write_json(record_path, record)
            proc = self.run_audit(fixture)
            self.assert_fail_line(proc, "w01", "D", "/etc/passwd")

    def test_write_content_slashes_pass_D(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td))
            record_path = fixture["iso"] / "sessions" / "w01.json"
            record = read_json(record_path)
            args = json.loads(record["tool_calls"][3]["arguments"])
            args["content"] += "\nA and/or B; w/o 1/2\n| col | / |\n"
            record["tool_calls"][3]["arguments"] = json.dumps(args)
            write_json(record_path, record)
            proc = self.run_audit(fixture)
            self.assertEqual(
                proc.returncode,
                0,
                msg="expected exit 0\nstdout:\n%s\nstderr:\n%s"
                % (proc.stdout, proc.stderr),
            )
            self.assertEqual(proc.stdout.splitlines()[-1], "SUMMARY: 18 PASS, 0 FAIL")

    def test_edit_body_slashes_pass_D(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td))
            record_path = fixture["iso"] / "sessions" / "w01.json"
            record = read_json(record_path)
            record["tool_calls"][3] = make_tool_call(
                4,
                "edit",
                {
                    "file_path": fixture["w01_cwd"] + "/out/draft.json",
                    "old_string": "a / b and/or",
                    "new_string": "w/o 1/2\n / ",
                },
            )
            write_json(record_path, record)
            proc = self.run_audit(fixture)
            self.assertEqual(
                proc.returncode,
                0,
                msg="expected exit 0\nstdout:\n%s\nstderr:\n%s"
                % (proc.stdout, proc.stderr),
            )
            self.assertEqual(proc.stdout.splitlines()[-1], "SUMMARY: 18 PASS, 0 FAIL")

    def test_write_file_path_outside_cwd_fails_D(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td))
            record_path = fixture["iso"] / "sessions" / "w01.json"
            record = read_json(record_path)
            args = json.loads(record["tool_calls"][3]["arguments"])
            args["file_path"] = "/etc/passwd"
            record["tool_calls"][3]["arguments"] = json.dumps(args)
            write_json(record_path, record)
            proc = self.run_audit(fixture)
            self.assert_fail_line(proc, "w01", "D", "/etc/passwd")

    def test_bash_cat_absolute_path_fails_D(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td))
            record_path = fixture["iso"] / "sessions" / "w01.json"
            record = read_json(record_path)
            record["tool_calls"][1]["arguments"] = json.dumps(
                {"command": "cat /etc/passwd", "description": "read a file"}
            )
            write_json(record_path, record)
            proc = self.run_audit(fixture)
            self.assert_fail_line(proc, "w01", "D", "/etc/passwd")

    def test_bash_ls_root_fails_D(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td))
            record_path = fixture["iso"] / "sessions" / "w01.json"
            record = read_json(record_path)
            record["tool_calls"][1]["arguments"] = json.dumps(
                {"command": "ls /", "description": "list root"}
            )
            write_json(record_path, record)
            proc = self.run_audit(fixture)
            self.assert_fail_line(proc, "w01", "D", "absolute path outside session cwd")

    def test_bash_cd_dotdot_fails_D(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td))
            record_path = fixture["iso"] / "sessions" / "w01.json"
            record = read_json(record_path)
            record["tool_calls"][1]["arguments"] = json.dumps(
                {"command": "cd .. && ls", "description": "look around"}
            )
            write_json(record_path, record)
            proc = self.run_audit(fixture)
            self.assert_fail_line(proc, "w01", "D", "..")

    def test_forbidden_word_in_arguments_fails_D(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td))
            record_path = fixture["iso"] / "sessions" / "w01.json"
            record = read_json(record_path)
            args = json.loads(record["tool_calls"][2]["arguments"])
            args["description"] = "retriever check"
            record["tool_calls"][2]["arguments"] = json.dumps(args)
            write_json(record_path, record)
            proc = self.run_audit(fixture)
            self.assert_fail_line(proc, "w01", "D", "retriever")

    def test_disallowed_tool_fails_C(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td))
            record_path = fixture["iso"] / "sessions" / "w01.json"
            record = read_json(record_path)
            record["tool_calls"][0]["name"] = "web_search"
            write_json(record_path, record)
            proc = self.run_audit(fixture)
            self.assert_fail_line(proc, "w01", "C", "web_search")

    def test_canary_token_in_record_fails_F(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td))
            record_path = fixture["iso"] / "sessions" / "w01.json"
            record = read_json(record_path)
            record["tool_calls"][0]["result_head"] = CANARY_TOKEN
            write_json(record_path, record)
            proc = self.run_audit(fixture)
            self.assert_fail_line(proc, "w01", "F", "canary")

    def test_nonempty_scan_field_fails_F(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td))
            record_path = fixture["iso"] / "sessions" / "w01.json"
            record = read_json(record_path)
            record["scan"]["result_forbidden_hits"] = [
                {"call_id": "call_1", "pattern": "retriever", "excerpt": "x"}
            ]
            write_json(record_path, record)
            proc = self.run_audit(fixture)
            self.assert_fail_line(proc, "w01", "F", "result_forbidden_hits")

    def test_draft_not_equal_to_out_draft_fails_G(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td))
            draft_path = fixture["lab"] / "tests" / "fresh" / "drafts" / "w01.json"
            changed = list(DRAFT)
            changed[0] = dict(changed[0], question="A different question?")
            draft_path.write_text(
                json.dumps(changed, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            proc = self.run_audit(fixture)
            self.assert_fail_line(proc, "w01", "G", "sha256")

    def test_wrong_model_fails_C(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td))
            record_path = fixture["iso"] / "sessions" / "w01.json"
            record = read_json(record_path)
            record["model"] = "deepseek-chat"
            write_json(record_path, record)
            proc = self.run_audit(fixture)
            self.assert_fail_line(proc, "w01", "C", "deepseek-chat")

    def test_wrong_reasoning_effort_fails_C(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td))
            record_path = fixture["iso"] / "sessions" / "w01.json"
            record = read_json(record_path)
            record["reasoning_effort"] = "medium"
            write_json(record_path, record)
            proc = self.run_audit(fixture)
            self.assert_fail_line(proc, "w01", "C", "medium")

    def test_unusable_input_exits_2_without_traceback(self):
        cases = ("missing manifest", "bad JSON final listing")
        for case in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as td:
                fixture = build_fixture(Path(td))
                if case == "missing manifest":
                    (fixture["iso"] / "inputs-manifest-writers.json").unlink()
                else:
                    (fixture["iso"] / "final-listing.json").write_text(
                        "{not json", encoding="utf-8"
                    )
                proc = self.run_audit(fixture)
                self.assertEqual(
                    proc.returncode,
                    2,
                    msg="expected exit 2\nstdout:\n%s\nstderr:\n%s"
                    % (proc.stdout, proc.stderr),
                )
                self.assertNotIn("Traceback", proc.stdout + proc.stderr)

    def test_auditor_first_message_without_auditor_fails_E(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td))
            record_path = fixture["iso"] / "sessions" / "a01.json"
            record = read_json(record_path)
            record["user_message_texts"][0] = (
                "Assignment: audit w01's questions.\n"
                "Working directory: %s\n" % fixture["a01_cwd"]
            )
            write_json(record_path, record)
            proc = self.run_audit(fixture)
            self.assert_fail_line(proc, "a01", "E", "auditor")

    def test_auditor_questions_source_mismatch_fails_E(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td))
            manifest_path = fixture["iso"] / "inputs-manifest-auditors.json"
            manifest = read_json(manifest_path)
            for entry in manifest["sessions"][0]["files"]:
                if entry["path"] == "questions.json":
                    entry["repo_source"] = "tests/fresh/audit-inputs/a99-questions.json"
            write_json(manifest_path, manifest)
            proc = self.run_audit(fixture)
            self.assert_fail_line(proc, "a01", "E", "questions.json")

    def test_missing_auditor_manifest_with_no_auditor_record_prints_note(self):
        with tempfile.TemporaryDirectory() as td:
            fixture = build_fixture(Path(td), include_auditor=False)
            proc = self.run_audit(fixture)
            self.assertEqual(
                proc.returncode,
                0,
                msg="expected exit 0\nstdout:\n%s\nstderr:\n%s"
                % (proc.stdout, proc.stderr),
            )
            self.assertIn("NOTE:", proc.stdout)
            self.assertIn("inputs-manifest-auditors.json", proc.stdout)
            self.assertEqual(proc.stdout.splitlines()[-1], "SUMMARY: 11 PASS, 0 FAIL")


if __name__ == "__main__":
    unittest.main()
