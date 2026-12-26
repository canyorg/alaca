#!/usr/bin/python3
"""Drives the real app through its states and saves pictures: screenshots.py LANG OUTDIR"""
import os
import sys
import tempfile
import time
from datetime import date, datetime, timedelta
from pathlib import Path

LANG, OUT = sys.argv[1], Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
home = tempfile.mkdtemp()
for v in ("XDG_DATA_HOME", "XDG_CONFIG_HOME", "LOCALAPPDATA"):
    os.environ[v] = home
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import alaca as u  # noqa: E402
from gi.repository import Adw, GLib, Graphene, Gtk  # noqa: E402

u.save_settings({"above": False, "sticky": False, "lang": LANG})
TEXT = {  # report, book + note, groceries, laundry, course, library, tickets, tags, typed line
    "en": ("Send the report", "Finish the book", "Two chapters left", "Groceries: milk, eggs, coffee", "Laundry",
           "Spanish class", "Return library books", "Book New Year tickets", ("work", "reading", "home", "course"),
           "Friday 18:30 dinner with Emma #friends !"),
    "tr": ("Raporu gönder", "Kitabı bitir", "Son iki bölüm kaldı", "Market: süt, yumurta, kahve", "Çamaşır",
           "Almanca dersi", "Kütüphane kitabını geri ver", "Yılbaşı biletlerini al", ("iş", "okuma", "ev", "kurs"),
           "Cuma 18:30 Elif’le yemek #arkadaşlar !"),
    "de": ("Bericht abschicken", "Buch fertig lesen", "Noch zwei Kapitel", "Einkauf: Milch, Eier, Kaffee", "Wäsche",
           "Englischkurs", "Bücher zurückbringen", "Silvestertickets buchen", ("arbeit", "lesen", "zuhause", "kurs"),
           "Freitag 18:30 Essen mit Jonas #freunde !"),
    "ru": ("Отправить отчёт", "Дочитать книгу", "Осталось две главы", "Купить молоко, яйца, кофе", "Стирка",
           "Урок английского", "Вернуть книги в библиотеку", "Купить билеты на Новый год", ("работа", "чтение", "дом", "курсы"),
           "В пятницу 18:30 ужин с Аней #друзья !"),
}[LANG]


def tasks():
    d = lambda n: (date.today() + timedelta(n)).isoformat()  # noqa: E731
    a, b, note, c, w, k, lib, tick, g, _typed = TEXT
    return [u.Task(a, date=d(0), time="18:00", tag=g[0], important=True), u.Task(b, date=d(0), time="21:00", tag=g[1], note=note),
            u.Task(c, date=d(0), tag=g[2]), u.Task(w, date=d(0), repeat="weekly"),
            u.Task(k, date=d(1), time="10:00", tag=g[3], repeat="weekly"), u.Task(lib, date=d(4)),
            u.Task(tick, date=d(4), important=True)]


app = u.App()


def reset(done=0, dark=False, view="today", timers=True):
    w = app.win
    s = w.store
    for t in list(s.tasks):
        w.end_alarm(t.id)
    s.tasks = tasks()
    for t in s.tasks[:done]:
        t.done_at = datetime.now().isoformat(timespec="seconds")
    if timers and not done:
        s.tasks[2].start_timer(1500)
        s.tasks[1].start_timer(262)
        s.tasks[1].timer_warned = 5
    Adw.StyleManager.get_default().set_color_scheme(
        Adw.ColorScheme.FORCE_DARK if dark else Adw.ColorScheme.FORCE_LIGHT)
    w.entry.set_text("")
    w.tabs[view][0].set_active(True)
    w.refresh()
    w.toasts.dismiss_all() if hasattr(w.toasts, "dismiss_all") else None


def rows():
    r = app.win.list.get_first_child()
    while r:
        if isinstance(r, u.TaskRow):
            yield r
        r = r.get_next_sibling()


def menu():
    reset()
    r = list(rows())[0]
    app.win.task_menu(r, 190, 28)


def alarm():
    reset()
    app.win.store.tasks[1].timer_end = time.time() + 0.2


def typing():
    reset(view="soon")
    app.win.entry.set_text(TEXT[-1])
    app.win.entry.set_position(-1)


def save(widget, name):
    paint = Gtk.WidgetPaintable.new(widget)
    w, h = paint.get_intrinsic_width(), paint.get_intrinsic_height()
    dx, dy = (w - widget.get_width()) / 2, (h - widget.get_height()) / 2
    snap = Gtk.Snapshot()
    paint.snapshot(snap, w, h)
    pop = app.win.menu_pop
    if name == "menu" and pop:
        ok, pt = list(rows())[0].compute_point(widget, Graphene.Point().init(190, 28))
        snap.translate(Graphene.Point().init(pt.x + dx, pt.y + dy))
        Gtk.WidgetPaintable.new(pop).snapshot(snap, pop.get_width(), pop.get_height())
    node = snap.to_node()
    tex = widget.get_native().get_renderer().render_texture(node, Graphene.Rect().init(0, 0, w, h))
    tex.save_to_png(str(OUT / f"{name}.png"))
    print("saved", name, w, h, flush=True)


STEPS = [("today", lambda: reset()), ("sunset", lambda: reset(3)), ("night", lambda: reset(4, True)),
         ("menu", menu), ("alarm", alarm), ("typing", typing)]


def run(i=0):
    if i == len(STEPS):
        app.quit()
        return False
    name, prepare = STEPS[i]
    prepare()

    def shot():
        save(app.win, name)
        run(i + 1)
        return False
    GLib.timeout_add(3200, shot)
    return False


app.connect_after("activate", lambda _a: GLib.timeout_add(900, run))
sys.exit(app.run([]))
