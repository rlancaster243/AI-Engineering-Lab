"""WP-4 tests: label register, harness, agreement counts, calibration record, command, human packet."""
import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest

import testsupport as ts
import calibration as cal
import evidence as ev
import human_packet
import run_lab05_wp4 as cmd

SCRIPT = os.path.join(ts.SRC, "run_lab05_wp4.py")
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
PACKET_COMMITTED = os.path.join(ts.LAB, "docs", "engineering", "wp4-human-review-packet.md")
RECORD_COMMITTED = os.path.join(ts.LAB, "docs", "engineering", "returns", "evidence", "wp4-calibration-record.json")


def read(p):
    with open(p, "rb") as f:
        return f.read()


def tiny_root(root, judge, reference, human=None, ids=("I001", "I002", "I003")):
    """A tiny frozen root with a packet, a key, and label files. Returns (register, evidence)."""
    packet = "# Layer B review\n\nintro\n\n" + "".join(
        "## %s\n\n**Question** q %s\n\n**Claim** c %s\n\n**Passage**\n\np %s\n\n" % (i, i, i, i) for i in ids)
    key = json.dumps({"seed": 1, "items": {i: "Q0%d-c1" % n for n, i in enumerate(ids, 1)}})
    files = {cal.PACKET: packet.encode(), cal.KEY: key.encode(), cal.CLAUDEBOT: judge.encode(), cal.EXAMINER: reference.encode()}
    if human is not None:
        files[cal.WP6 + "human-labels.txt"] = human.encode()
    ts.make_frozen(root, files)
    e = ev.Evidence(root)
    reg = {"schema": cal.SCHEMA_REGISTER, "agent_seats": ["Debug Examiner"], "human_label_files": [],
           "files": [
               {"path": cal.CLAUDEBOT, "role": "judge", "sha256": ev.sha256_bytes(files[cal.CLAUDEBOT]),
                "writer": "ClaudeBot reviewer seat", "writer_kind": "agent"},
               {"path": cal.EXAMINER, "role": "agent_reference", "sha256": ev.sha256_bytes(files[cal.EXAMINER]),
                "writer": "Debug Examiner", "writer_kind": "agent"}]}
    if human is not None:
        reg["files"].append({"path": cal.WP6 + "human-labels.txt", "role": "human", "writer": "R. Reviewer",
                             "writer_kind": "human", "sha256": ev.sha256_bytes(files[cal.WP6 + "human-labels.txt"])})
        reg["human_label_files"] = [cal.WP6 + "human-labels.txt"]
    return reg, e


L3 = "I001 SUPPORTED a\nI002 SUPPORTED b\nI003 UNSUPPORTED c\n"


class RegisterTests(unittest.TestCase):
    def setUp(self):
        self.reg, self.sha = cal.load_register()

    def test_committed_register_ok(self):
        self.assertEqual(cal.check_register(self.reg), [])

    def test_committed_register_marks_layer_b_files_agent_and_no_human(self):
        kinds = {f["path"]: f["writer_kind"] for f in self.reg["files"]}
        self.assertEqual(kinds, {cal.CLAUDEBOT: "agent", cal.EXAMINER: "agent"})
        self.assertEqual(self.reg["human_label_files"], [])

    def test_committed_register_sha_matches_files(self):
        e = ev.Evidence()
        for f in self.reg["files"]:
            self.assertEqual(f["sha256"], e.sha_of(f["path"]))
        self.assertEqual(e.sha_of(cal.EXAMINER), "7e8fe2385abaeb19b2d57eb1865042e5111fbe53e03cc7225159efdd4bda0407")
        self.assertEqual(e.sha_of(cal.CLAUDEBOT), "078aefadf2e9a1ab716dbe29651bf782fdf1a9a49089f7bdaa95deee5e1009d4")

    def test_human_kind_with_agent_seat_writer_rejected(self):
        r = copy.deepcopy(self.reg)
        r["files"][1].update(role="human", writer_kind="human")
        r["human_label_files"] = [cal.EXAMINER]
        self.assertTrue(any("agent seat" in e for e in cal.check_register(r)))

    def test_layer_b_file_marked_human_rejected_even_with_human_name(self):
        r = copy.deepcopy(self.reg)
        r["files"][1].update(role="human", writer_kind="human", writer="A. Person")
        r["human_label_files"] = [cal.EXAMINER]
        self.assertTrue(any("Layer B" in e for e in cal.check_register(r)))

    def test_missing_fields_rejected(self):
        for key in ("sha256", "writer", "writer_kind", "path"):
            r = copy.deepcopy(self.reg)
            del r["files"][0][key]
            self.assertTrue(cal.check_register(r), key)

    def test_bad_schema_and_roles(self):
        self.assertTrue(cal.check_register({"schema": "x"}))
        r = copy.deepcopy(self.reg)
        r["files"][0]["role"] = "agent_reference"
        self.assertTrue(cal.check_register(r))

    def test_human_list_must_match(self):
        r = copy.deepcopy(self.reg)
        r["human_label_files"] = ["x.txt"]
        self.assertTrue(any("human_label_files" in e for e in cal.check_register(r)))

    def test_is_agent_seat(self):
        for w in ("Debug Examiner", "ClaudeBot reviewer seat", "codexbot", "some LLM judge"):
            self.assertTrue(cal.is_agent_seat(w), w)
        self.assertFalse(cal.is_agent_seat("R. Reviewer"))


class ParseTests(unittest.TestCase):
    def test_parse_labels(self):
        got = cal.parse_labels(L3)
        self.assertEqual(got["I003"], ("UNSUPPORTED", "c"))

    def test_bad_lines_rejected(self):
        for bad in ("I001 MAYBE x\n", "I1 SUPPORTED x\n", "I001 SUPPORTED a\nI001 SUPPORTED b\n"):
            with self.assertRaises(cal.CalibrationError):
                cal.parse_labels(bad)

    def test_packet_has_19_items_with_fields(self):
        items = cal.parse_packet(ev.Evidence().read(cal.PACKET).decode("utf-8"))
        self.assertEqual([i[0] for i in items], ["I%03d" % n for n in range(1, 20)])
        for _id, q, c, p in items:
            self.assertTrue(q and c and p)


class AgreementTests(unittest.TestCase):
    def build(self, judge, reference, human=None):
        with tempfile.TemporaryDirectory() as d:
            reg, e = tiny_root(d, judge, reference, human)
            return cal.build_record(e, reg, "0" * 64)

    def test_all_agree(self):
        r = self.build(L3, L3)
        self.assertEqual((r["agent_agreement"]["agree"], r["agent_agreement"]["n"]), (3, 3))
        self.assertEqual(r["human_agreement"], "OPEN")
        self.assertEqual(r["human_n"], 0)

    def test_one_changed_judge_label_lowers_count_by_one(self):
        r = self.build(L3.replace("I001 SUPPORTED", "I001 UNSUPPORTED"), L3)
        self.assertEqual((r["agent_agreement"]["agree"], r["agent_agreement"]["n"]), (2, 3))
        self.assertEqual([x["item_id"] for x in r["items"] if x["agreement"]["agent_reference"] is False], ["I001"])
        self.assertEqual(r["judge_self_agreement"]["agree"], 3)  # the judge always matches its own file

    def test_self_agreement_marked_not_independent(self):
        r = self.build(L3, L3)
        self.assertIs(r["judge_self_agreement"]["independent"], False)

    def test_missing_item_not_counted_in_n(self):
        r = self.build(L3, "I001 SUPPORTED a\nI002 SUPPORTED b\n")
        self.assertEqual((r["agent_agreement"]["agree"], r["agent_agreement"]["n"]), (2, 2))
        row = [x for x in r["items"] if x["item_id"] == "I003"][0]
        self.assertIsNone(row["agreement"]["agent_reference"])

    def test_human_file_gives_human_agreement(self):
        r = self.build(L3, L3, human="I001 SUPPORTED a\nI002 UNSUPPORTED b\n")
        self.assertEqual(r["human_agreement"], "1/2")
        self.assertEqual(r["human_n"], 2)
        self.assertEqual(r["gaps"], [])
        self.assertEqual(r["agent_agreement"]["n"], 3)  # sources stay separate
        self.assertEqual(r["human_source"]["writer_kind"], "human")

    def test_register_sha_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            reg, e = tiny_root(d, L3, L3)
            reg["files"][0]["sha256"] = "1" * 64
            with self.assertRaises(cal.CalibrationError):
                cal.build_record(e, reg, "0" * 64)

    def test_register_with_agent_marked_human_refused_by_harness(self):
        with tempfile.TemporaryDirectory() as d:
            reg, e = tiny_root(d, L3, L3)
            reg["files"][1].update(role="human", writer_kind="human")
            reg["human_label_files"] = [cal.EXAMINER]
            with self.assertRaises(cal.CalibrationError):
                cal.build_record(e, reg, "0" * 64)

    def test_unknown_item_id_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            reg, e = tiny_root(d, L3 + "I004 SUPPORTED z\n", L3)
            with self.assertRaises(cal.CalibrationError):
                cal.build_record(e, reg, "0" * 64)


class JudgedRowTests(unittest.TestCase):
    def row(self, **kw):
        r = {"kind": "judge", "judge_id": "j", "agreement_rate": 0.5, "agreement_n": 4, "question_id": "Q05",
             "subset": "Q", "dimension": cal.DIMENSION, "value": "supported", "label": "OBSERVED",
             "detail": {"label_source": "agent_reference", "human_n": 0, "human_agreement": "OPEN"}}
        r.update(kw)
        return r

    def test_good_row(self):
        self.assertEqual(cal.check_judged_rows([self.row()]), [])

    def test_missing_each_key_rejected(self):
        for k in cal.RULE_JUDGE_KEYS:
            r = self.row()
            del r[k]
            self.assertTrue(cal.check_judged_rows([r]), k)

    def test_bad_values_rejected(self):
        for kw in ({"agreement_rate": 1.5}, {"agreement_rate": True}, {"agreement_n": 0}, {"agreement_n": 2.0},
                   {"judge_id": ""}):
            self.assertTrue(cal.check_judged_rows([self.row(**kw)]), kw)

    def test_label_source_and_human_open_required(self):
        self.assertTrue(cal.check_judged_rows([self.row(detail={"human_n": 0, "human_agreement": "OPEN"})]))
        self.assertTrue(cal.check_judged_rows([self.row(detail={"label_source": "x", "human_n": 0, "human_agreement": "0.9"})]))

    def test_does_not_replace_rule_score(self):
        self.assertTrue(cal.check_judged_rows([self.row(dimension="grounding")]))
        rule = [{"question_id": "Q05", "dimension": cal.DIMENSION}]
        self.assertTrue(cal.check_judged_rows([self.row()], rule))


class RecordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rec = cal.run()

    def test_nineteen_item_rows_with_fields(self):
        self.assertEqual(len(self.rec["items"]), 19)
        for r in self.rec["items"]:
            self.assertEqual(set(r), {"item_id", "claim_id", "judge_label", "reference_labels", "agreement"})
        self.assertEqual(self.rec["items"][16]["claim_id"], "CF-PARAPHRASE")
        self.assertEqual(self.rec["items"][8]["judge_label"], "UNSUPPORTED")

    def test_human_open_and_agent_proxy(self):
        self.assertEqual(self.rec["human_agreement"], "OPEN")
        self.assertEqual(self.rec["human_n"], 0)
        self.assertEqual((self.rec["agent_agreement"]["agree"], self.rec["agent_agreement"]["n"]), (19, 19))
        self.assertIn("agent-agreement proxy", self.rec["agent_agreement"]["kind"])
        self.assertTrue(all(r["reference_labels"]["human"] is None for r in self.rec["items"]))
        self.assertTrue(all(r["agreement"]["human"] is None for r in self.rec["items"]))

    def test_judge_independence_recorded_and_no_judged_rows(self):
        self.assertIs(self.rec["judge_self_agreement"]["independent"], False)
        self.assertEqual(self.rec["judge"]["writer_kind"], "agent")
        self.assertEqual(self.rec["judged_rows"], [])

    def test_no_blended_score_key(self):
        def keys(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    yield k
                    yield from keys(v)
            elif isinstance(o, list):
                for v in o:
                    yield from keys(v)
        bad = [k for k in keys(self.rec) if any(w in k for w in ("blend", "overall", "composite", "total", "mean"))]
        self.assertEqual(bad, [])

    def test_committed_record_is_byte_identical_to_a_fresh_run(self):
        self.assertEqual(read(RECORD_COMMITTED), ts.records.canonical_bytes(self.rec))


class CommandTests(unittest.TestCase):
    def run_cmd(self, out, *extra):
        return subprocess.run([sys.executable, "-B", SCRIPT, "--out", out] + list(extra),
                              capture_output=True, text=True, env=ENV)

    def test_two_runs_identical_bytes(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            p1, p2 = self.run_cmd(a), self.run_cmd(b)
            self.assertEqual((p1.returncode, p2.returncode), (0, 0), p1.stderr)
            self.assertEqual(read(os.path.join(a, cmd.RECORD_NAME)), read(os.path.join(b, cmd.RECORD_NAME)))
            self.assertIn("human_agreement: OPEN | human_n: 0", p1.stdout)
            self.assertIn("agent_agreement: 19/19", p1.stdout)

    def test_other_working_directory(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as cwd:
            p = subprocess.run([sys.executable, "-B", SCRIPT, "--out", a], capture_output=True, text=True, env=ENV, cwd=cwd)
            self.assertEqual(p.returncode, 0, p.stderr)

    def test_refuses_when_frozen_root_changed(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as out:
            root = os.path.join(d, "lab-01")
            import shutil
            shutil.copytree(ev.DEFAULT_ROOT, root)
            t = os.path.join(root, *cal.KEY.split("/"))
            data = read(t)
            with open(t, "wb") as f:
                f.write(data + b" ")
            p = self.run_cmd(os.path.join(out, "o"), "--frozen-root", root)
            self.assertEqual(p.returncode, 1)
            self.assertFalse(os.path.exists(os.path.join(out, "o")))

    def test_refuses_a_rejected_register(self):
        with tempfile.TemporaryDirectory() as d:
            reg, _ = cal.load_register()
            reg["files"][1].update(role="human", writer_kind="human")
            reg["human_label_files"] = [cal.EXAMINER]
            rp = os.path.join(d, "r.json")
            with open(rp, "w") as f:
                json.dump(reg, f)
            p = self.run_cmd(os.path.join(d, "o"), "--register", rp)
            self.assertEqual(p.returncode, 1)
            self.assertFalse(os.path.exists(os.path.join(d, "o")))


class HumanPacketTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = read(PACKET_COMMITTED).decode("utf-8")

    def test_committed_packet_matches_generator(self):
        e = ev.Evidence()
        self.assertEqual(self.text, human_packet.render(e.read(cal.PACKET).decode("utf-8"), e.sha_of(cal.PACKET)))

    def test_nineteen_items_with_empty_label_fields(self):
        self.assertEqual(self.text.count("\n## I"), 19)
        self.assertEqual(self.text.count("\nHuman label:\n\nReason:\n"), 19)

    def test_no_agent_label_or_justification(self):
        self.assertNotIn("SUPPORTED", self.text)
        e = ev.Evidence()
        for p in (cal.EXAMINER, cal.CLAUDEBOT):
            for lab, just in cal.parse_labels(e.read(p).decode("utf-8")).values():
                self.assertNotIn(just, self.text)

    def test_register_line_one_tag(self):
        self.assertEqual(self.text.split("\n")[0], "[register: ste-core]")


if __name__ == "__main__":
    unittest.main()
