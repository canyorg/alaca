"""Tasks, repeats, timers and the save file. Needs GTK and a display."""
import sys
import tempfile
import time
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import alaca as u

p = Path(tempfile.mkdtemp()) / "t.json"
s = u.Store(p)
t = u.Task("a", date=date.today().isoformat(), repeat="daily")
s.tasks.append(t)
s.set_done(t, True)
assert len(s.tasks) == 2 and s.tasks[1].day > date.today()
s = u.Store(p)
t = s.tasks[0]
s.set_done(t, False)
assert len(s.tasks) == 1
t.date, t.repeat = "2026-01-31", "monthly"
s.set_done(t, True)
assert s.tasks[1].day > date.today()
p.write_text("{broken", encoding="utf-8")
assert u.Store(p).recovered and len(list(p.parent.iterdir())) == 1

t = u.Task("x")
t.start_timer(900)
assert t.warning() == 0
t.timer_end = time.time() + 590
assert t.warning() == 10
t.timer_warned = 10
assert t.warning() == 0
t.timer_end = time.time() + 290
assert t.warning() == 5
t.timer_warned = 5
assert t.warning() == 0
t.start_timer(300)
assert t.warning() == 0
t.pause_timer()
assert not t.timer_end and 299 < t.remaining <= 300
t.resume_timer()
assert t.timer_end and u.countdown(4799.2) == "1:20:00"
print("ok store")
