"""Tasks, repeats, timers and the save file. Needs GTK and a display."""
import sys
import tempfile
import time
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import os
os.environ.setdefault("XDG_CONFIG_HOME", tempfile.mkdtemp())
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
assert u.Store(p).recovered and len(list(p.parent.glob("*.json"))) == 1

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

# one backup a day, seven at most, and never the damaged file over a good copy
s = u.Store(Path(tempfile.mkdtemp()) / "t.json")
s.tasks.append(u.Task("first"))
s.save()
old = s.path.parent / "backup"
old.mkdir(exist_ok=True)
for d in range(1, 10):
    (old / f"tasks-2026-01-{d:02d}.json").write_text("{}")
s.tasks.append(u.Task("second"))
s.save()
s.save()
names = sorted(f.name for f in old.iterdir())
assert len(names) == 7 and names[-1] == f"tasks-{date.today()}.json"
assert [t.title for t in u.Store(old / names[-1]).tasks] == ["first"]

# a full or read-only disk must not stop the app
told = []
s.failed = lambda: told.append(1)
s.path = Path(tempfile.mkdtemp()) / "file"
s.path.write_text("x")
s.path = s.path / "below" / "t.json"
s.save()
assert told

# the 31st stays the 31st after a short month
m = u.add_month
assert m(date(2027, 1, 31).replace(day=1), 1, 31) == date(2027, 2, 28) and m(date(2027, 2, 1), 1, 31) == date(2027, 3, 31)

was = u.autostart()
assert u.autostart(True) and u.autostart() and not u.autostart(False)
u.autostart(was)
print("ok store")
