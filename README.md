# Gap Map

A teacher gives a 20-question quiz. Eleven students pick "2" for 5 - (-3).

A gradebook sees eleven wrong answers. Gap Map sees one wrong idea: "minus a negative is just minus". It also sees that the same idea caused 8 wrong answers on an equations question. So the fix is one 15-minute group on negative numbers, not a week of equation drills.

Gap Map turns one quiz export into:

- a **gap map**: every student, every skill, at a glance;
- the **wrong ideas** behind the errors, read from which wrong option each student picked;
- **three small-group moves** for this week, root causes first;
- a **printable 15-minute reteach plan** for each group, with three check questions.

It is built for tutoring centres and schools that already run frequent quizzes and want more from them than a score.

![Gap Map report](docs/screenshots/report-top.png)

A full sample report is in [`docs/sample-report.html`](docs/sample-report.html).

## Try it in one minute

Needs Python 3.9 or newer. No packages to install.

```bash
git clone <this repo> && cd gap-map
python3 -m gapmap serve          # open http://127.0.0.1:8765 and click "Try a sample class"
```

Or from the command line:

```bash
python3 -m gapmap sample --out class.csv      # a made-up class of 30
python3 -m gapmap report class.csv --out report.html
python3 -m gapmap eval                         # score the detector on 50 synthetic classes
python3 -m gapmap suggest class.csv --key data/grade7_math_key_untagged.json   # tag a new quiz from its answers
python3 -m unittest                            # 31 tests
```

## How it works

A score only keeps right or wrong. Gap Map keeps the letter the student chose. In the answer key, each tempting wrong option is tagged with the idea that leads to it. For example, on 1/2 + 1/3 the option 2/5 is tagged "adds tops and bottoms".

1. **Score each skill** for each student: mastered (75 percent or more), shaky, or gap (under 50 percent).
2. **Find wrong ideas.** Two picks of options tied to the same idea mark it as confirmed. One pick marks it as possible.
3. **Follow the prerequisites.** Skills list what they build on (equations need negative numbers). If a student holds ideas in two skills, the more upstream one wins, because the other skills build on it.
4. **Group and rank.** Each student joins one group. Groups rank by students helped times skills unblocked. The top three become this week's moves.
5. **Attach a plan.** Each idea has a 15-minute plan: a hook that surfaces the wrong idea, a worked example, and a short practice step, plus three check questions.

```mermaid
flowchart LR
  A[Quiz export CSV<br/>student x question letters] --> P[Parse<br/>wide or long format]
  K[Answer key JSON<br/>skills, prerequisites,<br/>tagged wrong options] --> P
  P --> S[Per-skill scores]
  P --> M[Wrong-idea detector<br/>2 hits = confirmed]
  K --> G
  S --> G[Grouper<br/>root cause first,<br/>rank by impact]
  M --> G
  G --> R[HTML report<br/>map, moves, plans]
  G --> J[JSON API]
  L[Plan library<br/>15-min reteach + checks] --> R
```

## A new quiz with no tags yet

Tagging wrong options is the real work, so Gap Map helps with it. Run a new quiz once with an untagged key and it lists the wrong options many students picked, and which of them were picked by the same students. Those usually share one wrong idea.

On the sample class with every tag removed, all five planted wrong ideas appear in the list, including the one that crosses from negative numbers into equations. The top of the list:

```
Q1 option B (2): 11 students, 37%; goes with Q14 B (46% same students), Q3 A (40% same students)
Q6 option A (3/7): 9 students, 30%; goes with Q5 A (89% same students)
Q18 option A (60): 7 students, 23%; goes with Q20 A (50% same students)
```

![Tag suggestions](docs/screenshots/suggest.png)

The teacher tags those, re-runs, and gets the full report. The same list appears in the report under "Wrong answers worth tagging".

## Does the detector work?

We can only test this honestly on data where we know the truth, so the generator plants wrong ideas in made-up students and the detector has to find them. Across 50 synthetic classes (1,250 planted ideas):

| Measure | Result |
|---|---|
| Recall (planted ideas found) | 0.83 |
| Precision (flagged ideas that were planted) | 0.85 |

Run `python3 -m gapmap eval` to reproduce. With only two questions per idea, some misses are expected. Adding a third tagged question per idea is the simplest way to raise both numbers. These are simulation results, not classroom results.

## How this differs

Diagnostic question banks (Eedi's Diagnostic Questions is the best known) also tag wrong answers. They work on their own question bank. Gap Map is built for the quizzes a centre already gives: it reads a CSV export and a tagged answer key, and returns root-cause groups and printable 15-minute lessons.

## Bring your own quiz

- **Results CSV.** The web app ships with the sample quiz's answer key; run your own quiz from the command line with `--key`. A Google Forms style quiz export is read directly: Gap Map matches columns by question text and answers by option text. Any CSV with a `student` (or `Name`) column and one column per question id (`Q1`, `Q2`, ...) holding the letter also works, as does a long format (`student,question,answer`). Blank means skipped. See [`data/sample_google_forms.csv`](data/sample_google_forms.csv).
- **Answer key JSON.** Skills with prerequisites, wrong ideas, and questions with the right letter and tagged wrong options. See [`data/grade7_math_key.json`](data/grade7_math_key.json).

The web app also exposes `POST /api/analyze` (CSV body, JSON out) so a centre's own system can call it.

## Screenshots

| Upload | Gap map | Reteach plans |
|---|---|---|
| ![home](docs/screenshots/home.png) | ![map](docs/screenshots/report-map.png) | ![plans](docs/screenshots/report-plans.png) |

## Business model

- **Free teacher plan:** one class, unlimited quizzes. This is how we plan to reach teachers.
- **Centre plan:** a flat monthly fee per centre for all classes, shared answer keys and term trends.
- **Content packs:** tagged answer keys for national curriculum tests, planned to be sold per subject and grade.

The pitch deck in the submission has pricing and the first-year plan.

## Project layout

```
gapmap/core.py     parse, score, detect wrong ideas, group and rank
gapmap/plans.py    15-minute reteach plans, one per wrong idea
gapmap/report.py   self-contained printable HTML report
gapmap/server.py   local web app and JSON API (standard library only)
gapmap/synth.py    synthetic class generator with planted wrong ideas
data/              sample answer key and a synthetic class
tests/             unit, CLI and HTTP tests
```

## Data and credits

All student names and answers are synthetic, made by `gapmap/synth.py`. No real student data is used anywhere.

Built with the Python 3 standard library only. The demo video voiceover is Kokoro-82M (an open voice model, Apache 2.0), run locally; screenshots and the deck PDF were rendered with headless Chromium; the video was assembled with FFmpeg. The quiz items and reteach plans are original.

## License

MIT
