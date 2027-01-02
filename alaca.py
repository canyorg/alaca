#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Alaca: a to-do list under a sky that follows the time of day."""

import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import time as clock
import uuid
from dataclasses import asdict, dataclass, fields
from datetime import date, datetime, timedelta
from pathlib import Path

WINDOWS = sys.platform == "win32"
HERE = Path(getattr(sys, "_MEIPASS", None) or Path(__file__).resolve().parent)
sys.path.insert(0, str(HERE))

import goals as gl  # noqa: E402
import i18n  # noqa: E402
from goals import Goal  # noqa: E402
from i18n import _, add_month, duration, fold, parse, parse_goal, past_day, when, when_long  # noqa: E402

CONFIG = (Path(os.environ["LOCALAPPDATA"]) if WINDOWS else
          Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")) / "alaca" / "settings.json"


def load_settings():
    out = {"above": False, "sticky": False, "x11": False, "locked": False, "spot": [],
           "lang": "", "width": 560, "height": 760}
    try:
        raw = json.loads(CONFIG.read_text("utf-8"))
        if "locked" not in raw and raw.get("x11") and raw.get("above") and raw.get("sticky"):
            out["locked"] = True  # the pushpin of 1.9 did not hold the window yet
        out.update({k: raw[k] for k in out if type(raw.get(k)) is type(out[k])})
        if len(out["spot"]) != 2 or not all(type(n) is int for n in out["spot"]):
            out["spot"] = []
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return out


def save_settings(d):
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(d), "utf-8")


# A Wayland app cannot put itself on top; an X11 one (XWayland) can.
# So when the setting is on, choose X11 before GTK is loaded.
_s = load_settings()
if (_s["above"] or _s["sticky"] or _s["x11"]) and not WINDOWS and os.environ.get("DISPLAY") and not os.environ.get("GDK_BACKEND"):
    os.environ["GDK_BACKEND"] = "x11,*"
    FORCED_X11 = True
else:
    FORCED_X11 = False


def wait_for_window_manager(seconds=12):
    """Started with the computer, Alaca can be faster than the desktop. GTK then finds no window
    manager: the window lands under the top panel, cannot be dragged properly and is not pinned."""
    import ctypes as C
    try:
        x = C.CDLL("libX11.so.6")
    except OSError:
        return
    x.XOpenDisplay.restype = C.c_void_p
    x.XOpenDisplay.argtypes = [C.c_char_p]
    x.XDefaultRootWindow.restype = C.c_ulong
    x.XDefaultRootWindow.argtypes = [C.c_void_p]
    x.XInternAtom.restype = C.c_ulong
    x.XInternAtom.argtypes = [C.c_void_p, C.c_char_p, C.c_int]
    x.XGetWindowProperty.argtypes = [C.c_void_p, C.c_ulong, C.c_ulong, C.c_long, C.c_long, C.c_int, C.c_ulong] + [C.c_void_p] * 5
    x.XFree.argtypes = x.XCloseDisplay.argtypes = [C.c_void_p]
    end, dpy = clock.monotonic() + seconds, None
    while clock.monotonic() < end:
        dpy = dpy or x.XOpenDisplay(None)
        if dpy:
            kind, size, count, more, data = C.c_ulong(), C.c_int(), C.c_ulong(), C.c_ulong(), C.POINTER(C.c_ulong)()
            x.XGetWindowProperty(dpy, x.XDefaultRootWindow(dpy), x.XInternAtom(dpy, b"_NET_SUPPORTED", 0), 0, 1024, 0, 4,
                                 C.byref(kind), C.byref(size), C.byref(count), C.byref(more), C.byref(data))
            known = data[:count.value] if data else []
            if data:
                x.XFree(data)
            if x.XInternAtom(dpy, b"_NET_WM_MOVERESIZE", 0) in known:
                break
        clock.sleep(0.1)
    if dpy:
        x.XCloseDisplay(dpy)


# Only inside a desktop: a bare X server, as in the tests, never gets a window manager.
if os.environ.get("XDG_CURRENT_DESKTOP") and os.environ.get("DISPLAY") and (
        FORCED_X11 or not os.environ.get("WAYLAND_DISPLAY")):
    wait_for_window_manager()

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("PangoCairo", "1.0")
import cairo  # noqa: E402
from gi.repository import Adw, Gdk, Gio, GLib, Graphene, Gsk, Gtk, Pango, PangoCairo  # noqa: E402

import report  # noqa: E402

if WINDOWS:
    import winapi

APP_ID = "io.github.canyorg.Alaca"
VERSION = "1.9.1"

REPEATS = {"": "Never", "daily": "Every day", "weekly": "Every week", "monthly": "Every month"}


def countdown(sec):
    sec = max(0, math.ceil(sec))
    h, m, sn = sec // 3600, sec // 60 % 60, sec % 60
    return f"{h}:{m:02d}:{sn:02d}" if h else f"{m:02d}:{sn:02d}"


# ---------------------------------------------------------------- data

@dataclass
class Task:
    title: str
    id: str = ""
    note: str = ""
    date: str = ""        # ISO
    time: str = ""        # HH:MM
    tag: str = ""
    important: bool = False
    urgent: bool = False    # always at the very top
    repeat: str = ""
    done_at: str = ""     # ISO date-time
    created: str = ""
    notified: bool = False
    anchor: int = 0       # day of the month a monthly task belongs to (31 stays 31 after February)
    next_id: str = ""     # next copy of a repeating task
    timer_end: float = 0    # when a running timer ends (epoch)
    timer_left: float = 0   # seconds left on a paused timer
    timer_total: float = 0
    goal: str = ""          # the goal (its series) this task is a step of
    timer_warned: int = 0   # last warning given (10 or 5 minutes)

    def __post_init__(self):
        self.id = self.id or uuid.uuid4().hex
        self.created = self.created or datetime.now().isoformat(timespec="seconds")

    @property
    def day(self):
        return date.fromisoformat(self.date) if self.date else None

    @property
    def has_timer(self):
        return bool(self.timer_end or self.timer_left)

    @property
    def remaining(self):
        return self.timer_end - clock.time() if self.timer_end else self.timer_left

    def start_timer(self, sec):
        self.timer_end, self.timer_left = clock.time() + sec, 0
        self.timer_total, self.timer_warned = sec, 0

    def pause_timer(self):
        self.timer_left, self.timer_end = max(1, self.remaining), 0

    def resume_timer(self):
        self.timer_end, self.timer_left = clock.time() + self.timer_left, 0

    def clear_timer(self):
        self.timer_end = self.timer_left = self.timer_total = self.timer_warned = 0

    def warning(self):
        """The 'x minutes left' warning due now, or 0."""
        if not self.timer_end:
            return 0
        left = self.remaining
        m = 5 if left <= 300 else 10 if left <= 600 else 0
        if not m or left <= 0 or self.timer_total <= m * 60 or 0 < self.timer_warned <= m:
            return 0
        return m

    @property
    def done(self):
        return bool(self.done_at)

    @property
    def done_day(self):
        return datetime.fromisoformat(self.done_at).date() if self.done_at else None


class Store:
    def __init__(self, path=None):
        self.path = path or Path(GLib.get_user_data_dir()) / "alaca" / "tasks.json"
        self.tasks, self.goals = [], []
        self.recovered = False
        old = Path(GLib.get_user_data_dir()) / "ufuk" / "tasks.json"  # the app's first name
        if path is None and not self.path.exists() and old.exists():
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_bytes(old.read_bytes())
        if self.path.exists():
            try:
                known = {f.name for f in fields(Task)}
                raw = json.loads(self.path.read_text("utf-8"))
                self.tasks = [Task(**{k: v for k, v in t.items() if k in known})
                              for t in raw["tasks"]]
                for t in self.tasks:
                    t.day, t.done_day  # a broken date should fail here
                known = {f.name for f in fields(Goal)}
                self.goals = [Goal(**{k: v for k, v in g.items() if k in known}) for g in raw.get("goals", [])]
                for g in self.goals:
                    g.first, g.done_day
            except (ValueError, KeyError, TypeError, AttributeError):
                # Never overwrite an unreadable file, set it aside.
                self.path.rename(self.path.with_suffix(f".broken-{datetime.now():%Y%m%d%H%M%S}.json"))
                self.tasks, self.goals, self.recovered = [], [], True

    def backup(self):
        """Keeps the file as it was at the start of each of the last seven days in use."""
        old = self.path.parent / "backup"
        copy = old / f"tasks-{date.today()}.json"
        if self.path.exists() and not copy.exists():
            old.mkdir(exist_ok=True)
            shutil.copy2(self.path, copy)
            for f in sorted(old.glob("tasks-*.json"))[:-7]:
                f.unlink()

    def save(self):
        try:
            self._write()
        except OSError as e:  # disk full or read-only: keep running, say so
            print("not saved:", e, file=sys.stderr)
            self.failed()

    def failed(self):
        """Replaced by the window, which tells the user."""

    def _write(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.backup()
        tmp = self.path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"version": 2, "tasks": [asdict(t) for t in self.tasks],
                       "goals": [asdict(g) for g in self.goals]}, f,
                      ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.path)

    def get(self, tid):
        return next((t for t in self.tasks if t.id == tid), None)

    def goal(self, gid):
        return next((g for g in self.goals if g.id == gid), None)

    def goal_of(self, t):
        return gl.current(self.goals, t.goal, date.today()) if t.goal else None

    def goals_now(self):
        td = date.today()
        return [g for g in self.goals if g.place(td) == "now"]

    def goals_left_over(self):
        td = date.today()
        return [g for g in self.goals if g.place(td) == "past" and not g.done and not g.repeat
                and not any(o.series == g.series and o.first > g.first for o in self.goals)]

    def set_done(self, t, done):
        if done == t.done:
            return
        g = self.goal_of(t)
        if g:
            g.set_count(g.count + (1 if done else -1))
        if done:
            t.done_at = datetime.now().isoformat(timespec="seconds")
            t.clear_timer()
            if t.repeat:
                today = date.today()
                base = d = t.day or today
                i = 0
                anchor = (t.anchor or base.day) if t.repeat == "monthly" else 0
                while d <= max(today, base):
                    i += 1
                    d = (add_month(base.replace(day=1), i, anchor) if anchor else
                         base + timedelta(days=i * (7 if t.repeat == "weekly" else 1)))
                nxt = Task(t.title, note=t.note, date=d.isoformat(), time=t.time, tag=t.tag,
                           important=t.important, repeat=t.repeat, goal=t.goal, anchor=anchor)
                t.next_id = nxt.id
                self.tasks.append(nxt)
        else:
            t.done_at = ""
            nxt = self.get(t.next_id)
            if nxt and not nxt.done:
                self.tasks.remove(nxt)
            t.next_id = ""
        self.save()

    @staticmethod
    def key(t):
        return (t.date or "9999", not t.urgent, not t.important, t.time or "99:99", t.created)

    def open(self):
        return sorted((t for t in self.tasks if not t.done), key=self.key)

    def today_open(self):
        iso = date.today().isoformat()
        return sorted((t for t in self.tasks if not t.done and
                       (t.date <= iso if t.date else t.urgent)),
                      key=lambda t: (not t.urgent, t.date == iso, *self.key(t)))

    def today_done(self):
        td = date.today()
        return sorted((t for t in self.tasks if t.done and t.done_day == td),
                      key=lambda t: t.done_at, reverse=True)


# ---------------------------------------------------------------- scenery

def _rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def _mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


SUNRISE, SUNSET = 7, 19  # the sun is up in between; the moon has the other half

#  hour   sky top    sky middle horizon    sun        far hills  near hills silhouette
NIGHT = ("#10183F", "#26336F", "#5A6BAF", "#FFC27A", "#35427F", "#222C5E", "#0E1433")
PHASES = [
    (5.5, *NIGHT),
    (6.6, "#34367A", "#8A5C92", "#F2A07E", "#FFC27A", "#75578C", "#45396F", "#211D49"),
    (7.6, "#3B5C99", "#C98A93", "#FFC58A", "#FFD79A", "#A9809A", "#6C5F88", "#2E3358"),
    (9.5, "#2B74AB", "#6FAFD0", "#F7DDB5", "#FFF3CF", "#8FB3C4", "#5E8DA6", "#274B66"),
    (13.0, "#1F6CB0", "#5DA9DA", "#D8EAF0", "#FFF6D8", "#86B4CC", "#558CAA", "#234C69"),
    (16.0, "#2C6A9F", "#8FAEBE", "#FFCF8C", "#FFE3A0", "#A3A3B0", "#6F7F99", "#2B4260"),
    (18.3, "#43407F", "#C2607F", "#FFB066", "#FFD08A", "#9A5B84", "#5E4478", "#2C2450"),
    (19.2, "#2B2C68", "#7C4C86", "#E58A72", "#FFC27A", "#6A4A83", "#40356C", "#1D1A44"),
    (20.5, *NIGHT),
]
PHASES = [(p[0], *map(_rgb, p[1:])) for p in PHASES]


def phase(hour):
    for a, b in zip(PHASES, PHASES[1:]):
        if a[0] <= hour <= b[0]:
            t = (hour - a[0]) / (b[0] - a[0])
            return [_mix(x, y, t) for x, y in zip(a[1:], b[1:])]
    return list(PHASES[0][1:])


def darkness(hour):
    return max(1 - smooth(5.5, 7.2, hour), smooth(18.9, 20.5, hour))


def path(part, w, h, left):
    """Where the sun or moon stands: 0 rises in the east (left), 0.5 is highest, 1 sets in the west (right)."""
    x0, x1 = min(left, w - 92), w - 40
    rise, fall = (Sky.ridge(x, *Sky.far(h)) + 23 for x in (x0, x1))  # just behind the far hills
    y0 = rise + (fall - rise) * part
    return x0 + (x1 - x0) * part, y0 - (y0 - h * 0.36) * math.sin(math.pi * part)


def now():
    return datetime.now()


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


class Sky(Gtk.Widget):
    """The sky at this time of day: sunrise at 7 on the left, sunset at 19 on the right."""

    HEIGHT = 246

    def __init__(self, title=(), at=None):
        super().__init__(hexpand=True)
        self.at = at  # a fixed hour, for pictures
        self.set_size_request(-1, self.HEIGHT)
        self.title = title  # labels on the sky; the sun keeps clear of them
        self.minute = None
        self.ground = _rgb("#F1F5F9")
        rnd = random.Random(11)
        self.stars = [(rnd.random(), rnd.random() ** 1.3 * 0.62, rnd.uniform(0.6, 1.5),
                       rnd.uniform(0.45, 1)) for _ in range(80)]

    def follow_clock(self):
        t = now()
        if self.minute != (t.hour, t.minute):
            self.minute = (t.hour, t.minute)
            self.queue_draw()

    def set_ground(self, color):
        self.ground = _rgb(color)
        self.queue_draw()

    def do_snapshot(self, snap):
        w, h = self.get_width(), self.get_height()
        if w > 0 and h > 0:
            cr = snap.append_cairo(Graphene.Rect().init(0, 0, w, h))
            self.draw(cr, w, h)

    @staticmethod
    def far(h):
        return h * 0.76, 17, 0.0125, 0.6

    @staticmethod
    def ridge(x, base, amp, freq, ph):
        # In pixels, so a wide window shows more hills instead of stretched ones.
        return base - amp * (0.62 * math.sin(x * freq + ph) + 0.38 * math.sin(x * freq * 2.3 + ph * 1.7))

    def fill_ridge(self, cr, w, h, args, color):
        cr.move_to(0, h + 1)
        for x in range(0, w + 5, 4):
            cr.line_to(x, self.ridge(x, *args))
        cr.line_to(w + 4, h + 1)
        cr.close_path()
        cr.set_source_rgb(*color)
        cr.fill()

    def draw(self, cr, w, h):
        t = now()
        hour = t.hour + t.minute / 60 if self.at is None else self.at
        top, mid, low, sun, far, near, ink = phase(hour)
        night = darkness(hour)
        text = max((w - 680) / 2, 0) + 22 + max((lb.get_layout().get_pixel_size()[0] for lb in self.title), default=260)

        g = cairo.LinearGradient(0, 0, 0, h * 0.86)
        g.add_color_stop_rgb(0, *top)
        g.add_color_stop_rgb(0.28, *_mix(top, mid, 0.22))
        g.add_color_stop_rgb(0.66, *mid)
        g.add_color_stop_rgb(1, *low)
        # Stop short of the edge: on fractional scales the sky would shine through below the hill.
        cr.save()
        cr.rectangle(0, 0, w, h - 2)
        cr.clip()
        cr.set_source(g)
        cr.paint()

        shade = cairo.LinearGradient(0, 0, text + 90, 0)  # a little calm behind the title
        shade.add_color_stop_rgba(0, *top, 0.5)
        shade.add_color_stop_rgba(0.6, *top, 0.38)
        shade.add_color_stop_rgba(1, *top, 0)
        fade = cairo.LinearGradient(0, h * 0.45, 0, h * 0.72)
        fade.add_color_stop_rgba(0, 0, 0, 0, 1)
        fade.add_color_stop_rgba(1, 0, 0, 0, 0)
        cr.set_source(shade)
        cr.mask(fade)

        up = SUNRISE < hour < SUNSET
        x, y = path((hour - SUNRISE) / (SUNSET - SUNRISE) if up else
                    (hour - SUNSET) % 24 / (24 - SUNSET + SUNRISE), w, h, text + 34)
        if night > 0:
            for sx, sy, r, a in self.stars:
                if sx * w < text + 12 and 38 < sy * h < 156:  # keep the sky behind the title clear
                    continue
                if not up and math.hypot(sx * w - x, sy * h - y) < 27:  # no stars through the dark side of the moon
                    continue
                cr.set_source_rgba(1, 1, 1, a * night)
                cr.arc(sx * w, sy * h, r, 0, math.tau)
                cr.fill()

        if up:
            light = min(1, (hour - SUNRISE) * 1.2 + .15, (SUNSET - hour) * 1.2 + .15)
            glow = cairo.RadialGradient(x, y, 12, x, y, 130)
            glow.add_color_stop_rgba(0, *sun, 0.62 * light)
            glow.add_color_stop_rgba(0.4, *sun, 0.20 * light)
            glow.add_color_stop_rgba(1, *sun, 0)
            cr.set_source(glow)
            cr.paint()
            cr.set_source_rgb(*sun)
            cr.arc(x, y, 25, 0, math.tau)
            cr.fill()
        else:
            cr.push_group()
            cr.set_source_rgb(1, 0.96, 0.86)
            cr.arc(x, y, 21, 0, math.tau)
            cr.fill()
            cr.set_operator(cairo.OPERATOR_DEST_OUT)
            cr.arc(x - 10, y - 5, 18.5, 0, math.tau)
            cr.fill()
            cr.pop_group_to_source()
            cr.paint()

        self.fill_ridge(cr, w, h, self.far(h), far)
        self.fill_ridge(cr, w, h, (h * 0.85, 12, 0.0170, 2.6), near)

        # The front hill has the colour of the list, so the scene melts into it.
        front = (h * 0.945, 8, 0.0115, 4.4)
        for tx, s in ((w - 158, 1.0), (w - 143, 0.68), (w - 60, 0.82), (34, 0.9), (52, 1.2), (72, 0.7)):
            self.tree(cr, tx, self.ridge(tx, *front) + 3, s, ink)
        hx = w - 112
        self.house(cr, hx, self.ridge(hx, *front) + 4, ink, night)
        cr.restore()
        self.fill_ridge(cr, w, h, front, self.ground)

    @staticmethod
    def tree(cr, x, y, s, color):
        cr.set_source_rgb(*color)
        for i, (bw, by) in enumerate(((9, 0), (7.4, 9), (5.4, 18))):
            cr.move_to(x - bw * s, y - (3 + by) * s)
            cr.line_to(x + bw * s, y - (3 + by) * s)
            cr.line_to(x, y - (19 + by) * s)
            cr.close_path()
            cr.fill()
        cr.rectangle(x - 1.2 * s, y - 4 * s, 2.4 * s, 5 * s)
        cr.fill()

    @staticmethod
    def house(cr, x, y, color, light):
        cr.set_source_rgb(*color)
        cr.rectangle(x - 15, y - 19, 30, 20)
        cr.rectangle(x + 6, y - 35, 5, 12)
        cr.fill()
        cr.move_to(x - 20, y - 18)
        cr.line_to(x, y - 35)
        cr.line_to(x + 20, y - 18)
        cr.close_path()
        cr.fill()
        if light > 0:
            g = cairo.RadialGradient(x, y - 10, 2, x, y - 10, 42)
            g.add_color_stop_rgba(0, 1, 0.78, 0.42, 0.55 * light)
            g.add_color_stop_rgba(1, 1, 0.78, 0.42, 0)
            cr.set_source(g)
            cr.arc(x, y - 10, 42, 0, math.tau)
            cr.fill()
        cr.set_source_rgb(*_mix(_mix(color, (1, 1, 1), 0.22), (1, 0.82, 0.45), light))
        cr.rectangle(x - 9, y - 14, 6, 7)
        cr.rectangle(x + 3, y - 14, 6, 7)
        cr.fill()


# ---------------------------------------------------------------- style

LIGHT = dict(ground="#F1F5F9", ink="#1B2A41", soft="#54657D", line="#D9E1EA", field="#FFFFFF",
             hover="#E5ECF3", accent="#A64600", fill="#F09A2E", tick="#3A1E00", late="#B8283F", red="#D3162F",
             chip="#FFE7C6", chipink="#6B3300", pop="#FFFFFF", ring="#74859B")
DARK = dict(ground="#1A2040", ink="#EDF0FB", soft="#A9B3D6", line="#2E3763", field="#262E57",
            hover="#232A50", accent="#FFB65C", fill="#FFB65C", tick="#33200A", late="#FF97A3", red="#FF6374",
            chip="#4A3A4C", chipink="#FFD9A6", pop="#262E57", ring="#7480AF")

# Font sizes must be whole pixels: at 13.5px the GPU renderers cut off the top of the letters.
CSS = """
@define-color accent_bg_color $fill;
@define-color accent_fg_color $tick;
@define-color accent_color $accent;
@define-color window_bg_color $ground;
@define-color window_fg_color $ink;
@define-color view_bg_color $ground;
@define-color view_fg_color $ink;
@define-color dialog_bg_color $ground;
@define-color dialog_fg_color $ink;
@define-color popover_bg_color $pop;
@define-color popover_fg_color $ink;
@define-color card_bg_color $field;
@define-color card_fg_color $ink;

window.alaca { background: $ground; color: $ink; }
.alaca headerbar.skybar { background: none; box-shadow: none; border: none; }
.alaca headerbar.skybar button { color: white; }
.alaca headerbar.skybar button:hover { background-color: alpha(white, .16); }
.alaca headerbar.skybar windowcontrols button > image { background-color: alpha(white, .16); color: white; }
.alaca headerbar.skybar windowcontrols button:hover { background: none; }
.alaca headerbar.skybar windowcontrols button:hover > image { background-color: alpha(white, .3); }
.alaca headerbar.skybar button:focus-visible { outline-color: white; }

.pin, .pin:checked { background: none; box-shadow: none; padding: 4px; min-width: 26px; min-height: 26px; }
.pin:hover { background: alpha(white, .16); }
.day { font-family: $display;
       font-weight: 700; font-size: 41px; letter-spacing: -1px; color: white; }
.status { font-size: 16px; font-weight: 600; color: white; }
.clock { font-family: $display; font-weight: 700;
         font-size: 24px; color: white; font-feature-settings: "tnum"; }

.tab { background: none; box-shadow: none; border-radius: 9px; padding: 5px 10px; min-height: 26px;
       color: $soft; font-weight: 600; }
.tab:hover { background: $hover; }
.tab:checked { color: $ink; background: none; }
.narrow .tab { padding: 5px 3px; }
.narrow .tabs { margin: 0 -6px; border-spacing: 0; }
.narrow .tab .n { font-size: 0; }
.tab .bar { min-height: 3px; border-radius: 3px; background: transparent; transition: background 180ms; }
.tab:checked .bar { background: $fill; }
.tab .n { color: $soft; font-weight: 500; font-feature-settings: "tnum"; }

list.tasks { background: none; }
list.tasks > row { padding: 0; margin: 0; border-radius: 12px; background: none; transition: background 140ms; }
list.tasks > row.task:hover { background: $hover; }
.group { font-family: $display;
         font-size: 17px; font-weight: 700; color: $ink; }
.title { font-size: 16px; color: $ink; }
.meta { font-size: 13px; color: $soft; padding: 1px 0; }
.meta.late { color: $late; font-weight: 600; }
.meta.tag { color: $accent; font-weight: 600; }
.finished .title { color: $soft; text-decoration: line-through; }
button.bang { background: none; box-shadow: none; padding: 0; min-width: 34px; min-height: 34px;
    border-radius: 99px; font-size: 21px; font-weight: 800; color: $soft; opacity: 0; transition: opacity 140ms; }
row:hover button.bang, button.bang:focus-visible { opacity: .55; }
button.bang.on, row:hover button.bang.on { color: $red; opacity: 1; }
button.bang:hover { background: alpha($red, .13); color: $red; opacity: 1; }
button.urgent { background: none; box-shadow: none; padding: 0; min-width: 34px; min-height: 34px; border-radius: 99px;
    color: $red; opacity: 0; transition: opacity 140ms; -gtk-icon-size: 18px; }
row:hover button.urgent, button.urgent:focus-visible { opacity: .8; }
button.urgent:hover { background: alpha($red, .13); color: $red; opacity: 1; }
button.urgent.on, row:hover button.urgent.on { background: $red; color: $ground; opacity: 1; border-radius: 9px;
    padding: 2px 10px; min-height: 26px; font-size: 13px; font-weight: 700; }
.composer button.hurry { -gtk-icon-size: 20px; background: none; box-shadow: none; color: $red; border-radius: 11px; min-width: 40px; min-height: 40px; padding: 0; }
.composer button.hurry:hover { background: alpha($red, .13); }
.composer button.hurry:checked { background: $red; color: $field; }
.chip.hot { background: $red; color: $ground; }
.group.hot { color: $red; }
button.countdown { background: $chip; color: $chipink; box-shadow: none; border-radius: 9px; padding: 3px 9px;
    min-height: 24px; font-size: 14px; font-weight: 700; font-feature-settings: "tnum"; }
button.countdown:hover { background: mix($chip, $fill, .35); }
button.countdown.last { background: $red; color: $ground; }
button.countdown.paused { background: $hover; color: $soft; }

checkbutton.sun { padding: 10px; border-radius: 99px; }
checkbutton.sun > check { min-width: 22px; min-height: 22px; border-radius: 99px; padding: 0; margin: 0;
    -gtk-icon-size: 14px; border: 2px solid $ring; background: transparent; box-shadow: none; color: transparent;
    transition: background 220ms, border-color 220ms, box-shadow 320ms; }
checkbutton.sun:hover > check { border-color: $fill; box-shadow: 0 0 0 4px alpha($fill, .22); }
checkbutton.sun.important > check:not(:checked) { border-color: $red; }
checkbutton.sun > check:checked { background: $fill; border-color: $fill; color: $tick; }

.composer { background: $field; border: 1px solid $line; border-radius: 16px; padding: 5px 6px 5px 16px; }
.composer:focus-within { border-color: $fill; box-shadow: 0 0 0 3px alpha($fill, .25); }
.composer text { font-size: 16px; min-height: 40px; color: $ink; }
.composer text > placeholder { color: $soft; }
.composer button.add { background: $fill; color: $tick; border-radius: 11px; min-width: 40px; min-height: 40px; padding: 0; }
.composer button.add:disabled { background: transparent; color: $soft; }
.chip { background: $chip; color: $chipink; border-radius: 9px; padding: 3px 7px 3px 10px; min-height: 24px;
        font-size: 13px; font-weight: 600; box-shadow: none; }
.chip:hover { background: mix($chip, $fill, .35); }
button.ring { background: none; box-shadow: none; padding: 0; min-width: 44px; min-height: 44px; border-radius: 99px;
    color: $ink; font-size: 12px; font-weight: 700; font-feature-settings: "tnum"; }
button.ring:hover { background: alpha($fill, .18); }
.goal.past .title { color: $soft; }
.hint { font-size: 14px; color: $soft; }
button.step { background: none; box-shadow: none; color: $soft; border-radius: 99px; min-width: 34px; min-height: 34px; padding: 0; }
button.step:hover { background: alpha($fill, .22); color: $ink; }
button.carry { background: $chip; color: $chipink; box-shadow: none; border-radius: 9px; padding: 3px 11px; min-height: 26px;
    font-size: 13px; font-weight: 600; }
button.carry:hover { background: mix($chip, $fill, .35); }
.period { background: none; box-shadow: none; border: 1px solid $line; border-radius: 9px; padding: 3px 12px; min-height: 26px;
    font-size: 13px; font-weight: 600; color: $soft; }
.period:hover { background: $hover; }
.period:checked { background: $chip; border-color: $chip; color: $chipink; }
.empty-title { font-family: $display;
               font-size: 22px; font-weight: 700; color: $ink; }
.empty-body { font-size: 15px; color: $soft; }
.note { background: $field; border-radius: 12px; padding: 12px; }
.note text { background: none; }
"""
# libadwaita 1.6+ reads the accent colour from variables.
CSS_VARS = """
:root { --accent-bg-color: $fill; --accent-fg-color: $tick; --accent-color: $accent; }
"""


def css_for(tok):
    tok = dict(tok, display='"Onest ExtraBold", "Onest", sans-serif' if i18n.lang == "ru" else
               '"Bricolage Grotesque", "Bricolage Grotesque 14pt", "Adwaita Sans", "Cantarell", "Segoe UI", sans-serif')
    s = CSS + (CSS_VARS if Gtk.get_minor_version() >= 16 else "")
    return re.sub(r"\$(\w+)", lambda m: tok[m[1]], s)


# ---------------------------------------------------------------- start with the computer

AUTOSTART = CONFIG.parent.parent / "autostart" / f"{APP_ID}.desktop"


def autostart(on=None):
    """Tells whether Alaca starts with the computer; with on=True or False, changes it."""
    if WINDOWS:
        return winapi.autostart(on)
    if on:
        AUTOSTART.parent.mkdir(parents=True, exist_ok=True)
        launcher = shutil.which("alaca") or f'"{sys.executable}" "{Path(__file__).resolve()}"'
        AUTOSTART.write_text(f"[Desktop Entry]\nType=Application\nName=Alaca\nExec={launcher}\nIcon={APP_ID}\n", "utf-8")
    elif on is not None:
        AUTOSTART.unlink(missing_ok=True)
    return AUTOSTART.exists()


# ---------------------------------------------------------------- X11

class X11:
    """A short visit to the X server, for what GTK 4 no longer offers."""

    def __init__(self):
        import ctypes as C
        self.C, self.dpy = C, None
        try:
            x = self.x = C.CDLL("libX11.so.6")
        except OSError:
            return
        x.XOpenDisplay.restype = C.c_void_p
        x.XOpenDisplay.argtypes = [C.c_char_p]
        x.XInternAtom.restype = C.c_ulong
        x.XInternAtom.argtypes = [C.c_void_p, C.c_char_p, C.c_int]
        x.XDefaultRootWindow.restype = C.c_ulong
        x.XDefaultRootWindow.argtypes = [C.c_void_p]
        x.XSendEvent.argtypes = [C.c_void_p, C.c_ulong, C.c_int, C.c_long, C.c_void_p]
        x.XChangeProperty.argtypes = [C.c_void_p, C.c_ulong, C.c_ulong, C.c_ulong, C.c_int, C.c_int, C.c_void_p, C.c_int]
        x.XTranslateCoordinates.argtypes = [C.c_void_p, C.c_ulong, C.c_ulong, C.c_int, C.c_int] + [C.c_void_p] * 3
        x.XCloseDisplay.argtypes = [C.c_void_p]
        x.XSync.argtypes = [C.c_void_p, C.c_int]
        self.dpy = x.XOpenDisplay(None)

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        if self.dpy:
            self.x.XSync(self.dpy, 0)
            self.x.XCloseDisplay(self.dpy)

    def atom(self, name):
        return self.x.XInternAtom(self.dpy, name.encode(), 0)

    def ask(self, xid, what, *data):
        """Sends the window manager a request."""
        C = self.C

        class Msg(C.Structure):
            _fields_ = [("type", C.c_int), ("serial", C.c_ulong), ("send_event", C.c_int),
                        ("display", C.c_void_p), ("window", C.c_ulong), ("message_type", C.c_ulong),
                        ("format", C.c_int), ("data", C.c_long * 5), ("pad", C.c_long * 24)]
        if self.dpy:
            ev = Msg(33, 0, 1, self.dpy, xid, self.atom(what), 32, (C.c_long * 5)(*data))
            self.x.XSendEvent(self.dpy, self.x.XDefaultRootWindow(self.dpy), 0, (1 << 19) | (1 << 20), C.byref(ev))

    def state(self, xid, name, on):
        if self.dpy:
            self.ask(xid, "_NET_WM_STATE", int(on), self.atom(name), 0, 1)

    def lock(self, xid, on):
        """Without the move and resize functions, Super+drag and the keyboard cannot move the window either."""
        if self.dpy:
            hints = (self.C.c_long * 5)(3, 8 | 32, 0) if on else (self.C.c_long * 5)(2, 0, 0)
            kind = self.atom("_MOTIF_WM_HINTS")
            self.x.XChangeProperty(self.dpy, xid, kind, kind, 32, 0, hints, 5)

    def place(self, xid):
        if not self.dpy:
            return []
        C = self.C
        px, py, child = C.c_int(), C.c_int(), C.c_ulong()
        self.x.XTranslateCoordinates(self.dpy, xid, self.x.XDefaultRootWindow(self.dpy), 0, 0,
                                     C.byref(px), C.byref(py), C.byref(child))
        return [px.value, py.value]

    def move(self, xid, x, y):
        self.ask(xid, "_NET_MOVERESIZE_WINDOW", 10 | 1 << 8 | 1 << 9 | 2 << 12, x, y)


# ---------------------------------------------------------------- interface

def label(text, *classes, **kw):
    w = Gtk.Label(label=text, xalign=0, **kw)
    for c in classes:
        w.add_css_class(c)
    return w


class Wrap(Gtk.LayoutManager):
    """Puts the small print side by side and starts a new line when it gets too long."""

    GAP, LINE = 12, 2

    def do_get_request_mode(self, _w):
        return Gtk.SizeRequestMode.HEIGHT_FOR_WIDTH

    def lines(self, widget, width):
        out, x, y, high, c = [], 0, 0, 0, widget.get_first_child()
        while c:
            if c.should_layout():
                least, wish = c.measure(Gtk.Orientation.HORIZONTAL, -1)[:2]
                w = max(least, min(wish, width))
                h = c.measure(Gtk.Orientation.VERTICAL, w)[1]
                if x and x + w > width:
                    x, y, high = 0, y + high + self.LINE, 0
                out.append((c, x, y, w, h))
                x, high = x + w + self.GAP, max(high, h)
            c = c.get_next_sibling()
        return out, y + high

    def do_measure(self, widget, orientation, for_size):
        if orientation == Gtk.Orientation.VERTICAL:
            h = self.lines(widget, for_size if for_size >= 0 else 10 ** 6)[1]
            return h, h, -1, -1
        least, wish, c = 0, 0, widget.get_first_child()
        while c:
            a, b = c.measure(orientation, -1)[:2]
            least, wish = max(least, a), wish + b + (self.GAP if wish else 0)
            c = c.get_next_sibling()
        return least, wish, -1, -1

    def do_allocate(self, widget, width, _height, _baseline):
        rtl = widget.get_direction() == Gtk.TextDirection.RTL
        for c, x, y, w, h in self.lines(widget, width)[0]:
            c.allocate(w, h, -1, Gsk.Transform().translate(
                Graphene.Point().init(width - x - w if rtl else x, y)))


def evening(cr, w, h):
    """The cover of the report: the day is done."""
    sky = Sky(at=17.6)
    sky.set_ground("#FFFFFF")
    sky.draw(cr, w, h)


def finished_at(item, with_day):
    at = datetime.fromisoformat(item.done_at)
    day = f"{when(at.date())} " if with_day else ""
    return _("Finished: {when}", when=f"{day}{at:%H:%M}")


def row_key(controller, val, _code, state, win):
    row = controller.get_widget()
    task = isinstance(row, TaskRow)
    if val == Gdk.KEY_Menu or (val == Gdk.KEY_F10 and state & Gdk.ModifierType.SHIFT_MASK):
        (win.task_menu if task else win.goal_menu)(row, 60, row.get_height() / 2)
        return True
    if val == Gdk.KEY_Delete:
        win.delete(row.task) if task else win.delete_goal(row.goal)
        return True
    return False


class TaskRow(Gtk.ListBoxRow):
    def __init__(self, win, t, show_date=True, show_tag=True):
        super().__init__()
        self.task = t
        self.add_css_class("task")
        if t.done:
            self.add_css_class("finished")
        box = Gtk.Box(margin_start=2, margin_end=8)
        self.check = Gtk.CheckButton(active=t.done, valign=Gtk.Align.START)
        self.check.add_css_class("sun")
        if t.important or t.urgent:
            self.check.add_css_class("important")
        self.check.update_property([Gtk.AccessibleProperty.LABEL], [t.title])
        # Ask the widget for its row: holding `self` in a child's handler would leak the whole row.
        self.check.connect("toggled", lambda c: win.on_toggle(c.get_ancestor(TaskRow), c.get_active()))
        box.append(self.check)

        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, hexpand=True,
                      valign=Gtk.Align.CENTER, margin_top=10, margin_bottom=10, margin_start=4)
        col.append(label(t.title, "title", wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR))
        meta = Gtk.Box(layout_manager=Wrap())
        today = date.today()
        late = t.day and not t.done and t.day < today
        if t.done:
            meta.append(label(finished_at(t, show_date), "meta"))
        parts = []
        if t.date and (show_date or late) and not t.done:
            day = when(t.day, today)
            parts.append(_("Left over: {when}", when=day) if late and (show_date or t.urgent) else day)
        if t.time and not t.done:
            parts.append(t.time)
        if parts:
            meta.append(label(" ".join(parts), "meta", *(["late"] if late else [])))
        if t.repeat:
            meta.append(label(_(REPEATS[t.repeat]), "meta"))
        if t.tag and show_tag:
            meta.append(label(f"#{t.tag}", "meta", "tag", ellipsize=Pango.EllipsizeMode.END))
        g = win.store.goal_of(t)
        if g and g.title != t.title:
            meta.append(label(f"{_('Goal')}: {g.title}", "meta", ellipsize=Pango.EllipsizeMode.END))
        if t.note:
            meta.append(label(t.note.strip().split("\n")[0], "meta",
                              ellipsize=Pango.EllipsizeMode.END))
        if meta.get_first_child():
            col.append(meta)
        box.append(col)
        self.countdown = None
        if t.has_timer:
            self.countdown = Gtk.Button(valign=Gtk.Align.CENTER, margin_end=2)
            self.countdown.add_css_class("countdown")
            self.countdown.connect("clicked", lambda *_: win.toggle_timer(t))
            inner = Gtk.Box(spacing=5)
            if not t.timer_end:
                inner.append(Gtk.Image(icon_name="media-playback-pause-symbolic", pixel_size=12))
                self.countdown.add_css_class("paused")
            self.count_lbl = Gtk.Label()
            inner.append(self.count_lbl)
            self.countdown.set_child(inner)
            self.countdown.set_tooltip_text(_("Pause timer") if t.timer_end else _("Resume timer"))
            box.append(self.countdown)
            self.update_countdown()
        if not t.done:
            hurry = Gtk.Button(valign=Gtk.Align.CENTER, tooltip_text=_("Not urgent") if t.urgent else _("Mark as urgent"))
            hurry.add_css_class("urgent")
            if t.urgent:
                hurry.add_css_class("on")
                inner = Gtk.Box(spacing=6)
                inner.append(Gtk.Image(icon_name="alaca-urgent-symbolic", pixel_size=16))
                inner.append(Gtk.Label(label=_("Urgent")))
                hurry.set_child(inner)
            else:
                hurry.set_icon_name("alaca-urgent-symbolic")
            hurry.connect("clicked", lambda *_a: win.toggle_urgent(t))
            box.append(hurry)
            bang = Gtk.Button(label="!", valign=Gtk.Align.CENTER,
                              tooltip_text=_("Not important") if t.important else _("Mark as important"))
            bang.add_css_class("bang")
            if t.important:
                bang.add_css_class("on")
            bang.connect("clicked", lambda *_: win.toggle_important(t))
            box.append(bang)
        self.set_child(box)

        rc = Gtk.GestureClick(button=Gdk.BUTTON_SECONDARY)
        rc.connect("pressed", lambda c, _n, x, y: win.task_menu(c.get_widget(), x, y))
        self.add_controller(rc)
        lp = Gtk.GestureLongPress(touch_only=True)
        lp.connect("pressed", lambda c, x, y: win.task_menu(c.get_widget(), x, y))
        self.add_controller(lp)

        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", row_key, win)
        self.add_controller(keys)

    def update_countdown(self):
        if self.countdown:
            left = self.task.remaining
            self.count_lbl.set_label(countdown(left))
            if self.task.timer_end and left <= 300:
                self.countdown.add_css_class("last")


class Pin(Gtk.ToggleButton):
    """A pushpin at the top left: red while the window stays on the screen, pale otherwise."""

    def __init__(self, on):
        super().__init__(active=on, valign=Gtk.Align.CENTER, margin_start=8)
        self.add_css_class("pin")
        self.area = Gtk.DrawingArea(content_width=26, content_height=26)
        self.area.set_draw_func(self.draw)
        self.set_child(self.area)
        self.look(on)

    def look(self, on):
        name = _("Unpin") if on else _("Pin to the screen")
        self.set_tooltip_text(f"{name} (Ctrl+P)")
        self.update_property([Gtk.AccessibleProperty.LABEL], [name])
        self.area.queue_draw()

    def draw(self, _a, cr, _w, _h):
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        on = self.get_active()
        if on:
            cr.set_source_rgba(0, 0, 0, 0.28)  # its shadow on the sky
            cr.set_line_width(2)
            cr.move_to(6.5, 22.5)
            cr.line_to(15, 19)
            cr.stroke()
        cr.set_source_rgba(0.86, 0.88, 0.93, 1 if on else 0.6)
        cr.set_line_width(2)
        cr.move_to(6, 22.5)
        cr.line_to(10.4, 15.2)
        cr.stroke()
        ball = cairo.RadialGradient(13, 6.8, 0.8, 14.6, 9.6, 8.6)
        if on:
            ball.add_color_stop_rgb(0, 1, 0.72, 0.68)
            ball.add_color_stop_rgb(0.28, 0.95, 0.22, 0.24)
            ball.add_color_stop_rgb(1, 0.66, 0.04, 0.12)
        else:  # not in use: the same pin, drained of its colour
            ball.add_color_stop_rgba(0, 1, 1, 1, 0.95)
            ball.add_color_stop_rgba(0.3, 1, 1, 1, 0.7)
            ball.add_color_stop_rgba(1, 1, 1, 1, 0.35)
        cr.set_source(ball)
        cr.arc(14.6, 9.6, 7.4, 0, math.tau)
        cr.fill()


class Ring(Gtk.Button):
    """Shows how far a goal is; a click adds one, a click on a full ring takes it back."""

    def __init__(self, win, g):
        super().__init__(valign=Gtk.Align.START, tooltip_text=_("Not reached yet") if g.done else _("One more done"))
        self.add_css_class("ring")
        self.update_property([Gtk.AccessibleProperty.LABEL], [f"{g.title}, {_('{n} of {of}', n=g.count, of=g.target)}"])
        size = 26 if g.target == 1 else 36
        area = Gtk.DrawingArea(content_width=size, content_height=size, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        tok = DARK if Adw.StyleManager.get_default().get_dark() else LIGHT

        def draw(_a, cr, w, h):
            line = 2 if g.target == 1 else 3.6
            rad, x, y = (min(w, h) - line) / 2, w / 2, h / 2
            cr.set_line_width(line)
            if g.done:
                cr.set_source_rgb(*_rgb(tok["fill"]))
                cr.arc(x, y, rad + line / 2, 0, math.tau)
                cr.fill()
                cr.set_source_rgb(*_rgb(tok["tick"]))
                cr.set_line_width(size / 11)
                cr.set_line_cap(cairo.LINE_CAP_ROUND)
                cr.set_line_join(cairo.LINE_JOIN_ROUND)
                k = size / 26
                cr.move_to(x - 5 * k, y + .3 * k)
                cr.line_to(x - 1.6 * k, y + 3.8 * k)
                cr.line_to(x + 5.2 * k, y - 3.8 * k)
                cr.stroke()
                return
            cr.set_source_rgb(*_rgb(tok["ring"] if g.target == 1 else tok["line"]))
            cr.arc(x, y, rad, 0, math.tau)
            cr.stroke()
            if g.count:
                cr.set_source_rgb(*_rgb(tok["fill"]))
                cr.set_line_cap(cairo.LINE_CAP_ROUND)
                cr.arc(x, y, rad, -math.pi / 2, -math.pi / 2 + math.tau * g.count / g.target)
                cr.stroke()
        area.set_draw_func(draw)
        over = Gtk.Overlay(child=area)
        if g.target > 1 and not g.done:
            over.add_overlay(Gtk.Label(label=str(g.count), halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER))
        self.set_child(over)
        self.connect("clicked", lambda *_a: win.count_goal(g, -1 if g.done else 1))


class GoalRow(Gtk.ListBoxRow):
    def __init__(self, win, g, show_period=False):
        super().__init__()
        self.goal = g
        place = g.place(date.today())
        for c in ("task", "goal", place):
            self.add_css_class(c)
        if g.done:
            self.add_css_class("finished")
        box = Gtk.Box(margin_start=1, margin_end=8)
        box.append(Ring(win, g))
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, hexpand=True, valign=Gtk.Align.CENTER,
                      margin_top=10, margin_bottom=10, margin_start=5)
        col.append(label(g.title, "title", wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR))
        meta = Gtk.Box(layout_manager=Wrap())
        if show_period or place == "past":
            meta.append(label(i18n.span(g.period, g.first, g.last), "meta"))
        if g.done_at and show_period:
            meta.append(label(finished_at(g, False), "meta"))
        if g.target > 1:
            meta.append(label(_("{n} of {of}", n=g.count, of=g.target), "meta"))
        if g.repeat:
            meta.append(label(_({"week": "Every week", "month": "Every month"}.get(g.period, "Every year")), "meta"))
            run = gl.streak(win.store.goals, g)
            if run > 1:
                meta.append(label(i18n.in_a_row(run, g.period), "meta", "tag"))
        if any(t.goal == g.series and not t.done for t in win.store.today_open()) and not g.done and place == "now":
            meta.append(label(_("Step planned for today"), "meta", "tag"))
        if g.note:
            meta.append(label(g.note.strip().split("\n")[0], "meta", ellipsize=Pango.EllipsizeMode.END))
        if meta.get_first_child():
            col.append(meta)
        box.append(col)
        if place == "past" and not g.done:
            b = Gtk.Button(label=_("Carry over"), valign=Gtk.Align.CENTER)
            b.add_css_class("carry")
            b.connect("clicked", lambda *_a: win.move_goal(g, 0))
            box.append(b)
        elif place == "now" and not g.done:
            b = Gtk.Button(icon_name="list-add-symbolic", valign=Gtk.Align.CENTER, tooltip_text=_("Plan a step for today"))
            b.add_css_class("step")
            b.connect("clicked", lambda *_a: win.plan_step(g))
            box.append(b)
        self.set_child(box)

        rc = Gtk.GestureClick(button=Gdk.BUTTON_SECONDARY)
        rc.connect("pressed", lambda c, _n, x, y: win.goal_menu(c.get_widget(), x, y))
        self.add_controller(rc)
        lp = Gtk.GestureLongPress(touch_only=True)
        lp.connect("pressed", lambda c, x, y: win.goal_menu(c.get_widget(), x, y))
        self.add_controller(lp)
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", row_key, win)
        self.add_controller(keys)


class GoalDialog(Adw.Dialog):
    def __init__(self, win, g):
        super().__init__(title=_("Edit goal"), content_width=440)
        self.win, self.g = win, g
        page = Adw.PreferencesPage()
        a = Adw.PreferencesGroup()
        self.title_row = Adw.EntryRow(title=_("Goal"), text=g.title)
        self.title_row.connect("entry-activated", self.save)
        a.add(self.title_row)
        page.add(a)
        b = Adw.PreferencesGroup()
        self.period_row = Adw.ComboRow(title=_("Period"), model=Gtk.StringList.new([_("Week"), _("Month"), _("Year")]))
        self.period_row.set_selected(gl.PERIODS.index(g.period))
        self.target_row = Adw.SpinRow.new_with_range(1, 999, 1)
        self.target_row.set_title(_("How many times"))
        self.target_row.set_value(g.target)
        self.count_row = Adw.SpinRow.new_with_range(0, 9999, 1)
        self.count_row.set_title(_("Done so far"))
        self.count_row.set_value(g.count)
        self.repeat_row = Adw.SwitchRow(title=_("Comes back every time"), active=g.repeat)
        for row in (self.period_row, self.target_row, self.count_row, self.repeat_row):
            b.add(row)
        page.add(b)
        c = Adw.PreferencesGroup(title=_("Note"))
        self.note = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, height_request=84, accepts_tab=False)
        self.note.add_css_class("note")
        self.note.get_buffer().set_text(g.note)
        c.add(self.note)
        page.add(c)
        d = Adw.PreferencesGroup()
        rm = Gtk.Button(label=_("Delete"), halign=Gtk.Align.CENTER)
        rm.add_css_class("destructive-action")
        rm.add_css_class("pill")
        rm.connect("clicked", lambda *_a: (self.close(), win.delete_goal(g)))
        d.add(rm)
        page.add(d)
        bar = Adw.HeaderBar(show_end_title_buttons=False, show_start_title_buttons=False)
        cancel = Gtk.Button(label=_("Cancel"))
        cancel.connect("clicked", lambda *_a: self.close())
        save = Gtk.Button(label=_("Save"))
        save.add_css_class("suggested-action")
        save.connect("clicked", self.save)
        bar.pack_start(cancel)
        bar.pack_end(save)
        view = Adw.ToolbarView(content=page)
        view.add_top_bar(bar)
        self.set_child(view)

    def save(self, *_args):
        title = self.title_row.get_text().strip()
        if not title:
            self.title_row.add_css_class("error")
            self.title_row.grab_focus()
            return
        g, buf = self.g, self.note.get_buffer()
        period = gl.PERIODS[self.period_row.get_selected()]
        if period != g.period:
            nxt = g.place(date.today()) == "next"
            g.period = period
            g.start = gl.start_of(period, date.today(), int(nxt)).isoformat()
        g.title, g.target, g.repeat = title, int(self.target_row.get_value()), self.repeat_row.get_active()
        g.note = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False).strip()
        g.set_count(int(self.count_row.get_value()))
        self.win.store.save()
        self.close()
        self.win.refresh()


class EditDialog(Adw.Dialog):
    def __init__(self, win, t):
        super().__init__(title=_("Edit task"), content_width=440)
        self.win, self.t = win, t
        self.day = t.day

        page = Adw.PreferencesPage()
        g1 = Adw.PreferencesGroup()
        self.title_row = Adw.EntryRow(title=_("Task"), text=t.title)
        self.tag_row = Adw.EntryRow(title=_("Tag"), text=t.tag)
        g1.add(self.title_row)
        g1.add(self.tag_row)
        page.add(g1)

        g2 = Adw.PreferencesGroup()
        self.date_row = Adw.ActionRow(title=_("Date"))
        self.clear = Gtk.Button(icon_name="edit-clear-symbolic", valign=Gtk.Align.CENTER,
                                tooltip_text=_("Remove date"))
        self.clear.add_css_class("flat")
        self.clear.connect("clicked", lambda *_: self.set_day(None))
        cal = Gtk.Calendar()
        if t.date:
            cal.select_day(GLib.DateTime.new_local(self.day.year, self.day.month, self.day.day, 0, 0, 0))
        pop = Gtk.Popover(child=cal)

        def picked(c):
            d = c.get_date()
            self.set_day(date(d.get_year(), d.get_month(), d.get_day_of_month()))
            pop.popdown()

        cal.connect("day-selected", picked)
        self.pick = Gtk.MenuButton(popover=pop, valign=Gtk.Align.CENTER)
        self.date_row.add_suffix(self.clear)
        self.date_row.add_suffix(self.pick)
        self.time_row = Adw.EntryRow(title=_("Time (e.g. 15:30)"), text=t.time)
        self.time_row.connect("changed", lambda *_: self.time_row.remove_css_class("error"))
        self.rep_row = Adw.ComboRow(title=_("Repeat"), model=Gtk.StringList.new([_(x) for x in REPEATS.values()]))
        self.rep_row.set_selected(list(REPEATS).index(t.repeat) if t.repeat in REPEATS else 0)
        self.imp_row = Adw.SwitchRow(title=_("Important"), active=t.important)
        self.urg_row = Adw.SwitchRow(title=_("Urgent"), active=t.urgent)
        for r in (self.date_row, self.time_row, self.rep_row, self.urg_row, self.imp_row):
            g2.add(r)
        page.add(g2)

        g3 = Adw.PreferencesGroup(title=_("Note"))
        self.note = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, height_request=84, accepts_tab=False)
        self.note.add_css_class("note")
        self.note.get_buffer().set_text(t.note)
        g3.add(self.note)
        page.add(g3)

        g4 = Adw.PreferencesGroup()
        rm = Gtk.Button(label=_("Delete"), halign=Gtk.Align.CENTER)
        rm.add_css_class("destructive-action")
        rm.add_css_class("pill")
        rm.connect("clicked", self.remove)
        g4.add(rm)
        page.add(g4)

        bar = Adw.HeaderBar(show_end_title_buttons=False, show_start_title_buttons=False)
        cancel = Gtk.Button(label=_("Cancel"))
        cancel.connect("clicked", lambda *_: self.close())
        save = Gtk.Button(label=_("Save"))
        save.add_css_class("suggested-action")
        save.connect("clicked", self.save)
        bar.pack_start(cancel)
        bar.pack_end(save)
        for r in (self.title_row, self.tag_row, self.time_row):
            r.connect("entry-activated", self.save)
        view = Adw.ToolbarView(content=page)
        view.add_top_bar(bar)
        self.set_child(view)
        self.set_day(self.day)

    def set_day(self, d):
        self.day = d
        self.pick.set_label(when(d) if d else _("Choose"))
        self.clear.set_visible(d is not None)

    def remove(self, *_args):
        self.close()
        self.win.delete(self.t)

    def save(self, *_args):
        title = self.title_row.get_text().strip()
        if not title:
            self.title_row.add_css_class("error")
            self.title_row.grab_focus()
            return
        raw = self.time_row.get_text().strip()
        m = re.fullmatch(r"(\d{1,2})(?:[:.](\d{2}))?", raw)
        if raw and not (m and int(m[1]) < 24 and int(m[2] or 0) < 60):
            self.time_row.add_css_class("error")
            self.time_row.grab_focus()
            return
        time = f"{int(m[1]):02d}:{int(m[2] or 0):02d}" if raw else ""
        rep = list(REPEATS)[self.rep_row.get_selected()]
        day = self.day or (date.today() if time or rep else None)
        iso = day.isoformat() if day else ""
        t = self.t
        if (iso, time) != (t.date, t.time):
            t.notified, t.anchor = False, 0
        buf = self.note.get_buffer()
        t.title, t.date, t.time, t.repeat = title, iso, time, rep
        t.tag = re.sub(r"\s+", "-", self.tag_row.get_text().strip().lstrip("#"))
        t.important, t.urgent = self.imp_row.get_active(), self.urg_row.get_active()
        t.note = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False).strip()
        self.win.store.save()
        self.close()
        self.win.refresh()


class Window(Adw.ApplicationWindow):
    VIEWS = [("today", "Today"), ("tomorrow", "Tomorrow"), ("soon", "Upcoming"), ("goals", "Goals"), ("all", "All"), ("done", "Done")]

    PAGE = 150  # rows shown at once; whole days, so a few more

    def __init__(self, app):
        size = self.app_settings = load_settings()
        super().__init__(application=app, title="Alaca", default_width=max(400, size["width"]),
                         default_height=max(480, size["height"]))
        self.limit = self.PAGE
        self.set_size_request(400, 480)
        self.add_css_class("alaca")
        self.store = app.store
        self.store.failed = lambda: self.toasts.add_toast(Adw.Toast(title=_("Could not save, is the disk full?"), timeout=0))
        self.view = "today"
        self.ignore = set()
        self.pending = 0
        self.dead = False
        self.grips = {}  # gestures that drag the window -> their normal phase
        self.hidden_at = 0
        self.last_day = date.today()

        # Scenery and title
        bar = Adw.HeaderBar(show_title=False, valign=Gtk.Align.START)
        bar.add_css_class("skybar")
        menu = Gio.Menu()
        pin = Gio.Menu()
        pin.append(_("Always on top"), "win.above")
        if not WINDOWS:  # Windows has no public way to do this
            pin.append(_("Pin to all workspaces"), "win.sticky")
        pin.append(_("Start with the computer"), "win.autostart")
        menu.append_section(None, pin)
        rest = Gio.Menu()
        menu.append_section(None, rest)
        menu, root = rest, menu
        langs = Gio.Menu()
        for code, name in (("", _("System language")), *i18n.NAMES.items()):
            i = Gio.MenuItem.new(name, None)
            i.set_action_and_target_value("win.lang", GLib.Variant("s", code))
            langs.append_item(i)
        menu.append_submenu(_("Language"), langs)
        rep = Gio.Menu()
        for code, name in (("", _("Everything so far")), *((p, _(f"This {p}")) for p in gl.PERIODS)):
            i = Gio.MenuItem.new(name, None)
            i.set_action_and_target_value("win.report", GLib.Variant("s", code))
            rep.append_item(i)
        menu.append_submenu(_("Get a report"), rep)
        menu.append(_("Clear finished tasks"), "win.clear-done")
        menu.append(_("Keyboard shortcuts"), "win.shortcuts")
        menu.append(_("About Alaca"), "win.about")
        bar.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=root,
                                    primary=True, tooltip_text=_("Menu")))
        self.search_btn = Gtk.ToggleButton(icon_name="system-search-symbolic", tooltip_text=_("Search") + " (Ctrl+F)")
        bar.pack_end(self.search_btn)
        self.day_lbl = label("", "day")
        self.status_lbl = label("", "status")
        head = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin_start=22, margin_end=22,
                       margin_top=44, valign=Gtk.Align.START)
        self.clock_lbl = label("", "clock")
        head.append(self.day_lbl)
        head.append(self.clock_lbl)
        head.append(self.status_lbl)
        self.sky = Sky((self.day_lbl, self.clock_lbl, self.status_lbl))
        top = Gtk.Overlay(child=self.sky)
        self.handle = Gtk.WindowHandle(child=top)  # the whole sky moves the window, not just its top
        self.pin = Pin(self.app_settings["locked"])
        self.pin.connect("clicked", lambda *_args: self.set_pinned(self.pin.get_active()))
        bar.pack_start(self.pin)
        hc = Adw.Clamp(child=head, maximum_size=680, tightening_threshold=680, valign=Gtk.Align.START,
                       can_target=False)
        top.add_overlay(hc)
        top.add_overlay(bar)

        # Views
        tabs = Gtk.Box(spacing=2, margin_start=12, margin_end=12, margin_top=2, margin_bottom=2)
        tabs.add_css_class("tabs")
        self.tabs = {}
        first = None
        for key, name in self.VIEWS:
            b = Gtk.ToggleButton(group=first)
            first = first or b
            col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            line = Gtk.Box(spacing=6)
            n = label("", "n")
            line.append(label(_(name)))
            line.append(n)
            col.append(line)
            u = Gtk.Box()
            u.add_css_class("bar")
            col.append(u)
            b.set_child(col)
            b.add_css_class("tab")
            b.connect("toggled", lambda b, k=key: b.get_active() and self.show_view(k))
            tabs.append(b)
            self.tabs[key] = (b, n)

        self.search = Gtk.SearchEntry(placeholder_text=_("Search tasks, notes and tags"),
                                      margin_start=20, margin_end=20, margin_bottom=6, margin_top=4)
        self.search.connect("search-changed", lambda *_: self.refresh())
        self.search.connect("stop-search", lambda *_: self.search_btn.set_active(False))
        rev = Gtk.Revealer(child=self.search)
        self.search_btn.connect("toggled", self.on_search_toggle, rev)

        # List
        self.list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, margin_start=12, margin_end=12,
                                margin_bottom=16)
        self.list.add_css_class("tasks")
        self.list.connect("row-activated",
                          lambda _l, r: EditDialog(self, r.task).present(self) if isinstance(r, TaskRow) else
                          GoalDialog(self, r.goal).present(self))
        self.empty_t = label("", "empty-title", justify=Gtk.Justification.CENTER)
        self.empty_b = label("", "empty-body", wrap=True, justify=Gtk.Justification.CENTER, max_width_chars=36)
        for l in (self.empty_t, self.empty_b):
            l.set_xalign(0.5)
        empty = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, valign=Gtk.Align.CENTER,
                        margin_start=24, margin_end=24)
        empty.append(self.empty_t)
        empty.append(self.empty_b)
        self.stack = Gtk.Stack(vexpand=True, transition_type=Gtk.StackTransitionType.CROSSFADE,
                               transition_duration=160)
        self.scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER,
                                         child=self.clamp(self.list))
        self.stack.add_named(self.scroll, "list")
        self.stack.add_named(empty, "empty")

        # New task
        self.entry = Gtk.Text(hexpand=True, placeholder_text=_("Tomorrow 15:30 dentist #health"))
        self.entry.update_property([Gtk.AccessibleProperty.LABEL], [_("New task")])
        self.entry.connect("changed", self.on_typing)
        self.entry.connect("activate", self.add)
        self.add_btn = Gtk.Button(icon_name="list-add-symbolic", tooltip_text=_("Add"), sensitive=False,
                                  valign=Gtk.Align.CENTER)
        self.add_btn.add_css_class("add")
        self.add_btn.connect("clicked", self.add)
        comp = Gtk.Box(spacing=8)
        comp.add_css_class("composer")
        comp.append(self.entry)
        self.hurry = Gtk.ToggleButton(icon_name="alaca-urgent-symbolic", valign=Gtk.Align.CENTER,
                                      tooltip_text=_("Mark as urgent") + " (Ctrl+U)")
        self.hurry.add_css_class("hurry")
        self.hurry.connect("toggled", self.on_typing)
        self.hurry.connect("clicked", lambda *_a: self.entry.grab_focus_without_selecting())
        comp.append(self.hurry)
        comp.append(self.add_btn)
        self.chips = Gtk.Box(spacing=6, margin_bottom=8)
        strip = Gtk.ScrolledWindow(child=self.chips, hscrollbar_policy=Gtk.PolicyType.EXTERNAL,
                                   vscrollbar_policy=Gtk.PolicyType.NEVER, hexpand=True)
        self.chip_rev = Gtk.Revealer(child=strip, transition_type=Gtk.RevealerTransitionType.SLIDE_UP)
        # Which period a new goal is for; only shown among the goals
        self.goal_period, self.goal_next, self.step_of = "week", False, ""
        self.period_btns, first = {}, None
        periods = Gtk.Box(spacing=6, margin_bottom=8)
        for key, name in (("week", "Week"), ("month", "Month"), ("year", "Year")):
            b = Gtk.ToggleButton(label=_(name), group=first)
            first = first or b
            b.add_css_class("period")
            b.set_active(key == "week")
            b.connect("toggled", lambda b, k=key: b.get_active() and self.pick_period(period=k))
            periods.append(b)
            self.period_btns[key] = b
        self.next_btn = Gtk.ToggleButton(label=_("Next"), tooltip_text=_("Plan it for the next week, month or year"),
                                         margin_start=8)
        self.next_btn.add_css_class("period")
        self.next_btn.connect("toggled", lambda b: self.pick_period(nxt=b.get_active()))
        periods.append(self.next_btn)
        self.period_rev = Gtk.Revealer(child=periods, transition_type=Gtk.RevealerTransitionType.SLIDE_UP)
        bottom = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin_start=16, margin_end=16,
                         margin_top=6, margin_bottom=16)
        bottom.append(self.period_rev)
        bottom.append(self.chip_rev)
        bottom.append(comp)

        main = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.toasts = Adw.ToastOverlay(child=self.stack, vexpand=True)
        strip = Gtk.ScrolledWindow(child=tabs, hscrollbar_policy=Gtk.PolicyType.EXTERNAL,
                                   vscrollbar_policy=Gtk.PolicyType.NEVER)  # never wider than the window
        for w in (self.handle, self.clamp(strip), self.clamp(rev), self.toasts, self.clamp(bottom)):
            main.append(w)
        self.set_content(main)
        slim = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 540px"))
        slim.connect("apply", lambda *_a: (self.add_css_class("narrow"), self.refresh()))
        slim.connect("unapply", lambda *_a: (self.remove_css_class("narrow"), self.refresh()))
        self.add_breakpoint(slim)

        for name, fn in (("clear-done", self.clear_done), ("about", self.about),
                         ("shortcuts", self.shortcuts), ("undo", self.undo),
                         ("pin", lambda *_a: self.set_pinned(not self.settings["locked"])),
                         ("hurry", lambda *_a: self.hurry.set_active(not self.hurry.get_active())),
                         ("new", lambda *_: self.entry.grab_focus()),
                         ("find", lambda *_: self.search_btn.set_active(not self.search_btn.get_active()))):
            a = Gio.SimpleAction.new(name, None)
            a.connect("activate", fn)
            self.add_action(a)
        for i, (key, _n) in enumerate(self.VIEWS):
            a = Gio.SimpleAction.new(f"view{i + 1}", None)
            a.connect("activate", lambda *_a, k=key: self.tabs[k][0].set_active(True))
            self.add_action(a)

        for name, fn in (("t-important", self.toggle_important), ("t-urgent", self.toggle_urgent), ("t-postpone", self.postpone),
                         ("t-pause", self.toggle_timer), ("t-more", self.more_time),
                         ("t-clear", self.clear_timer), ("t-custom", self.custom_timer),
                         ("t-edit", lambda t: EditDialog(self, t).present(self)), ("t-delete", self.delete)):
            a = Gio.SimpleAction.new(name, GLib.VariantType("s"))
            a.connect("activate", lambda _a, v, f=fn: self.with_task(v.get_string(), f))
            self.add_action(a)
        a = Gio.SimpleAction.new("t-timer", GLib.VariantType("(si)"))
        a.connect("activate", lambda _a, v: self.with_task(v[0], lambda t: self.set_timer(t, v[1] * 60)))
        self.add_action(a)
        self.settings = self.app_settings
        for name, fn in (("g-step", self.plan_step), ("g-less", lambda g: self.count_goal(g, -1)),
                         ("g-more", lambda g: self.count_goal(g, 1)), ("g-now", lambda g: self.move_goal(g, 0)),
                         ("g-next", lambda g: self.move_goal(g, 1)), ("g-delete", self.delete_goal),
                         ("g-edit", lambda g: GoalDialog(self, g).present(self))):
            a = Gio.SimpleAction.new(name, GLib.VariantType("s"))
            a.connect("activate", lambda _a, v, f=fn: (g := self.store.goal(v.get_string())) and f(g))
            self.add_action(a)
        for key in ("above", "sticky"):
            a = Gio.SimpleAction.new_stateful(key, None, GLib.Variant("b", self.settings[key]))
            a.connect("activate", self.on_pin)
            self.add_action(a)
        a = Gio.SimpleAction.new("report", GLib.VariantType("s"))
        a.connect("activate", lambda _a, v: self.ask_report(v.get_string()))
        self.add_action(a)
        a = Gio.SimpleAction.new_stateful("lang", GLib.VariantType("s"), GLib.Variant("s", self.settings["lang"]))
        a.connect("activate", self.on_language)
        self.add_action(a)
        a = Gio.SimpleAction.new_stateful("autostart", None, GLib.Variant("b", autostart()))
        a.connect("activate", self.on_autostart)
        self.add_action(a)
        # Repeated: right after logging in, the first requests can get lost.
        self.connect("map", lambda *_args: [GLib.timeout_add(ms, self.apply_pin) for ms in (40, 250, 1500, 5000)])
        self.connect("map", lambda *_args: GLib.timeout_add(1200, self.find_spot))
        self.hold(self.settings["locked"])
        self.connect("close-request", self.on_close)
        self.menu_pop = None
        self.alarms = {}       # task id -> open dialog
        self.bell = None
        self.bell_until = 0

        self.undos = []
        self.tabs["today"][0].set_active(True)
        self.entry.grab_focus()
        if self.store.recovered:
            self.toasts.add_toast(Adw.Toast(title=_("The save file could not be read, a copy was kept"), timeout=0))
        GLib.timeout_add(1000, self.tick)

    @staticmethod
    def clamp(w):
        return Adw.Clamp(child=w, maximum_size=680, tightening_threshold=680)

    # --- list

    def show_view(self, key):
        self.view, self.limit = key, self.PAGE
        if key != "today":
            self.step_of = ""
        goals = key == "goals"
        self.period_rev.set_reveal_child(goals)
        self.hurry.set_visible(not goals)
        self.entry.set_placeholder_text(_("Go running 3x every week") if goals else _("Tomorrow 15:30 dentist #health"))
        self.entry.update_property([Gtk.AccessibleProperty.LABEL], [_("New goal") if goals else _("New task")])
        self.refresh()
        self.scroll.get_vadjustment().set_value(0)
        self.on_typing()

    def refresh(self):
        s, today = self.store, date.today()
        if gl.roll(s.goals, today):
            s.save()
        op, done = s.today_open(), s.today_done()
        self.clock_lbl.set_label(f"{now():%H:%M}")
        self.day_lbl.set_label(i18n.day_month(today))
        g = i18n.weekday(today)
        if op:
            st = i18n.tasks_left(g, len(op), sum(t.urgent for t in op))
        elif done:
            st = _("{day}, all done for today", day=g)
        else:
            st = _("{day}, nothing planned", day=g)
        if self.has_css_class("narrow"):  # the weekday goes, so the line stays clear of the sun
            st = st.removeprefix(f"{g}, ")
            st = st[0].upper() + st[1:]
        self.status_lbl.set_label(st)
        self.sky.queue_draw()

        opened = s.open()
        soon = [t for t in opened if t.day and t.day > today]
        tmr = [t for t in soon if t.day == today + timedelta(days=1)]
        for k, n in (("today", len(op)), ("tomorrow", len(tmr)), ("soon", len(soon)), ("all", len(opened)),
                     ("goals", sum(not g.done for g in s.goals_now()))):
            self.tabs[k][1].set_label("99+" if n > 99 else str(n) if n else "")

        groups = []  # (heading, tasks, show date, show tag)
        q = fold(self.search.get_text().strip()) if self.search_btn.get_active() else ""
        if q:
            hit = [t for t in opened + sorted((t for t in s.tasks if t.done), key=lambda t: t.done_at,
                                              reverse=True)
                   if q in fold(f"{t.title} {t.note} #{t.tag}")]
            groups = [("", hit, True, True),
                      (_("Goals"), [g for g in s.goals if q in fold(f"{g.title} {g.note}")], True, True)]
        elif self.view == "today":
            iso = today.isoformat()
            hot = [t for t in op if t.urgent]
            old, new = ([t for t in op if not t.urgent and (t.date < iso) == late] for late in (True, False))
            groups = [(_("Urgent"), hot, False, True), (_("Left over"), old, False, True),
                      (_("Today") if hot or old else "", new, False, True),
                      (_("Finished today"), done, False, True)]
        elif self.view == "tomorrow":
            groups = [("", tmr, False, True)]
        elif self.view == "soon":
            for d in sorted({t.date for t in soon}):
                dd = date.fromisoformat(d)
                groups.append((when_long(dd, today), [t for t in soon if t.date == d], False, True))
        elif self.view == "all":
            hot, calm = [t for t in opened if t.urgent], [t for t in opened if not t.urgent]
            tags = sorted({t.tag for t in calm if t.tag}, key=fold)
            rest = [t for t in calm if not t.tag]
            groups = [(_("Urgent"), hot, True, True)]
            groups += [(f"#{tag}", [t for t in calm if t.tag == tag], True, False) for tag in tags]
            groups.append((_("No tag") if tags or hot else "", rest, True, True))
        elif self.view == "done":
            al = sorted([t for t in s.tasks if t.done] + [g for g in s.goals if g.done and g.done_at], key=lambda t: t.done_at, reverse=True)
            for d in dict.fromkeys(t.done_day for t in al):
                groups.append((past_day(d, today), [t for t in al if t.done_day == d], False, True))

        self.close_menu()
        self.list.remove_all()
        if self.view == "goals" and not q:
            self.show_goals(today)
            self.stack.set_visible_child_name("list")
            return
        shown, limit = 0, self.limit
        for name, items, sd, st in groups:
            if not items:
                continue
            if shown >= limit:
                more = Gtk.Button(label=_("Show more"), halign=Gtk.Align.CENTER, margin_top=14)
                more.add_css_class("carry")
                more.connect("clicked", self.show_more)
                self.list.append(Gtk.ListBoxRow(activatable=False, selectable=False, focusable=False, child=more))
                break
            if name:
                r = Gtk.ListBoxRow(activatable=False, selectable=False, focusable=False)
                r.set_child(label(name, "group", *(["hot"] if name == _("Urgent") else []), margin_start=12, margin_top=18 if shown else 10,
                                  margin_bottom=4))
                self.list.append(r)
            for t in items:
                self.list.append(TaskRow(self, t, sd, st) if isinstance(t, Task) else GoalRow(self, t, True))
                shown += 1
        if not shown:
            title, body = {
                "today": (_("Nothing for today"), _("Type below and press Enter. Dates, times and #tags are picked out for you.")),
                "tomorrow": (_("Nothing for tomorrow"), _("Tasks you type here are added to tomorrow.")),
                "soon": (_("Nothing coming up"), _("Just write “friday” or “3 january” in the task.")),
                "all": (_("Your list is empty"), _("Write down the first thing on your mind.")),
                "done": (_("Nothing finished yet"), _("Finished tasks are kept here, day by day.")),
            }[self.view] if not q else (_("No results"), _("Try another word."))
            self.empty_t.set_label(title)
            self.empty_b.set_label(body)
        self.stack.set_visible_child_name("list" if shown else "empty")

    def show_more(self, _b):
        self.limit += self.PAGE
        at = self.scroll.get_vadjustment().get_value()
        self.refresh()
        GLib.idle_add(lambda: self.scroll.get_vadjustment().set_value(at) and False)

    def show_goals(self, today):
        s = self.store
        order = lambda g: (g.done, g.created)  # noqa: E731

        def heading(name, sub="", right="", first=False):
            box = Gtk.Box(spacing=9, margin_start=12, margin_end=14, margin_top=10 if first else 18, margin_bottom=2)
            box.append(label(name, "group"))
            box.append(label(sub, "meta", hexpand=True, valign=Gtk.Align.BASELINE_FILL))
            box.append(label(right, "meta"))
            self.list.append(Gtk.ListBoxRow(activatable=False, selectable=False, focusable=False, child=box))

        old = sorted(s.goals_left_over(), key=lambda g: (g.start, g.created))
        if old:
            heading(_("Left over"), first=True)
            for g in old:
                self.list.append(GoalRow(self, g))
        hints = {"week": "What do you want to have done by Sunday?", "month": "What should this month be about?",
                 "year": "What will you be glad to have done this year?"}
        for i, p in enumerate(gl.PERIODS):
            a = gl.start_of(p, today)
            b = gl.end_of(p, a)
            mine = sorted((g for g in s.goals_now() if g.period == p), key=order)
            heading(_(f"This {p}"), f"{i18n.span(p, a, b)}, {i18n.days_left((b - today).days + 1)}",
                    f"{sum(g.done for g in mine)}/{len(mine)}" if mine else "", first=not old and not i)
            for g in mine:
                self.list.append(GoalRow(self, g))
            if not mine:
                self.list.append(Gtk.ListBoxRow(activatable=False, selectable=False, focusable=False, child=label(
                    _(hints[p]), "hint", wrap=True, margin_start=12, margin_end=12, margin_top=4, margin_bottom=6)))
        for p in gl.PERIODS:
            coming = sorted((g for g in s.goals if g.period == p and g.place(today) == "next"), key=lambda g: g.created)
            if coming:
                heading(_(f"Next {p}"), i18n.span(p, coming[0].first, coming[0].last))
                for g in coming:
                    self.list.append(GoalRow(self, g))

    def on_toggle(self, row, active):
        t = row.task
        self.store.set_done(t, active)
        (row.add_css_class if active else row.remove_css_class)("finished")
        # Leave the row in place for a moment.
        if self.pending:
            GLib.source_remove(self.pending)
        self.pending = GLib.timeout_add(520, self._settle)

    def _settle(self):
        self.pending = 0
        self.refresh()
        return False

    # --- adding

    def defaults(self):
        today = date.today()
        return {"today": today, "tomorrow": today + timedelta(days=1), "soon": today + timedelta(days=1)}.get(self.view)

    def on_typing(self, *_args):
        text = self.entry.get_text()
        if not text.strip():
            self.ignore.clear()
        goals = self.view == "goals"
        title, f = (parse_goal if goals else parse)(text, ignore=self.ignore)
        self.add_btn.set_sensitive(bool(title))
        while child := self.chips.get_first_child():
            self.chips.remove(child)
        items = []
        if goals:
            p = f.get("period")
            if p:
                name = f"Every {p}" if f.get("repeat") else f"Next {p}" if f.get("next") else f"This {p}"
                items.append(("period", _(name)))
            if "target" in f:
                items.append(("target", f"{f['target']}×"))
            f = {}
        elif self.step_of:
            g = gl.current(self.store.goals, self.step_of, date.today())
            items.append(("goal", f"{_('Goal')}: {g.title}"))
        if "date" in f:
            items.append(("date", when(f["date"])))
        if "time" in f:
            items.append(("time", f["time"]))
        if "repeat" in f:
            items.append(("repeat", _(REPEATS[f["repeat"]])))
        if "tag" in f:
            items.append(("tag", f"#{f['tag']}"))
        if "important" in f:
            items.append(("important", _("Important")))
        if not goals and ("urgent" in f or self.hurry.get_active()):
            items.insert(0, ("urgent", _("Urgent")))
        for kind, txt in items:
            b = Gtk.Button(tooltip_text=_("Leave this as text"))
            box = Gtk.Box(spacing=5)
            box.append(Gtk.Label(label=txt))
            box.append(Gtk.Image(icon_name="window-close-symbolic", pixel_size=12))
            b.set_child(box)
            b.add_css_class("chip")
            if kind == "urgent":
                b.add_css_class("hot")
            b.connect("clicked", self.drop_chip, kind)
            self.chips.append(b)
        self.chip_rev.set_reveal_child(bool(items))
        self.period_rev.set_reveal_child(goals and not any(k == "period" for k, _t in items))

    def drop_chip(self, _b, kind):
        if kind == "goal":
            self.step_of = ""
        else:
            self.ignore.add(kind)
        if kind == "urgent":
            self.hurry.set_active(False)
        self.on_typing()
        self.entry.grab_focus_without_selecting()

    def pick_period(self, period=None, nxt=None):
        self.goal_period = period or self.goal_period
        self.goal_next = self.goal_next if nxt is None else nxt
        self.entry.grab_focus_without_selecting()

    def add_goal(self):
        title, f = parse_goal(self.entry.get_text(), ignore=self.ignore)
        if not title:
            return
        p = f.get("period", self.goal_period)
        nxt = f.get("next", False) if "period" in f else self.goal_next
        self.store.goals.append(Goal(title, p, gl.start_of(p, date.today(), int(nxt)).isoformat(),
                                     f.get("target", 1), repeat=f.get("repeat", False)))
        self.store.save()
        self.entry.set_text("")
        self.search_btn.set_active(False)
        self.refresh()
        self.entry.grab_focus()

    def add(self, *_args):
        if self.view == "goals":
            self.add_goal()
            return
        title, f = parse(self.entry.get_text(), ignore=self.ignore)
        if not title:
            return
        d = f.get("date") or self.defaults()
        t = Task(title, date=d.isoformat() if d else "", time=f.get("time", ""), tag=f.get("tag", ""),
                 important=f.get("important", False), repeat=f.get("repeat", ""), goal=self.step_of,
                 urgent=f.get("urgent", False) or self.hurry.get_active())
        self.hurry.set_active(False)
        self.step_of = ""
        # No instant reminder for a time that has already passed.
        t.notified = bool(t.time) and f"{t.date}T{t.time}" <= f"{datetime.now():%Y-%m-%dT%H:%M}"
        self.store.tasks.append(t)
        self.store.save()
        self.entry.set_text("")
        self.search_btn.set_active(False)
        self.refresh()
        today = date.today()
        hidden = (self.view == "today" and d > today) or \
            (self.view == "tomorrow" and d != today + timedelta(days=1)) or (self.view == "soon" and d <= today) \
            or self.view == "done"
        if hidden:
            where = when(d, today) if d else _("All")
            self.toasts.add_toast(Adw.Toast(title=_("Added to {where}", where=where), timeout=3))
        self.entry.grab_focus()

    # --- delete and undo

    def delete(self, t):
        if t in self.store.tasks:
            self._remove([t], _("“{title}” deleted", title=t.title))

    def clear_done(self, *_args):
        done = [t for t in self.store.tasks if t.done]
        if done:
            self._remove(done, i18n.finished_deleted(len(done)))

    def _remove(self, items, text):
        ids = {t.id for t in items}
        self.store.tasks = [t for t in self.store.tasks if t.id not in ids]
        self.store.save()
        for t in items:
            self.end_alarm(t.id)

        def back():
            self.store.tasks += items
        self.undos.append(back)
        self.refresh()
        self.toasts.add_toast(Adw.Toast(title=text, button_label=_("Undo"), action_name="win.undo",
                                        timeout=6, use_markup=False))

    def undo(self, *_args):
        if self.undos:
            self.undos.pop()()
            self.store.save()
            self.refresh()

    # --- goals

    def count_goal(self, g, by):
        was = g.done
        g.set_count(g.count + by)
        self.store.save()
        self.refresh()
        if g.done and not was:
            self.toasts.add_toast(Adw.Toast(title=_("Goal reached: {title}", title=g.title), timeout=4, use_markup=False))

    def plan_step(self, g):
        """Off to today's list, with the goal attached to whatever is typed next."""
        self.tabs["today"][0].set_active(True)
        self.step_of = g.series
        self.entry.set_text(g.title)
        self.on_typing()
        self.entry.grab_focus()
        self.entry.select_region(0, -1)

    def move_goal(self, g, offset):
        old = (g.start, g.repeat)
        g.start = gl.start_of(g.period, date.today(), offset).isoformat()

        def back():
            g.start, g.repeat = old
        self.undos.append(back)
        self.store.save()
        self.refresh()
        where = _(f"{'Next' if offset else 'This'} {g.period}")
        self.toasts.add_toast(Adw.Toast(title=_("“{title}” moved: {where}", title=g.title, where=where), timeout=6,
                                        button_label=_("Undo"), action_name="win.undo", use_markup=False))

    def delete_goal(self, g):
        if g not in self.store.goals:
            return
        # Older copies must not bring a deleted repeating goal back next week.
        others = [o for o in self.store.goals if o.series == g.series and o is not g and o.repeat]
        self.store.goals.remove(g)
        for o in others:
            o.repeat = False

        def back():
            self.store.goals.append(g)
            for o in others:
                o.repeat = True
        self.undos.append(back)
        self.store.save()
        self.refresh()
        self.toasts.add_toast(Adw.Toast(title=_("“{title}” deleted", title=g.title), button_label=_("Undo"),
                                        action_name="win.undo", timeout=6, use_markup=False))

    def goal_menu(self, row, x, y):
        g, place = row.goal, row.goal.place(date.today())

        def item(name, act):
            i = Gio.MenuItem.new(name, None)
            i.set_action_and_target_value(f"win.{act}", GLib.Variant("s", g.id))
            return i

        menu, a, b, c = (Gio.Menu() for _i in range(4))
        if place == "now" and not g.done:
            a.append_item(item(_("Plan a step for today"), "g-step"))
            a.append_item(item(_("One more done"), "g-more"))
        if g.count:
            a.append_item(item(_("One less"), "g-less"))
        if not g.done:
            if place == "past":
                b.append_item(item(_("Carry over"), "g-now"))
            elif place == "next":
                b.append_item(item(_("Bring it forward to now"), "g-now"))
            if place != "next" and not g.repeat:
                b.append_item(item(_(f"Move to next {g.period}"), "g-next"))
        c.append_item(item(_("Edit"), "g-edit"))
        c.append_item(item(_("Delete"), "g-delete"))
        for part in (a, b, c):
            if part.get_n_items():
                menu.append_section(None, part)
        self.open_menu(row, menu, x, y)

    # --- context menu

    def with_task(self, tid, fn):
        t = self.store.get(tid)
        if t:
            fn(t)

    def close_menu(self):
        if self.menu_pop:
            pop, self.menu_pop = self.menu_pop, None
            pop.unparent()

    def task_menu(self, row, x, y):
        t = row.task

        def item(name, act, sig="s", val=None):
            i = Gio.MenuItem.new(name, None)
            i.set_action_and_target_value(f"win.{act}", GLib.Variant(sig, val or t.id))
            return i

        menu = Gio.Menu()
        if not t.done:
            a = Gio.Menu()
            a.append_item(item(_("Not urgent") if t.urgent else _("Mark as urgent"), "t-urgent"))
            a.append_item(item(_("Not important") if t.important else _("Mark as important"), "t-important"))
            later = t.day and t.day > date.today()
            a.append_item(item(_("Move by one day") if later else _("Move to tomorrow"), "t-postpone"))
            menu.append_section(None, a)
            b = Gio.Menu()
            if t.has_timer:
                b.append_item(item(_("Pause timer") if t.timer_end else _("Resume timer"), "t-pause"))
                b.append_item(item(_("Add 5 minutes"), "t-more"))
                b.append_item(item(_("Remove timer"), "t-clear"))
            else:
                sub = Gio.Menu()
                for m in (10, 15, 25, 45, 60):
                    sub.append_item(item(i18n.minutes(m), "t-timer", "(si)", (t.id, m)))
                sub.append_item(item(_("Other…"), "t-custom"))
                b.append_submenu(_("Set a timer"), sub)
            menu.append_section(None, b)
        c = Gio.Menu()
        c.append_item(item(_("Edit"), "t-edit"))
        c.append_item(item(_("Delete"), "t-delete"))
        menu.append_section(None, c)

        self.open_menu(row, menu, x, y)

    def open_menu(self, row, menu, x, y):
        self.close_menu()
        pop = Gtk.PopoverMenu.new_from_model(menu)
        pop.set_parent(row)
        pop.set_has_arrow(False)
        pop.set_halign(Gtk.Align.START)
        r = Gdk.Rectangle()
        r.x, r.y, r.width, r.height = int(x), int(y), 1, 1
        pop.set_pointing_to(r)

        # The chosen action runs after the popover closes, so do not detach it yet.
        def closed(p):
            GLib.timeout_add(200, lambda: self.menu_pop is p and self.close_menu())
        pop.connect("closed", closed)
        self.menu_pop = pop
        pop.popup()

    def toggle_important(self, t):
        t.important = not t.important
        self.store.save()
        self.refresh()

    def toggle_urgent(self, t):
        t.urgent = not t.urgent
        self.store.save()
        self.refresh()
        if t.urgent:
            self.scroll.get_vadjustment().set_value(0)

    def postpone(self, t):
        old = (t.date, t.notified)
        today = date.today()
        t.date = (max(t.day or today, today) + timedelta(days=1)).isoformat()
        t.notified = False

        def back():
            t.date, t.notified = old
        self.undos.append(back)
        self.store.save()
        self.refresh()
        self.toasts.add_toast(Adw.Toast(title=_("“{title}” moved: {where}", title=t.title, where=when(t.day)), timeout=6,
                                        button_label=_("Undo"), action_name="win.undo", use_markup=False))

    # --- timer and bell

    def set_timer(self, t, sec):
        self.end_alarm(t.id)
        t.start_timer(sec)
        self.store.save()
        self.refresh()

    def toggle_timer(self, t):
        if t.has_timer:
            t.pause_timer() if t.timer_end else t.resume_timer()
            self.store.save()
            self.refresh()

    def more_time(self, t):
        paused = bool(t.timer_left)
        t.start_timer(max(0, t.remaining) + 300)
        if paused:
            t.pause_timer()
        self.store.save()
        self.refresh()

    def clear_timer(self, t):
        t.clear_timer()
        self.store.save()
        self.refresh()

    def custom_timer(self, t):
        e = Gtk.Entry(placeholder_text=_("40 or 17:30"), activates_default=True)
        d = Adw.AlertDialog(heading=_("Set a timer"), body=_("Type the minutes, or the time it should end."), extra_child=e)
        d.add_response("no", _("Cancel"))
        d.add_response("ok", _("Start"))
        d.set_response_appearance("ok", Adw.ResponseAppearance.SUGGESTED)
        d.set_default_response("ok")
        d.set_close_response("no")
        d.set_response_enabled("ok", False)
        e.connect("changed", lambda *_: d.set_response_enabled("ok", duration(e.get_text()) is not None))

        def done(_d, resp):
            sec = duration(e.get_text())
            if resp == "ok" and sec:
                self.set_timer(t, sec)
        d.connect("response", done)
        d.present(self)
        e.grab_focus()

    def tick_timers(self):
        changed = False
        for t in list(self.store.tasks):
            if t.done or not t.timer_end:
                continue
            left = t.remaining
            if left <= 0:
                t.clear_timer()
                changed = True
                self.ring(t, silent=left < -120)
                continue
            m = t.warning()
            if m:
                t.timer_warned = m
                changed = True
                self.notify(f"{t.id}-timer", i18n.minutes_left(m), t.title)
        if changed:
            self.store.save()
            self.refresh()
        row = self.list.get_first_child()
        while row:
            if isinstance(row, TaskRow):
                row.update_countdown()
            row = row.get_next_sibling()
        if self.alarms and clock.time() < self.bell_until:
            if not self.bell or (self.bell is not True and self.bell.poll() is not None):
                self.play()
        elif self.bell is True:  # Windows loops the sound itself
            self.stop_bell()

    def notify(self, key, title, body, alarm=None):
        if WINDOWS:
            try:
                winapi.toast(APP_ID, title, body)
            except OSError as e:
                print("notification failed:", e, file=sys.stderr)
            return
        n = Gio.Notification.new(title)
        n.set_body(body)
        n.set_priority(Gio.NotificationPriority.URGENT if alarm else Gio.NotificationPriority.HIGH)
        if alarm:
            v = GLib.Variant("s", alarm)
            n.add_button_with_target(_("Silence"), "app.alarm-stop", v)
            n.add_button_with_target(_("5 more minutes"), "app.alarm-more", v)
            n.add_button_with_target(_("Task done"), "app.alarm-done", v)
        self.get_application().send_notification(key, n)

    def play(self):
        wav = HERE / "data" / "bell.wav"
        if WINDOWS:
            winapi.ring(wav)
            self.bell = True
            return
        cmd = next((c for c in ("pw-play", "paplay", "aplay") if shutil.which(c)), None)
        if cmd:
            self.bell = subprocess.Popen([cmd, str(wav)], stdin=subprocess.DEVNULL,
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            Gdk.Display.get_default().beep()

    def ring(self, t, silent=False):
        self.notify(f"{t.id}-timer", _("Time’s up"), t.title, alarm=t.id)
        if silent:  # it ran out while the app was closed
            return
        d = Adw.AlertDialog(heading=_("Time’s up"), body=t.title)
        d.add_response("stop", _("Silence"))
        d.add_response("more", _("5 more minutes"))
        d.add_response("done", _("Task done"))
        d.set_response_appearance("done", Adw.ResponseAppearance.SUGGESTED)
        d.set_close_response("stop")
        d.connect("response", lambda _d, resp: self.answer(t.id, resp))
        self.alarms[t.id] = d
        self.bell_until = clock.time() + 60
        self.play()
        self.present()
        d.present(self)

    def answer(self, tid, resp):
        self.end_alarm(tid)
        t = self.store.get(tid)
        if not t or t.done:
            return
        if resp == "more":
            self.set_timer(t, 300)
        elif resp == "done":
            self.store.set_done(t, True)
            self.refresh()

    def end_alarm(self, tid):
        if not WINDOWS:
            self.get_application().withdraw_notification(f"{tid}-timer")
        d = self.alarms.pop(tid, None)
        if d:
            d.force_close()
        if not self.alarms:
            self.stop_bell()

    def stop_bell(self):
        if self.bell is True:
            winapi.silence()
        elif self.bell and self.bell.poll() is None:
            self.bell.terminate()
        self.bell = None

    def waiting_for(self):
        """What still has to ring or remind today: None, '' for a timer, or a time."""
        if any(t.timer_end and not t.done for t in self.store.tasks):
            return ""
        at = datetime.now()
        return min((t.time for t in self.store.tasks if not t.done and not t.notified and t.time
                    and t.date == at.date().isoformat() and t.time > f"{at:%H:%M}"), default=None)

    def on_close(self, *_args):
        self.remember_size()
        wait = self.waiting_for()
        if wait is None:
            return False
        # Something still has to ring: hide instead of quitting.
        self.set_visible(False)
        self.hidden_at = clock.time()
        self.notify("background", _("Alaca stays in the background"),
                    _("Next reminder: {time}", time=wait) if wait else _("Alaca opens again when the time is up."))
        return True

    def remember_size(self):
        if not self.is_maximized() and not self.is_fullscreen():
            self.settings["width"], self.settings["height"] = self.get_default_size()
            self.save_settings()

    def save_settings(self):
        try:
            save_settings(self.settings)
        except OSError as e:
            print("settings:", e, file=sys.stderr)

    # --- on top and pinned

    def on_pin(self, action, _p):
        self.change_pins(**{action.get_name(): not action.get_state().get_boolean()})

    def set_pinned(self, on):
        """The pushpin: fixed in its place, on top of everything and on every workspace, or none of it."""
        self.settings["locked"] = on
        self.settings["spot"] = self.place() if on else []
        self.change_pins(above=on, sticky=on)

    def change_pins(self, **wish):
        on = any(wish.values())
        if on and not WINDOWS and not self.x11_id() and not os.environ.get("DISPLAY"):
            self.toasts.add_toast(Adw.Toast(title=_("Pinning needs XWayland, which is missing here")))
            self.settings["locked"] = False
            self.show_pin()
            return
        for key, value in wish.items():
            self.lookup_action(key).set_state(GLib.Variant("b", value))
            self.settings[key] = value
        if on:
            self.settings["x11"] = True  # from now on start on X11, so that later clicks need no restart
        self.save_settings()
        self.show_pin()
        if WINDOWS or self.x11_id():
            self.apply_pin()
            GLib.timeout_add(300, self.apply_pin)  # the first request can get lost
        elif on:
            app = self.get_application()
            app.restart = True
            app.quit()

    def show_pin(self):
        on = self.settings["locked"]
        self.pin.set_active(on)
        self.pin.look(on)
        self.hold(on)

    def hold(self, on):
        """Switches dragging by the sky and the header bar off or on."""
        todo = [self.handle]
        while todo:
            w = todo.pop()
            if isinstance(w, Gtk.WindowHandle):
                for c in list(w.observe_controllers()):
                    if isinstance(c, Gtk.Gesture):
                        if c not in self.grips:
                            self.grips[c] = c.get_propagation_phase()
                        c.set_propagation_phase(Gtk.PropagationPhase.NONE if on else self.grips[c])
            child = w.get_first_child()
            while child:
                todo.append(child)
                child = child.get_next_sibling()

    def find_spot(self):
        """Pinned before its place could be known (a Wayland window): stay where the desktop put it."""
        if self.settings["locked"] and not self.settings["spot"] and not self.dead:
            self.settings["spot"] = self.place()
            self.save_settings()
        return False

    def place(self):
        """Where the window is, or nothing where nobody can tell."""
        if self.is_maximized() or self.is_fullscreen():
            return []
        if WINDOWS:
            return winapi.place()
        xid = self.x11_id()
        if not xid:
            return []
        with X11() as x:
            return x.place(xid)

    def on_autostart(self, action, _p):
        try:
            action.set_state(GLib.Variant("b", autostart(not action.get_state().get_boolean())))
        except OSError as e:
            print("autostart:", e, file=sys.stderr)

    def on_language(self, _a, value):
        self.settings["lang"] = value.get_string()
        self.save_settings()
        self.get_application().rebuild()

    def x11_id(self):
        s = self.get_surface()
        return s.get_xid() if s and hasattr(s, "get_xid") else 0

    def apply_pin(self):
        locked, spot = self.settings["locked"], self.settings["spot"]
        if WINDOWS:
            winapi.set_topmost(self.settings["above"])
            if locked and spot:
                winapi.move(*spot)
            return False
        xid = self.x11_id()
        if xid:
            with X11() as x:
                x.state(xid, "_NET_WM_STATE_ABOVE", self.settings["above"])
                x.state(xid, "_NET_WM_STATE_STICKY", self.settings["sticky"])
                if locked and spot and not self.is_maximized():
                    x.move(xid, *spot)
                x.lock(xid, locked)
        return False

    # --- report

    def ask_report(self, period):
        data = report.collect(self.store, period or None)
        if data.empty:
            self.toasts.add_toast(Adw.Toast(title=_("Nothing to report yet")))
            return
        d = Gtk.FileDialog(title=_("Get a report"), initial_name=f"Alaca-{_('Report')}-{date.today()}.pdf")
        docs = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOCUMENTS)
        if docs and Path(docs).is_dir():
            d.set_initial_folder(Gio.File.new_for_path(docs))
        kind = Gtk.FileFilter()
        kind.set_name("PDF")
        kind.add_mime_type("application/pdf")
        kind.add_pattern("*.pdf")
        kinds = Gio.ListStore.new(Gtk.FileFilter)
        kinds.append(kind)
        d.set_filters(kinds)

        def chosen(dialog, res):
            try:
                f = dialog.save_finish(res)
            except GLib.Error:  # cancelled
                return
            self.save_report(f.get_path(), data)
        d.save(self, None, chosen)

    def save_report(self, path, data):
        try:
            if not path:
                raise OSError("not a local file")
            report.write(path, data, self.store, evening)
        except (OSError, cairo.Error, MemoryError) as e:
            print("report:", e, file=sys.stderr)
            self.toasts.add_toast(Adw.Toast(title=_("The report could not be saved")))
            return
        t = Adw.Toast(title=_("Report saved"), button_label=_("Open"), timeout=10)
        t.connect("button-clicked", lambda *_a: Gtk.FileLauncher.new(Gio.File.new_for_path(path)).launch(self, None, None))
        self.toasts.add_toast(t)

    # --- other

    def on_search_toggle(self, b, rev):
        rev.set_reveal_child(b.get_active())
        if b.get_active():
            self.search.grab_focus()
        else:
            self.search.set_text("")
            self.entry.grab_focus()
        self.refresh()

    def tick(self):
        if self.dead:
            return False
        if WINDOWS and winapi.show_requested():
            self.present()
        at = datetime.now()
        self.clock_lbl.set_label(f"{now():%H:%M}")
        self.sky.follow_clock()
        self.tick_timers()
        if self.get_visible():
            self.hidden_at = 0
        elif self.hidden_at and clock.time() - self.hidden_at > 1800 and self.waiting_for() is None and not self.alarms:
            self.get_application().quit()  # nothing left to wait for
            return False
        if at.date() != self.last_day:
            self.last_day = at.date()
            self.refresh()
        hit = False
        for t in self.store.tasks:
            if (not t.done and not t.notified and t.time and t.date == at.date().isoformat()
                    and t.time <= f"{at:%H:%M}"):
                self.notify(t.id, t.title, f"{_('Today')} {t.time}" + (f"\n{t.note}" if t.note else ""))
                t.notified = hit = True
        if hit:
            self.store.save()
        return True

    def shortcuts(self, *_args):
        page = Adw.PreferencesPage()
        g = Adw.PreferencesGroup()
        for name, keys in ((_("New task"), "Ctrl N"), (_("Mark as urgent"), "Ctrl U"), (_("Pin to the screen"), "Ctrl P"), (_("Search"), "Ctrl F"), (_("Undo delete or move"), "Ctrl Shift Z"),
                           (_("Switch view"), "Alt 1–6"), (_("Menu of selected task"), "Shift F10"),
                           (_("Delete selected task"), "Delete"), (_("Quit"), "Ctrl Q")):
            r = Adw.ActionRow(title=name)
            r.add_suffix(label(keys, "meta"))
            g.add(r)
        page.add(g)
        h = Adw.PreferencesGroup(title=_("While typing"))
        for ex, mean in ((_("tomorrow, friday, next tuesday, 3 january, in 5 days"), _("Date")),
                         (_("15:30, at 9, 3pm"), _("Time")), (_("every day, every week, every month, every monday"), _("Repeat")),
                         (_("#school"), _("Tag")), ("!", _("Important")), (_("!! or urgent"), _("Urgent"))):
            h.add(Adw.ActionRow(title=mean, subtitle=ex))
        page.add(h)
        k = Adw.PreferencesGroup(title=_("Goals"))
        for ex, mean in ((_("this month, every week, next year"), _("Period")), (_("3x, 12 books"), _("How many times"))):
            k.add(Adw.ActionRow(title=mean, subtitle=ex))
        page.add(k)
        v = Adw.ToolbarView(content=page)
        v.add_top_bar(Adw.HeaderBar())
        Adw.Dialog(title=_("Keyboard shortcuts"), content_width=420, child=v).present(self)

    def about(self, *_args):
        Adw.AboutDialog(application_name="Alaca", application_icon=APP_ID, version=VERSION,
                        comments=_("The sky follows the time of day: the sun comes up at 7, and after sunset the moon and the light in the house take over."),
                        license_type=Gtk.License.MIT_X11).present(self)


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=(
            Gio.ApplicationFlags.NON_UNIQUE if WINDOWS else Gio.ApplicationFlags.DEFAULT_FLAGS))
        self.store = self.win = None
        self.restart = False
        self.css = Gtk.CssProvider()

    def do_startup(self):
        Adw.Application.do_startup(self)
        self.store = Store()
        if "X11" in type(Gdk.Display.get_default()).__name__:
            # Must load before the window surface exists, or get_xid is missing.
            gi.require_version("GdkX11", "4.0")
            from gi.repository import GdkX11  # noqa: F401
        i18n.pick(load_settings()["lang"], GLib.get_language_names())
        self.load_font()
        Gtk.IconTheme.get_for_display(Gdk.Display.get_default()).add_search_path(str(HERE / "data"))
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), self.css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.get_style_manager().connect("notify::dark", self.restyle)
        self.restyle()
        q = Gio.SimpleAction.new("quit", None)
        q.connect("activate", lambda *_args: (self.win and self.win.remember_size(), self.quit()))
        self.add_action(q)
        for resp in ("stop", "more", "done"):
            a = Gio.SimpleAction.new(f"alarm-{resp}", GLib.VariantType("s"))
            a.connect("activate", lambda _a, v, x=resp: self.win and self.win.answer(v.get_string(), x))
            self.add_action(a)
        for act, key in (("app.quit", "<Ctrl>q"), ("win.new", "<Ctrl>n"), ("win.hurry", "<Ctrl>u"), ("win.pin", "<Ctrl>p"), ("win.find", "<Ctrl>f"),
                         ("win.undo", "<Ctrl><Shift>z"), *((f"win.view{i}", f"<Alt>{i}") for i in range(1, 7))):
            self.set_accels_for_action(act, [key])

    def restyle(self, *_args):
        tok = DARK if self.get_style_manager().get_dark() else LIGHT
        self.css.load_from_string(css_for(tok))
        for w in self.get_windows():
            w.sky.set_ground(tok["ground"])

    def load_font(self):
        """Headline font from our own folder (Pango 1.56+); elsewhere the package installs it."""
        fonts = PangoCairo.FontMap.get_default()
        name = "Onest_800ExtraBold" if i18n.lang == "ru" else "BricolageGrotesque_700Bold"
        path = HERE / "fonts" / f"{name}.ttf"
        if path.exists() and hasattr(fonts, "add_font_file"):
            try:
                fonts.add_font_file(str(path))
            except GLib.Error as e:
                print("font not loaded:", e.message, file=sys.stderr)

    def make_window(self):
        win = self.win = Window(self)
        win.connect("destroy", lambda w: self.win is w and setattr(self, "win", None))
        win.sky.set_ground((DARK if self.get_style_manager().get_dark() else LIGHT)["ground"])
        return win

    def rebuild(self):
        """The language changed: same tasks, new window."""
        i18n.pick(load_settings()["lang"], GLib.get_language_names())
        self.load_font()
        self.restyle()
        old, size = self.win, self.win.get_default_size()
        old.dead = True
        old.stop_bell()
        new = self.make_window()
        new.set_default_size(*size)
        new.tabs[old.view][0].set_active(True)
        new.present()
        GLib.idle_add(lambda: old.destroy() and False)

    def do_activate(self):
        win = self.win or self.make_window()
        win.present()
        win.tick()


if __name__ == "__main__":
    GLib.set_prgname(APP_ID)
    GLib.set_application_name("Alaca")
    if WINDOWS:
        if not winapi.first_instance(APP_ID):
            sys.exit(0)
        if sys.stderr is None:  # no console: keep errors where they can be found
            CONFIG.parent.mkdir(parents=True, exist_ok=True)
            sys.stderr = open(CONFIG.parent / "error.log", "w", encoding="utf-8", buffering=1)
        winapi.register(APP_ID, "Alaca", HERE / "data" / "alaca.png")
    app = App()
    code = app.run(sys.argv)
    if app.restart:  # on top / pinned was switched on: start again on X11
        if FORCED_X11:
            os.environ.pop("GDK_BACKEND", None)
        os.execv(sys.executable, [sys.executable, os.path.abspath(__file__)])
    sys.exit(code)
