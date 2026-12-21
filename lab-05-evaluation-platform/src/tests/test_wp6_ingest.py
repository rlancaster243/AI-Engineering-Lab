"""WP-6 ingest tests: frozen/check_frozen_ingest.py, frozen/restore_ingest.py, the WP-6 command, and the
"frozen/ only" audit. The scratch trees hold tiny labs, so the checks run without the real copies, except
where a test says it checks the real copies (those need the restore step)."""
import builtins
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import testsupport as ts

FROZEN_DIR = os.path.join(ts.LAB, "frozen")
if FROZEN_DIR not in sys.path:
    sys.path.insert(0, FROZEN_DIR)
import check_frozen_ingest as chk  # noqa: E402
import restore_ingest as rst  # noqa: E402
import run_lab05_wp6 as cmd  # noqa: E402

CHECK = os.path.join(FROZEN_DIR, "check_frozen_ingest.py")
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
BASE = "c9e108bc20bfd83a5a5761248265b3b7c836916f"
LIVE = ("lab-01-document-assistant", "lab-02-voice-receptionist", "lab-03-invoice-processing", "lab-04-research-assistant")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def make_ingest(root, files=None):
    """Scratch frozen dir with lab-02/03/04, each holding the given files {rel: bytes} (default two)."""
    files = files or {"docs/a.md": b"alpha\n", "outputs/b.json": b"{}\n"}
    for lab, folder in chk.LABS.items():
        os.makedirs(os.path.join(root, lab), exist_ok=True)
        lines = []
        for rel, data in sorted(files.items()):
            p = os.path.join(root, lab, *rel.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(data)
            lines.append("%s  %s\t%s/%s" % (sha(data), rel, folder, rel))
        with open(os.path.join(root, lab, "MANIFEST.sha256"), "w", newline="") as f:
            f.write("\n".join(lines) + "\n")


def run_check(root, *extra):
    p = subprocess.run([sys.executable, "-B", CHECK, "--frozen-dir", root] + list(extra),
                       capture_output=True, text=True, env=ENV)
    return p.returncode, p.stdout + p.stderr


class CheckScript(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        make_ingest(self.t.name)

    def test_clean_tree_exits_0(self):
        rc, out = run_check(self.t.name)
        self.assertEqual(rc, 0, out)
        self.assertIn("OK: 6 listed files in 3 labs, 0 problem(s)", out)

    def test_changed_byte_exits_1_and_names_the_file(self):
        with open(os.path.join(self.t.name, "lab-03", "docs", "a.md"), "ab") as f:
            f.write(b"x")
        rc, out = run_check(self.t.name)
        self.assertEqual(rc, 1)
        self.assertIn("lab-03: MISMATCH docs/a.md", out)

    def test_missing_file_exits_1(self):
        os.remove(os.path.join(self.t.name, "lab-02", "outputs", "b.json"))
        rc, out = run_check(self.t.name)
        self.assertEqual(rc, 1)
        self.assertIn("lab-02: MISSING outputs/b.json", out)

    def test_unlisted_file_exits_1(self):
        with open(os.path.join(self.t.name, "lab-04", "extra.txt"), "w") as f:
            f.write("x")
        rc, out = run_check(self.t.name)
        self.assertEqual(rc, 1)
        self.assertIn("lab-04: UNLISTED extra.txt", out)

    def test_symlink_exits_1(self):
        p = os.path.join(self.t.name, "lab-02", "docs", "a.md")
        os.remove(p)
        os.symlink(os.path.join(self.t.name, "lab-03", "docs", "a.md"), p)
        rc, out = run_check(self.t.name)
        self.assertEqual(rc, 1)
        self.assertIn("lab-02: SYMLINK docs/a.md", out)

    def test_malformed_manifest_lines_exit_1(self):
        m = os.path.join(self.t.name, "lab-02", "MANIFEST.sha256")
        with open(m, newline="") as f:
            good = f.read()
        for bad in (good.replace("lab-02-voice-receptionist/", "lab-03-invoice-processing/", 1),   # wrong source prefix
                    good.replace("\n", "\r\n"),                                                      # carriage return
                    good + good.split("\n")[0] + "\n",                                               # duplicate path
                    good.replace("docs/a.md", "../a.md", 1)):
            with open(m, "w", newline="") as f:
                f.write(bad)
            rc, out = run_check(self.t.name)
            self.assertEqual(rc, 1, out)
            self.assertIn("MALFORMED", out)

    def test_empty_manifest_exits_1(self):
        with open(os.path.join(self.t.name, "lab-04", "MANIFEST.sha256"), "w") as f:
            f.write("")
        rc, out = run_check(self.t.name)
        self.assertEqual(rc, 1)
        self.assertIn("EMPTY manifest", out)

    def test_missing_manifest_exits_2(self):
        os.remove(os.path.join(self.t.name, "lab-03", "MANIFEST.sha256"))
        rc, out = run_check(self.t.name)
        self.assertEqual(rc, 2, out)

    def test_invalid_source_ref_exits_2(self):
        rc, _ = run_check(self.t.name, "--source-ref", "main; rm -rf")
        self.assertEqual(rc, 2)

    def test_source_ref_compares_with_the_git_blob(self):
        repo = os.path.join(self.t.name, "repo")
        os.makedirs(repo)
        git = lambda *a: subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t"] + list(a),
                                        capture_output=True, text=True, check=True)
        git("init", "-q")
        for lab, folder in chk.LABS.items():
            for rel, data in {"docs/a.md": b"alpha\n", "outputs/b.json": b"{}\n"}.items():
                p = os.path.join(repo, folder, *rel.split("/"))
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "wb") as f:
                    f.write(data)
        git("add", "-A")
        git("commit", "-q", "-m", "x")
        ref = git("rev-parse", "HEAD").stdout.strip()
        rc, out = run_check(self.t.name, "--source-ref", ref, "--repo", repo)
        self.assertEqual(rc, 0, out)
        # a copy that matches its manifest but differs from the blob is a SOURCE-MISMATCH
        make_ingest(self.t.name, {"docs/a.md": b"other\n", "outputs/b.json": b"{}\n"})
        rc, out = run_check(self.t.name, "--source-ref", ref, "--repo", repo)
        self.assertEqual(rc, 1)
        self.assertIn("SOURCE-MISMATCH docs/a.md", out)

    def test_ingest_summary_reports_manifest_hashes(self):
        problems, info = cmd.ingest_summary(self.t.name)
        self.assertEqual(problems, [])
        self.assertEqual(info["check_exit"], 0)
        for lab in chk.LABS:
            with open(os.path.join(self.t.name, lab, "MANIFEST.sha256"), "rb") as f:
                self.assertEqual(info["labs"][lab]["manifest_sha256"], sha(f.read()))


class RestoreScript(unittest.TestCase):
    def test_restore_writes_the_listed_bytes_from_git(self):
        with tempfile.TemporaryDirectory() as t:
            repo = os.path.join(t, "repo")
            os.makedirs(repo)
            git = lambda *a: subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t"] + list(a),
                                            capture_output=True, text=True, check=True)
            git("init", "-q")
            data = {"docs/a.md": b"alpha\r\n\x00\xff\n", "outputs/b.json": b"{}\n"}
            for folder in chk.LABS.values():
                for rel, d in data.items():
                    p = os.path.join(repo, folder, *rel.split("/"))
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    with open(p, "wb") as f:
                        f.write(d)
            git("add", "-A")
            git("commit", "-q", "-m", "x")
            ref = git("rev-parse", "HEAD").stdout.strip()
            fd = os.path.join(t, "frozen")
            make_ingest(fd, data)
            shutil.rmtree(os.path.join(fd, "lab-02", "docs"))
            self.assertEqual(run_check(fd)[0], 1)
            self.assertEqual(rst.main(["--commit", ref, "--repo", repo, "--frozen-dir", fd]), 0)
            rc, out = run_check(fd, "--source-ref", ref, "--repo", repo)
            self.assertEqual(rc, 0, out)

    def test_restore_reports_an_unreadable_source(self):
        with tempfile.TemporaryDirectory() as t:
            repo = os.path.join(t, "repo")
            subprocess.run(["git", "init", "-q", repo], check=True)
            make_ingest(os.path.join(t, "f"))
            with mock.patch("sys.stdout", new_callable=io.StringIO):
                self.assertEqual(rst.main(["--commit", BASE, "--repo", repo, "--frozen-dir", os.path.join(t, "f")]), 1)


class RealManifests(unittest.TestCase):
    def test_manifests_list_the_18_files_with_lab_prefixed_sources(self):
        total = 0
        for lab, folder in chk.LABS.items():
            with open(os.path.join(FROZEN_DIR, lab, "MANIFEST.sha256"), "r", encoding="utf-8", newline="") as f:
                problems = []
                entries = chk.parse_manifest(f.read(), folder, problems)
            self.assertEqual(problems, [])
            self.assertEqual(len(entries), 6, lab)
            for _sha, rel, src in entries:
                self.assertEqual(src, folder + "/" + rel)
            total += len(entries)
        self.assertEqual(total, 18)

    def test_real_copies_match_manifests_and_base_blobs(self):
        """Needs the restore step (frozen/restore_ingest.py) on a clean checkout."""
        rc, out = run_check(FROZEN_DIR)
        self.assertEqual(rc, 0, out)
        self.assertIn("OK: 18 listed files in 3 labs, 0 problem(s)", run_check(FROZEN_DIR)[1])
        # The blob comparison needs a repository that holds the base commit (a git archive export has none).
        have = subprocess.run(["git", "cat-file", "-e", BASE + "^{commit}"], cwd=ts.LAB, capture_output=True).returncode == 0
        if not have:
            self.skipTest("no repository with the base commit here; the manifest check above passed")
        rc, out = run_check(FROZEN_DIR, "--source-ref", BASE, "--repo", ts.LAB)
        self.assertEqual(rc, 0, out)


class FrozenOnly(unittest.TestCase):
    """No WP-6 code opens a live folder of Labs 01 to 04 at grade time."""

    def test_command_touches_no_live_lab_folder(self):
        seen = []
        real_open, real_walk, real_isfile, real_islink = builtins.open, os.walk, os.path.isfile, os.path.islink
        real_listdir, real_scandir = os.listdir, os.scandir

        def rec(p):
            seen.append(os.fspath(p) if isinstance(p, (str, bytes, os.PathLike)) else str(p))

        def f_open(p, *a, **k):
            rec(p)
            return real_open(p, *a, **k)

        def f_walk(p, *a, **k):
            rec(p)
            return real_walk(p, *a, **k)

        def f_isfile(p):
            rec(p)
            return real_isfile(p)

        def f_islink(p):
            rec(p)
            return real_islink(p)

        def f_listdir(p="."):
            rec(p)
            return real_listdir(p)

        def f_scandir(p="."):
            rec(p)
            return real_scandir(p)

        with tempfile.TemporaryDirectory() as out, mock.patch("builtins.open", f_open), \
                mock.patch("os.walk", f_walk), mock.patch("os.path.isfile", f_isfile), \
                mock.patch("os.path.islink", f_islink), mock.patch("os.listdir", f_listdir), \
                mock.patch("os.scandir", f_scandir), mock.patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(cmd.main(["--out", out]), 0)
        self.assertGreater(len(seen), 50)
        self.assertTrue(any(os.sep + "frozen" + os.sep + "lab-02" in p for p in seen))
        live = [p for p in seen if any(("/" + n) in p.replace(os.sep, "/") for n in LIVE)]
        self.assertEqual(live, [])

    def test_wp6_sources_open_no_live_folder_name(self):
        for name in ("run_lab05_wp6.py", "scorer_abstain_correct.py"):
            with open(os.path.join(ts.SRC, name), encoding="utf-8") as f:
                text = f.read()
            for n in LIVE:
                self.assertNotIn(n, text, (name, n))
        # The ingest scripts name Labs 02 to 04 only as manifest source-path prefixes (the LABS table).
        for name in ("check_frozen_ingest.py", "restore_ingest.py"):
            with open(os.path.join(FROZEN_DIR, name), encoding="utf-8") as f:
                text = f.read()
            self.assertEqual(text.count("lab-01-document-assistant"), 0, name)


class Command(unittest.TestCase):
    def _scratch_ingest(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        d = os.path.join(t.name, "frozen")
        for lab in chk.LABS:
            shutil.copytree(os.path.join(FROZEN_DIR, lab), os.path.join(d, lab))
        return d

    def test_refuses_when_an_ingest_file_changed_and_writes_nothing(self):
        d = self._scratch_ingest()
        p = os.path.join(d, "lab-04", "outputs", "wp5-measurement.json")
        with open(p, "ab") as f:
            f.write(b" ")
        with tempfile.TemporaryDirectory() as out, mock.patch("sys.stderr", new_callable=io.StringIO) as err, \
                mock.patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(cmd.main(["--out", out, "--ingest-dir", d]), 1)
            self.assertEqual(os.listdir(out), [])
        self.assertIn("REFUSING TO RUN: the ingest check found", err.getvalue())

    def test_refuses_when_an_ingest_file_is_missing(self):
        d = self._scratch_ingest()
        os.remove(os.path.join(d, "lab-02", "docs", "engineering", "returns", "RT-L02-WP1-return.md"))
        with tempfile.TemporaryDirectory() as out, mock.patch("sys.stderr", new_callable=io.StringIO), \
                mock.patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(cmd.main(["--out", out, "--ingest-dir", d]), 1)
            self.assertEqual(os.listdir(out), [])

    def test_record_is_deterministic_and_holds_no_bar_no_judged_row_no_blend(self):
        outs = []
        for _ in range(2):
            with tempfile.TemporaryDirectory() as out, mock.patch("sys.stdout", new_callable=io.StringIO):
                self.assertEqual(cmd.main(["--out", out]), 0)
                with open(os.path.join(out, cmd.RECORD_NAME), "rb") as f:
                    outs.append(f.read())
        self.assertEqual(outs[0], outs[1])
        rec = json.loads(outs[0].decode("utf-8"))
        self.assertEqual((rec["human_agreement"], rec["human_n"], rec["judged_rows"], rec["bar"]), ("OPEN", 0, [], None))
        self.assertEqual(rec["canfail_on_head"]["probes"]["caught"], 3)
        self.assertEqual(rec["canfail_on_head"]["required"], {"caught": 8, "n": 8, "not_caught_case_ids": []})
        self.assertEqual(rec["canfail_on_head"]["control"]["false_alarms"], 0)
        self.assertEqual(rec["abstain_correct_partial"]["counts"], {"fail": 3, "pass": 17, "n": 20})
        self.assertEqual(rec["abstain_correct_partial"]["full_suite_abstain_correct"], "OPEN")
        self.assertEqual(rec["ingest_check"]["check_exit"], 0)
        self.assertEqual(len(rec["ingest_check"]["files"]), 18)
        self.assertFalse(rec["wp3_rerun_vs_committed_wp3_record"]["bytes_equal"])
        text = outs[0].decode("utf-8")
        import re
        self.assertIsNone(re.search(r"12\s*(of|/)\s*16", text))
        import validate
        errs = []
        for k in ("canfail_on_head", "abstain_correct_partial", "ingest_check"):
            validate._names({kk: None for kk in rec[k]}, k, errs)
        self.assertEqual(errs, [])

    def test_committed_record_matches_a_fresh_record(self):
        committed = os.path.join(ts.LAB, "docs", "engineering", "returns", "evidence", cmd.RECORD_NAME)
        if not os.path.exists(committed):
            self.skipTest("no committed WP-6 record yet")
        with tempfile.TemporaryDirectory() as out, mock.patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(cmd.main(["--out", out]), 0)
            with open(os.path.join(out, cmd.RECORD_NAME), "rb") as a, open(committed, "rb") as b:
                self.assertEqual(a.read(), b.read())


if __name__ == "__main__":
    unittest.main()
