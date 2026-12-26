# SPDX-License-Identifier: MIT
"""Goals for a week, a month or a year. No GTK in here, so it is easy to test."""

import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta

PERIODS = ("week", "month", "year")


def start_of(period, day, offset=0):
    """First day of the period around `day`; offset 1 is the one after it."""
    if period == "week":
        return day - timedelta(days=day.weekday()) + timedelta(weeks=offset)
    if period == "month":
        m = day.year * 12 + day.month - 1 + offset
        return date(m // 12, m % 12 + 1, 1)
    return date(day.year + offset, 1, 1)


def end_of(period, start):
    return start_of(period, start, 1) - timedelta(days=1)


@dataclass
class Goal:
    title: str
    period: str = "week"
    start: str = ""       # ISO, first day of the period
    target: int = 1       # how many times
    count: int = 0
    repeat: bool = False  # comes back every period
    note: str = ""
    id: str = ""
    series: str = ""      # the same for every copy of a repeating goal; tasks point to it
    done_at: str = ""
    created: str = ""

    def __post_init__(self):
        self.id = self.id or uuid.uuid4().hex
        self.series = self.series or self.id
        self.created = self.created or datetime.now().isoformat(timespec="seconds")
        self.start = self.start or start_of(self.period, date.today()).isoformat()
        if self.period not in PERIODS:
            raise ValueError(self.period)
        self.target, self.count = max(1, int(self.target)), max(0, int(self.count))

    @property
    def first(self):
        return date.fromisoformat(self.start)

    @property
    def last(self):
        return end_of(self.period, self.first)

    @property
    def done(self):
        return self.count >= self.target

    @property
    def done_day(self):
        return datetime.fromisoformat(self.done_at).date() if self.done_at else None

    def set_count(self, n):
        self.count = max(0, n)
        if not self.done:
            self.done_at = ""
        elif not self.done_at:
            self.done_at = datetime.now().isoformat(timespec="seconds")

    def place(self, today):
        """past, now or next, seen from today"""
        return "past" if self.last < today else "next" if self.first > today else "now"


def roll(goals, today):
    """Brings repeating goals into the current period. True if something was added."""
    latest = {}
    for g in goals:
        if g.series not in latest or g.first > latest[g.series].first:
            latest[g.series] = g
    fresh = [Goal(g.title, g.period, start_of(g.period, today).isoformat(), g.target, repeat=True,
                  note=g.note, series=g.series)
             for g in latest.values() if g.repeat and g.last < today]
    goals += fresh
    return bool(fresh)


def current(goals, series, today):
    """The copy of a goal that a finished step counts for."""
    mine = sorted((g for g in goals if g.series == series), key=lambda g: g.start)
    return next((g for g in mine if g.place(today) == "now"), mine[-1] if mine else None)


def streak(goals, goal):
    """How many periods in a row this repeating goal was reached, up to and including now."""
    reached = {g.start for g in goals if g.series == goal.series and g.done}
    n, at = int(goal.start in reached), start_of(goal.period, goal.first, -1)
    while at.isoformat() in reached:
        n, at = n + 1, start_of(goal.period, at, -1)
    return n
