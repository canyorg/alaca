"""Uses the real window: typing goals, planning a step, finishing it, moving and undoing."""
import os
import sys
import tempfile
from datetime import date
from pathlib import Path
home = tempfile.mkdtemp()
for v in ("XDG_DATA_HOME", "XDG_CONFIG_HOME", "LOCALAPPDATA"):
    os.environ[v] = home
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import alaca as u
from gi.repository import GLib

u.save_settings({"above": False, "sticky": False, "lang": "en"})
app, result = u.App(), []


def rows(kind):
    r = app.win.list.get_first_child()
    while r:
        if isinstance(r, kind):
            yield r
        r = r.get_next_sibling()


def check():
    w = app.win
    s = w.store

    def type_(text):
        w.entry.set_text(text)
        w.add()
    w.tabs["goals"][0].set_active(True)
    type_("Go running 3x every week")
    w.period_btns["year"].set_active(True)
    type_("Read 12 books")
    w.next_btn.set_active(True)
    type_("Learn Spanish")
    w.next_btn.set_active(False)
    run, books, spanish = s.goals
    assert (run.title, run.target, run.period, run.repeat) == ("Go running", 3, "week", True)
    assert (books.target, books.period, books.first.year) == (12, "year", date.today().year)
    assert spanish.place(date.today()) == "next" and len(list(rows(u.GoalRow))) == 3
    assert w.tabs["goals"][1].get_label() == "2"

    w.tabs["today"][0].set_active(True)     # urgent: by button, by word, by click; always first
    type_("Calm")
    w.hurry.set_active(True)
    type_("By button")
    assert s.tasks[-1].urgent and not w.hurry.get_active()
    type_("By word !!")
    calm, button, word = s.tasks
    assert word.urgent and word.title == "By word" and s.today_open()[2] is calm
    w.toggle_urgent(calm)
    w.toggle_urgent(button)
    assert s.today_open()[-1] is button
    word.date = ""
    assert word in s.today_open()           # urgent without a date still shows up today
    assert "urgent" in w.status_lbl.get_label()
    s.tasks.clear()
    w.tabs["goals"][0].set_active(True)
    assert not w.hurry.get_visible()

    w.plan_step(run)
    assert w.view == "today" and w.entry.get_text() == "Go running"
    type_("Run in the park")
    t = s.tasks[-1]
    assert t.goal == run.series and t.day == date.today() and not w.step_of
    type_("Something else")
    assert s.tasks[-1].goal == ""
    next(r for r in rows(u.TaskRow) if r.task is t).check.set_active(True)
    assert run.count == 1
    s.set_done(t, False)
    assert run.count == 0

    for _i in range(3):
        w.count_goal(run, 1)
    assert run.done and run.done_at and len([g for g in s.goals_now() if not g.done]) == 1
    w.tabs["done"][0].set_active(True)
    assert [r.goal for r in rows(u.GoalRow)] == [run]
    w.tabs["goals"][0].set_active(True)
    w.count_goal(run, -1)
    assert not run.done

    w.move_goal(books, 1)
    assert books.place(date.today()) == "next"
    w.undo()
    assert books.place(date.today()) == "now"
    old = u.Goal("Old", "month", u.gl.start_of("month", date.today(), -1).isoformat())
    s.goals.append(old)
    w.refresh()
    assert s.goals_left_over() == [old] and next(rows(u.GoalRow)).goal is old
    w.move_goal(old, 0)
    assert not s.goals_left_over()

    last = u.Goal("Go running", "week", u.gl.start_of("week", date.today(), -1).isoformat(), 3, 3, True, series=run.series)
    s.goals.append(last)
    w.delete_goal(run)
    assert run not in s.goals and sum(g.title == "Go running" for g in s.goals) == 1  # it stays deleted
    w.undo()
    assert run in s.goals and last.repeat
    for r in list(rows(u.GoalRow)):
        w.goal_menu(r, 10, 10)
    u.GoalDialog(w, books).save()
    w.shortcuts()
    # the pushpin holds the window; the menu can change "on top" alone
    if u.WINDOWS or w.x11_id():
        on = lambda: [w.lookup_action(k).get_state().get_boolean() for k in ("above", "sticky")]  # noqa: E731
        w.pin.emit("clicked")
        w.pin.set_active(True)
        w.set_pinned(True)
        held = lambda: [c.get_propagation_phase() == u.Gtk.PropagationPhase.NONE for c in w.grips]  # noqa: E731
        assert len(w.grips) >= 4 and all(held()) and u.load_settings()["locked"]  # sky and header bar
        assert on() == [True, True] and w.pin.get_active() and u.load_settings()["above"] and u.load_settings()["x11"]
        w.activate_action("win.above", None)
        assert on() == [False, True] and w.pin.get_active()
        w.activate_action("win.pin", None)
        assert on() == [False, False] and not w.pin.get_active() and not any(held())
        w.activate_action("win.pin", None)
        assert on() == [True, True] and w.pin.get_active()
        w.set_pinned(False)
        assert on() == [False, False] and not u.load_settings()["above"]
    assert w.sky.get_ancestor(u.Gtk.WindowHandle)
    pdf = Path(home) / "r.pdf"
    w.save_report(str(pdf), u.report.collect(s))
    assert pdf.read_bytes().startswith(b"%PDF")
    w.save_report(str(Path(home) / "no" / "such" / "folder.pdf"), u.report.collect(s))  # a toast, not a crash
    w.activate_action("win.report", GLib.Variant("s", "week"))
    again = u.Store()
    assert {g.id for g in again.goals} == {g.id for g in s.goals} and not again.recovered
    # a file from version 1.2 has no goals
    p = Path(home) / "old.json"
    p.write_text('{"version": 1, "tasks": [{"title": "a", "date": "2026-12-26"}]}', "utf-8")
    assert u.Store(p).tasks[0].goal == "" and u.Store(p).goals == []
    result.append("ok goals in the window")


def run():
    try:
        check()
    except BaseException:
        import traceback
        traceback.print_exc()
    app.quit()
    return False


app.connect_after("activate", lambda _a: GLib.timeout_add(700, run))
app.run([])
print(*result or ["FAILED"])
sys.exit(not result)
