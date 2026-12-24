import copy
import json
import os
import threading
import unittest
import urllib.request
import urllib.error

from gapmap import InputError, analyze, analyze_text, load_key, parse_results, suggest_tags
from gapmap.__main__ import main as cli_main
from gapmap.plans import PLANS
from gapmap.report import render
from gapmap.synth import make_class, to_csv, to_forms_csv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = load_key(os.path.join(ROOT, "data", "grade7_math_key.json"))


def perfect(key):
    return {q["id"]: q["answer"] for q in key["questions"]}


class KeyTests(unittest.TestCase):
    def test_sample_key_is_valid(self):
        self.assertEqual(len(KEY["questions"]), 20)

    def test_every_misconception_has_a_plan(self):
        self.assertEqual(set(KEY["misconceptions"]), set(PLANS))

    def test_every_misconception_can_show_up_twice(self):
        # Confirmation needs two hits, so each idea needs two chances.
        for mid in KEY["misconceptions"]:
            n = sum(1 for q in KEY["questions"] if mid in q.get("distractors", {}).values())
            self.assertGreaterEqual(n, 2, mid)

    def test_rejects_right_answer_tagged_as_misconception(self):
        bad = copy.deepcopy(KEY)
        bad["questions"][0]["distractors"] = {"A": "NEG_SUB"}
        with self.assertRaises(InputError):
            load_key(bad)

    def test_rejects_unknown_prereq(self):
        bad = copy.deepcopy(KEY)
        bad["skills"]["EQ"]["prereqs"] = ["NOPE"]
        with self.assertRaises(InputError):
            load_key(bad)


class ParseTests(unittest.TestCase):
    def test_wide_and_long_agree(self):
        wide = "student," + ",".join(q["id"] for q in KEY["questions"]) + "\n"
        wide += "Ana," + ",".join("a" for _ in KEY["questions"]) + "\n"
        long_ = "student,question,answer\n" + "".join("Ana,%s,A\n" % q["id"] for q in KEY["questions"])
        self.assertEqual(parse_results(wide, KEY), parse_results(long_, KEY))

    def test_google_forms_export_matches_letter_csv(self):
        res = make_class(KEY, n=12, seed=4)[0]
        self.assertEqual(parse_results(to_forms_csv(res, KEY), KEY), parse_results(to_csv(res, KEY), KEY))

    def test_unmatched_answer_text_is_wrong_without_idea(self):
        import csv, io
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["Name"] + [q["text"] for q in KEY["questions"]])
        w.writerow(["Ana", "seven"] + [q["options"][q["answer"]] for q in KEY["questions"][1:]])
        st = analyze(parse_results(buf.getvalue(), KEY), KEY)["students"][0]
        self.assertEqual(st["total"], 19)
        self.assertEqual(st["misconceptions"], {})

    def test_missing_column_is_a_clear_error(self):
        with self.assertRaises(InputError) as ctx:
            parse_results("student,Q1\nAna,A\n", KEY)
        self.assertIn("Q2", str(ctx.exception))

    def test_duplicate_student_rejected(self):
        head = "student," + ",".join(q["id"] for q in KEY["questions"]) + "\n"
        row = "Ana," + ",".join("A" for _ in KEY["questions"]) + "\n"
        with self.assertRaises(InputError):
            parse_results(head + row + row, KEY)

    def test_bom_and_blank_lines_ok(self):
        text = "﻿student,question,answer\n\nAna,Q1,a\n"
        res = parse_results(text, KEY)
        self.assertEqual(res["Ana"]["Q1"], "A")
        self.assertEqual(res["Ana"]["Q2"], "")

    def test_empty_file(self):
        with self.assertRaises(InputError):
            parse_results("student,Q1\n", KEY)


class AnalysisTests(unittest.TestCase):
    def test_perfect_student_is_on_track(self):
        a = analyze({"Ana": perfect(KEY)}, KEY)
        st = a["students"][0]
        self.assertEqual(st["total"], 20)
        self.assertEqual(st["confirmed"], [])
        self.assertEqual(a["groups"][0]["id"], "on_track")

    def test_two_hits_confirm_one_hit_is_possible(self):
        ans = perfect(KEY)
        ans["Q5"] = "A"   # FRAC_ADD
        ans["Q6"] = "A"   # FRAC_ADD
        ans["Q17"] = "A"  # AREA_PERIM once
        st = analyze({"Ana": ans}, KEY)["students"][0]
        self.assertEqual(st["confirmed"], ["FRAC_ADD"])
        self.assertEqual(st["possible"], ["AREA_PERIM"])

    def test_root_cause_wins_group(self):
        # NEG feeds EQ, so a NEG idea should beat an AREA idea for the same student.
        ans = perfect(KEY)
        ans.update({"Q1": "B", "Q3": "A", "Q18": "A", "Q20": "A"})
        a = analyze({"Ana": ans}, KEY)
        self.assertEqual(a["groups"][0]["id"], "mis:NEG_SUB")
        self.assertIn("EQ", a["groups"][0]["unlocks"])

    def test_spill_into_other_skill_is_counted(self):
        ans = perfect(KEY)
        ans.update({"Q1": "B", "Q14": "B"})  # Q14 is an equations question
        a = analyze({"Ana": ans}, KEY)
        neg = [m for m in a["misconceptions"] if m["id"] == "NEG_SUB"][0]
        self.assertEqual(neg["spill_errors"], 1)
        self.assertEqual(neg["spills_into"], ["EQ"])

    def test_gap_without_clear_idea_goes_to_review(self):
        ans = perfect(KEY)
        for q in ("Q17", "Q18", "Q19", "Q20"):
            ans[q] = "D"  # wrong but not a tagged distractor
        a = analyze({"Ana": ans}, KEY)
        self.assertEqual(a["groups"][0]["id"], "review:AREA")

    def test_blank_counts_as_wrong_not_misconception(self):
        ans = perfect(KEY)
        ans["Q1"] = ""
        st = analyze({"Ana": ans}, KEY)["students"][0]
        self.assertEqual(st["blanks"], 1)
        self.assertEqual(st["total"], 19)
        self.assertEqual(st["misconceptions"], {})

    def test_every_student_in_exactly_one_group(self):
        res, _ = make_class(KEY, n=30, seed=3)
        a = analyze(res, KEY)
        names = [n for g in a["groups"] for n in g["students"]]
        self.assertEqual(sorted(names), sorted(res))


class SyntheticTests(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(make_class(KEY, seed=1)[0], make_class(KEY, seed=1)[0])

    def test_finds_planted_misconceptions(self):
        # On synthetic classes we know the truth, so we can score the detector.
        tp = fp = planted = 0
        for seed in range(20):
            res, held = make_class(KEY, n=30, seed=seed)
            for st in analyze(res, KEY)["students"]:
                for m in st["confirmed"]:
                    if m in held[st["name"]]:
                        tp += 1
                    else:
                        fp += 1
            planted += sum(len(v) for v in held.values())
        self.assertGreater(tp / planted, 0.75)   # recall
        self.assertGreater(tp / (tp + fp), 0.8)  # precision

    def test_top_move_is_biggest_planted_idea(self):
        a = analyze_text(to_csv(make_class(KEY)[0], KEY), KEY)
        self.assertEqual(a["moves"][0]["id"], "mis:NEG_SUB")


class SuggestTests(unittest.TestCase):
    def untagged(self):
        k = copy.deepcopy(KEY)
        for q in k["questions"]:
            q["distractors"] = {}
        return k

    def test_recovers_planted_ideas_from_an_untagged_key(self):
        res, _ = make_class(KEY, n=30, seed=7)
        found = suggest_tags(res, self.untagged())
        by = {(c["question"], c["option"]): c for c in found}
        self.assertIn(("Q5", "A"), by)  # adds tops and bottoms
        self.assertIn(("Q1", "B"), by)  # minus a negative
        self.assertIn("Q6", [p["question"] for p in by[("Q5", "A")]["same_students_as"]])
        self.assertIn("Q3", [p["question"] for p in by[("Q1", "B")]["same_students_as"]])

    def test_fully_tagged_key_needs_few_suggestions(self):
        res, _ = make_class(KEY, n=30, seed=7)
        self.assertLessEqual(len(suggest_tags(res, KEY)), 2)


class OutputTests(unittest.TestCase):
    def test_report_escapes_names(self):
        ans = perfect(KEY)
        html = render(analyze({"<script>x</script>": ans}, KEY), KEY)
        self.assertNotIn("<script>x", html)
        self.assertIn("&lt;script&gt;", html)

    def test_report_has_sections(self):
        html = render(analyze(make_class(KEY)[0], KEY), KEY)
        for anchor in ('id="moves"', 'id="map"', 'id="ideas"', 'id="plans"', "Root cause found"):
            self.assertIn(anchor, html)

    def test_cli_report_and_json(self):
        import tempfile, io, contextlib
        with tempfile.TemporaryDirectory() as d:
            csv_path = os.path.join(d, "c.csv")
            out = os.path.join(d, "r.html")
            self.assertEqual(cli_main(["sample", "--out", csv_path]), 0)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(cli_main(["report", csv_path, "--out", out]), 0)
            self.assertTrue(os.path.getsize(out) > 5000)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                cli_main(["report", csv_path, "--json"])
            self.assertEqual(json.loads(buf.getvalue())["n_students"], 30)

    def test_cli_bad_file_exit_code(self):
        import tempfile, io, contextlib
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "bad.csv")
            with open(p, "w") as fh:
                fh.write("student,Q1\nAna,A\n")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(cli_main(["report", p]), 2)


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from gapmap.server import make_server
        cls.httpd = make_server(0)
        cls.port = cls.httpd.server_address[1]
        cls.t = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.t.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def url(self, p):
        return "http://127.0.0.1:%d%s" % (self.port, p)

    def test_home_and_sample(self):
        self.assertIn(b"Gap Map", urllib.request.urlopen(self.url("/")).read())
        self.assertIn(b"Root cause found", urllib.request.urlopen(self.url("/report?sample=1")).read())

    def test_post_csv_returns_json(self):
        body = to_csv(make_class(KEY, n=10, seed=2)[0], KEY).encode()
        req = urllib.request.Request(self.url("/api/analyze"), data=body, headers={"Content-Type": "text/csv"})
        data = json.loads(urllib.request.urlopen(req).read())
        self.assertEqual(data["n_students"], 10)

    def test_bad_csv_is_400(self):
        req = urllib.request.Request(self.url("/report"), data=b"student,Q1\nAna,A\n", headers={"Content-Type": "text/csv"})
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req)
        self.assertEqual(ctx.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
