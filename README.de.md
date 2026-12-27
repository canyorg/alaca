# Alaca

[English](README.md) | [Türkçe](README.tr.md) | **Deutsch** | [Русский](README.ru.md)

Eine Aufgabenliste unter einem Himmel, der der Uhr folgt. Um 7 geht im Osten die Sonne auf, um 19 Uhr im Westen unter. Dann kommt der Mond, und im Haus geht das Licht an.

![Morgens, abends und nachts](docs/de/day.png)

## Was Alaca kann

- **Einfach eintippen.** Aus `Freitag 18:30 Essen mit Jonas #freunde !` wird eine Aufgabe mit Datum, Uhrzeit, Tag und rotem Ausrufezeichen.
- **Ziele für Woche, Monat und Jahr.** `Jede Woche 3x laufen` zählt bis drei und beginnt nächste Woche von vorn. Plane direkt aus einem Ziel einen Schritt für heute; ist er erledigt, kommt auch das Ziel voran. Was offen bleibt, lässt sich mitnehmen.
- **Ein neuer Tag beginnt von selbst.** Um Mitternacht werden die Aufgaben von morgen zu denen von heute, Unerledigtes kommt unter *Noch offen* mit, Erledigtes wandert mit Uhrzeit nach *Erledigt*.
- **Timer.** Rechtsklick auf eine Aufgabe und 10 Minuten, eine Stunde oder ein Ende wie `17:30` wählen. 10 und 5 Minuten vorher kommt ein Hinweis, am Ende klingelt es.
- Per Rechtsklick **auf morgen verschieben** und bei Bedarf rückgängig machen.
- **Wiederholungen:** jeden Tag, jede Woche, jeden Monat.
- **Immer im Vordergrund**, unter Linux auch auf allen Arbeitsflächen.
- **Vier Sprachen:** Englisch, Türkisch, Deutsch und Russisch. Alaca folgt der Systemsprache, im Menü lässt sie sich ändern.
- **Privat.** Deine Aufgaben liegen in einer Datei auf deinem Rechner. Kein Konto, kein Internet.

![Ziele, ein Ziel eintippen, einen Schritt für heute planen](docs/de/goals.png)

![Offenes von gestern, Erledigtes mit Uhrzeit](docs/de/days.png)

![Kontextmenü, Timer, Aufgabe eintippen](docs/de/features.png)

## Installation

**Fedora 40+**

```bash
sudo dnf install https://github.com/canyorg/alaca/raw/main/dist/alaca-1.5-1.noarch.rpm
```

**Ubuntu 24.04, 25.10, 26.04**

```bash
wget https://github.com/canyorg/alaca/raw/main/dist/alaca_1.5_all.deb
sudo apt install ./alaca_1.5_all.deb
```

Ubuntu 22.04 wird nicht unterstützt: Die libadwaita dort (1.1) ist zu alt, Alaca braucht 1.5.

**Windows 10, 11**

`Alaca-Setup.exe` unter [Releases](https://github.com/canyorg/alaca/releases/latest) herunterladen. Die Datei ist nicht signiert, Windows fragt daher eventuell nach: *Weitere Informationen*, dann *Trotzdem ausführen*.

![Alaca, Windows](docs/de/windows.png)

## Was du eintippen kannst

| Bedeutung | Beispiele |
| --- | --- |
| Datum | `heute`, `morgen`, `Freitag`, `nächsten Dienstag`, `3. Januar`, `in 5 Tagen` |
| Uhrzeit | `15:30`, `um 9`, `9 Uhr` |
| Wiederholung | `jeden Tag`, `jede Woche`, `jeden Monat`, `jeden Montag` |
| Tag | `#uni` |
| Wichtig | `!` |
| Ziele | `3x`, `12 Bücher`, `diesen Monat`, `jede Woche`, `nächstes Jahr` |

Alaca versteht die Sprache, die eingestellt ist. Wird etwas erkannt, das Text bleiben soll, klick auf das × daran.

## Tastenkürzel

| Tasten | Aktion |
| --- | --- |
| Ctrl+N | Neue Aufgabe |
| Ctrl+F | Suchen |
| Alt+1–6 | Ansicht wechseln |
| Shift+F10 | Menü der gewählten Aufgabe |
| Delete | Gewählte Aufgabe löschen |
| Ctrl+Shift+Z | Löschen oder Verschieben rückgängig |
| Ctrl+Q | Beenden |

## Gut zu wissen

- Die Aufgaben liegen in `~/.local/share/alaca/tasks.json` (Windows: `%LOCALAPPDATA%\alaca\tasks.json`).
- Schließt du das Fenster, während ein Timer läuft, bleibt Alaca im Hintergrund und öffnet sich wieder, wenn die Zeit um ist.
- Erinnerungen für Aufgaben mit Uhrzeit, etwa 15:30, kommen nur, solange Alaca geöffnet ist.
- Unter Wayland kann sich eine App nicht selbst in den Vordergrund setzen. Ist die Option an, läuft Alaca über XWayland und startet einmal neu.

## Aus dem Quellcode starten

```bash
git clone https://github.com/canyorg/alaca.git
cd alaca
python3 alaca.py
```

## Lizenz

Der Code steht unter MIT. Die Schriften Bricolage Grotesque und Onest stehen unter der SIL Open Font License, siehe [`fonts`](fonts).
