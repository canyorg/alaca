# SPDX-License-Identifier: MIT
"""Languages: interface strings, dates and the "type it naturally" parser."""

import calendar
import re
from datetime import date, datetime, timedelta

NAMES = {"en": "English", "tr": "Türkçe", "de": "Deutsch", "ru": "Русский"}
lang = "en"

MONTHS = {
    "en": "January February March April May June July August September October November December",
    "tr": "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık",
    "de": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember",
    "ru": "января февраля марта апреля мая июня июля августа сентября октября ноября декабря",
}
DAYS = {
    "en": "Monday Tuesday Wednesday Thursday Friday Saturday Sunday",
    "tr": "Pazartesi Salı Çarşamba Perşembe Cuma Cumartesi Pazar",
    "de": "Montag Dienstag Mittwoch Donnerstag Freitag Samstag Sonntag",
    "ru": "Понедельник Вторник Среда Четверг Пятница Суббота Воскресенье",
}
MONTHS = {k: v.split() for k, v in MONTHS.items()}
DAYS = {k: v.split() for k, v in DAYS.items()}

# English text -> (Turkish, German, Russian)
T = {
    "Today": ("Bugün", "Heute", "Сегодня"),
    "Tomorrow": ("Yarın", "Morgen", "Завтра"),
    "Yesterday": ("Dün", "Gestern", "Вчера"),
    "Upcoming": ("Yakında", "Demnächst", "Скоро"),
    "All": ("Tümü", "Alle", "Все"),
    "Done": ("Bitenler", "Erledigt", "Готово"),
    "Every day": ("Her gün", "Jeden Tag", "Каждый день"),
    "Every week": ("Her hafta", "Jede Woche", "Каждую неделю"),
    "Every month": ("Her ay", "Jeden Monat", "Каждый месяц"),
    "Every year": ("Her yıl", "Jedes Jahr", "Каждый год"),
    "Never": ("Yok", "Nie", "Нет"),
    "Finished today": ("Bugün bitenler", "Heute erledigt", "Сделано сегодня"),
    "Left over: {when}": ("Yarım kaldı: {when}", "Noch offen: {when}", "Не закончено: {when}"),
    "Finished: {when}": ("Bitti: {when}", "Erledigt: {when}", "Сделано: {when}"),
    "No tag": ("Etiketsiz", "Ohne Tag", "Без тега"),
    # header
    "{day}, all done for today": ("{day}, bugünün işleri bitti", "{day}, für heute alles erledigt",
                                  "{day}, на сегодня всё сделано"),
    "{day}, nothing planned": ("{day}, bugün için iş yok", "{day}, heute steht nichts an",
                               "{day}, на сегодня дел нет"),
    # menu
    "Always on top": ("Her zaman üstte", "Immer im Vordergrund", "Поверх всех окон"),
    "Pin to all workspaces": ("Sabitle (tüm çalışma alanlarında)", "Auf allen Arbeitsflächen anheften",
                              "Закрепить на всех рабочих столах"),
    "Pin to the screen": ("Ekrana sabitle", "Am Bildschirm anheften", "Закрепить на экране"),
    "Unpin": ("Sabitlemeyi kaldır", "Lösen", "Открепить"),
    "Language": ("Dil", "Sprache", "Язык"),
    "System language": ("Sistem dili", "Systemsprache", "Язык системы"),
    "Clear finished tasks": ("Bitenleri temizle", "Erledigte löschen", "Удалить сделанные"),
    "Keyboard shortcuts": ("Klavye kısayolları", "Tastenkürzel", "Горячие клавиши"),
    "About Alaca": ("Alaca hakkında", "Über Alaca", "О программе Alaca"),
    "Menu": ("Menü", "Menü", "Меню"),
    "Search": ("Ara", "Suchen", "Поиск"),
    "Search tasks, notes and tags": ("İşlerde, notlarda ve etiketlerde ara", "Aufgaben, Notizen und Tags durchsuchen",
                                     "Искать в делах, заметках и тегах"),
    # composer
    "Tomorrow 15:30 dentist #health": ("Yarın 15:30 dişçi #sağlık", "Morgen 15:30 Zahnarzt #gesundheit",
                                       "Завтра 15:30 стоматолог #здоровье"),
    "New task": ("Yeni iş", "Neue Aufgabe", "Новое дело"),
    "Add": ("Ekle", "Hinzufügen", "Добавить"),
    "Added to {where}": ("Eklendi: {where}", "Hinzugefügt: {where}", "Добавлено: {where}"),
    "Leave this as text": ("Böyle algılama, metinde bırak", "Als Text stehen lassen", "Оставить как текст"),
    # empty states
    "Nothing for today": ("Bugün için iş yok", "Heute steht nichts an", "На сегодня дел нет"),
    "Type below and press Enter. Dates, times and #tags are picked out for you.": (
        "Aşağıya yaz, Enter’a bas. Tarih, saat ve #etiketi kendisi ayırır.",
        "Unten eintippen und Enter drücken. Datum, Uhrzeit und #Tags werden erkannt.",
        "Напишите ниже и нажмите Enter. Дата, время и #теги распознаются сами."),
    "Nothing for tomorrow": ("Yarın için iş yok", "Morgen steht nichts an", "На завтра дел нет"),
    "Tasks you type here are added to tomorrow.": (
        "Buraya yazdığın iş yarına eklenir.", "Was du hier eintippst, landet bei morgen.",
        "Дела, добавленные здесь, попадут на завтра."),
    "Nothing coming up": ("İleri tarihli iş yok", "Demnächst steht nichts an", "Предстоящих дел нет"),
    "Just write “friday” or “3 january” in the task.": (
        "Yazarken “cuma” ya da “3 ocak” demen yeterli.", "Schreib einfach „Freitag“ oder „3. Januar“ dazu.",
        "Просто напишите «в пятницу» или «3 января»."),
    "Your list is empty": ("Listen boş", "Deine Liste ist leer", "Список пуст"),
    "Write down the first thing on your mind.": (
        "Aklındaki ilk işi aşağıya yaz.", "Schreib unten auf, was dir als Erstes einfällt.",
        "Запишите ниже первое, что придёт в голову."),
    "Nothing finished yet": ("Henüz biten iş yok", "Noch nichts erledigt", "Пока ничего не сделано"),
    "Finished tasks are kept here, day by day.": (
        "Tamamladığın işler burada günlere göre durur.", "Erledigte Aufgaben stehen hier nach Tagen sortiert.",
        "Сделанные дела хранятся здесь по дням."),
    "No results": ("Sonuç yok", "Keine Treffer", "Ничего не найдено"),
    "Try another word.": ("Başka bir kelime dene.", "Versuch es mit einem anderen Wort.", "Попробуйте другое слово."),
    # task
    "Important": ("Önemli", "Wichtig", "Важно"),
    "Mark as important": ("Önemli yap", "Als wichtig markieren", "Отметить как важное"),
    "Not important": ("Önemi kaldır", "Nicht mehr wichtig", "Снять отметку «важно»"),
    "Urgent": ("Acil", "Dringend", "Срочно"),
    "Mark as urgent": ("Acil yap", "Als dringend markieren", "Отметить как срочное"),
    "Not urgent": ("Acil değil", "Nicht mehr dringend", "Снять отметку «срочно»"),
    "!! or urgent": ("!! ya da acil", "!! oder dringend", "!! или срочно"),
    "Move to tomorrow": ("Yarına ertele", "Auf morgen verschieben", "Перенести на завтра"),
    "Move by one day": ("Bir gün ertele", "Um einen Tag verschieben", "Перенести на день"),
    "Set a timer": ("Süre ver", "Timer stellen", "Поставить таймер"),
    "Other…": ("Başka bir süre…", "Andere Dauer…", "Другое время…"),
    "Pause timer": ("Sayacı duraklat", "Timer anhalten", "Приостановить таймер"),
    "Resume timer": ("Sayacı sürdür", "Timer fortsetzen", "Продолжить таймер"),
    "Add 5 minutes": ("5 dakika ekle", "5 Minuten mehr", "Добавить 5 минут"),
    "Remove timer": ("Sayacı kaldır", "Timer entfernen", "Убрать таймер"),
    "Edit": ("Düzenle", "Bearbeiten", "Изменить"),
    "Delete": ("Sil", "Löschen", "Удалить"),
    "“{title}” deleted": ("“{title}” silindi", "„{title}“ gelöscht", "«{title}» удалено"),
    "“{title}” moved: {where}": ("“{title}” ertelendi: {where}", "„{title}“ verschoben: {where}",
                                 "«{title}» перенесено: {where}"),
    "Undo": ("Geri al", "Rückgängig", "Отменить"),
    # editor
    "Edit task": ("İşi düzenle", "Aufgabe bearbeiten", "Изменить дело"),
    "Task": ("İş", "Aufgabe", "Дело"),
    "Tag": ("Etiket", "Tag", "Тег"),
    "Date": ("Tarih", "Datum", "Дата"),
    "Remove date": ("Tarihi kaldır", "Datum entfernen", "Убрать дату"),
    "Choose": ("Seç", "Wählen", "Выбрать"),
    "Time (e.g. 15:30)": ("Saat (ör. 15:30)", "Uhrzeit (z. B. 15:30)", "Время (напр. 15:30)"),
    "Time": ("Saat", "Uhrzeit", "Время"),
    "Repeat": ("Tekrar", "Wiederholen", "Повтор"),
    "Note": ("Not", "Notiz", "Заметка"),
    "Cancel": ("Vazgeç", "Abbrechen", "Отмена"),
    "Save": ("Kaydet", "Speichern", "Сохранить"),
    # timer
    "Type the minutes, or the time it should end.": (
        "Dakika yaz ya da ne zaman biteceğini söyle.", "Gib die Minuten ein oder wann Schluss ist.",
        "Введите минуты или время окончания."),
    "40 or 17:30": ("40 ya da 17:30", "40 oder 17:30", "40 или 17:30"),
    "Start": ("Başlat", "Starten", "Запустить"),
    "Time’s up": ("Süre doldu", "Zeit ist um", "Время вышло"),
    "Silence": ("Sustur", "Ausschalten", "Выключить"),
    "5 more minutes": ("5 dakika daha", "Noch 5 Minuten", "Ещё 5 минут"),
    "Task done": ("Bitti", "Erledigt", "Готово"),
    "Alaca stays in the background": ("Alaca arka planda açık", "Alaca läuft im Hintergrund weiter", "Alaca работает в фоне"),
    "Next reminder: {time}": ("Sıradaki hatırlatma: {time}", "Nächste Erinnerung: {time}", "Следующее напоминание: {time}"),
    "Could not save, is the disk full?": ("Kaydedilemedi, disk dolu olabilir", "Nicht gespeichert, ist die Festplatte voll?",
                                          "Не удалось сохранить. Возможно, диск заполнен"),
    "Show more": ("Daha fazla göster", "Mehr anzeigen", "Показать ещё"),
    "Start with the computer": ("Bilgisayarla birlikte aç", "Mit dem Rechner starten", "Запускать вместе с компьютером"),
    "Alaca opens again when the time is up.": (
        "Süre dolunca Alaca kendisi açılır.", "Alaca öffnet sich wieder, wenn die Zeit um ist.",
        "Alaca откроется снова, когда время выйдет."),
    "Pinning needs XWayland, which is missing here": (
        "Bu masaüstünde XWayland yok, sabitlenemiyor", "Dafür fehlt hier XWayland",
        "Для этого нужен XWayland, а здесь его нет"),
    "The save file could not be read, a copy was kept": (
        "Kayıt dosyası okunamadı, yedeği saklandı", "Datei nicht lesbar, Kopie wurde aufbewahrt",
        "Файл не читается, копия сохранена"),
    # report
    "Get a report": ("Rapor al", "Bericht erstellen", "Получить отчёт"),
    "Everything so far": ("Şu ana kadar hepsi", "Alles bis heute", "Всё до сегодня"),
    "Report": ("Rapor", "Bericht", "Отчёт"),
    "Goals reached": ("Ulaşılan hedefler", "Erreichte Ziele", "Достигнутые цели"),
    "Goals in progress": ("Devam eden hedefler", "Laufende Ziele", "Цели в работе"),
    "Goals not reached": ("Ulaşılamayan hedefler", "Nicht erreichte Ziele", "Недостигнутые цели"),
    "Finished tasks": ("Biten işler", "Erledigte Aufgaben", "Сделанные дела"),
    "Still open": ("Bekleyen işler", "Offene Aufgaben", "Ещё не сделано"),
    "Report saved": ("Rapor kaydedildi", "Bericht gespeichert", "Отчёт сохранён"),
    "Open": ("Aç", "Öffnen", "Открыть"),
    "Nothing to report yet": ("Raporlanacak bir şey yok", "Noch nichts zu berichten", "Пока нечего показать в отчёте"),
    "The report could not be saved": ("Rapor kaydedilemedi", "Bericht konnte nicht gespeichert werden", "Не удалось сохранить отчёт"),
    # shortcuts
    "Undo delete or move": ("Silmeyi ya da ertelemeyi geri al", "Löschen oder Verschieben rückgängig",
                            "Отменить удаление или перенос"),
    "Switch view": ("Görünüm değiştir", "Ansicht wechseln", "Сменить вид"),
    "Menu of selected task": ("Seçili işin menüsü", "Menü der gewählten Aufgabe", "Меню выбранного дела"),
    "Delete selected task": ("Seçili işi sil", "Gewählte Aufgabe löschen", "Удалить выбранное дело"),
    "Quit": ("Çık", "Beenden", "Выйти"),
    "While typing": ("Yazarken", "Beim Eintippen", "При вводе"),
    "tomorrow, friday, next tuesday, 3 january, in 5 days": (
        "yarın, cuma, haftaya salı, 3 ocak, 5 gün sonra",
        "morgen, Freitag, nächsten Dienstag, 3. Januar, in 5 Tagen",
        "завтра, в пятницу, в следующий вторник, 3 января, через 5 дней"),
    "15:30, at 9, 3pm": ("15:30, saat 9", "15:30, um 9, 9 Uhr", "15:30, в 9 часов"),
    "every day, every week, every month, every monday": (
        "her gün, her hafta, her ay, her pazartesi",
        "jeden Tag, jede Woche, jeden Monat, jeden Montag",
        "каждый день, каждую неделю, каждый месяц, каждый понедельник"),
    "#school": ("#okul", "#uni", "#учёба"),
    "The sky follows the time of day: the sun comes up at 7, and after sunset the moon and the light in the house take over.": (
        "Gökyüzü saate göre değişir: güneş 7’de doğar, batınca ay çıkar ve evin ışığı yanar.",
        "Der Himmel folgt der Uhr: Um 7 geht die Sonne auf, nach Sonnenuntergang leuchten der Mond und das Licht im Haus.",
        "Небо следует за временем суток: в 7 утра встаёт солнце, а после заката светят луна и окна дома."),
    # goals
    "Goals": ("Hedefler", "Ziele", "Цели"),
    "Week": ("Hafta", "Woche", "Неделя"),
    "Month": ("Ay", "Monat", "Месяц"),
    "Year": ("Yıl", "Jahr", "Год"),
    "Next": ("Sonraki", "Nächste", "Следующая"),
    "Plan it for the next week, month or year": (
        "Sonraki hafta, ay ya da yıl için planla", "Für die nächste Woche, den nächsten Monat oder das nächste Jahr planen",
        "Запланировать на следующую неделю, месяц или год"),
    "This week": ("Bu hafta", "Diese Woche", "Эта неделя"),
    "This month": ("Bu ay", "Dieser Monat", "Этот месяц"),
    "This year": ("Bu yıl", "Dieses Jahr", "Этот год"),
    "Next week": ("Gelecek hafta", "Nächste Woche", "Следующая неделя"),
    "Next month": ("Gelecek ay", "Nächster Monat", "Следующий месяц"),
    "Next year": ("Gelecek yıl", "Nächstes Jahr", "Следующий год"),
    "Left over": ("Yarım kalanlar", "Noch offen", "Осталось незаконченным"),
    "What do you want to have done by Sunday?": (
        "Pazara kadar neyi bitirmiş olmak istiyorsun?", "Was soll bis Sonntag geschafft sein?",
        "Что хочется успеть до воскресенья?"),
    "What should this month be about?": (
        "Bu ay neye odaklanacaksın?", "Worum soll es diesen Monat gehen?", "Чему посвятить этот месяц?"),
    "What will you be glad to have done this year?": (
        "Yıl biterken neyi başarmış olmak istersin?", "Worüber freust du dich am Jahresende?",
        "Чему вы будете рады в конце года?"),
    "Go running 3x every week": ("Her hafta 3 kez koşu", "Jede Woche 3x laufen", "Каждую неделю 3 раза бегать"),
    "New goal": ("Yeni hedef", "Neues Ziel", "Новая цель"),
    "Edit goal": ("Hedefi düzenle", "Ziel bearbeiten", "Изменить цель"),
    "Goal": ("Hedef", "Ziel", "Цель"),
    "Period": ("Süre", "Zeitraum", "Период"),
    "How many times": ("Kaç kez", "Wie oft", "Сколько раз"),
    "Done so far": ("Şimdiye kadar", "Bisher geschafft", "Уже сделано"),
    "Comes back every time": ("Her dönem tekrarla", "Jedes Mal wiederholen", "Повторять каждый раз"),
    "{n} of {of}": ("{n} / {of}", "{n} von {of}", "{n} из {of}"),
    "One more done": ("Bir tane daha yaptım", "Eins mehr geschafft", "Ещё раз сделано"),
    "One less": ("Bir azalt", "Eins weniger", "На один меньше"),
    "Not reached yet": ("Tamamlanmadı olarak işaretle", "Noch nicht erreicht", "Ещё не достигнута"),
    "Plan a step for today": ("Bugüne bir adım ekle", "Schritt für heute planen", "Запланировать шаг на сегодня"),
    "Step planned for today": ("Adımı bugün listende", "Schritt steht für heute an", "Шаг запланирован на сегодня"),
    "Carry over": ("Devam et", "Mitnehmen", "Перенести"),
    "Move to next week": ("Gelecek haftaya taşı", "Auf nächste Woche verschieben", "Перенести на следующую неделю"),
    "Move to next month": ("Gelecek aya taşı", "Auf nächsten Monat verschieben", "Перенести на следующий месяц"),
    "Move to next year": ("Gelecek yıla taşı", "Auf nächstes Jahr verschieben", "Перенести на следующий год"),
    "Bring it forward to now": ("Bu döneme al", "Auf jetzt vorziehen", "Начать сейчас"),
    "Goal reached: {title}": ("Hedefe ulaştın: {title}", "Ziel erreicht: {title}", "Цель достигнута: {title}"),
    "3x, 12 books": ("3 kez, 12 kitap", "3x, 12 Bücher", "3 раза, 12 книг"),
    "this month, every week, next year": ("bu ay, her hafta, gelecek yıl", "diesen Monat, jede Woche, nächstes Jahr",
                                          "в этом месяце, каждую неделю, в следующем году"),
}
_COL = {"tr": 0, "de": 1, "ru": 2}


def _(text, **kw):
    s = text if lang == "en" else T[text][_COL[lang]]
    return s.format(**kw) if kw else s


def ru_form(n, one, few, many):
    if n % 10 == 1 and n % 100 != 11:
        return one
    return few if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14 else many


def tasks_left(day, n, urgent=0):
    if urgent:
        more = {"en": "urgent", "tr": "acil", "de": "dringend", "ru": ru_form(urgent, "срочное", "срочных", "срочных")}[lang]
        return f"{tasks_left(day, n)}, {urgent} {more}"
    return {"en": f"{day}, {n} task{'s' * (n != 1)} left", "tr": f"{day}, {n} iş kaldı",
            "de": f"{day}, noch {n} Aufgabe{'n' * (n != 1)}",
            "ru": f"{day}, осталось {n} {ru_form(n, 'дело', 'дела', 'дел')}"}[lang]


def summary(tasks, goals):
    """First sentence of the report."""
    if not goals:
        return {"en": f"You finished {tasks} task{'s' * (tasks != 1)}.", "tr": f"{tasks} iş bitirdin.",
                "de": f"Du hast {tasks} Aufgabe{'n' * (tasks != 1)} erledigt.",
                "ru": f"Сделано: {tasks} {ru_form(tasks, 'дело', 'дела', 'дел')}."}[lang]
    if lang == "tr":
        return f"{tasks} iş bitirdin, {goals} hedefe ulaştın."
    if lang == "de":
        return (f"Du hast {tasks} Aufgabe{'n' * (tasks != 1)} erledigt und {goals} Ziel{'e' * (goals != 1)} erreicht.")
    if lang == "ru":
        return (f"Сделано: {tasks} {ru_form(tasks, 'дело', 'дела', 'дел')}. "
                f"Достигнуто: {goals} {ru_form(goals, 'цель', 'цели', 'целей')}.")
    return f"You finished {tasks} task{'s' * (tasks != 1)} and reached {goals} goal{'s' * (goals != 1)}."


def finished_deleted(n):
    return {"en": f"{n} finished task{'s' * (n != 1)} deleted", "tr": f"{n} biten iş silindi",
            "de": f"{n} erledigte Aufgabe{'n' * (n != 1)} gelöscht",
            "ru": f"Удалено: {n} {ru_form(n, 'дело', 'дела', 'дел')}"}[lang]


def minutes(n):
    if n == 60:
        return {"en": "1 hour", "tr": "1 saat", "de": "1 Stunde", "ru": "1 час"}[lang]
    return {"en": f"{n} minutes", "tr": f"{n} dakika", "de": f"{n} Minuten",
            "ru": f"{n} {ru_form(n, 'минута', 'минуты', 'минут')}"}[lang]


def minutes_left(n):
    return {"en": f"{n} minutes left", "tr": f"{n} dakika kaldı", "de": f"Noch {n} Minuten",
            "ru": f"Осталось {n} {ru_form(n, 'минута', 'минуты', 'минут')}"}[lang]


def days_left(n):
    """n counts today as well."""
    if n == 1:
        return {"en": "last day", "tr": "son gün", "de": "letzter Tag", "ru": "последний день"}[lang]
    return {"en": f"{n} days left", "tr": f"{n} gün kaldı", "de": f"noch {n} Tage",
            "ru": f"{ru_form(n, 'остался', 'осталось', 'осталось')} {n} {ru_form(n, 'день', 'дня', 'дней')}"}[lang]


def in_a_row(n, period):
    unit = {"en": {"week": "weeks", "month": "months", "year": "years"},
            "tr": {"week": "hafta", "month": "ay", "year": "yıl"},
            "de": {"week": "Wochen", "month": "Monate", "year": "Jahre"},
            "ru": {"week": ru_form(n, "неделя", "недели", "недель"), "month": ru_form(n, "месяц", "месяца", "месяцев"),
                   "year": ru_form(n, "год", "года", "лет")}}[lang][period]
    return {"en": f"{n} {unit} in a row", "tr": f"{n} {unit} üst üste", "de": f"{n} {unit} in Folge",
            "ru": f"{n} {unit} подряд"}[lang]


RU_MONTHS = "Январь Февраль Март Апрель Май Июнь Июль Август Сентябрь Октябрь Ноябрь Декабрь".split()


def span(period, a, b):
    """The dates of a period, for a heading."""
    if period == "year":
        return str(a.year)
    if period == "month":
        m = (RU_MONTHS if lang == "ru" else MONTHS[lang])[a.month - 1]
        return m if a.year == date.today().year else f"{m} {a.year}"
    if a.month == b.month:
        return {"en": f"{day_month(a)}–{b.day}", "de": f"{a.day}.–{day_month(b)}"}.get(lang, f"{a.day}–{day_month(b)}")
    return f"{day_month(a)} – {day_month(b)}"


def pick(setting, system):
    """Chosen language, else the first system language we speak, else English."""
    global lang
    lang = setting if setting in NAMES else next(
        (s[:2] for s in system if s[:2] in NAMES), "en")
    return lang


# ---------------------------------------------------------------- dates

def day_month(d):
    m = MONTHS[lang][d.month - 1]
    return {"en": f"{m} {d.day}", "de": f"{d.day}. {m}"}.get(lang, f"{d.day} {m}")


def weekday(d):
    return DAYS[lang][d.weekday()]


def when(d, today=None):
    today = today or date.today()
    diff = (d - today).days
    if diff in (0, 1, -1):
        return _({0: "Today", 1: "Tomorrow", -1: "Yesterday"}[diff])
    if 1 < diff < 7:
        return weekday(d)
    s = day_month(d)
    return s if d.year == today.year else f"{s}{',' if lang == 'en' else ''} {d.year}"


def when_long(d, today=None):
    """Group heading: adds the weekday where the date alone does not say it."""
    s = when(d, today)
    today = today or date.today()
    if (d - today).days < 7:
        return s
    return f"{weekday(d)}, {s}" if lang in ("en", "de") else f"{s} {weekday(d).lower() if lang == 'ru' else weekday(d)}"


def past_day(d, today=None):
    """Heading for finished tasks: the day, always with its weekday."""
    s = when(d, today)
    if s == _("Today"):
        return s
    if s == _("Yesterday") or lang in ("en", "de"):
        return f"{s}, {weekday(d)}" if s == _("Yesterday") else f"{weekday(d)}, {s}"
    return f"{s} {weekday(d).lower() if lang == 'ru' else weekday(d)}"


def add_month(d, n=1, day=0):
    """day: the wanted day of the month, if it is not the one of d"""
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    return date(y, m, min(day or d.day, calendar.monthrange(y, m)[1]))


# ---------------------------------------------------------------- parser

_FOLD = str.maketrans("İIıĞğÜüŞşÖöÇçÄäЁё", "iiiGgUuSsOoCcAaЕе")


def fold(s):
    """Lower-cases and drops accents without changing the length, so positions still match."""
    return "".join(c.lower() if len(c.lower()) == 1 else c for c in s.translate(_FOLD))


_RU_DAYS = ["понедельник", "вторник", "сред[ау]", "четверг", "пятниц[ау]", "суббот[ау]", "воскресенье"]
_DAY = {k: [fold(x) for x in v] for k, v in DAYS.items()}
_DAY["ru"] = _RU_DAYS
_DAY["de"][5] = "(?:samstag|sonnabend)"
_MONTH = {k: [fold(x) for x in v] for k, v in MONTHS.items()}
_MONTH["en"] = [m if len(m) < 4 else f"{m[:3]}(?:{m[3:]})?" for m in _MONTH["en"]]
_MONTH["en"][8] = "sept?(?:ember)?"

R = {
    "en": dict(
        today=r"today", tomorrow=r"tomorrow", after=r"(?:the )?day after tomorrow",
        in_n=[r"in (?P<n>\d{1,3}) (?P<u>day|week)s?", r"(?P<n>\d{1,3}) (?P<u>day|week)s? later"],
        next_day=r"(?:on )?next (?P<d>{D})", next_week=r"next week",
        weekday=r"(?:on )?(?P<d>{D})",
        md=[r"(?:on )?(?P<g>\d{1,2})(?:st|nd|rd|th)? (?:of )?(?P<m>{M})(?:,? (?P<y>\d{4}))?",
            r"(?:on )?(?P<m>{M}) (?P<g>\d{1,2})(?:st|nd|rd|th)?(?:,? (?P<y>\d{4}))?"],
        time=[r"(?:at )?(?P<h>\d{1,2})(?::(?P<n>\d{2}))? ?(?P<ap>[ap])\.?m\b\.?",
              r"(?:at )?(?P<h>\d{1,2}):(?P<n>\d{2})", r"at (?P<h>\d{1,2})"],
        every_day=r"every (?P<d>{D})", daily=r"every ?day|daily", weekly=r"every week|weekly",
        monthly=r"every month|monthly", urgent=r"urgent|asap"),
    "tr": dict(
        today=r"bugun", tomorrow=r"yarin", after=r"obur gun",
        in_n=[r"(?P<n>\d{1,3}) (?P<u>gun|hafta) sonra"],
        next_day=r"haftaya (?P<d>{D})(?: gunu)?", next_week=r"haftaya",
        weekday=r"(?P<d>{D})(?: gunu)?",
        md=[r"(?P<g>\d{1,2}) (?P<m>{M})(?: (?P<y>\d{4}))?"],
        time=[r"saat (?P<h>\d{1,2})(?:[:.](?P<n>\d{2}))?(?:'?(?:de|da|te|ta))?",
              r"(?P<h>\d{1,2}):(?P<n>\d{2})(?:'?(?:de|da|te|ta))?"],
        every_day=r"her (?P<d>{D})", daily=r"her gun", weekly=r"her hafta", monthly=r"her ay",
        urgent=r"acil(?:en)?"),
    "de": dict(
        today=r"heute", tomorrow=r"morgen", after=r"ubermorgen",
        in_n=[r"in (?P<n>\d{1,3}) (?P<u>tag|woche)(?:en|n)?"],
        next_day=r"(?:am )?nachste[nrs]? (?P<d>{D})", next_week=r"nachste woche",
        weekday=r"(?:am )?(?P<d>{D})",
        md=[r"(?:am )?(?P<g>\d{1,2})\.? (?P<m>{M})(?: (?P<y>\d{4}))?"],
        time=[r"(?:um )?(?P<h>\d{1,2})(?:[:.](?P<n>\d{2}))? uhr", r"(?:um )?(?P<h>\d{1,2}):(?P<n>\d{2})",
              r"um (?P<h>\d{1,2})"],
        every_day=r"jeden (?P<d>{D})", daily=r"jeden tag|taglich", weekly=r"jede woche|wochentlich",
        monthly=r"jeden monat|monatlich", urgent=r"dringend|eilig"),
    "ru": dict(
        today=r"сегодня", tomorrow=r"завтра", after=r"послезавтра",
        in_n=[r"через (?:(?P<n>\d{1,3}) )?(?P<u>день|дня|дней|недел[юиь])"],
        next_day=r"(?:во? )?следующ(?:ий|ую|ее) (?P<d>{D})", next_week=r"на следующей неделе",
        weekday=r"(?:во? )?(?P<d>{D})",
        md=[r"(?P<g>\d{1,2}) (?P<m>{M})(?: (?P<y>\d{4}))?"],
        time=[r"(?:в )?(?P<h>\d{1,2}):(?P<n>\d{2})", r"в (?P<h>\d{1,2}) час(?:а|ов)?", r"в (?P<h>\d{1,2})"],
        every_day=r"кажд(?:ый|ую|ое) (?P<d>{D})", daily=r"каждый день|ежедневно",
        weekly=r"каждую неделю|еженедельно", monthly=r"каждый месяц|ежемесячно",
        urgent=r"срочно"),
}


def parse(text, today=None, ignore=()):
    """'Tomorrow 15:30 dentist #health !' -> (title, {date, time, tag, important, repeat})"""
    today = today or date.today()
    r = R[lang]
    days, months = _DAY[lang], _MONTH[lang]
    dd, mm = "|".join(sorted(days, key=len, reverse=True)), "|".join(months)
    out, buf = {}, text

    def index(options, word):
        return next(i for i, o in enumerate(options) if re.fullmatch(o, word))

    def take(kind, pattern, fn):
        nonlocal buf
        if kind in ignore or kind in out:
            return
        pattern = pattern.replace("{D}", dd).replace("{M}", mm)
        for m in re.finditer(rf"(?<![\w.:/#])(?:{pattern})(?![\w/]|[.:]\d)", fold(buf)):
            val = fn(m)
            if val is not None:
                out[kind] = val
                buf = buf[:m.start()] + " " + buf[m.end():]
                return

    def upcoming(m):
        return today + timedelta(days=(index(days, m["d"]) - today.weekday()) % 7)

    def next_week(m):
        return today + timedelta(days=7 - today.weekday() + index(days, m["d"]))

    def in_n(m):
        week = m["u"][:3] in ("wee", "haf", "woc", "нед")
        return today + timedelta(days=int(m["n"] or 1) * (7 if week else 1))

    def make(day, month, year):
        try:
            d = date(int(year or today.year), int(month), int(day))
            return d if year or d >= today else d.replace(year=d.year + 1)
        except ValueError:
            return None

    def clock(m):
        g = m.groupdict()
        h, n = int(g["h"]), int(g.get("n") or 0)
        if g.get("ap"):
            if not 1 <= h <= 12:
                return None
            h = h % 12 + 12 * (g["ap"] == "p")
        return f"{h:02d}:{n:02d}" if h < 24 and n < 60 else None

    if "tag" not in ignore:
        m = re.search(r"(?<!\S)#([\w-]+)", buf)
        if m:
            out["tag"] = m[1]
            buf = buf[:m.start()] + " " + buf[m.end():]
    for kind, pattern in (("urgent", r"(?<!\S)!{2,}(?!\S)"), ("important", r"(?<!\S)!(?!\S)")):
        m = None if kind in ignore else re.search(pattern, buf)
        if m:
            out[kind] = True
            buf = buf[:m.start()] + " " + buf[m.end():]
    take("urgent", r["urgent"], lambda m: True)
    for p in r["time"]:
        take("time", p, clock)

    if "repeat" not in ignore:
        found = []
        take("repeat", r["every_day"], lambda m: (found.append(upcoming(m)), "weekly")[1])
        if found and "date" not in ignore:
            out["date"] = found[0]
        for kind in ("daily", "weekly", "monthly"):
            take("repeat", r[kind], lambda m, k=kind: k)

    take("date", r["after"], lambda m: today + timedelta(days=2))
    take("date", r["today"], lambda m: today)
    take("date", r["tomorrow"], lambda m: today + timedelta(days=1))
    for p in r["in_n"]:
        take("date", p, in_n)
    take("date", r["next_day"], next_week)
    take("date", r["next_week"], lambda m: today + timedelta(days=7))
    for p in r["md"]:
        take("date", p, lambda m: make(m["g"], index(months, m["m"]) + 1, m["y"]))
    take("date", r"(?P<y>\d{4})-(?P<m>\d{2})-(?P<g>\d{2})", lambda m: make(m["g"], m["m"], m["y"]))
    take("date", r"(?P<g>\d{1,2})\.(?P<m>\d{1,2})(?:\.(?P<y>\d{4})|\.)?", lambda m: make(m["g"], m["m"], m["y"]))
    take("date", r["weekday"], upcoming)
    if ("time" in out or "repeat" in out) and "date" not in out and "date" not in ignore:
        out["date"] = today
    return re.sub(r"\s+", " ", buf).strip(), out


# this, next, every; "loose" words such as "a week" only count next to a number of times
G = {
    "en": dict(times=r"(\d{1,3}) ?(?:x|times)", this=r"this {P}", next=r"next {P}", every=r"every {P}|{L}", loose=r"(?:a|per) {P}",
               week="week", month="month", year="year", L=("weekly", "monthly", "yearly")),
    "tr": dict(times=r"(\d{1,3}) ?(?:x|kez|kere|defa)", this=r"bu {P}", next=r"(?:gelecek|onumuzdeki|haftaya) {P}", every=r"her {P}|{L}",
               loose=r"{P}d[ae]", week="hafta", month="ay", year="(?:yil|sene)", L=("haftalik", "aylik", "yillik")),
    "de": dict(times=r"(\d{1,3}) ?-?(?:x|mal)", this=r"diese[nrs]? {P}", next=r"nachste[nrs]? {P}", every=r"jede[ns]? {P}|{L}",
               loose=r"(?:pro|die|im) {P}", week="woche", month="monat", year="jahr", L=("wochentlich", "monatlich", "jahrlich")),
    "ru": dict(times=r"(\d{1,3}) ?(?:x|х|раза?)", this=r"(?:на |в )?эт(?:ой|у|ом|от) {P}", next=r"(?:на |в )?следующ(?:ей|ем|ую|ий) {P}",
               every=r"кажд(?:ую|ый) {P}|{L}", loose=r"в {P}", week="недел[юие]", month="месяце?", year="год[у]?",
               L=("еженедельно", "ежемесячно", "ежегодно")),
}


def parse_goal(text, ignore=()):
    """'Go running 3x every week' -> ('Go running', {target, period, next, repeat})"""
    g, out, buf = G[lang], {}, text

    def take(pattern):
        nonlocal buf
        m = re.search(rf"(?<![\w.:/#])(?:{pattern})(?![\w/]|[.:]\d)", fold(buf))
        if m:
            buf = buf[:m.start()] + " " + buf[m.end():]
        return m

    if "target" not in ignore:
        m = take(g["times"])
        if m and int(m[1]) > 0:
            out["target"] = int(m[1])
    if "period" not in ignore:
        for word, extra in (("next", {"next": True}), ("this", {}), ("every", {"repeat": True}), ("loose", {"repeat": True})):
            if word == "loose" and "target" not in out:
                continue
            for i, p in enumerate(("week", "month", "year")):
                if "period" not in out and take(g[word].replace("{P}", g[p]).replace("{L}", g["L"][i])):
                    out.update(period=p, **extra)
    if "target" not in out and "target" not in ignore:
        # "Read 12 books": count to 12, and keep the words as they are
        m = re.search(r"(?<![\w.,:/#-])(\d{1,3})(?= [^\W\d])", buf)
        if m and 2 <= int(m[1]) <= 365:
            out["target"] = int(m[1])
    return re.sub(r"\s+", " ", buf).strip(), out


_HOUR = r"(?:h|hrs?|hours?|saat|sa|std|stunden?|ч|час(?:а|ов)?)\.?"
_MIN = r"(?:m|mins?|minutes?|minuten?|dk|dakika|мин|минут[аы]?)\.?"


def duration(text, now=None):
    """'40', '1 hour 20 min' or an end time '17:30' -> seconds (None if unclear)"""
    now = now or datetime.now()
    s = fold(text.strip())
    m = re.fullmatch(r"(\d{1,2})[:.](\d{2})", s)
    if m:
        if int(m[1]) > 23 or int(m[2]) > 59:
            return None
        end = now.replace(hour=int(m[1]), minute=int(m[2]), second=0, microsecond=0)
        if end <= now:
            end += timedelta(days=1)
        return int((end - now).total_seconds())
    m = re.fullmatch(rf"(?:(\d{{1,2}}) ?{_HOUR})? ?(?:(\d{{1,4}}) ?(?:{_MIN})?)?", s)
    if not m or not (m[1] or m[2]):
        return None
    sec = int(m[1] or 0) * 3600 + int(m[2] or 0) * 60
    return sec if 0 < sec <= 86400 else None
