"""WP-4 tests: label register, harness, agreement counts, calibration record, command, human packet."""
import copy
import json
import os
import re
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


SYNTH_REVIEWER = "Rowan Quill"  # clearly synthetic test name, never committed as a label
HUMAN_REL = cal.HUMAN_DIR + "synthetic-test-labels.txt"


def human_text(body, name=SYNTH_REVIEWER):
    return "Reviewer: %s\n%s" % (name, body)


def tiny_root(root, judge, reference, human=None, ids=("I001", "I002", "I003"), lab=None):
    """A tiny frozen root with a packet, a key, and label files. Returns (register, evidence).
    A human file (full text) is written under lab/docs/engineering/human-labels/, outside the manifest."""
    packet = "# Layer B review\n\nintro\n\n" + "".join(
        "## %s\n\n**Question** q %s\n\n**Claim** c %s\n\n**Passage**\n\np %s\n\n" % (i, i, i, i) for i in ids)
    key = json.dumps({"seed": 1, "items": {i: "Q0%d-c1" % n for n, i in enumerate(ids, 1)}})
    files = {cal.PACKET: packet.encode(), cal.KEY: key.encode(), cal.CLAUDEBOT: judge.encode(), cal.EXAMINER: reference.encode()}
    ts.make_frozen(root, files)
    e = ev.Evidence(root)
    reg = {"schema": cal.SCHEMA_REGISTER, "agent_seats": ["Debug Examiner"], "human_label_files": [],
           "files": [
               {"path": cal.CLAUDEBOT, "role": "judge", "sha256": ev.sha256_bytes(files[cal.CLAUDEBOT]),
                "writer": "ClaudeBot reviewer seat", "writer_kind": "agent"},
               {"path": cal.EXAMINER, "role": "agent_reference", "sha256": ev.sha256_bytes(files[cal.EXAMINER]),
                "writer": "Debug Examiner", "writer_kind": "agent"}]}
    reg["human_reviewers"] = []
    if human is not None:
        full = os.path.join(lab, *HUMAN_REL.split("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as f:
            f.write(human.encode())
        reg["files"].append({"path": HUMAN_REL, "role": "human", "writer": SYNTH_REVIEWER,
                             "writer_kind": "human", "sha256": ev.sha256_bytes(human.encode())})
        reg["human_label_files"] = [HUMAN_REL]
        reg["human_reviewers"] = [SYNTH_REVIEWER]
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
        for w in ("Debug Examiner", "ClaudeBot reviewer seat", "codexbot", "claude-fable-5-2", "deepseek-v3", "Grok", "llama-3", "n/a", "none",
                  "claude-opus-5-5", "gpt-6.2-sol", "Claude", "Codex", "Mesh Orchestrator", "TBD", "unknown", "x", ""):
            self.assertTrue(cal.is_agent_seat(w), w)
        for w in ("Rowan Quill", "Na Li", "Ai Tanaka", "Judge Mathis", "Human Rivera", "Test Okafor"):
            self.assertFalse(cal.is_agent_seat(w), w)

    def test_ordinary_names_accepted_when_on_allowlist(self):
        for w in ("Na Li", "Ai Tanaka", "Judge Mathis"):
            self.assertEqual(self.human_entry(w, [w]), [], w)

    def human_entry(self, writer, reviewers):
        r = copy.deepcopy(self.reg)
        r["files"].append({"path": HUMAN_REL, "role": "human", "writer": writer, "writer_kind": "human",
                           "sha256": "3" * 64})
        r["human_label_files"] = [HUMAN_REL]
        r["human_reviewers"] = reviewers
        return cal.check_register(r)

    def test_committed_human_reviewers_empty(self):
        self.assertEqual(self.reg["human_reviewers"], [])

    def test_human_writer_must_be_on_allowlist(self):
        self.assertEqual(self.human_entry(SYNTH_REVIEWER, [SYNTH_REVIEWER]), [])
        self.assertTrue(any("human_reviewers" in e for e in self.human_entry(SYNTH_REVIEWER, [])))
        self.assertTrue(any("human_reviewers" in e for e in self.human_entry(SYNTH_REVIEWER, ["Other Person"])))

    def test_model_ids_and_generic_names_rejected_as_human_writers(self):
        for w in ("claude-fable-5-2", "claude-opus-5-5", "gpt-6.2-sol", "Claude", "Codex", "Mesh Orchestrator",
                  "TBD", "unknown", "x"):
            # even when the name is put on the allowlist, it is rejected
            errs = self.human_entry(w, [w])
            self.assertTrue(any("agent" in e for e in errs), w)
            # and when it is not on the allowlist
            self.assertTrue(any("not on human_reviewers" in e for e in self.human_entry(w, [])), w)

    def test_judge_and_reference_must_be_different_files(self):
        r = copy.deepcopy(self.reg)
        r["files"][1]["path"] = r["files"][0]["path"]
        self.assertTrue(any("same file" in e for e in cal.check_register(r)))

    def test_judge_and_reference_roles_tied_to_preregistered_paths(self):
        r = copy.deepcopy(self.reg)
        r["files"][0]["path"], r["files"][1]["path"] = r["files"][1]["path"], r["files"][0]["path"]
        errs = cal.check_register(r)
        self.assertTrue(any("role judge must use" in e for e in errs), errs)
        self.assertTrue(any("role agent_reference must use" in e for e in errs), errs)
        r = copy.deepcopy(self.reg)
        r["files"][0]["path"] = "checker/output/wp6/other.txt"
        self.assertTrue(any("role judge must use" in e for e in cal.check_register(r)))

    def test_mesh_seats_rejected_even_on_allowlist(self):
        for w in ("Principal Architect", "Solutions Architecture", "Delivery Engineer", "Mesh Orchestrator",
                  "Debug Examiner", "CodexBot", "principal architect", "DELIVERY ENGINEER"):
            self.assertTrue(cal.is_agent_seat(w), w)
            self.assertTrue(any("agent" in e for e in self.human_entry(w, [w])), w)
        self.assertFalse(cal.is_agent_seat("Rowan Architect"))

    def test_agent_file_writer_tied_to_known_path(self):
        for idx in (0, 1):
            r = copy.deepcopy(self.reg)
            r["files"][idx]["writer"] = "Some Other Seat"
            self.assertTrue(any("known writer" in e for e in cal.check_register(r)), idx)

    def test_model_family_digits_and_chatgpt_rejected(self):
        for w in ("gpt6", "ChatGPT", "claude3", "Fable5", "gpt-6.2-sol"):
            self.assertTrue(cal.is_agent_seat(w), w)

    def test_malformed_register_returns_errors_not_exceptions(self):
        def mut(**kw):
            r = copy.deepcopy(self.reg)
            r["files"].append(dict({"path": HUMAN_REL, "role": "human", "writer": "Rowan Quill",
                                    "writer_kind": "human", "sha256": "3" * 64}, **kw))
            r["human_reviewers"] = ["Rowan Quill"]
            r["human_label_files"] = [HUMAN_REL]
            return r
        cases = {
            "role list": mut(role=["human"]),
            "role dict": mut(role={"a": 1}),
            "writer number": mut(writer=5),
            "writer list": mut(writer=["x"]),
            "path list": mut(path=["a"]),
            "path number": mut(path=7),
            "kind list": mut(writer_kind=["human"]),
        }
        r = mut()
        r["human_label_files"] = [HUMAN_REL, 5]
        cases["mixed human_label_files"] = r
        r = mut()
        r["human_label_files"] = "x"
        cases["human_label_files string"] = r
        r = mut()
        r["agent_seats"] = [1, None]
        cases["agent_seats non-str"] = r
        r = copy.deepcopy(self.reg)
        r["files"][0]["role"] = ["judge"]
        cases["judge role list"] = r
        for why, r in cases.items():
            errs = cal.check_register(r)
            self.assertIsInstance(errs, list, why)
            self.assertTrue(errs, why)

    def test_bad_human_reviewers_list_rejected(self):
        r = copy.deepcopy(self.reg)
        r["human_reviewers"] = "Rowan Quill"
        self.assertTrue(cal.check_register(r))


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
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as lab:
            reg, e = tiny_root(d, judge, reference, human, lab=lab)
            return cal.build_record(e, reg, "0" * 64, lab_dir=lab)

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
        r = self.build(L3, L3, human=human_text("I001 SUPPORTED a\nI002 UNSUPPORTED b\n"))
        self.assertEqual(r["human_agreement"], "1/2")
        self.assertEqual(r["human_n"], 2)
        self.assertEqual(r["gaps"], [])
        self.assertEqual(r["agent_agreement"]["n"], 3)  # sources stay separate
        self.assertEqual(r["human_source"]["writer_kind"], "human")
        self.assertNotIn(HUMAN_REL, r["inputs"])  # not frozen evidence, so not in the manifest-pinned inputs
        self.assertEqual(r["human_source"]["path"], HUMAN_REL)

    def test_human_file_outside_manifest_not_readable_as_evidence(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as lab:
            reg, e = tiny_root(d, L3, L3, human_text("I001 SUPPORTED a\n"), lab=lab)
            with self.assertRaises(ev.EvidenceError):
                e.read(HUMAN_REL)

    def test_human_file_problems_rejected(self):
        bad = {
            "lower case word": human_text("I001 supported a\n"),
            "no reason": human_text("I001 SUPPORTED\n"),
            "no reviewer line": "I001 SUPPORTED a\n",
            "wrong reviewer": human_text("I001 SUPPORTED a\n", name="Someone Else"),
            "repeat": human_text("I001 SUPPORTED a\nI001 SUPPORTED b\n"),
            "unknown item": human_text("I009 SUPPORTED a\n"),
        }
        for why, text in bad.items():
            with self.assertRaises(cal.CalibrationError, msg=why):
                self.build(L3, L3, human=text)

    def test_human_file_with_no_item_lines_rejected(self):
        with self.assertRaises(cal.CalibrationError) as c:
            cal.parse_human_file("Reviewer: Rowan Quill\n\n")
        self.assertIn("no item lines", str(c.exception))
        with self.assertRaises(cal.CalibrationError):
            self.build(L3, L3, human=human_text(""))

    def test_human_file_bom_and_crlf_accepted(self):
        text = "\ufeffReviewer: Rowan Quill\r\nI001 SUPPORTED a\r\nI002 UNSUPPORTED b\r\n"
        name, labs = cal.parse_human_file(text)
        self.assertEqual(name, "Rowan Quill")
        self.assertEqual(labs, {"I001": ("SUPPORTED", "a"), "I002": ("UNSUPPORTED", "b")})
        r = self.build(L3, L3, human=text)
        self.assertEqual((r["human_agreement"], r["human_n"]), ("1/2", 2))

    def test_human_file_sha_and_path_checked(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as lab:
            reg, e = tiny_root(d, L3, L3, human_text("I001 SUPPORTED a\n"), lab=lab)
            reg["files"][2]["sha256"] = "2" * 64
            with self.assertRaises(cal.CalibrationError):
                cal.build_record(e, reg, "0" * 64, lab_dir=lab)
            reg["files"][2]["sha256"] = ev.sha256_bytes(human_text("I001 SUPPORTED a\n").encode())
            reg["files"][2]["path"] = "frozen/lab-01/" + HUMAN_REL
            reg["human_label_files"] = [reg["files"][2]["path"]]
            self.assertTrue(any("human label file path" in x for x in cal.check_register(reg)))

    def test_writer_not_on_human_reviewers_rejected_by_harness(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as lab:
            reg, e = tiny_root(d, L3, L3, human_text("I001 SUPPORTED a\n"), lab=lab)
            reg["human_reviewers"] = []
            with self.assertRaises(cal.CalibrationError):
                cal.build_record(e, reg, "0" * 64, lab_dir=lab)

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

    def test_command_reads_human_file_in_a_scratch_lab_copy(self):
        import shutil
        with tempfile.TemporaryDirectory() as d:
            lab = os.path.join(d, "lab")
            shutil.copytree(ts.LAB, lab, ignore=shutil.ignore_patterns("__pycache__", ".git", "*.pyc"))
            text = human_text("I001 SUPPORTED a\nI009 UNSUPPORTED b\nI002 UNSUPPORTED c\n")
            hp = os.path.join(lab, *HUMAN_REL.split("/"))
            os.makedirs(os.path.dirname(hp))
            with open(hp, "w") as f:
                f.write(text)
            rp = os.path.join(lab, cal.REGISTER_REL)
            with open(rp) as f:
                reg = json.load(f)
            reg["human_reviewers"] = [SYNTH_REVIEWER]
            reg["human_label_files"] = [HUMAN_REL]
            reg["files"].append({"path": HUMAN_REL, "role": "human", "writer": SYNTH_REVIEWER, "writer_kind": "human",
                                 "sha256": ev.sha256_bytes(text.encode())})
            with open(rp, "w") as f:
                json.dump(reg, f)
            p = subprocess.run([sys.executable, "-B", os.path.join(lab, "src", "run_lab05_wp4.py"), "--out",
                                os.path.join(d, "o")], capture_output=True, text=True, env=ENV)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("human_agreement: 2/3 | human_n: 3", p.stdout)
            self.assertIn("agent_agreement: 19/19", p.stdout)

    def test_unknown_item_id_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            reg, e = tiny_root(d, L3 + "I004 SUPPORTED z\n", L3)
            with self.assertRaises(cal.CalibrationError):
                cal.build_record(e, reg, "0" * 64)


class JudgedRowTests(unittest.TestCase):
    def row(self, **kw):
        r = {"kind": "judge", "judge_id": "j", "agreement_rate": 0.5, "agreement_n": 4, "question_id": "Q05",
             "subset": "Q", "dimension": cal.DIMENSION, "value": "supported", "label": "OBSERVED",
             "detail": {"label_source": "human", "human_n": 4, "human_agreement": "2/4"}}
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

    def open_row(self, **kw):
        d = {"label_source": "agent_reference", "human_n": 0, "human_agreement": "OPEN",
             "agreement_kind": "agent-agreement proxy; not a human agreement"}
        d.update(kw)
        return self.row(agreement_rate=1.0, agreement_n=19, detail=d)

    def test_human_n_zero_open_proxy_row_accepted(self):
        self.assertEqual(cal.check_judged_rows([self.open_row()]), [])

    def test_human_n_zero_needs_exact_open(self):
        for ha in ("19/19", "open", None, ""):
            errs = cal.check_judged_rows([self.open_row(human_agreement=ha)])
            self.assertTrue(any("OPEN" in e for e in errs), ha)

    def test_human_n_zero_must_say_proxy(self):
        for kind in (None, "", "agreement", "agent-agreement proxy", "human agreement"):
            self.assertTrue(cal.check_judged_rows([self.open_row(agreement_kind=kind)]), kind)

    def test_human_n_zero_must_not_claim_human_source(self):
        self.assertTrue(cal.check_judged_rows([self.open_row(label_source="human")]))

    def test_label_source_required_and_human_when_human_n_positive(self):
        for src in ("agent_reference", "judge_self", "agent", "x"):
            errs = cal.check_judged_rows([self.row(detail={"label_source": src, "human_n": 4, "human_agreement": "2/4"})])
            self.assertTrue(any("label_source" in e for e in errs), src)
        self.assertTrue(cal.check_judged_rows([self.row(detail={"human_n": 4, "human_agreement": "2/4"})]))
        self.assertTrue(cal.check_judged_rows([self.open_row(label_source="")]))

    def test_human_agreement_must_be_consistent(self):
        d = {"label_source": "human", "human_n": 4}
        for ha in ("OPEN", None, "2/5", "5/4", "x", "3/4"):
            self.assertTrue(cal.check_judged_rows([self.row(detail=dict(d, human_agreement=ha))]), ha)
        self.assertEqual(cal.check_judged_rows([self.row(agreement_rate=0.3333, agreement_n=3,
                         detail={"label_source": "human", "human_n": 3, "human_agreement": "1/3"})]), [])

    def test_agreement_n_must_equal_human_n(self):
        d = {"label_source": "human", "human_n": 3, "human_agreement": "2/3"}
        self.assertTrue(cal.check_judged_rows([self.row(agreement_n=4, detail=d)]))

    def test_dimension_must_be_semantic_grounding(self):
        for dim in ("other", None, ""):
            errs = cal.check_judged_rows([self.row(dimension=dim)])
            self.assertTrue(any("dimension must be" in e for e in errs), dim)

    def test_question_id_must_be_non_empty_string(self):
        for q in (None, "", "  ", 5):
            errs = cal.check_judged_rows([self.row(question_id=q)])
            self.assertTrue(any("question_id" in e for e in errs), q)

    def test_malformed_rows_return_errors_not_exceptions(self):
        for kw in ({"question_id": ["Q05"]}, {"question_id": {"a": 1}}, {"dimension": ["semantic_grounding"]},
                   {"detail": "x"}, {"detail": {"label_source": ["human"], "human_n": [1], "human_agreement": {}}},
                   {"judge_id": ["j"]}, {"agreement_rate": [0.5]}):
            errs = cal.check_judged_rows([self.row(**kw), self.row(**kw)], [{"question_id": "Q05"}, "x"])
            self.assertIsInstance(errs, list, kw)
            self.assertTrue(errs, kw)

    def test_duplicate_pair_rejected(self):
        errs = cal.check_judged_rows([self.row(), self.row()])
        self.assertTrue(any("second judged row" in e for e in errs))
        self.assertEqual(cal.check_judged_rows([self.row(), self.row(question_id="Q06")]), [])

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


class RegisterPathLabelTests(unittest.TestCase):
    def test_default_is_lab_relative(self):
        self.assertEqual(cal.register_label_for(cal.DEFAULT_REGISTER), "docs/engineering/wp4-label-register.json")

    def test_outside_lab_uses_basename_not_absolute(self):
        with tempfile.TemporaryDirectory() as d:
            rp = os.path.join(d, "other-register.json")
            with open(rp, "w") as f:
                json.dump(cal.load_register()[0], f)
            self.assertEqual(cal.register_label_for(rp), "other-register.json")
            rec = cal.run(register_path=rp)
            self.assertEqual(rec["label_register"]["path"], "other-register.json")
            self.assertNotIn(d, json.dumps(rec))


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
        body = self.text[self.text.index("\n## I001"):]
        self.assertNotIn("SUPPORTED", body)  # label words appear only in the instruction header
        self.assertIn("SUPPORTED or UNSUPPORTED", self.text)
        self.assertIn("wp4-human-label-format.md", self.text)
        self.assertEqual(len(re.findall(r"^I\d{3} (?:UN)?SUPPORTED", self.text, re.M)), 0)
        e = ev.Evidence()
        for p in (cal.EXAMINER, cal.CLAUDEBOT):
            for lab, just in cal.parse_labels(e.read(p).decode("utf-8")).values():
                self.assertNotIn(just, self.text)

    def test_format_file_exists_and_names_rules(self):
        t = read(os.path.join(ts.LAB, "docs", "engineering", "wp4-human-label-format.md")).decode("utf-8")
        for needle in ("SUPPORTED", "UNSUPPORTED", "Reviewer:", "docs/engineering/human-labels/", "human_reviewers"):
            self.assertIn(needle, t)
        self.assertFalse(os.path.exists(os.path.join(ts.LAB, "docs", "engineering", "human-labels")))

    def test_register_line_one_tag(self):
        self.assertEqual(self.text.split("\n")[0], "[register: ste-core]")


if __name__ == "__main__":
    unittest.main()
