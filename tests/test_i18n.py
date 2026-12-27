import sys
from datetime import date, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import i18n

SAT = date(2026, 12, 26)
D = lambda m, d, y=2026: date(y, m, d)  # noqa: E731
CASES = {
    "en": [
        ("Tomorrow 15:30 dentist #health !", "dentist", dict(date=D(12, 27), time="15:30", tag="health", important=True)),
        ("call mom at 9", "call mom", dict(date=SAT, time="09:00")),
        ("gym 3pm", "gym", dict(date=SAT, time="15:00")), ("lunch 12:15 am", "lunch", dict(date=SAT, time="00:15")),
        ("rent on friday", "rent", dict(date=D(1, 1, 2027))), ("next tuesday class", "class", dict(date=D(12, 29))),
        ("January 3rd birthday", "birthday", dict(date=D(1, 3, 2027))), ("3 jan party", "party", dict(date=D(1, 3, 2027))),
        ("in 5 days bill", "bill", dict(date=D(12, 31))), ("in 2 weeks trip", "trip", dict(date=D(1, 9, 2027))),
        ("every monday 9:00 standup", "standup", dict(date=D(12, 28), time="09:00", repeat="weekly")),
        ("water plants daily", "water plants", dict(date=SAT, repeat="daily")),
        ("day after tomorrow bread", "bread", dict(date=D(12, 28))),
        ("march in the parade", "march in the parade", {}), ("fix may bug", "fix may bug", {}),
        ("look at 9gag", "look at 9gag", {}), ("buy 2 marbles", "buy 2 marbles", {}),
        ("release 2.0.1", "release 2.0.1", {}), ("ship 2026-12-31", "ship", dict(date=D(12, 31)))],
    "tr": [
        ("Yarın 15:30 dişçi #sağlık", "dişçi", dict(date=D(12, 27), time="15:30", tag="sağlık")),
        ("YARIN İŞ görüşmesi !", "İŞ görüşmesi", dict(date=D(12, 27), important=True)),
        ("cuma günü kira", "kira", dict(date=D(1, 1, 2027))), ("3 ocak doğum günü", "doğum günü", dict(date=D(1, 3, 2027))),
        ("haftaya salı ders", "ders", dict(date=D(12, 29))), ("saat 9'da ara", "ara", dict(date=SAT, time="09:00")),
        ("saat 15.30 toplantı", "toplantı", dict(date=SAT, time="15:30")),
        ("her pazartesi 9:00 spor", "spor", dict(date=D(12, 28), time="09:00", repeat="weekly")),
        ("5 gün sonra fatura", "fatura", dict(date=D(12, 31))), ("pazara git", "pazara git", {}),
        ("28.12 sınav", "sınav", dict(date=D(12, 28))), ("sürüm 2.0.1 yayınla", "sürüm 2.0.1 yayınla", {}),
        ("her gün su iç", "su iç", dict(date=SAT, repeat="daily")), ("öbür gün ekmek", "ekmek", dict(date=D(12, 28))),
        ("saatini tamir et", "saatini tamir et", {}), ("31 şubat x", "31 şubat x", {}), ("Wow!! süt al", "Wow!! süt al", {})],
    "de": [
        ("Morgen 15:30 Zahnarzt #gesundheit !", "Zahnarzt", dict(date=D(12, 27), time="15:30", tag="gesundheit", important=True)),
        ("übermorgen Brot", "Brot", dict(date=D(12, 28))), ("am Freitag Miete", "Miete", dict(date=D(1, 1, 2027))),
        ("nächsten Dienstag Kurs", "Kurs", dict(date=D(12, 29))), ("3. Januar Geburtstag", "Geburtstag", dict(date=D(1, 3, 2027))),
        ("5. März Steuer", "Steuer", dict(date=D(3, 5, 2027))), ("in 5 Tagen Rechnung", "Rechnung", dict(date=D(12, 31))),
        ("in 2 Wochen Reise", "Reise", dict(date=D(1, 9, 2027))), ("um 9 anrufen", "anrufen", dict(date=SAT, time="09:00")),
        ("9 Uhr Sport", "Sport", dict(date=SAT, time="09:00")), ("heute 15.30 Uhr Treffen", "Treffen", dict(date=SAT, time="15:30")),
        ("jeden Montag Training", "Training", dict(date=D(12, 28), repeat="weekly")),
        ("täglich Wasser trinken", "Wasser trinken", dict(date=SAT, repeat="daily")),
        ("28.12. Prüfung", "Prüfung", dict(date=D(12, 28))), ("Morgenmantel kaufen", "Morgenmantel kaufen", {}),
        ("Straße fegen", "Straße fegen", {})],
    "ru": [
        ("Завтра 15:30 стоматолог #здоровье !", "стоматолог", dict(date=D(12, 27), time="15:30", tag="здоровье", important=True)),
        ("послезавтра хлеб", "хлеб", dict(date=D(12, 28))), ("в пятницу аренда", "аренда", dict(date=D(1, 1, 2027))),
        ("во вторник урок", "урок", dict(date=D(12, 29))), ("в следующую среду врач", "врач", dict(date=D(12, 30))),
        ("3 января день рождения", "день рождения", dict(date=D(1, 3, 2027))), ("5 мая парад", "парад", dict(date=D(5, 5, 2027))),
        ("через 5 дней счёт", "счёт", dict(date=D(12, 31))), ("через неделю поездка", "поездка", dict(date=D(1, 2, 2027))),
        ("позвонить в 9 часов", "позвонить", dict(date=SAT, time="09:00")),
        ("каждый понедельник спорт", "спорт", dict(date=D(12, 28), repeat="weekly")),
        ("каждую пятницу уборка", "уборка", dict(date=D(1, 1, 2027), repeat="weekly")),
        ("ежедневно пить воду", "пить воду", dict(date=SAT, repeat="daily")),
        ("завтрак приготовить", "завтрак приготовить", {})],
}
bad = 0
for code, cases in CASES.items():
    i18n.lang = code
    for text, title, want in cases:
        got = i18n.parse(text, SAT)
        if got != (title, want):
            bad += 1
            print("FAIL", code, repr(text), got)
for code, text, title, want in (
        ("en", "urgent call the bank", "call the bank", dict(urgent=True)), ("en", "pay rent !!", "pay rent", dict(urgent=True)),
        ("en", "pay rent !", "pay rent", dict(important=True)), ("tr", "Acil faturayı öde", "faturayı öde", dict(urgent=True)),
        ("tr", "acil yarın 9:00 doktor !", "doktor", dict(urgent=True, important=True, date=D(12, 27), time="09:00")),
        ("tr", "aciliyet listesi", "aciliyet listesi", {}), ("de", "Dringend Arzt anrufen", "Arzt anrufen", dict(urgent=True)),
        ("ru", "Срочно оплатить счёт", "оплатить счёт", dict(urgent=True))):
    i18n.lang = code
    if i18n.parse(text, SAT) != (title, want):
        bad += 1
        print("FAIL urgent", text, i18n.parse(text, SAT))
i18n.lang = "ru"
assert i18n.tasks_left("Суббота", 5, 2) == "Суббота, осталось 5 дел, 2 срочных"
GOALS = {
    "en": [("Go running 3x every week", "Go running", dict(target=3, period="week", repeat=True)),
           ("gym 3 times a week", "gym", dict(target=3, period="week", repeat=True)), ("take a week off", "take a week off", {}),
           ("Read 12 books this year", "Read 12 books", dict(target=12, period="year")),
           ("Learn German next year", "Learn German", dict(period="year", next=True)), ("Finish thesis", "Finish thesis", {}),
           ("Plan 2027", "Plan 2027", {}), ("Pass B1 exam this month", "Pass B1 exam", dict(period="month"))],
    "tr": [("Her hafta 3 kez koşu", "koşu", dict(target=3, period="week", repeat=True)),
           ("Haftada 3 kez spor", "spor", dict(target=3, period="week", repeat=True)),
           ("Bu yıl 12 kitap oku", "12 kitap oku", dict(target=12, period="year")),
           ("Gelecek yıl B1 sınavı", "B1 sınavı", dict(period="year", next=True)), ("Ayda ile buluş", "Ayda ile buluş", {}),
           ("bu ay tezi bitir", "tezi bitir", dict(period="month")), ("ayda 2 kere sinema", "sinema", dict(target=2, period="month", repeat=True))],
    "de": [("Jede Woche 3x laufen", "laufen", dict(target=3, period="week", repeat=True)),
           ("3 mal pro Woche Sport", "Sport", dict(target=3, period="week", repeat=True)),
           ("Dieses Jahr 12 Bücher lesen", "12 Bücher lesen", dict(target=12, period="year")),
           ("Nächsten Monat umziehen", "umziehen", dict(period="month", next=True)), ("Monatskarte kaufen", "Monatskarte kaufen", {})],
    "ru": [("Каждую неделю 3 раза бегать", "бегать", dict(target=3, period="week", repeat=True)),
           ("спорт 3 раза в неделю", "спорт", dict(target=3, period="week", repeat=True)),
           ("В этом году прочитать 12 книг", "прочитать 12 книг", dict(target=12, period="year")),
           ("В следующем году сдать экзамен", "сдать экзамен", dict(period="year", next=True)),
           ("в этом месяце переехать", "переехать", dict(period="month"))],
}
for code, cases in GOALS.items():
    i18n.lang = code
    for text, title, want in cases:
        got = i18n.parse_goal(text)
        if got != (title, want):
            bad += 1
            print("FAIL goal", code, repr(text), got)
i18n.lang = "en"
NOW = datetime(2026, 12, 26, 13, 40)
for text, sec in (("40", 2400), ("40 dk", 2400), ("40 min", 2400), ("1 saat 20 dk", 4800), ("1 hour 20 min", 4800),
                  ("1 Std 20 Minuten", 4800), ("1 час 20 минут", 4800), ("2 h", 7200), ("17:30", 13800),
                  ("13:00", 84000), ("25:10", None), ("", None), ("abc", None), ("0", None)):
    if i18n.duration(text, NOW) != sec:
        bad += 1
        print("FAIL duration", text, i18n.duration(text, NOW))
for en, row in i18n.T.items():
    assert len(row) == 3 and all(row), en
    for s in row:
        assert sorted(__import__("re").findall(r"{\w+}", s)) == sorted(__import__("re").findall(r"{\w+}", en)), (en, s)
for sys_langs, want in ((["de_DE.UTF-8", "de", "C"], "de"), (["fr_FR", "fr"], "en"), (["C"], "en"), (["ru"], "ru")):
    assert i18n.pick("", sys_langs) == want
assert i18n.pick("tr", ["de"]) == "tr"
print("FAILED" if bad else "ok", sum(map(len, [*CASES.values(), *GOALS.values()])), "sentences,", len(i18n.T), "strings")
sys.exit(bool(bad))
