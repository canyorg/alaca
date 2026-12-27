"""Leaves the window open over midnight and checks where every task ends up."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path
home = tempfile.mkdtemp()
for v in ("XDG_DATA_HOME", "XDG_CONFIG_HOME", "LOCALAPPDATA"):
    os.environ[v] = home
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import alaca as u
from gi.repository import GLib, Gtk

clock = [dt.datetime(2026, 12, 26, 23, 59, 50)]


class Day(dt.date):
    @classmethod
    def today(cls):
        return clock[0].date()


class Moment(dt.datetime):
    @classmethod
    def now(cls, tz=None):
        return clock[0]


for mod in (u, u.i18n, u.gl):
    mod.date, mod.datetime = Day, Moment
u.save_settings({"above": False, "sticky": False, "lang": "tr"})
app, result = u.App(), []


def texts(widget):
    out, c = [], widget.get_first_child()
    if isinstance(widget, Gtk.Label):
        out.append(widget.get_label())
    while c:
        out += texts(c)
        c = c.get_next_sibling()
    return out


def check():
    w = app.win
    s = w.store
    w.entry.set_text("Rapor")
    w.add()
    w.entry.set_text("Alışveriş")
    w.add()
    w.entry.set_text("Yarın 09:00 diş hekimi")
    w.add()
    report, shopping, dentist = s.tasks
    s.set_done(shopping, True)
    w.refresh()
    before = texts(w.list)
    assert "Rapor" in before and "Alışveriş" in before and "diş hekimi" not in before
    assert "Yarım kalanlar" not in before and "Bitti: 23:59" in before

    clock[0] = dt.datetime(2026, 12, 27, 0, 0, 1)
    w.tick()                                # nothing but the clock moves on
    after = texts(w.list)
    assert w.day_lbl.get_label() == "27 Aralık" and w.clock_lbl.get_label() == "00:00"
    assert after[:4] == ["!", "Yarım kalanlar", "Rapor", "Dün"] or after[:3] == ["Yarım kalanlar", "Rapor", "Dün"], after
    assert "diş hekimi" in after and "Alışveriş" not in after
    assert w.tabs["tomorrow"][1].get_label() == "" and w.tabs["today"][1].get_label() == "2"

    w.tabs["done"][0].set_active(True)
    done = texts(w.list)
    assert "Dün, Cumartesi" in done and "Alışveriş" in done and "Bitti: 23:59" in done, done
    w.tabs["all"][0].set_active(True)
    assert "Yarım kaldı: Dün" in texts(w.list)

    clock[0] = dt.datetime(2026, 12, 29, 8, 0)  # laptop asleep for two days
    w.tabs["today"][0].set_active(True)
    w.tick()
    assert [t.title for t in s.today_open()] == ["Rapor", "diş hekimi"] and "Bugün" not in texts(w.list)
    w.tabs["done"][0].set_active(True)
    assert "26 Aralık Cumartesi" in texts(w.list)
    # closing: quit when nothing is due, hide while a reminder or a timer is still to come
    clock[0] = dt.datetime(2026, 12, 29, 8, 0)
    told = []
    w.notify = lambda key, title, body, alarm=None: told.append((key, title, body))
    assert w.waiting_for() is None and not w.on_close()
    s.tasks.append(u.Task("Toplantı", date="2026-12-29", time="15:30"))
    assert w.waiting_for() == "15:30" and w.on_close() and not w.get_visible()
    assert told[-1][2] == "Sıradaki hatırlatma: 15:30"
    clock[0] = dt.datetime(2026, 12, 29, 15, 30)
    w.tick()
    assert told[-1][1] == "Toplantı" and w.waiting_for() is None
    w.present()
    report.start_timer(900)
    assert w.waiting_for() == ""
    report.clear_timer()

    # a long history opens in pages
    for i in range(400):
        d = dt.date(2026, 12, 28) - dt.timedelta(days=i // 10)
        s.tasks.append(u.Task(f"n{i}", date=d.isoformat(), done_at=f"{d}T10:00:00"))
    w.tabs["today"][0].set_active(True)
    w.tabs["done"][0].set_active(True)
    count = lambda: sum(x.startswith("n") for x in texts(w.list))  # noqa: E731
    first = count()
    assert 140 <= first <= 170 and "Daha fazla göster" in texts(w.list)
    w.show_more(None)
    assert count() > first + 100

    # rows that are gone must really be gone
    import gc
    gone = []
    for row in (u.TaskRow(w, report), u.GoalRow(w, u.Goal("g", target=3))):
        row.weak_ref(lambda *_a: gone.append(1))  # tells when GTK itself frees the row
        w.list.append(row)
        gc.collect()
        if isinstance(row, u.TaskRow):  # and its handlers still find it after a collection
            row.check.set_active(True)
            assert report.done
            row.check.set_active(False)
        w.list.remove(row)
        del row
        gc.collect()
    assert len(gone) == 2, "a list row leaks"

    # a long line of small print must wrap, not widen the window
    u.i18n.lang = "ru"
    g = u.Goal("x" * 12, "week", "2026-12-21", 30, 30, True, done_at="2026-12-26T10:00:00")
    row = u.GoalRow(w, g, True)
    assert row.measure(Gtk.Orientation.HORIZONTAL, -1)[0] < 330, row.measure(Gtk.Orientation.HORIZONTAL, -1)[0]
    result.append("ok midnight")


def run():
    try:
        check()
    except BaseException:
        import traceback
        traceback.print_exc()
    app.quit()
    return False


app.connect_after("activate", lambda _a: GLib.timeout_add(500, run))
app.run([])
print(*result or ["FAILED"])
sys.exit(not result)
