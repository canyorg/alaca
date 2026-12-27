"""Collects the right things and writes a readable PDF in every language."""
import re
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import alaca as u
import report

assert not re.search(r"font-size: \d+\.\d", u.CSS), "whole pixels only, see the comment at CSS"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp())
OUT.mkdir(parents=True, exist_ok=True)
DAY = date(2026, 12, 27)
W = {"en": ("Send the report", "Finish the book", "Groceries", "Go running", "Read 12 books", "Pass the driving test", "Fix the bike", "work", "home"),
     "tr": ("Raporu gönder", "Kitabı bitir", "Alışveriş", "Koşu", "12 kitap oku", "Ehliyet sınavını geç", "Bisikleti tamir et", "iş", "ev"),
     "de": ("Bericht abschicken", "Buch fertig lesen", "Einkaufen", "Laufen gehen", "12 Bücher lesen", "Führerschein bestehen", "Fahrrad reparieren", "arbeit", "zuhause"),
     "ru": ("Отправить отчёт", "Дочитать книгу", "Купить продукты", "Пробежка", "Прочитать 12 книг", "Сдать на права", "Починить велосипед", "работа", "дом")}


def store(lang, many=1):
    a, b, c, run, books, test, bike, work, home = W[lang]
    s = u.Store(Path(tempfile.mkdtemp()) / "t.json")
    for i in range(many):
        for n, (t, tag, at) in enumerate(((a, work, "09:12"), (b, "", "21:40"), (c, home, "17:05"))):
            d = DAY - timedelta(days=i * 2 + n)
            s.tasks.append(u.Task(t, tag=tag, date=d.isoformat(), done_at=f"{d}T{at}:00"))
    s.tasks += [u.Task(a, urgent=True, date=DAY.isoformat(), time="18:00"), u.Task(c, tag=home)]
    G = u.Goal
    for w in (1, 2):
        d = date(2026, 12, 21) - timedelta(weeks=w)
        s.goals.append(G(run, "week", d.isoformat(), 3, 3, True, series="r", done_at=f"{d + timedelta(5)}T10:00:00"))
    s.goals += [G(run, "week", "2026-12-21", 3, 2, True, series="r"), G(books, "year", "2026-01-01", 12, 9),
                G(test, "month", "2026-12-01", 1, 1, done_at="2026-12-19T12:00:00"), G(bike, "week", "2026-12-14")]
    return s


for lang in W:
    u.i18n.lang = lang
    s = store(lang, 12)
    every = report.collect(s, None, DAY)
    assert every.finished == 36 and len(every.reached) == 3 and len(every.running) == 2 and len(every.missed) == 1
    assert every.first == date(2026, 12, 3) and list(every.done) == sorted(every.done, reverse=True) and every.tags[0][1] == 12
    week = report.collect(s, "week", DAY)
    assert min(week.done) >= date(2026, 12, 21) and not week.missed and not week.reached
    f = OUT / f"{lang}.pdf"
    pages = report.write(f, every, s, u.evening, DAY)
    raw = f.read_bytes()
    assert raw.startswith(b"%PDF") and pages >= 2 and len(raw) > 9000, (pages, len(raw))
    report.write(OUT / f"{lang}-week.pdf", week, s, u.evening, DAY)
empty = u.Store(Path(tempfile.mkdtemp()) / "t.json")
assert report.collect(empty, None, DAY).empty
print("ok report")
