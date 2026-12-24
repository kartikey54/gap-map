"""Short reteach plans, one per misconception.

Each plan fits a 15 minute small-group slot: a hook that surfaces the wrong
idea, a worked example that fixes it, and three check questions the teacher
can ask at the end to see if it stuck.
"""

PLANS = {
    "NEG_SUB": {
        "why": "The student sees two minus signs and keeps only one.",
        "steps": [
            ("3 min", "On a number line, show 5 - 3 as 'move left 3'. Ask: what should taking away a debt of 3 do?"),
            ("7 min", "Work 5 - (-3): taking away -3 is the same as adding 3, so 5 + 3 = 8. Repeat with -7 - (-2) = -5."),
            ("5 min", "Students rewrite each 'minus a negative' as 'plus' before they compute."),
        ],
        "checks": [("6 - (-4)", "10"), ("-2 - (-9)", "7"), ("x - (-5) = 12, x = ?", "7")],
    },
    "NEG_MUL": {
        "why": "The student copies the sign of the numbers instead of using the sign rule.",
        "steps": [
            ("4 min", "Pattern table: 3 x -2 = -6, 2 x -2 = -4, 1 x -2 = -2, 0 x -2 = 0. Ask what comes next."),
            ("6 min", "Continue the pattern to -1 x -2 = 2. State the rule: same signs give positive."),
            ("5 min", "Sort ten products and quotients into 'positive' and 'negative' piles before computing."),
        ],
        "checks": [("(-3) x (-7)", "21"), ("(-20) / (-4)", "5"), ("(-2) x 6", "-12")],
    },
    "FRAC_ADD": {
        "why": "The student treats a fraction as two separate whole numbers.",
        "steps": [
            ("4 min", "Draw 1/2 and 1/3 of the same bar. Ask: can 1/2 + 1/3 be 2/5, which is less than 1/2?"),
            ("6 min", "Rename both as sixths with the bar: 3/6 + 2/6 = 5/6. Only the tops add once the pieces match."),
            ("5 min", "Students estimate first (bigger or smaller than 1?), then add with a common denominator."),
        ],
        "checks": [("1/4 + 1/2", "3/4"), ("2/5 + 1/3", "11/15"), ("Is 1/3 + 1/3 = 2/6? Why not?", "No, it is 2/3")],
    },
    "FRAC_DIV": {
        "why": "The student multiplies straight across or flips the wrong fraction.",
        "steps": [
            ("4 min", "Ask: how many halves fit in 3/4? Show with a bar that the answer is more than 1."),
            ("6 min", "Keep, change, flip: 3/4 / 1/2 = 3/4 x 2/1 = 3/2. Check it against the bar."),
            ("5 min", "Students circle the divisor first, flip only that one, then multiply."),
        ],
        "checks": [("1/2 / 1/4", "2"), ("3 / 1/2", "6"), ("2/3 / 2", "1/3")],
    },
    "PCT_BASE": {
        "why": "The student divides the change by the new value instead of the starting value.",
        "steps": [
            ("3 min", "Ask: a price goes from 80 to 100, then back to 80. Is the rise the same percent as the fall?"),
            ("7 min", "Percent change = change / original. 20 / 80 = 25 percent up; 20 / 100 = 20 percent down."),
            ("5 min", "Students underline the 'from' value in each question before dividing."),
        ],
        "checks": [("From 40 to 50, percent increase?", "25%"), ("From 200 to 150, percent decrease?", "25%"), ("From 60 to 90, percent increase?", "50%")],
    },
    "RATIO_ADD": {
        "why": "The student keeps the difference the same instead of the multiplier.",
        "steps": [
            ("4 min", "Mix 2 cups flour with 3 cups milk, then 6 flour with 7 milk. Ask: does it taste the same?"),
            ("6 min", "Build a ratio table: 2:3, 4:6, 6:9. The 'times' row is what stays the same."),
            ("5 min", "Students write the scale factor (x3) on an arrow before filling in the missing value."),
        ],
        "checks": [("3:5 = 9:?", "15"), ("A 4 cm by 6 cm photo becomes 10 cm wide. New height?", "15 cm"), ("2:7 = ?:21", "6")],
    },
    "EQ_ORDER": {
        "why": "The student undoes steps in the order they were done, not in reverse.",
        "steps": [
            ("4 min", "Socks then shoes: to undo, shoes come off first. Do the same for 'times 2, then plus 6'."),
            ("6 min", "Solve 2x + 6 = 20 by undoing +6 first, then /2: x = 7. Check by putting 7 back in."),
            ("5 min", "Students write the 'build' steps, then the 'undo' steps in reverse, before solving."),
        ],
        "checks": [("3x + 5 = 26", "x = 7"), ("x/4 - 1 = 2", "x = 12"), ("5x - 3 = 22", "x = 5")],
    },
    "EQ_BALANCE": {
        "why": "The student moves or removes a term on one side but not the other.",
        "steps": [
            ("4 min", "Use a balance picture: whatever you take off one pan you must take off the other."),
            ("6 min", "Solve 4x - 5 = 3x + 2 by doing each step to both sides out loud: x - 5 = 2, so x = 7."),
            ("5 min", "Students write the operation on both sides in a margin column for every line."),
        ],
        "checks": [("x + 9 = 4", "x = -5"), ("5x + 1 = 3x + 9", "x = 4"), ("x/2 + 3 = 7", "x = 8")],
    },
    "AREA_PERIM": {
        "why": "The student adds side lengths when the question asks for area, or the reverse.",
        "steps": [
            ("4 min", "Grid paper: count the squares inside a 6 by 4 rectangle (area) and the steps around it (perimeter)."),
            ("6 min", "Area is inside, in square units. Perimeter is the fence, in plain units. Label units every time."),
            ("5 min", "Students sort five questions into 'inside' or 'fence' before solving."),
        ],
        "checks": [("Area of a 5 by 3 rectangle", "15"), ("Perimeter of a 5 by 3 rectangle", "16"), ("Fence for a 10 by 2 garden", "24")],
    },
    "AREA_TRI": {
        "why": "The student uses base times height without the half.",
        "steps": [
            ("4 min", "Cut a rectangle along its diagonal. Ask: how much of the rectangle is each triangle?"),
            ("6 min", "Triangle area = half of base x height. 10 x 6 = 60, half is 30."),
            ("5 min", "Students sketch the surrounding rectangle and halve it for three triangles."),
        ],
        "checks": [("Triangle, base 6, height 4", "12"), ("Triangle, base 9, height 2", "9"), ("Triangle, base 7, height 10", "35")],
    },
}


def review_plan(skill_name):
    """Plan for a student with a low skill score but no single clear misconception."""
    return {
        "why": "Scores are low across this skill with no single repeated wrong answer, so start from the basics.",
        "steps": [
            ("5 min", "Re-teach one core example of %s, thinking aloud at each step." % skill_name.lower()),
            ("5 min", "Pairs solve two similar items; the teacher listens for the step where they stop."),
            ("5 min", "Exit ticket with one easy and one medium item."),
        ],
        "checks": [],
    }
