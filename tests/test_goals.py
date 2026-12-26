import sys
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from goals import Goal, current, end_of, roll, start_of, streak

D = date
assert start_of("week", D(2026, 12, 27)) == D(2026, 12, 21) and end_of("week", D(2026, 12, 28)) == D(2027, 1, 3)
assert start_of("month", D(2026, 12, 26), 1) == D(2027, 1, 1) and end_of("month", D(2028, 2, 1)) == D(2028, 2, 29)
assert start_of("month", D(2027, 1, 5), -1) == D(2026, 12, 1) and end_of("year", D(2026, 1, 1)) == D(2026, 12, 31)

g = Goal("run", "week", "2026-12-21", target=3, repeat=True)
g.set_count(2)
assert not g.done and not g.done_at
g.set_count(3)
assert g.done and g.done_at
g.set_count(2)
assert not g.done_at
g.set_count(3)
goals = [g, Goal("book", "week", "2026-12-21")]
assert not roll(goals, D(2026, 12, 27)) and goals[1].place(D(2026, 12, 28)) == "past"
assert roll(goals, D(2026, 12, 28)) and len(goals) == 3      # only the repeating one returns
n = goals[2]
assert (n.start, n.count, n.target, n.series) == ("2026-12-28", 0, 3, g.series) and not roll(goals, D(2026, 12, 30))
assert current(goals, g.series, D(2026, 12, 29)) is n and streak(goals, n) == 1
n.set_count(3)
assert streak(goals, n) == 2
assert roll(goals, D(2027, 1, 20)) and goals[-1].start == "2027-01-18" and streak(goals, goals[-1]) == 0  # weeks skipped
assert Goal("x", "year", "2027-01-01").place(D(2026, 12, 26)) == "next" and current([], "?", D(2026, 1, 1)) is None
print("ok goals")
