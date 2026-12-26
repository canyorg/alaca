#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Alaca: işler bittikçe güneşin battığı bir yapılacaklar uygulaması."""

import calendar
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

CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "alaca" / "settings.json"


def load_settings():
    out = {"above": False, "sticky": False}
    try:
        raw = json.loads(CONFIG.read_text("utf-8"))
        out.update({k: bool(raw[k]) for k in out if k in raw})
    except (OSError, ValueError, TypeError):
        pass
    return out


def save_settings(d):
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(d), "utf-8")


# Wayland'de bir uygulama kendini "hep üstte" yapamaz; X11'de (XWayland) yapabilir.
# Bu yüzden ayar açıksa GTK yüklenmeden önce X11'i seçiyoruz.
if any(load_settings().values()) and os.environ.get("DISPLAY") and not os.environ.get("GDK_BACKEND"):
    os.environ["GDK_BACKEND"] = "x11,*"
    FORCED_X11 = True
else:
    FORCED_X11 = False

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
import cairo  # noqa: E402
from gi.repository import Adw, Gdk, Gio, GLib, Graphene, Gtk, Pango  # noqa: E402

APP_ID = "io.github.canyorg.Alaca"
VERSION = "1.1"

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
         "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
TEKRAR = {"": "Yok", "daily": "Her gün", "weekly": "Her hafta", "monthly": "Her ay"}


# ---------------------------------------------------------------- tarih & metin

_FOLD = str.maketrans("İIıĞğÜüŞşÖöÇç", "iiiGgUuSsOoCc")


def fold(s):
    """Türkçe harfleri sadeleştirir; uzunluğu değiştirmez, böylece konumlar korunur."""
    return "".join(c.lower() if len(c.lower()) == 1 else c for c in s.translate(_FOLD))


def tarih_yaz(d, today=None):
    today = today or date.today()
    fark = (d - today).days
    if fark == 0:
        return "Bugün"
    if fark == 1:
        return "Yarın"
    if fark == -1:
        return "Dün"
    if 1 < fark < 7:
        return GUNLER[d.weekday()]
    s = f"{d.day} {AYLAR[d.month - 1]}"
    return s if d.year == today.year else f"{s} {d.year}"


def ay_ekle(d, n=1):
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


_GUN_RE = "|".join(sorted((fold(g) for g in GUNLER), key=len, reverse=True))
_AY_RE = "|".join(fold(a) for a in AYLAR)
_EK = r"(?:'?(?:de|da|te|ta))?"


def cozumle(metin, today=None, ignore=()):
    """'Yarın 15:30 dişçi #sağlık !' -> (başlık, {date, time, tag, important, repeat})"""
    today = today or date.today()
    gunler = [fold(g) for g in GUNLER]
    aylar = [fold(a) for a in AYLAR]
    out = {}
    buf = metin

    def al(kind, pattern, fn):
        nonlocal buf
        if kind in ignore or kind in out:
            return
        for m in re.finditer(pattern, fold(buf)):
            val = fn(m)
            if val is None:
                continue
            raw = buf[m.start():m.end()]
            out[kind] = val(raw) if callable(val) else val
            buf = buf[:m.start()] + " " + buf[m.end():]
            return

    def sonraki(ad):
        return today + timedelta(days=(gunler.index(ad) - today.weekday()) % 7)

    def gun_ay(m):
        try:
            g, a = int(m[1]), aylar.index(m[2]) + 1
            d = date(int(m[3]) if m[3] else today.year, a, g)
            return d if m[3] or d >= today else date(today.year + 1, a, g)
        except ValueError:
            return None

    def sayisal(m):
        try:
            d = date(int(m[3]) if m[3] else today.year, int(m[2]), int(m[1]))
            return d if m[3] or d >= today else d.replace(year=d.year + 1)
        except ValueError:
            return None

    def saat(m):
        h, dk = int(m[1]), int(m[2] or 0)
        return f"{h:02d}:{dk:02d}" if h < 24 and dk < 60 else None

    al("tag", r"(?<!\S)#[\w-]+", lambda m: lambda raw: raw[1:])
    al("important", r"(?<!\S)!+(?!\S)", lambda m: True)
    al("time", r"\bsaat (\d{1,2})(?:[:.](\d{2}))?" + _EK + r"(?![\w:.]\d|\w)", saat)
    al("time", r"(?<![\w:.])(\d{1,2}):(\d{2})" + _EK + r"(?![\w:])", saat)

    if "repeat" not in ignore:
        m = re.search(rf"\bher ({_GUN_RE})\b", fold(buf))
        if m:
            out["repeat"] = "weekly"
            if "date" not in ignore:
                out["date"] = sonraki(m[1])
            buf = buf[:m.start()] + " " + buf[m.end():]
        else:
            al("repeat", r"\bher (gun|hafta|ay)\b",
               lambda m: {"gun": "daily", "hafta": "weekly", "ay": "monthly"}[m[1]])

    al("date", r"\bbugun\b", lambda m: today)
    al("date", r"\byarin\b", lambda m: today + timedelta(days=1))
    al("date", r"\bobur gun\b", lambda m: today + timedelta(days=2))
    al("date", r"\b(\d{1,3}) (gun|hafta) sonra\b",
       lambda m: today + timedelta(days=int(m[1]) * (7 if m[2] == "hafta" else 1)))
    al("date", rf"\bhaftaya ({_GUN_RE})(?: gunu)?\b",
       lambda m: today - timedelta(days=today.weekday()) + timedelta(days=7 + gunler.index(m[1])))
    al("date", r"\bhaftaya\b", lambda m: today + timedelta(days=7))
    al("date", rf"\b(\d{{1,2}}) ({_AY_RE})(?: (\d{{4}}))?\b", gun_ay)
    al("date", r"(?<![\w.])(\d{1,2})\.(\d{1,2})(?:\.(\d{4}))?(?![\w.]*\d)", sayisal)
    al("date", rf"\b({_GUN_RE})(?: gunu)?\b", lambda m: sonraki(m[1]))
    if ("time" in out or "repeat" in out) and "date" not in out and "date" not in ignore:
        out["date"] = today
    return re.sub(r"\s+", " ", buf).strip(), out


def sure_coz(metin, now=None):
    """'40', '1 saat 20 dk' ya da bitiş saati '17:30' -> saniye (anlaşılmazsa None)"""
    now = now or datetime.now()
    s = fold(metin.strip())
    m = re.fullmatch(r"(\d{1,2})[:.](\d{2})", s)
    if m:
        if int(m[1]) > 23 or int(m[2]) > 59:
            return None
        end = now.replace(hour=int(m[1]), minute=int(m[2]), second=0, microsecond=0)
        if end <= now:
            end += timedelta(days=1)
        return int((end - now).total_seconds())
    m = re.fullmatch(r"(?:(\d{1,2}) ?(?:saat|sa|s))? ?(?:(\d{1,4}) ?(?:dakika|dk|d)?)?", s)
    if not m or not (m[1] or m[2]):
        return None
    sec = int(m[1] or 0) * 3600 + int(m[2] or 0) * 60
    return sec if 0 < sec <= 86400 else None


def sure_yaz(sec):
    sec = max(0, math.ceil(sec))
    h, m, sn = sec // 3600, sec // 60 % 60, sec % 60
    return f"{h}:{m:02d}:{sn:02d}" if h else f"{m:02d}:{sn:02d}"


# ---------------------------------------------------------------- veri

@dataclass
class Task:
    title: str
    id: str = ""
    note: str = ""
    date: str = ""        # ISO
    time: str = ""        # SS:DD
    tag: str = ""
    important: bool = False
    repeat: str = ""
    done_at: str = ""     # ISO tarih-saat
    created: str = ""
    notified: bool = False
    next_id: str = ""     # tekrar eden işin bir sonraki kopyası
    timer_end: float = 0    # sayaç çalışıyorsa bitiş anı (epoch)
    timer_left: float = 0   # sayaç duraklatıldıysa kalan saniye
    timer_total: float = 0
    timer_warned: int = 0   # en son hangi dakikada uyarıldı (10 ya da 5)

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
        """Şu an verilmesi gereken 'x dakika kaldı' uyarısı; yoksa 0."""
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
        self.tasks = []
        self.recovered = False
        old = Path(GLib.get_user_data_dir()) / "ufuk" / "tasks.json"  # uygulamanın ilk adı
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
                    t.day, t.done_day  # bozuk tarih varsa burada yakala
            except (ValueError, KeyError, TypeError, AttributeError):
                # Okunamayan dosyanın üstüne yazma, kenara al.
                self.path.rename(self.path.with_suffix(f".bozuk-{datetime.now():%Y%m%d%H%M%S}.json"))
                self.tasks, self.recovered = [], True

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"version": 1, "tasks": [asdict(t) for t in self.tasks]}, f,
                      ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.path)

    def get(self, tid):
        return next((t for t in self.tasks if t.id == tid), None)

    def set_done(self, t, done):
        if done == t.done:
            return
        if done:
            t.done_at = datetime.now().isoformat(timespec="seconds")
            t.clear_timer()
            if t.repeat:
                today = date.today()
                base = d = t.day or today
                i = 0
                while d <= max(today, base):
                    i += 1
                    d = (ay_ekle(base, i) if t.repeat == "monthly" else
                         base + timedelta(days=i * (7 if t.repeat == "weekly" else 1)))
                nxt = Task(t.title, note=t.note, date=d.isoformat(), time=t.time, tag=t.tag,
                           important=t.important, repeat=t.repeat)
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
        return (t.date or "9999", not t.important, t.time or "99:99", t.created)

    def open(self):
        return sorted((t for t in self.tasks if not t.done), key=self.key)

    def today_open(self):
        iso = date.today().isoformat()
        return sorted((t for t in self.tasks if not t.done and t.date and t.date <= iso),
                      key=lambda t: (t.date == iso, *self.key(t)))

    def today_done(self):
        td = date.today()
        return sorted((t for t in self.tasks if t.done and t.done_day == td),
                      key=lambda t: t.done_at, reverse=True)


# ---------------------------------------------------------------- manzara

def _rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def _mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


#        ilerleme  gök üst     gök orta    ufuk       güneş      uzak tepe  yakın tepe  siluet
PHASES = [
    (0.00, "#2B74AB", "#6FAFD0", "#F7DDB5", "#FFF3CF", "#8FB3C4", "#5E8DA6", "#274B66"),
    (0.45, "#2C6A9F", "#8FAEBE", "#FFCF8C", "#FFE3A0", "#A3A3B0", "#6F7F99", "#2B4260"),
    (0.78, "#43407F", "#C2607F", "#FFB066", "#FFD08A", "#9A5B84", "#5E4478", "#2C2450"),
    (1.00, "#10183F", "#26336F", "#5A6BAF", "#FFC27A", "#35427F", "#222C5E", "#0E1433"),
]
PHASES = [(p[0], *map(_rgb, p[1:])) for p in PHASES]


def phase(p):
    for a, b in zip(PHASES, PHASES[1:]):
        if p <= b[0]:
            t = (p - a[0]) / (b[0] - a[0])
            return [_mix(x, y, t) for x, y in zip(a[1:], b[1:])]
    return list(PHASES[-1][1:])


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


class Sky(Gtk.Widget):
    """Bugünkü işlerin ne kadarı bittiyse güneş o kadar alçalır."""

    HEIGHT = 236

    def __init__(self):
        super().__init__(hexpand=True)
        self.set_size_request(-1, self.HEIGHT)
        self.p = 0.0
        self.ground = _rgb("#F1F5F9")
        rnd = random.Random(11)
        self.stars = [(rnd.random(), rnd.random() ** 1.3 * 0.62, rnd.uniform(0.6, 1.5),
                       rnd.uniform(0.45, 1)) for _ in range(80)]
        self.anim = Adw.TimedAnimation.new(
            self, 0, 0, 1300, Adw.CallbackAnimationTarget.new(self._step))
        self.anim.set_easing(Adw.Easing.EASE_IN_OUT_CUBIC)

    def _step(self, v):
        self.p = v
        self.queue_draw()

    def set_progress(self, p):
        if abs(self.anim.get_value_to() - p) < 1e-6:
            return
        self.anim.pause()
        self.anim.set_value_from(self.p)
        self.anim.set_value_to(p)
        self.anim.play()

    def set_ground(self, color):
        self.ground = _rgb(color)
        self.queue_draw()

    def do_snapshot(self, snap):
        w, h = self.get_width(), self.get_height()
        if w > 0 and h > 0:
            cr = snap.append_cairo(Graphene.Rect().init(0, 0, w, h))
            self.draw(cr, w, h)

    @staticmethod
    def ridge(x, base, amp, freq, ph):
        # Piksel tabanlı: geniş pencerede tepeler gerilmez, manzara uzar.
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
        p = self.p
        top, mid, low, sun, far, near, ink = phase(p)
        night = smooth(0.80, 1.0, p)

        g = cairo.LinearGradient(0, 0, 0, h * 0.86)
        g.add_color_stop_rgb(0, *top)
        g.add_color_stop_rgb(0.28, *_mix(top, mid, 0.22))
        g.add_color_stop_rgb(0.66, *mid)
        g.add_color_stop_rgb(1, *low)
        cr.set_source(g)
        cr.paint()

        if night > 0:
            for sx, sy, r, a in self.stars:
                if sx * w < 300 and 30 < sy * h < 146:  # başlığın arkası temiz kalsın
                    continue
                cr.set_source_rgba(1, 1, 1, a * night)
                cr.arc(sx * w, sy * h, r, 0, math.tau)
                cr.fill()

        # Güneş
        t = min(1, p / 0.94)
        x, y = w * (0.80 - 0.16 * t), h * (0.40 + 0.56 * t ** 1.35)
        glow = cairo.RadialGradient(x, y, 12, x, y, 130)
        glow.add_color_stop_rgba(0, *sun, 0.62 * (1 - night))
        glow.add_color_stop_rgba(0.4, *sun, 0.20 * (1 - night))
        glow.add_color_stop_rgba(1, *sun, 0)
        cr.set_source(glow)
        cr.paint()
        cr.set_source_rgb(*sun)
        cr.arc(x, y, 25, 0, math.tau)
        cr.fill()

        # Hilal
        if night > 0:
            mx, my = w * 0.76, h * (0.62 - 0.24 * night)
            cr.push_group()
            cr.set_source_rgb(1, 0.96, 0.86)
            cr.arc(mx, my, 21, 0, math.tau)
            cr.fill()
            cr.set_operator(cairo.OPERATOR_DEST_OUT)
            cr.arc(mx - 10, my - 5, 18.5, 0, math.tau)
            cr.fill()
            cr.pop_group_to_source()
            cr.paint_with_alpha(night)

        self.fill_ridge(cr, w, h, (h * 0.76, 17, 0.0125, 0.6), far)
        self.fill_ridge(cr, w, h, (h * 0.85, 12, 0.0170, 2.6), near)

        # Ön tepe listenin zeminiyle aynı renk: manzara listeye karışır.
        front = (h * 0.945, 8, 0.0115, 4.4)
        for tx, s in ((w - 158, 1.0), (w - 143, 0.68), (w - 60, 0.82), (34, 0.9), (52, 1.2), (72, 0.7)):
            self.tree(cr, tx, self.ridge(tx, *front) + 3, s, ink)
        hx = w - 112
        self.house(cr, hx, self.ridge(hx, *front) + 4, ink, smooth(0.86, 1.0, p))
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


# ---------------------------------------------------------------- stil

LIGHT = dict(ground="#F1F5F9", ink="#1B2A41", soft="#54657D", line="#D9E1EA", field="#FFFFFF",
             hover="#E5ECF3", accent="#C4560A", fill="#F09A2E", tick="#3A1E00", late="#B8283F", red="#D3162F",
             chip="#FFE7C6", chipink="#6B3300", pop="#FFFFFF", ring="#8494A8")
DARK = dict(ground="#1A2040", ink="#EDF0FB", soft="#A9B3D6", line="#2E3763", field="#262E57",
            hover="#232A50", accent="#FFB65C", fill="#FFB65C", tick="#33200A", late="#FF97A3", red="#FF6374",
            chip="#4A3A4C", chipink="#FFD9A6", pop="#262E57", ring="#7480AF")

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

.day { font-family: "Bricolage Grotesque", "Adwaita Sans", "Cantarell", sans-serif;
       font-weight: 700; font-size: 41px; letter-spacing: -1px; color: white; }
.status { font-size: 16px; font-weight: 600; color: white; }
.clock { font-family: "Bricolage Grotesque", "Adwaita Sans", "Cantarell", sans-serif; font-weight: 700;
         font-size: 24px; color: white; font-feature-settings: "tnum"; }

.tab { background: none; box-shadow: none; border-radius: 9px; padding: 5px 10px; min-height: 26px;
       color: $soft; font-weight: 600; }
.tab:hover { background: $hover; }
.tab:checked { color: $ink; background: none; }
.tab .bar { min-height: 3px; border-radius: 3px; background: transparent; transition: background 180ms; }
.tab:checked .bar { background: $fill; }
.tab .n { color: $soft; font-weight: 500; font-feature-settings: "tnum"; }

list.tasks { background: none; }
list.tasks > row { padding: 0; margin: 0; border-radius: 12px; background: none; transition: background 140ms; }
list.tasks > row.task:hover { background: $hover; }
.group { font-family: "Bricolage Grotesque", "Adwaita Sans", "Cantarell", sans-serif;
         font-size: 17px; font-weight: 700; color: $ink; }
.title { font-size: 16px; color: $ink; }
.meta { font-size: 13.5px; color: $soft; }
.meta.late { color: $late; font-weight: 600; }
.meta.tag { color: $accent; font-weight: 600; }
.finished .title { color: $soft; text-decoration: line-through; }
button.bang { background: none; box-shadow: none; padding: 0; min-width: 34px; min-height: 34px;
    border-radius: 99px; font-size: 21px; font-weight: 800; color: $soft; opacity: 0; transition: opacity 140ms; }
row:hover button.bang, button.bang:focus-visible { opacity: .55; }
button.bang.on, row:hover button.bang.on { color: $red; opacity: 1; }
button.bang:hover { background: alpha($red, .13); color: $red; opacity: 1; }
button.countdown { background: $chip; color: $chipink; box-shadow: none; border-radius: 9px; padding: 3px 9px;
    min-height: 24px; font-size: 14.5px; font-weight: 700; font-feature-settings: "tnum"; }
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
        font-size: 13.5px; font-weight: 600; box-shadow: none; }
.chip:hover { background: mix($chip, $fill, .35); }
.empty-title { font-family: "Bricolage Grotesque", "Adwaita Sans", "Cantarell", sans-serif;
               font-size: 22px; font-weight: 700; color: $ink; }
.empty-body { font-size: 15px; color: $soft; }
.note { background: $field; border-radius: 12px; padding: 12px; }
.note text { background: none; }
"""
# libadwaita 1.6+ sistem vurgu rengini değişkenden okur.
CSS_VARS = """
:root { --accent-bg-color: $fill; --accent-fg-color: $tick; --accent-color: $accent; }
"""


def css_for(tok):
    s = CSS + (CSS_VARS if Gtk.get_minor_version() >= 16 else "")
    return re.sub(r"\$(\w+)", lambda m: tok[m[1]], s)


# ---------------------------------------------------------------- X11

def x11_state(xid, state, on):
    """Pencere yöneticisinden bir _NET_WM_STATE ister."""
    import ctypes as C

    class Msg(C.Structure):
        _fields_ = [("type", C.c_int), ("serial", C.c_ulong), ("send_event", C.c_int),
                    ("display", C.c_void_p), ("window", C.c_ulong), ("message_type", C.c_ulong),
                    ("format", C.c_int), ("data", C.c_long * 5), ("pad", C.c_long * 24)]

    try:
        x = C.CDLL("libX11.so.6")
    except OSError:
        return
    x.XOpenDisplay.restype = C.c_void_p
    x.XOpenDisplay.argtypes = [C.c_char_p]
    x.XInternAtom.restype = C.c_ulong
    x.XInternAtom.argtypes = [C.c_void_p, C.c_char_p, C.c_int]
    x.XDefaultRootWindow.restype = C.c_ulong
    x.XDefaultRootWindow.argtypes = [C.c_void_p]
    x.XSendEvent.argtypes = [C.c_void_p, C.c_ulong, C.c_int, C.c_long, C.c_void_p]
    x.XCloseDisplay.argtypes = [C.c_void_p]
    x.XSync.argtypes = [C.c_void_p, C.c_int]
    dpy = x.XOpenDisplay(None)
    if not dpy:
        return
    atom = lambda n: x.XInternAtom(dpy, n.encode(), 0)  # noqa: E731
    ev = Msg(33, 0, 1, dpy, xid, atom("_NET_WM_STATE"), 32, (C.c_long * 5)(int(on), atom(state), 0, 1, 0))
    x.XSendEvent(dpy, x.XDefaultRootWindow(dpy), 0, (1 << 19) | (1 << 20), C.byref(ev))
    x.XSync(dpy, 0)
    x.XCloseDisplay(dpy)


# ---------------------------------------------------------------- arayüz

def label(text, *classes, **kw):
    w = Gtk.Label(label=text, xalign=0, **kw)
    for c in classes:
        w.add_css_class(c)
    return w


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
        if t.important:
            self.check.add_css_class("important")
        self.check.update_property([Gtk.AccessibleProperty.LABEL], [t.title])
        self.check.connect("toggled", lambda c: win.on_toggle(self, c.get_active()))
        box.append(self.check)

        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1, hexpand=True,
                      valign=Gtk.Align.CENTER, margin_top=10, margin_bottom=11, margin_start=4)
        col.append(label(t.title, "title", wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR))
        meta = Gtk.Box(spacing=12)
        today = date.today()
        late = t.day and not t.done and t.day < today
        when = []
        if t.date and (show_date or late):
            when.append(tarih_yaz(t.day, today))
        if t.time:
            when.append(t.time)
        if when:
            meta.append(label(" ".join(when), "meta", *(["late"] if late else [])))
        if t.repeat:
            meta.append(label(TEKRAR[t.repeat], "meta"))
        if t.tag and show_tag:
            meta.append(label(f"#{t.tag}", "meta", "tag", ellipsize=Pango.EllipsizeMode.END))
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
            self.countdown.set_tooltip_text("Duraklat" if t.timer_end else "Sürdür")
            box.append(self.countdown)
            self.update_countdown()
        if not t.done:
            bang = Gtk.Button(label="!", valign=Gtk.Align.CENTER,
                              tooltip_text="Önemi kaldır" if t.important else "Önemli yap")
            bang.add_css_class("bang")
            if t.important:
                bang.add_css_class("on")
            bang.connect("clicked", lambda *_: win.toggle_important(t))
            box.append(bang)
        self.set_child(box)

        rc = Gtk.GestureClick(button=Gdk.BUTTON_SECONDARY)
        rc.connect("pressed", lambda _g, _n, x, y: win.task_menu(self, x, y))
        self.add_controller(rc)
        lp = Gtk.GestureLongPress(touch_only=True)
        lp.connect("pressed", lambda _g, x, y: win.task_menu(self, x, y))
        self.add_controller(lp)

        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self._key, win)
        self.add_controller(keys)

    def update_countdown(self):
        if self.countdown:
            left = self.task.remaining
            self.count_lbl.set_label(sure_yaz(left))
            if self.task.timer_end and left <= 300:
                self.countdown.add_css_class("last")

    def _key(self, _c, val, _code, state, win):
        if val == Gdk.KEY_Menu or (val == Gdk.KEY_F10 and state & Gdk.ModifierType.SHIFT_MASK):
            win.task_menu(self, 60, self.get_height() / 2)
            return True
        if val == Gdk.KEY_Delete:
            win.delete(self.task)
            return True
        return False


class EditDialog(Adw.Dialog):
    def __init__(self, win, t):
        super().__init__(title="İşi düzenle", content_width=440)
        self.win, self.t = win, t
        self.day = t.day

        page = Adw.PreferencesPage()
        g1 = Adw.PreferencesGroup()
        self.title_row = Adw.EntryRow(title="İş", text=t.title)
        self.tag_row = Adw.EntryRow(title="Etiket", text=t.tag)
        g1.add(self.title_row)
        g1.add(self.tag_row)
        page.add(g1)

        g2 = Adw.PreferencesGroup()
        self.date_row = Adw.ActionRow(title="Tarih")
        self.clear = Gtk.Button(icon_name="edit-clear-symbolic", valign=Gtk.Align.CENTER,
                                tooltip_text="Tarihi kaldır")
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
        self.time_row = Adw.EntryRow(title="Saat (ör. 15:30)", text=t.time)
        self.time_row.connect("changed", lambda *_: self.time_row.remove_css_class("error"))
        self.rep_row = Adw.ComboRow(title="Tekrar", model=Gtk.StringList.new(list(TEKRAR.values())))
        self.rep_row.set_selected(list(TEKRAR).index(t.repeat) if t.repeat in TEKRAR else 0)
        self.imp_row = Adw.SwitchRow(title="Önemli", active=t.important)
        for r in (self.date_row, self.time_row, self.rep_row, self.imp_row):
            g2.add(r)
        page.add(g2)

        g3 = Adw.PreferencesGroup(title="Not")
        self.note = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, height_request=84, accepts_tab=False)
        self.note.add_css_class("note")
        self.note.get_buffer().set_text(t.note)
        g3.add(self.note)
        page.add(g3)

        g4 = Adw.PreferencesGroup()
        rm = Gtk.Button(label="Sil", halign=Gtk.Align.CENTER)
        rm.add_css_class("destructive-action")
        rm.add_css_class("pill")
        rm.connect("clicked", self.remove)
        g4.add(rm)
        page.add(g4)

        bar = Adw.HeaderBar(show_end_title_buttons=False, show_start_title_buttons=False)
        cancel = Gtk.Button(label="Vazgeç")
        cancel.connect("clicked", lambda *_: self.close())
        save = Gtk.Button(label="Kaydet")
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
        self.pick.set_label(tarih_yaz(d) if d else "Seç")
        self.clear.set_visible(d is not None)

    def remove(self, *_):
        self.close()
        self.win.delete(self.t)

    def save(self, *_):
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
        rep = list(TEKRAR)[self.rep_row.get_selected()]
        day = self.day or (date.today() if time or rep else None)
        iso = day.isoformat() if day else ""
        t = self.t
        if (iso, time) != (t.date, t.time):
            t.notified = False
        buf = self.note.get_buffer()
        t.title, t.date, t.time, t.repeat = title, iso, time, rep
        t.tag = re.sub(r"\s+", "-", self.tag_row.get_text().strip().lstrip("#"))
        t.important = self.imp_row.get_active()
        t.note = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False).strip()
        self.win.store.save()
        self.close()
        self.win.refresh()


class Window(Adw.ApplicationWindow):
    VIEWS = [("today", "Bugün"), ("tomorrow", "Yarın"), ("soon", "Yakında"), ("all", "Tümü"), ("done", "Bitenler")]

    def __init__(self, app):
        super().__init__(application=app, title="Alaca", default_width=500, default_height=720)
        self.set_size_request(400, 480)
        self.add_css_class("alaca")
        self.store = app.store
        self.view = "today"
        self.ignore = set()
        self.pending = 0
        self.last_day = date.today()

        # Manzara ve başlık
        self.sky = Sky()
        bar = Adw.HeaderBar(show_title=False, valign=Gtk.Align.START)
        bar.add_css_class("skybar")
        menu = Gio.Menu()
        pin = Gio.Menu()
        pin.append("Her zaman üstte", "win.above")
        pin.append("Sabitle (tüm çalışma alanlarında)", "win.sticky")
        menu.append_section(None, pin)
        rest = Gio.Menu()
        menu.append_section(None, rest)
        menu, root = rest, menu
        menu.append("Bitenleri temizle", "win.clear-done")
        menu.append("Klavye kısayolları", "win.shortcuts")
        menu.append("Alaca hakkında", "win.about")
        bar.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=root,
                                    primary=True, tooltip_text="Menü"))
        self.search_btn = Gtk.ToggleButton(icon_name="system-search-symbolic", tooltip_text="Ara (Ctrl+F)")
        bar.pack_end(self.search_btn)
        self.day_lbl = label("", "day")
        self.status_lbl = label("", "status")
        head = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin_start=22, margin_end=22,
                       margin_top=36, valign=Gtk.Align.START)
        self.clock_lbl = label("", "clock")
        head.append(self.day_lbl)
        head.append(self.clock_lbl)
        head.append(self.status_lbl)
        top = Gtk.Overlay(child=self.sky)
        hc = Adw.Clamp(child=head, maximum_size=680, tightening_threshold=680, valign=Gtk.Align.START,
                       can_target=False)
        top.add_overlay(hc)
        top.add_overlay(bar)

        # Görünümler
        tabs = Gtk.Box(spacing=2, margin_start=12, margin_end=12, margin_top=2, margin_bottom=2)
        self.tabs = {}
        first = None
        for key, name in self.VIEWS:
            b = Gtk.ToggleButton(group=first)
            first = first or b
            col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            line = Gtk.Box(spacing=6)
            n = label("", "n")
            line.append(label(name))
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

        self.search = Gtk.SearchEntry(placeholder_text="İşlerde, notlarda ve etiketlerde ara",
                                      margin_start=20, margin_end=20, margin_bottom=6, margin_top=4)
        self.search.connect("search-changed", lambda *_: self.refresh())
        self.search.connect("stop-search", lambda *_: self.search_btn.set_active(False))
        rev = Gtk.Revealer(child=self.search)
        self.search_btn.connect("toggled", self.on_search_toggle, rev)

        # Liste
        self.list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, margin_start=12, margin_end=12,
                                margin_bottom=16)
        self.list.add_css_class("tasks")
        self.list.connect("row-activated",
                          lambda _l, r: isinstance(r, TaskRow) and EditDialog(self, r.task).present(self))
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

        # Yeni iş
        self.entry = Gtk.Text(hexpand=True, placeholder_text="Yarın 15:30 dişçi #sağlık")
        self.entry.update_property([Gtk.AccessibleProperty.LABEL], ["Yeni iş"])
        self.entry.connect("changed", self.on_typing)
        self.entry.connect("activate", self.add)
        self.add_btn = Gtk.Button(icon_name="list-add-symbolic", tooltip_text="Ekle", sensitive=False,
                                  valign=Gtk.Align.CENTER)
        self.add_btn.add_css_class("add")
        self.add_btn.connect("clicked", self.add)
        comp = Gtk.Box(spacing=8)
        comp.add_css_class("composer")
        comp.append(self.entry)
        comp.append(self.add_btn)
        self.chips = Gtk.Box(spacing=6, margin_bottom=8)
        strip = Gtk.ScrolledWindow(child=self.chips, hscrollbar_policy=Gtk.PolicyType.EXTERNAL,
                                   vscrollbar_policy=Gtk.PolicyType.NEVER, hexpand=True)
        self.chip_rev = Gtk.Revealer(child=strip, transition_type=Gtk.RevealerTransitionType.SLIDE_UP)
        bottom = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin_start=16, margin_end=16,
                         margin_top=6, margin_bottom=16)
        bottom.append(self.chip_rev)
        bottom.append(comp)

        main = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.toasts = Adw.ToastOverlay(child=self.stack, vexpand=True)
        for w in (top, self.clamp(tabs), self.clamp(rev), self.toasts, self.clamp(bottom)):
            main.append(w)
        self.set_content(main)

        for name, fn in (("clear-done", self.clear_done), ("about", self.about),
                         ("shortcuts", self.shortcuts), ("undo", self.undo),
                         ("new", lambda *_: self.entry.grab_focus()),
                         ("find", lambda *_: self.search_btn.set_active(not self.search_btn.get_active()))):
            a = Gio.SimpleAction.new(name, None)
            a.connect("activate", fn)
            self.add_action(a)
        for i, (key, _n) in enumerate(self.VIEWS):
            a = Gio.SimpleAction.new(f"view{i + 1}", None)
            a.connect("activate", lambda *_a, k=key: self.tabs[k][0].set_active(True))
            self.add_action(a)

        for name, fn in (("t-important", self.toggle_important), ("t-postpone", self.postpone),
                         ("t-pause", self.toggle_timer), ("t-more", self.more_time),
                         ("t-clear", self.clear_timer), ("t-custom", self.custom_timer),
                         ("t-edit", lambda t: EditDialog(self, t).present(self)), ("t-delete", self.delete)):
            a = Gio.SimpleAction.new(name, GLib.VariantType("s"))
            a.connect("activate", lambda _a, v, f=fn: self.with_task(v.get_string(), f))
            self.add_action(a)
        a = Gio.SimpleAction.new("t-timer", GLib.VariantType("(si)"))
        a.connect("activate", lambda _a, v: self.with_task(v[0], lambda t: self.set_timer(t, v[1] * 60)))
        self.add_action(a)
        self.settings = load_settings()
        for key in ("above", "sticky"):
            a = Gio.SimpleAction.new_stateful(key, None, GLib.Variant("b", self.settings[key]))
            a.connect("activate", self.on_pin)
            self.add_action(a)
        self.connect("map", lambda *_: GLib.timeout_add(250, self.apply_pin))
        self.connect("close-request", self.on_close)
        self.menu_pop = None
        self.alarms = {}       # iş kimliği -> açık pencere
        self.bell = None
        self.bell_until = 0

        self.undos = []
        self.tabs["today"][0].set_active(True)
        self.entry.grab_focus()
        if self.store.recovered:
            self.toasts.add_toast(Adw.Toast(title="Kayıt dosyası okunamadı, yedeği saklandı", timeout=0))
        GLib.timeout_add(1000, self.tick)

    @staticmethod
    def clamp(w):
        return Adw.Clamp(child=w, maximum_size=680, tightening_threshold=680)

    # --- liste

    def show_view(self, key):
        self.view = key
        self.refresh()
        self.scroll.get_vadjustment().set_value(0)
        self.on_typing()

    def refresh(self):
        s, today = self.store, date.today()
        op, done = s.today_open(), s.today_done()
        self.clock_lbl.set_label(f"{datetime.now():%H:%M}")
        self.day_lbl.set_label(f"{today.day} {AYLAR[today.month - 1]}")
        g = GUNLER[today.weekday()]
        if op:
            st = f"{g}, {len(op)} iş kaldı"
        elif done:
            st = f"{g}, bugünün işleri bitti"
        else:
            st = f"{g}, bugün için iş yok"
        self.status_lbl.set_label(st)
        total = len(op) + len(done)
        self.sky.set_progress(len(done) / total if total else 0.0)

        opened = s.open()
        soon = [t for t in opened if t.day and t.day > today]
        tmr = [t for t in soon if t.day == today + timedelta(days=1)]
        for k, n in (("today", len(op)), ("tomorrow", len(tmr)), ("soon", len(soon)), ("all", len(opened))):
            self.tabs[k][1].set_label(str(n) if n else "")

        groups = []  # (başlık, işler, tarih göster, etiket göster)
        q = fold(self.search.get_text().strip()) if self.search_btn.get_active() else ""
        if q:
            hit = [t for t in opened + sorted((t for t in s.tasks if t.done), key=lambda t: t.done_at,
                                              reverse=True)
                   if q in fold(f"{t.title} {t.note} #{t.tag}")]
            groups = [("", hit, True, True)]
        elif self.view == "today":
            groups = [("", op, False, True), ("Bugün bitenler", done, False, True)]
        elif self.view == "tomorrow":
            groups = [("", tmr, False, True)]
        elif self.view == "soon":
            for d in sorted({t.date for t in soon}):
                dd = date.fromisoformat(d)
                name = tarih_yaz(dd, today)
                if name not in GUNLER and name != "Yarın":
                    name += f" {GUNLER[dd.weekday()]}"
                groups.append((name, [t for t in soon if t.date == d], False, True))
        elif self.view == "all":
            tags = sorted({t.tag for t in opened if t.tag}, key=fold)
            rest = [t for t in opened if not t.tag]
            groups = [(f"#{tag}", [t for t in opened if t.tag == tag], True, False) for tag in tags]
            groups.append(("Etiketsiz" if tags else "", rest, True, True))
        else:
            al = sorted((t for t in s.tasks if t.done), key=lambda t: t.done_at, reverse=True)
            for d in dict.fromkeys(t.done_day for t in al):
                groups.append((tarih_yaz(d, today), [t for t in al if t.done_day == d], False, True))

        self.close_menu()
        self.list.remove_all()
        shown = 0
        for name, items, sd, st in groups:
            if not items:
                continue
            if name:
                r = Gtk.ListBoxRow(activatable=False, selectable=False, focusable=False)
                r.set_child(label(name, "group", margin_start=12, margin_top=18 if shown else 10,
                                  margin_bottom=4))
                self.list.append(r)
            for t in items:
                self.list.append(TaskRow(self, t, sd, st))
                shown += 1
        if not shown:
            title, body = {
                "today": ("Bugün için iş yok", "Aşağıya yaz, Enter’a bas. Tarih, saat ve #etiketi kendisi ayırır."),
                "tomorrow": ("Yarın için iş yok", "Buraya yazdığın iş yarına eklenir."),
                "soon": ("İleri tarihli iş yok", "Yazarken “cuma” ya da “3 ocak” demen yeterli."),
                "all": ("Listen boş", "Aklındaki ilk işi aşağıya yaz."),
                "done": ("Henüz biten iş yok", "Tamamladığın işler burada günlere göre durur."),
            }[self.view] if not q else ("Sonuç yok", "Başka bir kelime dene.")
            self.empty_t.set_label(title)
            self.empty_b.set_label(body)
        self.stack.set_visible_child_name("list" if shown else "empty")

    def on_toggle(self, row, active):
        t = row.task
        self.store.set_done(t, active)
        (row.add_css_class if active else row.remove_css_class)("finished")
        # Manzarayı hemen oynat, satırı kısa bir an yerinde bırak.
        op, dn = len(self.store.today_open()), len(self.store.today_done())
        self.sky.set_progress(dn / (op + dn) if op + dn else 0.0)
        if self.pending:
            GLib.source_remove(self.pending)
        self.pending = GLib.timeout_add(520, self._settle)

    def _settle(self):
        self.pending = 0
        self.refresh()
        return False

    # --- ekleme

    def defaults(self):
        today = date.today()
        return {"today": today, "tomorrow": today + timedelta(days=1), "soon": today + timedelta(days=1)}.get(self.view)

    def on_typing(self, *_):
        text = self.entry.get_text()
        if not text.strip():
            self.ignore.clear()
        title, f = cozumle(text, ignore=self.ignore)
        self.add_btn.set_sensitive(bool(title))
        while child := self.chips.get_first_child():
            self.chips.remove(child)
        items = []
        if "date" in f:
            items.append(("date", tarih_yaz(f["date"])))
        if "time" in f:
            items.append(("time", f["time"]))
        if "repeat" in f:
            items.append(("repeat", TEKRAR[f["repeat"]]))
        if "tag" in f:
            items.append(("tag", f"#{f['tag']}"))
        if "important" in f:
            items.append(("important", "Önemli"))
        for kind, txt in items:
            b = Gtk.Button(tooltip_text="Böyle algılama, metinde bırak")
            box = Gtk.Box(spacing=5)
            box.append(Gtk.Label(label=txt))
            box.append(Gtk.Image(icon_name="window-close-symbolic", pixel_size=12))
            b.set_child(box)
            b.add_css_class("chip")
            b.connect("clicked", self.drop_chip, kind)
            self.chips.append(b)
        self.chip_rev.set_reveal_child(bool(items))

    def drop_chip(self, _b, kind):
        self.ignore.add(kind)
        self.on_typing()
        self.entry.grab_focus_without_selecting()

    def add(self, *_):
        title, f = cozumle(self.entry.get_text(), ignore=self.ignore)
        if not title:
            return
        d = f.get("date") or self.defaults()
        t = Task(title, date=d.isoformat() if d else "", time=f.get("time", ""), tag=f.get("tag", ""),
                 important=f.get("important", False), repeat=f.get("repeat", ""))
        # Saati çoktan geçmiş işi eklerken hemen bildirim gönderme.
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
            where = tarih_yaz(d, today) if d else "Tümü"
            self.toasts.add_toast(Adw.Toast(title=f"Eklendi: {where}", timeout=3))
        self.entry.grab_focus()

    # --- silme ve geri alma

    def delete(self, t):
        if t in self.store.tasks:
            self._remove([t], f"“{t.title}” silindi")

    def clear_done(self, *_):
        done = [t for t in self.store.tasks if t.done]
        if done:
            self._remove(done, f"{len(done)} biten iş silindi")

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
        self.toasts.add_toast(Adw.Toast(title=text, button_label="Geri al", action_name="win.undo",
                                        timeout=6, use_markup=False))

    def undo(self, *_):
        if self.undos:
            self.undos.pop()()
            self.store.save()
            self.refresh()

    # --- sağ tık menüsü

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
            a.append_item(item("Önemi kaldır" if t.important else "Önemli yap", "t-important"))
            later = t.day and t.day > date.today()
            a.append_item(item("Bir gün ertele" if later else "Yarına ertele", "t-postpone"))
            menu.append_section(None, a)
            b = Gio.Menu()
            if t.has_timer:
                b.append_item(item("Sayacı duraklat" if t.timer_end else "Sayacı sürdür", "t-pause"))
                b.append_item(item("5 dakika ekle", "t-more"))
                b.append_item(item("Sayacı kaldır", "t-clear"))
            else:
                sub = Gio.Menu()
                for m in (10, 15, 25, 45, 60):
                    sub.append_item(item("1 saat" if m == 60 else f"{m} dakika", "t-timer", "(si)", (t.id, m)))
                sub.append_item(item("Başka bir süre…", "t-custom"))
                b.append_submenu("Süre ver", sub)
            menu.append_section(None, b)
        c = Gio.Menu()
        c.append_item(item("Düzenle", "t-edit"))
        c.append_item(item("Sil", "t-delete"))
        menu.append_section(None, c)

        self.close_menu()
        pop = Gtk.PopoverMenu.new_from_model(menu)
        pop.set_parent(row)
        pop.set_has_arrow(False)
        pop.set_halign(Gtk.Align.START)
        r = Gdk.Rectangle()
        r.x, r.y, r.width, r.height = int(x), int(y), 1, 1
        pop.set_pointing_to(r)

        # Seçilen eylem popover kapandıktan sonra çalışır; hemen koparırsak kaybolur.
        def closed(p):
            GLib.timeout_add(200, lambda: self.menu_pop is p and self.close_menu())
        pop.connect("closed", closed)
        self.menu_pop = pop
        pop.popup()

    def toggle_important(self, t):
        t.important = not t.important
        self.store.save()
        self.refresh()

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
        self.toasts.add_toast(Adw.Toast(title=f"“{t.title}” ertelendi: {tarih_yaz(t.day)}", timeout=6,
                                        button_label="Geri al", action_name="win.undo", use_markup=False))

    # --- sayaç ve zil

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
        e = Gtk.Entry(placeholder_text="40 ya da 17:30", activates_default=True)
        d = Adw.AlertDialog(heading="Süre ver", body="Dakika yaz ya da ne zaman biteceğini söyle.", extra_child=e)
        d.add_response("no", "Vazgeç")
        d.add_response("ok", "Başlat")
        d.set_response_appearance("ok", Adw.ResponseAppearance.SUGGESTED)
        d.set_default_response("ok")
        d.set_close_response("no")
        d.set_response_enabled("ok", False)
        e.connect("changed", lambda *_: d.set_response_enabled("ok", sure_coz(e.get_text()) is not None))

        def done(_d, resp):
            sec = sure_coz(e.get_text())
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
                n = Gio.Notification.new(f"{m} dakika kaldı")
                n.set_body(t.title)
                n.set_priority(Gio.NotificationPriority.HIGH)
                self.get_application().send_notification(f"{t.id}-sayac", n)
        if changed:
            self.store.save()
            self.refresh()
        row = self.list.get_first_child()
        while row:
            if isinstance(row, TaskRow):
                row.update_countdown()
            row = row.get_next_sibling()
        if self.alarms and clock.time() < self.bell_until and (not self.bell or self.bell.poll() is not None):
            self.play()

    def play(self):
        here = Path(__file__).resolve().parent
        wav = next((p for p in (here / "data" / "zil.wav", Path("/usr/share/alaca/zil.wav")) if p.exists()), None)
        cmd = next((c for c in ("pw-play", "paplay", "aplay") if shutil.which(c)), None)
        if wav and cmd:
            self.bell = subprocess.Popen([cmd, str(wav)], stdin=subprocess.DEVNULL,
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            Gdk.Display.get_default().beep()

    def ring(self, t, silent=False):
        n = Gio.Notification.new("Süre doldu")
        n.set_body(t.title)
        n.set_priority(Gio.NotificationPriority.URGENT)
        v = GLib.Variant("s", t.id)
        n.add_button_with_target("Sustur", "app.alarm-stop", v)
        n.add_button_with_target("5 dakika daha", "app.alarm-more", v)
        n.add_button_with_target("Bitti", "app.alarm-done", v)
        self.get_application().send_notification(f"{t.id}-sayac", n)
        if silent:  # süre, uygulama kapalıyken çoktan dolmuş
            return
        d = Adw.AlertDialog(heading="Süre doldu", body=t.title)
        d.add_response("stop", "Sustur")
        d.add_response("more", "5 dakika daha")
        d.add_response("done", "Bitti")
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
        self.get_application().withdraw_notification(f"{tid}-sayac")
        d = self.alarms.pop(tid, None)
        if d:
            d.force_close()
        if not self.alarms and self.bell and self.bell.poll() is None:
            self.bell.terminate()

    def on_close(self, *_):
        # Sayaç çalışırken pencere kapanırsa gizlen, zil yine çalsın.
        if any(t.timer_end and not t.done for t in self.store.tasks):
            self.set_visible(False)
            n = Gio.Notification.new("Sayaç arka planda sürüyor")
            n.set_body("Süre dolunca Alaca kendisi açılır.")
            self.get_application().send_notification("arka-plan", n)
            return True
        return False

    # --- üstte tutma ve sabitleme

    def on_pin(self, action, _p):
        key, on = action.get_name(), not action.get_state().get_boolean()
        if on and not self.x11_id() and not os.environ.get("DISPLAY"):
            self.toasts.add_toast(Adw.Toast(title="Bu masaüstünde XWayland yok, sabitlenemiyor"))
            return
        action.set_state(GLib.Variant("b", on))
        self.settings[key] = on
        save_settings(self.settings)
        if self.x11_id():
            self.apply_pin()
            GLib.timeout_add(300, self.apply_pin)  # bazen ilk istek kaçabiliyor
        elif on:
            app = self.get_application()
            app.restart = True
            app.quit()

    def x11_id(self):
        s = self.get_surface()
        return s.get_xid() if s and hasattr(s, "get_xid") else 0

    def apply_pin(self):
        xid = self.x11_id()
        if xid:
            x11_state(xid, "_NET_WM_STATE_ABOVE", self.settings["above"])
            x11_state(xid, "_NET_WM_STATE_STICKY", self.settings["sticky"])
        return False

    # --- diğer

    def on_search_toggle(self, b, rev):
        rev.set_reveal_child(b.get_active())
        if b.get_active():
            self.search.grab_focus()
        else:
            self.search.set_text("")
            self.entry.grab_focus()
        self.refresh()

    def tick(self):
        now = datetime.now()
        self.clock_lbl.set_label(f"{now:%H:%M}")
        self.tick_timers()
        if now.date() != self.last_day:
            self.last_day = now.date()
            self.refresh()
        hit = False
        for t in self.store.tasks:
            if (not t.done and not t.notified and t.time and t.date == now.date().isoformat()
                    and t.time <= f"{now:%H:%M}"):
                n = Gio.Notification.new(t.title)
                n.set_body(f"Bugün {t.time}" + (f"\n{t.note}" if t.note else ""))
                n.set_priority(Gio.NotificationPriority.HIGH)
                self.get_application().send_notification(t.id, n)
                t.notified = hit = True
        if hit:
            self.store.save()
        return True

    def shortcuts(self, *_):
        page = Adw.PreferencesPage()
        g = Adw.PreferencesGroup()
        for name, keys in (("Yeni iş", "Ctrl N"), ("Ara", "Ctrl F"), ("Silineni geri al", "Ctrl Shift Z"),
                           ("Görünüm değiştir", "Alt 1–5"), ("Seçili işin menüsü", "Shift F10"),
                           ("Seçili işi sil", "Delete"), ("Çık", "Ctrl Q")):
            r = Adw.ActionRow(title=name)
            r.add_suffix(label(keys, "meta"))
            g.add(r)
        page.add(g)
        h = Adw.PreferencesGroup(title="Yazarken")
        for ex, mean in (("yarın, cuma, haftaya salı, 3 ocak, 5 gün sonra", "Tarih"),
                         ("15:30, saat 9", "Saat"), ("her gün, her hafta, her ay, her pazartesi", "Tekrar"),
                         ("#okul", "Etiket"), ("!", "Önemli")):
            h.add(Adw.ActionRow(title=mean, subtitle=ex))
        page.add(h)
        v = Adw.ToolbarView(content=page)
        v.add_top_bar(Adw.HeaderBar())
        Adw.Dialog(title="Klavye kısayolları", content_width=420, child=v).present(self)

    def about(self, *_):
        Adw.AboutDialog(application_name="Alaca", application_icon=APP_ID, version=VERSION,
                        comments="İşlerin bittikçe güneş batar. Hepsi bitince evin ışığı yanar.",
                        license_type=Gtk.License.MIT_X11).present(self)


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)
        self.store = self.win = None
        self.restart = False
        self.css = Gtk.CssProvider()

    def do_startup(self):
        Adw.Application.do_startup(self)
        self.store = Store()
        if "X11" in type(Gdk.Display.get_default()).__name__:
            # Pencere yüzeyi oluşmadan yüklenmeli, yoksa get_xid görünmez.
            gi.require_version("GdkX11", "4.0")
            from gi.repository import GdkX11  # noqa: F401
        here = Path(__file__).resolve().parent
        Gtk.IconTheme.get_for_display(Gdk.Display.get_default()).add_search_path(str(here / "data"))
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), self.css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.get_style_manager().connect("notify::dark", self.restyle)
        self.restyle()
        q = Gio.SimpleAction.new("quit", None)
        q.connect("activate", lambda *_: self.quit())
        self.add_action(q)
        for resp in ("stop", "more", "done"):
            a = Gio.SimpleAction.new(f"alarm-{resp}", GLib.VariantType("s"))
            a.connect("activate", lambda _a, v, x=resp: self.win and self.win.answer(v.get_string(), x))
            self.add_action(a)
        for act, key in (("app.quit", "<Ctrl>q"), ("win.new", "<Ctrl>n"), ("win.find", "<Ctrl>f"),
                         ("win.undo", "<Ctrl><Shift>z"), *((f"win.view{i}", f"<Alt>{i}") for i in range(1, 6))):
            self.set_accels_for_action(act, [key])

    def restyle(self, *_):
        tok = DARK if self.get_style_manager().get_dark() else LIGHT
        self.css.load_from_string(css_for(tok))
        for w in self.get_windows():
            w.sky.set_ground(tok["ground"])

    def do_activate(self):
        win = self.win
        if not win:
            win = self.win = Window(self)
            win.connect("destroy", lambda *_: setattr(self, "win", None))
            win.sky.set_ground((DARK if self.get_style_manager().get_dark() else LIGHT)["ground"])
        win.present()
        win.tick()


if __name__ == "__main__":
    GLib.set_prgname(APP_ID)
    GLib.set_application_name("Alaca")
    app = App()
    code = app.run(sys.argv)
    if app.restart:  # hep üstte / sabitle açıldı: X11 ile yeniden başla
        if FORCED_X11:
            os.environ.pop("GDK_BACKEND", None)
        os.execv(sys.executable, [sys.executable, os.path.abspath(__file__)])
    sys.exit(code)
