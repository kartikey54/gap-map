"""Make a believable but fully made-up class of quiz results.

Every name and answer here is synthetic. The generator plants a few
misconceptions in some students so the demo has a story to find.
"""
import csv
import io
import random

FIRST = ["An", "Bao", "Chi", "Dung", "Giang", "Ha", "Hieu", "Hoa", "Huy", "Khanh",
         "Lan", "Linh", "Long", "Mai", "Minh", "My", "Nam", "Ngoc", "Nhi", "Phong",
         "Phuc", "Quan", "Quynh", "Son", "Tam", "Thao", "Trang", "Tuan", "Vy", "Yen"]

# Share of the class that holds each planted misconception.
DEFAULT_PLANT = {"NEG_SUB": 0.3, "FRAC_ADD": 0.2, "AREA_TRI": 0.17, "PCT_BASE": 0.1, "EQ_ORDER": 0.07}


def make_class(key, n=30, seed=7, plant=None):
    rng = random.Random(seed)
    plant = DEFAULT_PLANT if plant is None else plant
    names = ["%s %s." % (FIRST[i % len(FIRST)], chr(65 + (i * 7) % 26)) for i in range(n)]
    held = {name: set() for name in names}
    for mid, share in plant.items():
        for name in rng.sample(names, max(1, round(share * n))):
            held[name].add(mid)
    results = {}
    for name in names:
        ability = rng.uniform(0.55, 0.95)
        ans = {}
        for q in key["questions"]:
            opts = sorted(q["options"])
            trap = [o for o, m in q.get("distractors", {}).items() if m in held[name]]
            r = rng.random()
            if trap and r < 0.85:
                ans[q["id"]] = rng.choice(trap)
            elif rng.random() < 0.02:
                ans[q["id"]] = ""
            elif rng.random() < ability:
                ans[q["id"]] = q["answer"]
            else:
                ans[q["id"]] = rng.choice([o for o in opts if o != q["answer"]])
        results[name] = ans
    return results, held


def to_csv(results, key):
    qids = [q["id"] for q in key["questions"]]
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["student"] + qids)
    for name, ans in results.items():
        w.writerow([name] + [ans[q] for q in qids])
    return buf.getvalue()


def to_forms_csv(results, key):
    """Same answers, laid out like a Google Forms quiz export: full question
    text as headers and option text in the cells."""
    qs = key["questions"]
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["Timestamp", "Score", "Name"] + [q["text"] for q in qs])
    for i, (name, ans) in enumerate(results.items()):
        right = sum(ans[q["id"]] == q["answer"] for q in qs)
        w.writerow(["2026/12/15 09:%02d:00" % (i % 60), "%d / %d" % (right, len(qs)), name]
                   + [q["options"].get(ans[q["id"]], "") for q in qs])
    return buf.getvalue()
