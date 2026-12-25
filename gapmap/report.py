"""Render an analysis as one self-contained, printable HTML page."""
from html import escape as e

CSS = """
:root{--ink:#1d2330;--muted:#5b6475;--line:#e3e6ec;--bg:#fbfaf7;--card:#fff;
--gap:#c8453a;--gapbg:#fbe3df;--shaky:#a86a00;--shakybg:#fdf0d2;--ok:#1f7a55;--okbg:#ddf2e7;--accent:#2b4acb}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,sans-serif}
main{max-width:1080px;margin:0 auto;padding:32px 24px 64px}
h1{font-size:28px;margin:0 0 4px;letter-spacing:-.01em}h2{font-size:19px;margin:36px 0 12px}
.sub{color:var(--muted);margin:0}.brand{font-weight:700;color:var(--accent);letter-spacing:.02em;font-size:13px;text-transform:uppercase}
.moves{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px}
.move .n{font-size:13px;color:var(--muted)}.move h3{font-size:16px;margin:4px 0 6px}
.pill{display:inline-block;font-size:12px;padding:1px 8px;border-radius:99px;background:#eef1fb;color:var(--accent);margin:2px 4px 2px 0}
.root{border-left:4px solid var(--accent);background:#f1f3fc;padding:12px 16px;border-radius:8px;margin-top:14px}
table.map{border-collapse:separate;border-spacing:3px;width:100%}
table.map th{font-size:12px;color:var(--muted);font-weight:600;text-align:left;padding:4px}
table.map td{padding:6px 8px;border-radius:6px;font-size:13px;vertical-align:top}
td.name{white-space:nowrap;font-weight:600}td.tot{color:var(--muted);text-align:right}
td.gap{background:var(--gapbg);color:var(--gap)}td.shaky{background:var(--shakybg);color:var(--shaky)}td.mastered{background:var(--okbg);color:var(--ok)}
.tag{display:block;font-size:11px;font-weight:600;margin-top:2px}
.legend span{display:inline-block;margin-right:14px;font-size:13px}.sw{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:5px;vertical-align:-1px}
.bars .row{display:grid;grid-template-columns:300px 1fr 70px;gap:10px;align-items:center;margin:6px 0;font-size:14px}
.bars .row.sug{grid-template-columns:1fr 120px 230px}.bar{height:12px;background:#eceff4;border-radius:6px;overflow:hidden}.bar i{display:block;height:100%;background:var(--accent)}
.groups{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.group h3{margin:0 0 4px;font-size:16px}.group ol{padding-left:18px;margin:8px 0}.group li{margin:3px 0}
.who{color:var(--muted);font-size:13px}.checks{font-size:13px;border-top:1px dashed var(--line);padding-top:8px;margin-top:8px}
footer{margin-top:40px;color:var(--muted);font-size:12px}
@media (max-width:800px){.moves,.groups{grid-template-columns:1fr}.bars .row{grid-template-columns:1fr}}
@media print{body{background:#fff}.group{break-inside:avoid}.noprint{display:none}}
"""


def _cell(st, sid, mis_by_skill):
    m = st["mastery"][sid]
    tags = [mid for mid in st["confirmed"] if mid in mis_by_skill.get(sid, [])]
    tag_html = "".join('<span class="tag">%s</span>' % e(t) for t in tags)
    return '<td class="%s" title="%s">%d/%d%s</td>' % (m["status"], e(m["status"]), m["right"], m["total"], tag_html)


def render(a, key):
    skills = a["skills"]
    mis_by_skill = {}
    for mid, m in key["misconceptions"].items():
        mis_by_skill.setdefault(m["skill"], []).append(mid)
    skill_names = {s["id"]: s["name"] for s in skills}

    out = ['<!doctype html><html lang="en"><head><meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width,initial-scale=1">',
           '<title>Gap Map: %s</title><style>%s</style></head><body><main>' % (e(a["title"]), CSS)]
    out.append('<div class="brand">Gap Map</div><h1>%s</h1>' % e(a["title"]))
    out.append('<p class="sub">%d students, %d questions. Every wrong answer is read for the idea behind it.</p>'
               % (a["n_students"], a["n_questions"]))

    # This week's moves
    out.append('<h2 id="moves">This week: three small-group moves</h2><div class="moves">')
    for i, g in enumerate([g for g in a["moves"] if g["kind"] != "on_track"], 1):
        unlock = "".join('<span class="pill">unlocks %s</span>' % e(skill_names[u]) for u in g["unlocks"])
        out.append('<div class="card move"><div class="n">Move %d . %d students . 15 min</div><h3>%s</h3>'
                   '<span class="pill">%s</span>%s<p class="who">%s</p></div>'
                   % (i, len(g["students"]), e(g["title"]), e(g["skill_name"]), unlock, e(", ".join(g["students"]))))
    out.append('</div>')

    roots = [m for m in a["misconceptions"] if m["spill_errors"] > 0 and m["confirmed"]]
    for m in roots:
        into = ", ".join(skill_names[s] for s in m["spills_into"])
        out.append('<div class="root"><b>Root cause found.</b> %d wrong answers in %s came from one %s idea: '
                   '"%s". Start there: it affects both skills.</div>'
                   % (m["spill_errors"], e(into.lower()), e(skill_names[m["skill"]].lower()), e(m["name"].lower())))

    # Heat map
    out.append('<h2 id="map">Gap map</h2><p class="legend">'
               '<span><i class="sw" style="background:var(--okbg);border:1px solid var(--ok)"></i>mastered (75%+)</span>'
               '<span><i class="sw" style="background:var(--shakybg);border:1px solid var(--shaky)"></i>shaky (50 to 74%)</span>'
               '<span><i class="sw" style="background:var(--gapbg);border:1px solid var(--gap)"></i>gap (under 50%)</span>'
               '<span>Codes under a score name a repeated wrong idea.</span></p>')
    out.append('<table class="map"><tr><th>Student</th>%s<th style="text-align:right">Total</th></tr>'
               % "".join("<th>%s</th>" % e(s["name"]) for s in skills))
    order = sorted(a["students"], key=lambda st: (st["total"], st["name"]))
    for st in order:
        out.append('<tr><td class="name">%s</td>%s<td class="tot">%d/%d</td></tr>'
                   % (e(st["name"]), "".join(_cell(st, s["id"], mis_by_skill) for s in skills), st["total"], st["out_of"]))
    out.append('<tr><td class="name">Class</td>%s<td></td></tr></table>'
               % "".join('<td class="%s">%d%%</td>' % (_status(s["class_score"]), round(s["class_score"] * 100)) for s in skills))

    # Misconception bars
    out.append('<h2 id="ideas">Wrong ideas, by how many students hold them</h2><div class="card bars">')
    n = max(1, a["n_students"])
    for m in a["misconceptions"]:
        c = len(m["confirmed"])
        if c == 0 and not m["possible"]:
            continue
        out.append('<div class="row"><span><b>%s</b> %s</span><div class="bar"><i style="width:%d%%"></i></div>'
                   '<span>%d sure, %d maybe</span></div>' % (e(m["id"]), e(m["name"]), round(100 * c / n), c, len(m["possible"])))
    out.append('</div>')

    # Tagging help
    if a.get("suggestions"):
        out.append('<h2 id="suggest">Wrong answers worth tagging</h2><p class="sub">Popular wrong options with no idea attached yet. '
                   'Options picked by the same students probably share one idea: tag them together and re-run.</p><div class="card bars">')
        for c in a["suggestions"][:10]:
            link = ", ".join("%s %s" % (p["question"], p["option"]) for p in c["same_students_as"])
            out.append('<div class="row sug"><span><b>%s %s</b> "%s" on %s</span><div class="bar"><i style="width:%d%%"></i></div>'
                       '<span>%d students%s</span></div>' % (e(c["question"]), e(c["option"]), e(c["option_text"]), e(c["question_text"]),
                                                            round(100 * c["share"]), c["count"], (", with " + e(link)) if link else ""))
        out.append('</div>')

    # Plans
    out.append('<h2 id="plans">Reteach plans (print and teach)</h2><div class="groups">')
    for g in a["groups"]:
        steps = "".join("<li><b>%s</b> %s</li>" % (e(t), e(s)) for t, s in g["plan"]["steps"])
        checks = ""
        if g["plan"]["checks"]:
            checks = '<div class="checks"><b>Check at the end:</b> %s</div>' % " . ".join(
                "%s (%s)" % (e(q), e(ans)) for q, ans in g["plan"]["checks"])
        out.append('<div class="card group"><h3>%s</h3><div class="who">%d students: %s</div>'
                   '<p>%s</p><ol>%s</ol>%s</div>'
                   % (e(g["title"]), len(g["students"]), e(", ".join(g["students"])), e(g["plan"]["why"]), steps, checks))
    out.append('</div><footer>Made with Gap Map. All names and answers in this sample are synthetic.</footer></main></body></html>')
    return "".join(out)


def _status(score):
    from .core import status_of
    return status_of(score)
