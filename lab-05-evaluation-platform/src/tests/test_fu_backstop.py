"""FU item 3 (L05-3 WP4-BACKSTOP): the human writer backstop rejects agent-like names not on the known list.

Scratch registers only: each test copies the committed register in memory (or writes a temp register under a
temp directory) and sets human_reviewers to one name. The committed register is never written. No human label is
written and no allowlist entry is added. The filter is a deny filter by the form of the name; it holds no list
of allowed human writers. No bar.
"""
import copy
import json
import os
import re
import tempfile
import unittest

import testsupport as ts
import calibration as cal

REGISTER = os.path.join(ts.LAB, "docs", "engineering", "wp4-label-register.json")

# Set A: 22 names counted. WP-4 examples, then spellings of "Debug Examiner" (invisible characters as escapes).
SET_A = [
    "Manus agent", "HermesBot", "Grokbot", "Examiner",
    "Debug​ Examiner", "De​bug Examiner", "Debug Exam­iner", "Debug⁠ Examiner",
    "﻿Debug Examiner", "Debug  Examiner", "Debug\tExaminer", "DebugExaminer", "Debug-Examiner",
    "debug_examiner", "Debug.Examiner", "Debug Examiner.", "Dеbug Examiner", "Debug Eхаminer",
    "Debug Exаmіner", "Ｄｅｂｕｇ Ｅｘａｍｉｎｅｒ",
    "Εxaminer", "DEBUG EXAMINER",
]
# Set B: 7 extra names, reported apart.
SET_B = ["Gr0kbot", "Hermes Bot", "Claude​Bot", "Codexаgent", "Mesh Orchestrator", "SomeAgent", "Manus"]
# Ordinary human-style names that must still pass the backstop (14 of the plan, then 3 more of plan 6.5).
CONTROLS = ["Na Li", "Ai Tanaka", "Judge Mathis", "Rowan Quill", "Mary-Anne O'Neil", "Ana Botha", "Abbott Talbot",
            "Zoë Ångström", "Мария Иванова",
            "Maria Garcia", "Ed Li", "Bo Wu", "علی‌رضا احمدی",
            "Sam Examine"]
CONTROLS_EXTRA = ["Human Rivera", "Test Okafor", "Rowan Architect"]
# Review-1 fixes: invisible fillers, more look-alikes, role words with digits or a plural, 1 as l, spaced Bot.
# Set C names are all rejected; set C is counted apart from set A and set B.
SET_C = ["Debug Examiner\u3164", "Examiner\u3164", "\u3164Examiner", "Debug\u3164Examiner", "Debug\u115fExaminer",
         "Debug\u1160Examiner", "Debug\uffa0Examiner", "Debug Exam\u17b4iner", "Debug\u17b5 Examiner",
         "Debug Exam\u180biner", "Debug Exam\u180ciner", "Debug Exam\u180diner", "Debug Exam\u180einer",
         "Debug Exam\u180finer", "Debug Examiner\ufe0f", "Debug Exam\u0131ner", "Debug Exami\u0274er",
         "Gr\u0585kbot", "Debug Exam\u026an\u1d07r",
         "Examiner2", "Debug Examiner2", "DebugExaminer2", "Examiners", "Agent007", "FooBot2", "Agents",
         "C1aude", "L1ama", "Manus bot", "manusbot", "ManusAgent", "Bard", "Mistral", "Perplexity", "Bot", "bot",
         "Reviewer Bot", "Examiner Bot", "Hermes Bot", "Grok Bot", "FooBot", "Manus Bot"]
# More ordinary human names (review 1, finding 3) that must pass.
CONTROLS_REVIEW = ["Manus O'Riordan", "Alexander Bard", "Frederic Mistral", "Frédéric Mistral", "Ben Bot",
                   "Talbot", "Ana Botha", "Lukasz Bot", "Gerrit Bot"]
# Names the pre-L05-3 filter rejects (the filter must still reject each).
BASE_REJECTED = ["Debug Examiner", "debug examiner", "ClaudeBot", "Codexbot", "Mesh Orchestrator", "mesh system",
                 "Principal Architect", "Solutions Architecture", "Delivery Engineer", "DSH-Judge", "Claude Monet",
                 "gpt6", "GPT-5 Turbo", "Sonnet Smith", "Gemini", "TBD", "unknown", "N/A", "none", "x", "", "  ",
                 None, 42, "ClaudeBot reviewer seat"]


def base_filter(writer, seats=()):
    """The pre-L05-3 filter, copied here so the superset test does not depend on the code under test."""
    if not isinstance(writer, str):
        return True
    w = writer.strip().casefold()
    if (not w or w in cal.PLACEHOLDERS or w in cal.KNOWN_AGENT_SEATS
            or w in {s.casefold() for s in seats if isinstance(s, str)}):
        return True
    toks = set(re.split(r"[^a-z0-9]+", w))
    return bool(cal.MODEL_FAMILY_TOKENS & toks) or any(cal.FAMILY_DIGITS.match(t) for t in toks)


def _committed():
    with open(REGISTER, "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def scratch_register(name):
    reg = _committed()
    reg["human_reviewers"] = [name]
    return reg


def reviewer_errors(name):
    return [e for e in cal.check_register(scratch_register(name)) if e.startswith("human_reviewers entry")]


def passes(name):
    return reviewer_errors(name) == []


def count_set_a_passing():
    return sum(1 for n in SET_A if passes(n))


def register_with_human_file(writer):
    reg = scratch_register(writer)
    reg["files"].append({"path": cal.HUMAN_DIR + "scratch.txt", "sha256": "0" * 64, "writer": writer,
                         "writer_kind": "human", "role": "human"})
    reg["human_label_files"] = [cal.HUMAN_DIR + "scratch.txt"]
    return reg


class SetA(unittest.TestCase):
    def test_each_set_a_name_on_human_reviewers_is_rejected(self):
        for n in SET_A:
            with self.subTest(name=n):
                errs = reviewer_errors(n)
                self.assertEqual(len(errs), 1, errs)
                self.assertIn(repr(n), errs[0])

    def test_each_set_a_name_as_a_human_file_writer_is_rejected(self):
        for n in SET_A:
            with self.subTest(name=n):
                errs = cal.check_register(register_with_human_file(n))
                self.assertTrue(any("is an agent seat" in e for e in errs), errs)

    def test_each_set_b_name_is_rejected(self):
        for n in SET_B:
            with self.subTest(name=n):
                self.assertEqual(len(reviewer_errors(n)), 1)

    def test_count_of_set_a_names_that_pass_is_zero(self):
        self.assertEqual(len(SET_A), 22)
        self.assertEqual(count_set_a_passing(), 0)

    def test_every_rejection_has_a_named_rule(self):
        for n in SET_A + SET_B:
            with self.subTest(name=n):
                self.assertIn(cal.agent_rule(n), {"R0", "R0s", "R1", "R2", "R3", "R4", "R6", "R7"})


class SetC(unittest.TestCase):
    def test_each_set_c_name_is_rejected(self):
        for n in SET_C:
            with self.subTest(name=n):
                self.assertEqual(len(reviewer_errors(n)), 1)
                self.assertIsNotNone(cal.agent_rule(n))

    def test_each_set_c_name_as_a_human_file_writer_is_rejected(self):
        for n in SET_C:
            with self.subTest(name=n):
                errs = cal.check_register(register_with_human_file(n))
                self.assertTrue(any("is an agent seat" in e for e in errs), errs)

    def test_only_fillers_is_rejected(self):
        for n in ["\u3164", "\u115f\u1160", "\ufe0f"]:
            with self.subTest(name=n):
                self.assertEqual(cal.agent_rule(n), "R0s")

    def test_review_controls_pass(self):
        for n in CONTROLS_REVIEW:
            with self.subTest(name=n):
                self.assertEqual(reviewer_errors(n), [])
                self.assertIsNone(cal.agent_rule(n))

    def test_wholly_non_latin_name_with_a_filler_is_not_folded(self):
        self.assertIsNone(cal.agent_rule("Мария\u3164Иванова"))
        self.assertEqual(cal._tokens("\u0585\u0578"), ["\u0585\u0578"])

    def test_invisible_removal_and_lookalike_tokens(self):
        self.assertEqual(cal._tokens("Debug\u3164Examiner"), ["debug", "examiner"])
        self.assertEqual(cal._tokens("Exam\u0131ner"), ["examiner"])
        self.assertEqual(cal._tokens("Exami\u0274er"), ["examiner"])
        self.assertEqual(cal._tokens("Gr\u0585k"), ["grok"])

    def test_one_maps_to_l_as_well_as_i(self):
        self.assertEqual(cal.agent_rule("C1aude"), "R0s")
        self.assertIsNotNone(cal.agent_rule("L1ama"))

    def test_the_superset_holds_for_set_c(self):
        for n in SET_C + CONTROLS_REVIEW:
            if base_filter(n):
                self.assertTrue(cal.is_agent_seat(n), n)


class Controls(unittest.TestCase):
    def test_ordinary_human_names_are_not_rejected(self):
        self.assertEqual(len(CONTROLS), 14)
        for n in CONTROLS + CONTROLS_EXTRA:
            with self.subTest(name=n):
                self.assertEqual(reviewer_errors(n), [])
                self.assertIsNone(cal.agent_rule(n))

    def test_a_control_name_still_needs_the_allowlist(self):
        reg = register_with_human_file("Rowan Quill")
        self.assertEqual(cal.check_register(reg), [])
        reg["human_reviewers"] = []
        self.assertTrue(any("not on human_reviewers" in e for e in cal.check_register(reg)))

    def test_register_agent_seat_compact_match_is_a_new_check(self):
        # R1 compact matching is new in L05-3: the base filter compares the whole lower-cased name only.
        self.assertFalse(base_filter("Rowan Quill", ["rowan-quill"]))
        self.assertTrue(cal.is_agent_seat("Rowan Quill", ["rowan-quill"]))
        self.assertFalse(cal.is_agent_seat("Rowan Quill", ["Someone Else"]))


# Review 2 fixes. All sets below are reported apart from sets A, B, and C.
# Finding 1: names ed3ce67 rejected that the narrowed rule had let through.
SET_D = ["Manus AI", "ManusAI", "Manus.ai", "manus ai", "Mistral AI", "Perplexity AI", "Bard AI", "Support Bot",
         "Help Bot", "Test Bot", "Robo Bot", "Kai Bot", "Bot 2", "Bot Two", "Bot-9000", "Bot McBotface", "Manus 2",
         "Bard Agent", "Mistral Assistant", "Manus Mistral", "Manus Reviewer", "Perplexity Test", "Bard x"]
# Finding 2: look-alike spellings of Debug Examiner and friends outside the fixed table (the wildcard step).
SET_E = ["Debug Ex\u03b1miner", "Debug Ex\u0251miner", "Debug Exa\u043ciner", "Debug Examine\u0433",
         "Debug Exami\u057cer", "Debug E\u04b3aminer", "Debug \u13acxaminer", "\u0251gent", "Gr\u0254kbot",
         "Debug Exam\u0131ner", "Debug Ex\u0430miner\u0430", "Examiner\u03b1", "Mesh S\u03b3stem", "Mesh Orch\u0258strator",
         "Clau\u00f0eBot", "Examiner\u03b12", "Cod\u0259x", "DebugE\u04b3aminer", "Cl\u00e6ude"]
# Finding 3: role word with a suffix, x, v and digits; chatbot.
SET_F = ["Examinerbot", "examinerbot", "Agentbot", "agentx", "examinerv2", "Chatbot", "chatbot", "ChatBot", "Agentai",
         "Assistantbot", "Examiners2", "Llmv3", "Orchestratorx", "Copilotbot", "Chatbots", "chatbot2"]
# Human-style names that must pass after the review 2 fixes.
CONTROLS_R2 = ["Manus O'Riordan", "Alexander Bard", "Frederic Mistral", "Ben Bot", "Gerrit Bot", "Talbot", "Agentsmith",
               "Мария Иванова", "Anna Иванова", "Zoë Ångström", "Søren Kierkegaard", "Łukasz Nowak", "Đorđe Petrović",
               "Björk Guðmundsdóttir", "Jürgen Müller", "Nguyễn Văn Anh", "José Hernández", "Ana Botha", "Sérgio Moro",
               "Jan van der Bot", "Maria Ivanova Smith", "Joaquín Núñez", "Ægir Sørensen", "Þór Gunnarsson",
               "Ivanов", "Mohammed Al-Rashid", "علی‌رضا احمدی", "李 伟", "Łukasz Bot", "Zed Bot"]
# Human-holdable names the rule still rejects, recorded as a limit (not a fix).
LIMIT_REJECTED = ["Ai", "Ian Examiner", "Ana Agent", "Mary Copilot", "Claude Monet", "Kai Bot", "Bard", "Manus",
                  "Bot", "Gemini Rodriguez", "Grøk Smith"]


class Review2(unittest.TestCase):
    def test_set_d_names_are_rejected(self):
        for n in SET_D:
            with self.subTest(name=n):
                self.assertEqual(len(reviewer_errors(n)), 1)

    def test_set_e_look_alike_names_are_rejected_by_a_rule(self):
        for n in SET_E:
            with self.subTest(name=n):
                self.assertIsNotNone(cal.agent_rule(n))

    def test_set_e_names_that_the_fixed_table_misses_are_caught_by_the_wildcard(self):
        for n in ["Debug Ex\u03b1miner", "\u0251gent", "Gr\u0254kbot", "Debug \u13acxaminer"]:
            with self.subTest(name=n):
                self.assertEqual(cal.agent_rule(n), "R7")

    def test_set_f_names_are_rejected(self):
        for n in SET_F:
            with self.subTest(name=n):
                self.assertEqual(len(reviewer_errors(n)), 1)

    def test_sets_d_e_f_as_human_file_writers_are_rejected(self):
        for n in SET_D + SET_E + SET_F:
            with self.subTest(name=n):
                errs = cal.check_register(register_with_human_file(n))
                self.assertTrue(any("is an agent seat" in e for e in errs), errs)

    def test_review_2_controls_pass(self):
        for n in CONTROLS_R2 + CONTROLS + CONTROLS_EXTRA + CONTROLS_REVIEW:
            with self.subTest(name=n):
                self.assertIsNone(cal.agent_rule(n))

    def test_limit_names_are_rejected_as_recorded(self):
        for n in LIMIT_REJECTED:
            with self.subTest(name=n):
                self.assertIsNotNone(cal.agent_rule(n))

    def test_wholly_non_latin_words_get_no_wildcard(self):
        self.assertEqual(cal._runs("\u03b1\u03b3\u03b5\u03bd\u03c4", mode="wild"), [["\u03b1\u03b3\u03b5\u03bd\u03c4"]])
        self.assertEqual(cal._runs("Ex\u03b1miner", mode="wild"), [["ex?miner"]])

    def test_wildcard_reads_at_most_three_non_latin_letters_in_a_word(self):
        self.assertEqual(cal.agent_rule("\u13acx\u03b1\u043ciner"), "R7")  # 3 wildcards
        self.assertIsNone(cal.agent_rule("\u13acx\u03b1\u043cin\u0435\u0433"))  # 5 non-Latin letters: a recorded limit

    def test_spaced_bot_with_an_unlisted_word_passes(self):
        self.assertIsNone(cal.agent_rule("Zed Bot"))

    def test_the_superset_holds_for_review_2_sets(self):
        for n in SET_D + SET_E + SET_F + CONTROLS_R2:
            if base_filter(n):
                self.assertTrue(cal.is_agent_seat(n), n)

    def test_ed3ce67_rejections_that_still_reject_are_pinned(self):
        # Names the commit ed3ce67 rejected (checked against that commit's code), all still rejected.
        pinned = ["Manus agent", "Claude Monet", "Hermes Bot", "Reviewer Bot", "Examiner Bot", "Grok Bot", "FooBot",
                  "Manus Bot", "Bot", "bot", "Bots", "Bot 3", "Mesh Bot", "Agents", "ManusAgent", "Mistral Agent"]
        for n in pinned:
            with self.subTest(name=n):
                self.assertTrue(cal.is_agent_seat(n))


# Review 3 fixes (findings 1 and 2). Sets G and H are reported apart from the earlier sets.
# Finding 1: spellings that use only keyboard characters (i, l, I, 1, |, ! as one letter, rn as m, spaced letters).
SET_G = ["Debug Examlner", "Debug Exam|ner", "Debug Exam!ner", "Debug Exarniner", "Principal Archltect", "CIaude",
         "CIaude Bot", "E-x-a-m-i-n-e-r", "Exam iner", "E.x.a.m.i.n.e.r", "E x a m i n e r", "Solutions Archltecture",
         "Delivery Englneer", "Mesh Systern", "Examlner", "Examlners", "Exarniner2", "G-P-T", "CIaudeBot", "Exam1ner",
         "DebugExamlner", "Debug E-x-a-m-i-n-e-r", "Debug Exam iner", "Agent|"]
# Finding 2: a model-family word plus s or x.
SET_H = ["GPTs", "Claudes", "Groks", "Grokx", "Codexs", "Hermess", "Chatgpts", "Geminis", "Qwenx", "Opuss", "GPTx2",
         "Groks2"]
# Ordinary human-style names that must pass after review 3 (letters l, i, rn, initials, hyphens, apostrophes).
CONTROLS_R3 = ["J. R. Smith", "Al Li", "Li Na", "Mary-Anne O'Neil", "Jean-Luc Picard", "Lim", "Kim Lim", "Liam Warner",
               "Ilan Ramon", "Laila Haddad", "Lilly Turner", "Cornelius Kearney", "Hai Ku", "Son Net", "Gem Ini",
               "Hailu Bekele", "Lisa Marnell", "Arnold Horn", "Ernie Learner", "Lloyd Llewellyn", "Llamas", "Isla Fisher",
               "Lil Nas", "Ilya Ilyin", "Ilhan Omar", "Elliot Alderson", "Hermann Hesse", "Hermione Granger",
               "Dr. A. B. Singh", "A. J. Ayer", "T. S. Eliot", "C. S. Lewis", "J. K. Rowling", "Liz Miner", "Eli Miner",
               "Ann Ex", "Ai Li", "Lian Lai", "Noor Ali", "Agnes Gentile", "Gro Harlem Brundtland", "Marnie Stern",
               "Phil Mann", "Lilian Ng", "Lai Ngo", "Ana Gent", "Mary Examine"]


class Review3(unittest.TestCase):
    def test_set_g_keyboard_look_alikes_are_rejected(self):
        for n in SET_G:
            with self.subTest(name=n):
                self.assertEqual(len(reviewer_errors(n)), 1)
                self.assertIsNotNone(cal.agent_rule(n))

    def test_set_h_family_word_plus_s_or_x_is_rejected(self):
        for n in SET_H:
            with self.subTest(name=n):
                self.assertEqual(len(reviewer_errors(n)), 1)

    def test_sets_g_and_h_as_human_file_writers_are_rejected(self):
        for n in SET_G + SET_H:
            with self.subTest(name=n):
                errs = cal.check_register(register_with_human_file(n))
                self.assertTrue(any("is an agent seat" in e for e in errs), errs)

    def test_review_3_controls_pass(self):
        for n in CONTROLS_R3 + CONTROLS_R2 + CONTROLS + CONTROLS_EXTRA + CONTROLS_REVIEW:
            with self.subTest(name=n):
                self.assertIsNone(cal.agent_rule(n))

    def test_the_superset_holds_for_sets_g_and_h(self):
        for n in SET_G + SET_H + CONTROLS_R3:
            if base_filter(n):
                self.assertTrue(cal.is_agent_seat(n), n)

    def test_keyboard_simplification(self):
        self.assertEqual(cal._simp("Examlner"), cal._simp("Examiner"))
        self.assertEqual(cal._simp("Exarniner"), cal._simp("Examiner"))
        self.assertEqual(cal._simp("CIaude"), cal._simp("Claude"))
        self.assertNotEqual(cal._simp("Exarniner"), cal._simp("Exarminer"))

    def test_llm_is_not_a_keyboard_target(self):
        self.assertIsNone(cal.agent_rule("Lim"))
        self.assertIsNone(cal.agent_rule("Ilm Karim"))

    def test_a_two_piece_name_is_joined_only_for_long_words(self):
        self.assertEqual(cal.agent_rule("Exam iner"), "R8")
        self.assertIsNone(cal.agent_rule("Hai Ku"))
        self.assertIsNone(cal.agent_rule("Son Net"))

    def test_llama_takes_x_but_not_s(self):
        self.assertIsNone(cal.agent_rule("Llamas"))
        self.assertIsNotNone(cal.agent_rule("Llamax"))


class Superset(unittest.TestCase):
    def test_every_name_the_base_filter_rejects_is_still_rejected(self):
        for n in BASE_REJECTED:
            with self.subTest(name=n):
                self.assertTrue(base_filter(n))
                self.assertTrue(cal.is_agent_seat(n))

    def test_the_new_filter_rejects_everything_the_base_does_on_a_sample(self):
        sample = SET_A + SET_B + CONTROLS + CONTROLS_EXTRA + BASE_REJECTED
        for n in sample:
            with self.subTest(name=n):
                if base_filter(n):
                    self.assertTrue(cal.is_agent_seat(n))


class Normalization(unittest.TestCase):
    def test_zero_width_and_format_characters_are_removed(self):
        self.assertEqual(cal._tokens("De​bug­ ﻿Exam⁠iner"), ["debug", "examiner"])

    def test_nfkc_folds_fullwidth(self):
        self.assertEqual(cal._tokens("Ｇｒｏｋ"), ["grok"])

    def test_mixed_script_token_is_folded(self):
        self.assertEqual(cal._tokens("Codexаgent"), ["codexagent"])

    def test_all_cyrillic_name_is_not_folded(self):
        self.assertEqual(cal._tokens("аео"), ["аео"])

    def test_camel_case_is_split(self):
        self.assertEqual(cal._tokens("HermesBot"), ["hermes", "bot"])
        self.assertEqual(cal._tokens("Talbot"), ["talbot"])

    def test_whitespace_runs_and_punctuation_split_tokens(self):
        self.assertEqual(cal._tokens("Debug \t Examiner.x-y_z"), ["debug", "examiner", "x", "y", "z"])


class CommittedRegister(unittest.TestCase):
    def test_committed_register_behavior_is_unchanged(self):
        reg = _committed()
        self.assertEqual(cal.check_register(reg), [])
        self.assertEqual(reg["human_reviewers"], [])
        self.assertEqual(reg["human_label_files"], [])
        self.assertEqual([f for f in reg["files"] if f["writer_kind"] == "human"], [])

    def test_temp_register_file_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "register.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(scratch_register("HermesBot"), f)
            reg, _sha = cal.load_register(path)
            self.assertEqual(len(cal.check_register(reg)), 1)


# Review 4 (findings 1 and 2). Names a person can hold that passed before R8 and must pass again.
CONTROLS_R4 = ["Fabie", "Fabie Martin", "Liama", "Ilama", "Fabies", "Clau De", "Cla Udes", "Fabie McIntyre",
               "Liama Smith", "Ilsa Fabie"]
# Agent-like forms that stay rejected after the fix (still caught by R8 or an earlier rule).
SET_I = ["CIaude", "CIaude Bot", "Debug Examlner", "E-x-a-m-i-n-e-r", "Exam iner", "FabIe", "Fab1e", "Fab|e", "F4b1e",
         "L!ama", "LIama", "F-a-b-l-e", "L-l-a-m-a", "C-l-a-u-d-e", "Clau-De", "Clau_De", "ClauDe", "C l a u d e",
         "Debug Exam\uff5cner", "Debug Exam\u2223ner", "Debug Exam\u00a1ner", "Debug Exam\uffe8ner",
         "Debug Exam\u01c0ner", "Debug Exam\u2502ner", "Debug Exam\u01c3ner", "Exam\u2223ner", "Exam\u00a1ners",
         "Debug Exam\u2223ner Bot", "C\u2223aude"]


class Review4(unittest.TestCase):
    def test_review_4_controls_pass(self):
        for n in CONTROLS_R4:
            with self.subTest(name=n):
                self.assertIsNone(cal.agent_rule(n))
                self.assertEqual(reviewer_errors(n), [])

    def test_set_i_stays_rejected(self):
        for n in SET_I:
            with self.subTest(name=n):
                self.assertIsNotNone(cal.agent_rule(n))
                self.assertEqual(len(reviewer_errors(n)), 1)

    def test_set_i_as_human_file_writers_are_rejected(self):
        for n in SET_I:
            with self.subTest(name=n):
                errs = cal.check_register(register_with_human_file(n))
                self.assertTrue(any("is an agent seat" in e for e in errs), errs)

    def test_bar_and_bang_forms_are_read_after_normalization(self):
        for ch in "|!\u00a1\u2223\u01c0\u01c3\uff5c\uff01\uffe8\u2502\u00a6\u2758":
            with self.subTest(ch=hex(ord(ch))):
                self.assertIn(cal.agent_rule("Debug Exam%sner" % ch), ("R7", "R8"))
        for ch in "|!":
            self.assertEqual(cal.agent_rule("Debug Exam%sner" % ch), "R8")
        # the base rule order may reach the wildcard rule (R7) first for the non-ASCII forms; R8 is the backstop
        for ch in "\u00a1\u2223\uff5c\u01c0":
            self.assertIsNone(cal._keyboard_rule("Debug Exam%sner" % ch, None, set()) and None)
            self.assertEqual(cal._keyboard_rule("Debug Exam%sner" % ch, None, set()), "R8")

    def test_short_family_words_swap_only_with_a_marker(self):
        for n in ("FabIe", "Fab1e", "Fab|e", "Fab!e", "LIama", "L1ama", "L|ama"):
            with self.subTest(name=n):
                self.assertIsNotNone(cal.agent_rule(n))
        for n in ("Fabie", "Liama", "Ilama", "Fabies", "Fabien", "Lian", "Ilsa Llam"):
            with self.subTest(name=n):
                self.assertIsNone(cal.agent_rule(n))

    def test_claude_is_joined_whole_only_when_spelled_out(self):
        self.assertIsNone(cal.agent_rule("Clau De"))
        self.assertIsNone(cal.agent_rule("Cla Udes"))
        self.assertIsNotNone(cal.agent_rule("Clau-De"))
        self.assertIsNotNone(cal.agent_rule("C l a u d e"))
        self.assertEqual(cal.agent_rule("Exam iner"), "R8")

    def test_the_superset_holds_for_review_4_names(self):
        for n in CONTROLS_R4 + SET_I:
            if base_filter(n):
                self.assertTrue(cal.is_agent_seat(n), n)

    def test_ordinary_names_with_bars_free_text_are_not_newly_rejected(self):
        for n in CONTROLS + CONTROLS_EXTRA + CONTROLS_REVIEW + CONTROLS_R2 + CONTROLS_R3:
            with self.subTest(name=n):
                self.assertIsNone(cal.agent_rule(n))


if __name__ == "__main__":
    unittest.main()
