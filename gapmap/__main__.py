"""Command line: python3 -m gapmap <results.csv> [--key key.json] [--out report.html] [--json]"""
import argparse
import json
import os
import sys

from .core import InputError, analyze, analyze_text, load_key
from .report import render
from .synth import make_class, to_csv

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_KEY = os.path.join(HERE, "..", "data", "grade7_math_key.json")


def main(argv=None):
    p = argparse.ArgumentParser(prog="gapmap", description="Quiz answers in, gap map and reteach plans out.")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("report", help="analyze a results CSV")
    r.add_argument("results")
    r.add_argument("--key", default=DEFAULT_KEY)
    r.add_argument("--out", default="report.html")
    r.add_argument("--json", action="store_true", help="print the analysis as JSON instead")
    s = sub.add_parser("sample", help="write a synthetic class CSV")
    s.add_argument("--key", default=DEFAULT_KEY)
    s.add_argument("--n", type=int, default=30)
    s.add_argument("--seed", type=int, default=7)
    s.add_argument("--out", default="-")
    ev = sub.add_parser("eval", help="score the detector on synthetic classes with known answers")
    ev.add_argument("--key", default=DEFAULT_KEY)
    ev.add_argument("--classes", type=int, default=50)
    sg = sub.add_parser("suggest", help="suggest wrong options worth tagging, from a class's answers")
    sg.add_argument("results")
    sg.add_argument("--key", default=DEFAULT_KEY)
    w = sub.add_parser("serve", help="run the local web app")
    w.add_argument("--port", type=int, default=8765)
    a = p.parse_args(argv)

    if a.cmd == "serve":
        from .server import serve
        serve(a.port)
        return 0
    try:
        key = load_key(a.key)
        if a.cmd == "eval":
            tp = fp = planted = 0
            for seed in range(a.classes):
                res, held = make_class(key, seed=seed)
                for st in analyze(res, key)["students"]:
                    for m in st["confirmed"]:
                        tp, fp = (tp + 1, fp) if m in held[st["name"]] else (tp, fp + 1)
                planted += sum(len(v) for v in held.values())
            print("classes=%d planted=%d recall=%.2f precision=%.2f"
                  % (a.classes, planted, tp / planted, tp / max(1, tp + fp)))
            return 0
        if a.cmd == "suggest":
            from .core import parse_results, suggest_tags
            with open(a.results, encoding="utf-8") as fh:
                res = parse_results(fh.read(), key)
            found = suggest_tags(res, key)
            if not found:
                print("No untagged wrong option was picked by 15%+ of the class.")
            for c in found:
                link = ", ".join("%s %s (%.0f%% same students)" % (p["question"], p["option"], p["overlap"] * 100) for p in c["same_students_as"])
                print("%s option %s (%s): %d students, %.0f%%%s" % (c["question"], c["option"], c["option_text"], c["count"],
                      c["share"] * 100, ("; goes with " + link) if link else ""))
            return 0
        if a.cmd == "sample":
            text = to_csv(make_class(key, n=a.n, seed=a.seed)[0], key)
            if a.out == "-":
                sys.stdout.write(text)
            else:
                with open(a.out, "w", encoding="utf-8") as fh:
                    fh.write(text)
            return 0
        with open(a.results, encoding="utf-8") as fh:
            analysis = analyze_text(fh.read(), key)
    except (InputError, OSError, ValueError) as exc:
        print("gapmap: %s" % exc, file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(analysis, indent=2))
        return 0
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(render(analysis, key))
    top = [g for g in analysis["groups"] if g["kind"] != "on_track"][:3]
    print("Wrote %s. Top moves:" % a.out)
    for i, g in enumerate(top, 1):
        print("  %d. %s (%d students)" % (i, g["title"], len(g["students"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
