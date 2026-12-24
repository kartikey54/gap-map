"""Gap Map core: quiz answers in, per-skill gaps, root causes and reteach groups out.

Pure functions over plain dicts so the same code runs in the CLI, the web
server and the tests. No third-party packages.
"""
import csv
import io
import json

from .plans import PLANS, review_plan

MASTERED = 0.75
GAP = 0.5


class InputError(ValueError):
    """Raised when a key or a results file cannot be read."""


# ---------- loading ----------

def load_key(path_or_dict):
    key = path_or_dict
    if not isinstance(key, dict):
        with open(path_or_dict, encoding="utf-8") as fh:
            key = json.load(fh)
    validate_key(key)
    return key


def validate_key(key):
    for field in ("skills", "misconceptions", "questions"):
        if field not in key:
            raise InputError("answer key is missing '%s'" % field)
    skills = key["skills"]
    for sid, s in skills.items():
        for p in s.get("prereqs", []):
            if p not in skills:
                raise InputError("skill %s lists unknown prerequisite %s" % (sid, p))
    for mid, m in key["misconceptions"].items():
        if m.get("skill") not in skills:
            raise InputError("misconception %s points at unknown skill" % mid)
    seen = set()
    for q in key["questions"]:
        if q["id"] in seen:
            raise InputError("question %s appears twice" % q["id"])
        seen.add(q["id"])
        if q.get("skill") not in skills:
            raise InputError("question %s has unknown skill" % q["id"])
        if q.get("answer") not in q.get("options", {}):
            raise InputError("question %s answer is not one of its options" % q["id"])
        for opt, mid in q.get("distractors", {}).items():
            if mid not in key["misconceptions"]:
                raise InputError("question %s option %s names unknown misconception %s" % (q["id"], opt, mid))
            if opt == q["answer"]:
                raise InputError("question %s marks the right answer as a misconception" % q["id"])
    return True


def parse_results(text, key):
    """Read a results CSV.

    Wide format (one row per student, a column per question id) is what most
    form tools export. Long format (student,question,answer) also works.
    Returns {student: {question_id: answer_letter_or_''}} in file order.
    """
    text = text.lstrip("﻿")
    rows = list(csv.reader(io.StringIO(text)))
    rows = [r for r in rows if any(c.strip() for c in r)]
    if len(rows) < 2:
        raise InputError("results file has no student rows")
    header = [h.strip() for h in rows[0]]
    qids = [q["id"] for q in key["questions"]]
    lower = [h.lower() for h in header]
    results = {}
    if lower[:3] == ["student", "question", "answer"]:
        for r in rows[1:]:
            if len(r) < 3:
                raise InputError("row %r needs student,question,answer" % (r,))
            name, qid, ans = r[0].strip(), r[1].strip(), r[2].strip().upper()
            if qid not in qids:
                raise InputError("unknown question id %s" % qid)
            results.setdefault(name, {})[qid] = ans
    else:
        missing = [q for q in qids if q not in header]
        if missing:
            raise InputError("results file is missing question columns: %s" % ", ".join(missing))
        idx = {q: header.index(q) for q in qids}
        for r in rows[1:]:
            name = r[0].strip()
            if not name:
                continue
            if name in results:
                raise InputError("student %s appears twice" % name)
            results[name] = {q: (r[i].strip().upper() if i < len(r) else "") for q, i in idx.items()}
    for name, ans in results.items():
        for q in qids:
            ans.setdefault(q, "")
    return results


# ---------- analysis ----------

def _dependents(key):
    """How many skills sit downstream of each skill (directly or not)."""
    skills = key["skills"]
    out = {}
    for sid in skills:
        seen, stack = set(), [sid]
        while stack:
            cur = stack.pop()
            for other, s in skills.items():
                if cur in s.get("prereqs", []) and other not in seen:
                    seen.add(other)
                    stack.append(other)
        out[sid] = len(seen)
    return out


def status_of(score):
    if score >= MASTERED:
        return "mastered"
    if score >= GAP:
        return "shaky"
    return "gap"


def analyze(results, key):
    validate_key(key)
    skills = key["skills"]
    mis = key["misconceptions"]
    questions = key["questions"]
    deps = _dependents(key)

    # How many chances each misconception had to show up.
    chances = {m: 0 for m in mis}
    for q in questions:
        for m in set(q.get("distractors", {}).values()):
            chances[m] += 1

    students = []
    for name, answers in results.items():
        per_skill = {s: [0, 0] for s in skills}
        hits = {}
        hit_qs = {}
        blanks = 0
        for q in questions:
            a = answers.get(q["id"], "")
            per_skill[q["skill"]][1] += 1
            if a == q["answer"]:
                per_skill[q["skill"]][0] += 1
            elif a == "":
                blanks += 1
            else:
                m = q.get("distractors", {}).get(a)
                if m:
                    hits[m] = hits.get(m, 0) + 1
                    hit_qs.setdefault(m, []).append(q["id"])
        mastery = {}
        for s, (right, total) in per_skill.items():
            raw = right / total if total else 0.0
            mastery[s] = {"right": right, "total": total, "score": round(raw, 3), "status": status_of(raw)}
        confirmed = sorted([m for m, n in hits.items() if n >= 2], key=lambda m: (-hits[m], m))
        possible = sorted([m for m, n in hits.items() if n == 1], key=lambda m: m)
        total_right = sum(v["right"] for v in mastery.values())
        students.append({
            "name": name,
            "total": total_right,
            "out_of": len(questions),
            "blanks": blanks,
            "mastery": mastery,
            "misconceptions": {m: {"hits": hits[m], "questions": hit_qs[m]} for m in hits},
            "confirmed": confirmed,
            "possible": possible,
        })

    n = len(students) or 1
    skill_summary = []
    for sid, s in skills.items():
        scores = [st["mastery"][sid]["score"] for st in students]
        counts = {"mastered": 0, "shaky": 0, "gap": 0}
        for st in students:
            counts[st["mastery"][sid]["status"]] += 1
        skill_summary.append({
            "id": sid,
            "name": s["name"],
            "prereqs": s.get("prereqs", []),
            "dependents": deps[sid],
            "class_score": round(sum(scores) / n, 3),
            "counts": counts,
        })

    mis_summary = []
    for mid, m in mis.items():
        conf = [st["name"] for st in students if mid in st["confirmed"]]
        poss = [st["name"] for st in students if mid in st["possible"]]
        # Questions outside the misconception's own skill where it caused errors.
        spill = sorted({q["id"] for q in questions
                        if mid in q.get("distractors", {}).values() and q["skill"] != m["skill"]})
        spill_hits = sum(1 for st in students for q in st["misconceptions"].get(mid, {}).get("questions", []) if q in spill)
        mis_summary.append({
            "id": mid,
            "name": m["name"],
            "skill": m["skill"],
            "chances": chances[mid],
            "confirmed": conf,
            "possible": poss,
            "spills_into": sorted({q["skill"] for q in questions if q["id"] in spill}),
            "spill_errors": spill_hits,
        })
    mis_summary.sort(key=lambda x: (-len(x["confirmed"]), -len(x["possible"]), x["id"]))

    groups = build_groups(students, key, deps)
    return {
        "title": key.get("title", "Quiz"),
        "n_students": len(students),
        "n_questions": len(questions),
        "skills": skill_summary,
        "misconceptions": mis_summary,
        "students": students,
        "groups": groups,
        "moves": groups[:3],
    }


def build_groups(students, key, deps):
    """Put each student in one reteach group, root causes first.

    A student with a confirmed misconception joins the group for it; if they
    have several, the one on the most upstream skill wins, because fixing a
    prerequisite also unblocks the skills built on it. A student with a gap
    but no clear misconception joins a review group for their weakest skill.
    Everyone else is on track.
    """
    skills = key["skills"]
    mis = key["misconceptions"]
    buckets = {}
    for st in students:
        if st["confirmed"]:
            best = sorted(st["confirmed"], key=lambda m: (-deps[mis[m]["skill"]], -st["misconceptions"][m]["hits"], m))[0]
            gid = "mis:" + best
        else:
            gaps = [s for s in skills if st["mastery"][s]["status"] == "gap"]
            if gaps:
                weakest = sorted(gaps, key=lambda s: (st["mastery"][s]["score"], -deps[s], s))[0]
                gid = "review:" + weakest
            else:
                gid = "on_track"
        buckets.setdefault(gid, []).append(st["name"])

    groups = []
    for gid, names in buckets.items():
        kind, _, ref = gid.partition(":")
        if kind == "mis":
            sid = mis[ref]["skill"]
            plan = PLANS.get(ref) or review_plan(skills[sid]["name"])
            title = mis[ref]["name"]
        elif kind == "review":
            sid = ref
            plan = review_plan(skills[sid]["name"])
            title = "Review: " + skills[sid]["name"]
        else:
            sid = None
            plan = {"why": "No gaps found on this quiz.", "steps": [("15 min", "Extension problems or peer tutoring for a reteach group.")], "checks": []}
            title = "On track"
        downstream = deps[sid] if sid else 0
        # Impact: students helped, weighted up when the skill unlocks others.
        impact = 0 if kind == "on_track" else len(names) * (1 + downstream) * (1.0 if kind == "mis" else 0.6)
        groups.append({
            "id": gid,
            "kind": "on_track" if kind == "on_track" else kind,
            "title": title,
            "skill": sid,
            "skill_name": skills[sid]["name"] if sid else "",
            "unlocks": [o for o, s in skills.items() if sid and sid in s.get("prereqs", [])],
            "students": sorted(names),
            "impact": round(impact, 2),
            "plan": {"why": plan["why"], "steps": [list(s) for s in plan["steps"]], "checks": [list(c) for c in plan["checks"]]},
        })
    groups.sort(key=lambda g: (-g["impact"], g["kind"] == "on_track", g["id"]))
    return groups


def analyze_text(csv_text, key):
    return analyze(parse_results(csv_text, key), key)
