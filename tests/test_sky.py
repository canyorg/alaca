"""The sun rises at 7 on the left, is highest at 13 and sets at 19 on the right."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import alaca as u

for w in (400, 540, 1200):
    at = [u.path(i / 48, w, 236, 260) for i in range(49)]
    assert all(a[0] < b[0] for a, b in zip(at, at[1:])), "always moves east to west"
    assert min(range(49), key=lambda i: at[i][1]) in range(22, 27), "highest around noon"
    hill = lambda x: u.Sky.ridge(x, *u.Sky.far(236))  # noqa: E731
    for i in (0, 48):
        top = at[i][1] - 25
        assert -4 < hill(at[i][0]) - top < 4, "touches the hills at sunrise and sunset"
    assert at[24][1] < 100
for minute in range(24 * 60):
    h = minute / 60
    a, b = u.phase(h), u.phase((h + 1 / 60) % 24)
    assert max(abs(x - y) for p, q in zip(a, b) for x, y in zip(p, q)) < 0.02, "no jumps in colour"
assert u.darkness(2) == u.darkness(23) == 1 and u.darkness(9) == u.darkness(13) == 0
print("ok sky")
