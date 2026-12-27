# SPDX-License-Identifier: MIT
"""The report: everything finished and every goal, as an A4 PDF."""

import math
from dataclasses import dataclass, field
from datetime import date, datetime

import cairo
import gi

gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Pango, PangoCairo  # noqa: E402

import goals as gl  # noqa: E402
import i18n  # noqa: E402
from i18n import _  # noqa: E402

W, H = 595.28, 841.89  # A4 in points
LEFT, RIGHT, BOTTOM = 52, W - 52, H - 62
INK, SOFT, SUN, TICK, RED, LINE = ((0.106, 0.165, 0.255), (0.33, 0.396, 0.49), (0.941, 0.604, 0.18),
                                   (0.227, 0.118, 0), (0.827, 0.086, 0.184), (0.85, 0.88, 0.92))


@dataclass
class Data:
    first: date
    last: date
    done: dict = field(default_factory=dict)       # day -> finished tasks, newest day first
    reached: list = field(default_factory=list)
    running: list = field(default_factory=list)
    missed: list = field(default_factory=list)
    open: list = field(default_factory=list)
    tags: list = field(default_factory=list)       # (tag, how many), most first

    @property
    def finished(self):
        return sum(map(len, self.done.values()))

    @property
    def empty(self):
        return not (self.done or self.reached or self.running or self.missed or self.open)


def collect(store, period=None, today=None):
    """period is week, month or year for the current one, None for everything so far."""
    today = today or date.today()
    since = gl.start_of(period, today) if period else date.min
    fits = lambda d: d is not None and since <= d <= today  # noqa: E731
    tasks = sorted((t for t in store.tasks if t.done and fits(t.done_day)), key=lambda t: t.done_at)
    out = Data(since, today)
    for d in sorted({t.done_day for t in tasks}, reverse=True):
        out.done[d] = [t for t in tasks if t.done_day == d]
    count = {}
    for t in tasks:
        if t.tag:
            count[t.tag] = count.get(t.tag, 0) + 1
    out.tags = sorted(count.items(), key=lambda x: (-x[1], i18n.fold(x[0])))
    for g in sorted(store.goals, key=lambda g: (g.start, g.created), reverse=True):
        if g.done:
            if fits(g.done_day or min(g.last, today)):
                out.reached.append(g)
        elif g.place(today) == "now":
            out.running.append(g)
        elif g.place(today) == "past" and g.last >= since:
            out.missed.append(g)
    out.open = store.open()
    if not period:
        starts = [t.done_day for t in tasks] + [
            g.done_day or datetime.fromisoformat(g.created).date() for g in out.reached + out.running + out.missed]
        out.first = min([*starts, today])
    return out


class Writer:
    def __init__(self, path, sky, made):
        self.made, self.sky = made, sky
        self.surface = cairo.PDFSurface(str(path), W, H)
        self.surface.set_metadata(cairo.PDF_METADATA_TITLE, f"Alaca: {_('Report')}")
        self.cr = cairo.Context(self.surface)
        self.page, self.y = 1, 0
        self.head = '"Onest ExtraBold", Onest' if i18n.lang == "ru" else "Bricolage Grotesque, Bricolage Grotesque 14pt"

    def layout(self, text, size, bold=False, head=False, width=None):
        lay = PangoCairo.create_layout(self.cr)
        d = Pango.FontDescription()
        d.set_family((self.head.replace('"', "") + ", " if head else "") + "Adwaita Sans, Inter, Cantarell, Ubuntu, Segoe UI, Sans")
        d.set_weight(Pango.Weight.BOLD if bold else Pango.Weight.NORMAL)
        d.set_absolute_size(size * Pango.SCALE)
        lay.set_font_description(d)
        lay.set_text(text, -1)
        if width:
            lay.set_width(int(width * Pango.SCALE))
            lay.set_wrap(Pango.WrapMode.WORD_CHAR)
        return lay

    def show(self, lay, x, y, color):
        self.cr.set_source_rgb(*color)
        self.cr.move_to(x, y)
        PangoCairo.show_layout(self.cr, lay)
        w, h = lay.get_pixel_size()
        return w, h

    def text(self, text, x, y, size, color=INK, **kw):
        return self.show(self.layout(text, size, **kw), x, y, color)

    def footer(self):
        self.text(f"Alaca, {long_day(self.made)}", LEFT, H - 42, 9, SOFT)
        lay = self.layout(str(self.page), 9)
        self.show(lay, RIGHT - lay.get_pixel_size()[0], H - 42, SOFT)

    def room(self, need):
        if self.y + need > BOTTOM:
            self.footer()
            self.cr.show_page()
            self.page += 1
            self.y = 56

    def close(self):
        self.footer()
        self.surface.finish()

    # --- pieces

    def cover(self, title, sub):
        cr, high = self.cr, 176
        cr.save()
        cr.rectangle(0, 0, W, high)
        cr.clip()
        self.sky(cr, int(W) + 1, high)
        cr.restore()
        self.text(title, LEFT, 34, 34, (1, 1, 1), bold=True, head=True)
        self.text(sub, LEFT, 80, 13, (1, 1, 1), bold=True)
        self.y = high + 18

    def heading(self, text, count=None, after=40):
        self.room(34 + after)
        self.y += 14
        w, h = self.text(text, LEFT, self.y, 17, bold=True, head=True)
        if count is not None:
            self.text(str(count), LEFT + w + 9, self.y + 4, 12, SOFT)
        self.y += h + 6

    def mark(self, kind, x, y):
        """done, open, urgent or missed; drawn, so no font has to know the sign"""
        cr = self.cr
        cr.set_line_width(1.2)
        cr.new_path()
        cr.arc(x + 6, y + 8, 5.4, 0, math.tau)
        if kind == "done":
            cr.set_source_rgb(*SUN)
            cr.fill()
            cr.set_source_rgb(*TICK)
            cr.set_line_width(1.4)
            cr.move_to(x + 3.6, y + 8.1)
            cr.line_to(x + 5.4, y + 9.9)
            cr.line_to(x + 8.6, y + 6.2)
        else:
            cr.set_source_rgb(*(RED if kind == "urgent" else SOFT))
        cr.stroke()

    def row(self, kind, title, small="", right="", share=None):
        r = self.layout(right, 10)
        lay = self.layout(title, 11.5, width=RIGHT - LEFT - 24 - (r.get_pixel_size()[0] + 14 if right else 0))
        h = lay.get_pixel_size()[1]
        sub = self.layout(small, 9.5, width=RIGHT - LEFT - 24) if small else None
        sh = sub.get_pixel_size()[1] + 1 if sub else 0
        bar = 8 if share is not None else 0
        self.room(h + sh + bar + 9)
        self.mark(kind, LEFT, self.y - 0.5)
        self.show(lay, LEFT + 24, self.y, INK)
        if right:
            self.show(r, RIGHT - r.get_pixel_size()[0], self.y + 1.5, SOFT)
        self.y += h
        if sub:
            self.show(sub, LEFT + 24, self.y + 1, SOFT)
            self.y += sh
        if share is not None:
            self.bar(share, LEFT + 24, self.y + 4, 180)
            self.y += bar
        self.y += 8

    def bar(self, share, x, y, width):
        cr = self.cr
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_width(3.4)
        cr.set_source_rgb(*LINE)
        cr.move_to(x + 2, y)
        cr.line_to(x + width, y)
        cr.stroke()
        if share > 0:
            cr.set_source_rgb(*SUN)
            cr.move_to(x + 2, y)
            cr.line_to(x + 2 + (width - 2) * min(1, share), y)
            cr.stroke()
        cr.set_line_cap(cairo.LINE_CAP_BUTT)

    def day(self, text):
        self.room(50)
        self.y += 7
        self.y += self.text(text, LEFT, self.y, 11.5, bold=True)[1] + 6


def long_day(d):
    return f"{i18n.day_month(d)}{',' if i18n.lang == 'en' else ''} {d.year}"


def write(path, data, store, sky, made=None):
    """sky(cr, width, height) paints the picture on the first page."""
    made = made or datetime.now().date()
    p = Writer(path, sky, made)
    p.cover(_("Report"), long_day(data.first) if data.first == data.last else f"{long_day(data.first)} – {long_day(data.last)}")

    lay = p.layout(i18n.summary(data.finished, len(data.reached)), 15, bold=True, width=RIGHT - LEFT)
    p.y += p.show(lay, LEFT, p.y, INK)[1] + 4
    if data.tags:
        lay = p.layout("   ".join(f"#{t} {n}" for t, n in data.tags[:12]), 10.5, width=RIGHT - LEFT)
        p.y += p.show(lay, LEFT, p.y, SOFT)[1] + 4

    def goal(g, kind, right=""):
        small = [i18n.span(g.period, g.first, g.last)]
        if g.target > 1:
            small.append(_("{n} of {of}", n=g.count, of=g.target))
        run = gl.streak(store.goals, g) if g.repeat else 0
        if run > 1 and g.done:
            small.append(i18n.in_a_row(run, g.period))
        p.row(kind, g.title, "   ".join(small), right, None if g.done or g.target == 1 else g.count / g.target)

    if data.reached:
        p.heading(_("Goals reached"), len(data.reached))
        for g in data.reached:
            goal(g, "done", long_day(g.done_day) if g.done_day else "")
    if data.running:
        p.heading(_("Goals in progress"), len(data.running))
        for g in data.running:
            goal(g, "open", i18n.days_left((g.last - data.last).days + 1))
    if data.missed:
        p.heading(_("Goals not reached"), len(data.missed))
        for g in data.missed:
            goal(g, "missed")
    if data.done:
        p.heading(_("Finished tasks"), data.finished, after=70)
        for d, tasks in data.done.items():
            p.day(f"{i18n.weekday(d)}, {long_day(d)}")
            for t in tasks:
                at = f"{datetime.fromisoformat(t.done_at):%H:%M}"
                p.row("done", t.title, right=f"#{t.tag}   {at}" if t.tag else at)
    if data.open:
        p.heading(_("Still open"), len(data.open))
        for t in data.open:
            small = [x for x in (_("Urgent") if t.urgent else "", f"#{t.tag}" if t.tag else "") if x]
            when = " ".join(x for x in (i18n.when(t.day, data.last) if t.day else "", t.time) if x)
            p.row("urgent" if t.urgent else "open", t.title, "   ".join(small), when)
    p.close()
    return p.page
