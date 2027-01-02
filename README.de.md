# Alaca

[English](README.md) | [Türkçe](README.tr.md) | **Deutsch** | [Русский](README.ru.md)

Eine Aufgabenliste für Linux und Windows, unter einem Himmel, der der Uhr folgt. Um 7 geht im Osten die Sonne auf, um 19 Uhr im Westen unter. Dann kommt der Mond, und im Haus geht das Licht an.

![Morgens, abends und nachts](docs/de/day.png)

## Auf einen Blick

- Aufgaben eintippen, wie man sie sagt; Datum, Uhrzeit und Tag werden erkannt
- Dringendes steht immer ganz oben
- Timer, die neben der Aufgabe herunterzählen und am Ende klingeln
- Ziele für Woche, Monat und Jahr, verknüpft mit dem, was heute ansteht
- Unerledigtes kommt mit in den nächsten Tag, Erledigtes behält seine Uhrzeit
- Ein PDF-Bericht über alles Erledigte und die erreichten Ziele
- Englisch, Türkisch, Deutsch und Russisch
- Deine Aufgaben bleiben auf deinem Rechner: kein Konto, kein Internet

## Installation

**Fedora 40+**

```bash
sudo dnf install https://github.com/canyorg/alaca/raw/main/dist/alaca-1.9.1-1.noarch.rpm
```

**Ubuntu 24.04, 25.10, 26.04**

```bash
wget https://github.com/canyorg/alaca/raw/main/dist/alaca_1.9.1_all.deb
sudo apt install ./alaca_1.9.1_all.deb
```

Ubuntu 22.04 wird nicht unterstützt, die Systembibliotheken sind zu alt.

**Windows 10, 11**

`Alaca-Setup.exe` unter [Releases](https://github.com/canyorg/alaca/releases/latest) herunterladen. Die Datei ist nicht signiert, Windows fragt daher eventuell nach: *Weitere Informationen*, dann *Trotzdem ausführen*.

![Alaca, Windows](docs/de/windows.png)

## So benutzt du Alaca

### 1. Eine Aufgabe hinzufügen

Unten eintippen und Enter drücken:

```
Freitag 18:30 Essen mit Jonas #freunde !
```

Beim Tippen zeigt Alaca über dem Feld, was erkannt wurde: Tag, Uhrzeit, Schlagwort und ob es wichtig ist. Was Text bleiben soll, entfernst du mit dem ×. Ohne Datum landet die Aufgabe dort, wo du gerade bist, unter **Morgen** also bei morgen.

### 2. Wenn es dringend ist

Beim Eintippen auf die Sirene neben dem **+** drücken, `!!` oder das Wort `dringend` schreiben oder Strg+U benutzen. Bei einer vorhandenen Aufgabe mit der Maus darüberfahren und auf die Sirene klicken.

Dringendes steht unter **Dringend** ganz oben, vor allem anderen, und kommt mit in den nächsten Tag, bis es erledigt ist. **Wichtig** ist eine Stufe darunter: Das rote `!` stellt eine Aufgabe vor die anderen desselben Tages.

![Eine dringende Aufgabe hinzufügen, Dringendes ganz oben](docs/de/urgent.png)

### 3. Durch den Tag

- **Erledigen:** auf den Kreis klicken. Ein zweiter Klick nimmt es zurück.
- **Wichtig:** mit der Maus über die Aufgabe fahren und rechts auf das `!` klicken.
- **Ändern:** auf die Aufgabe klicken, dort stehen Datum, Uhrzeit, Wiederholung, Tag und Notiz.
- **Alles andere:** per Rechtsklick **Auf morgen verschieben**, **Timer stellen** und **Löschen**. Löschen und Verschieben lassen sich rückgängig machen.

![Kontextmenü, Timer, Aufgabe eintippen](docs/de/features.png)

### 4. Einen Timer stellen

Rechtsklick auf die Aufgabe, **Timer stellen** und 10 bis 60 Minuten wählen. Unter **Andere Dauer…** gibst du beliebige Minuten oder ein Ende wie `17:30` ein. Ein Klick auf den Countdown hält ihn an. 10 und 5 Minuten vorher kommt ein Hinweis, am Ende klingelt es.

### 5. Wenn der Tag vorbei ist

Um Mitternacht werden die Aufgaben von morgen zu denen von heute. Was du nicht geschafft hast, kommt ganz oben unter **Noch offen** mit. Erledigtes steht unter **Erledigt**, nach Tagen sortiert und mit Uhrzeit.

![Offenes von gestern, Erledigtes mit Uhrzeit](docs/de/days.png)

### 6. Ziele setzen

**Ziele** öffnen, **Woche**, **Monat** oder **Jahr** wählen und eintippen:

```
Jede Woche 3x laufen
Dieses Jahr 12 Bücher lesen
Nächstes Jahr Spanisch lernen
```

1. Nach jedem Mal einmal auf den Ring klicken.
2. Mit **+** einen Schritt für heute planen. Ist er erledigt, kommt auch das Ziel voran.
3. Was nicht rechtzeitig klappt, wartet unter **Noch offen**. **Mitnehmen** holt es in die laufende Woche, den Monat oder das Jahr.

Mit **Nächste** planst du voraus. Ein Ziel mit `jede Woche` beginnt von selbst neu und zeigt, wie viele Wochen in Folge es geklappt hat.

![Ziele, ein Ziel eintippen, einen Schritt für heute planen](docs/de/goals.png)

### 7. Einen Bericht erstellen

Im Menü oben rechts **Bericht erstellen** wählen, dann **Alles bis heute**, **Diese Woche**, **Dieser Monat** oder **Dieses Jahr**. Alaca fragt, wohin das PDF gespeichert werden soll. Darin stehen erreichte, laufende und nicht erreichte Ziele, alles Erledigte mit Tag und Uhrzeit und was noch offen ist.

Was du mit **Erledigte löschen** entfernst, fehlt auch im Bericht. Also zuerst den Bericht erstellen.

![Der Bericht](docs/de/report.png)

### 8. Im Blick behalten

Klick auf die Pinnnadel oben links. Ist sie rot, bleibt das Fenster genau an seinem Platz und lässt sich nicht verschieben. Es liegt über allen anderen Fenstern, unter Linux auch auf jeder Arbeitsfläche, und steht nach einem Neustart wieder an derselben Stelle. Zum Verschieben klick die Pinnnadel noch einmal an und zieh das Fenster an einer beliebigen Stelle des Himmels.

Einzeln einstellbar ist das im Menü oben rechts: **Immer im Vordergrund**, **Auf allen Arbeitsflächen anheften** (nur Linux), **Mit dem Rechner starten** und **Sprache**.

## Was du eintippen kannst

| Bedeutung | Beispiele |
| --- | --- |
| Datum | `heute`, `morgen`, `Freitag`, `nächsten Dienstag`, `3. Januar`, `in 5 Tagen` |
| Uhrzeit | `15:30`, `um 9`, `9 Uhr` |
| Wiederholung | `jeden Tag`, `jede Woche`, `jeden Monat`, `jeden Montag` |
| Tag | `#uni` |
| Dringend | `!!`, `dringend` |
| Wichtig | `!` |
| Bei Zielen | `3x`, `12 Bücher`, `diesen Monat`, `jede Woche`, `nächstes Jahr` |

Alaca versteht die Sprache, die eingestellt ist.

## Tastenkürzel

| Tasten | Aktion |
| --- | --- |
| Strg+N | Neue Aufgabe |
| Strg+F | Suchen |
| Strg+U | Als dringend markieren |
| Strg+P | Am Bildschirm anheften |
| Alt+1–6 | Ansicht wechseln |
| Umschalt+F10 | Menü der gewählten Aufgabe |
| Entf | Gewählte Aufgabe löschen |
| Strg+Umschalt+Z | Löschen oder Verschieben rückgängig |
| Strg+Q | Beenden |

## Gut zu wissen

- **Aktualisieren:** mit Strg+Q beenden und die neue Version genauso installieren. Deine Aufgaben bleiben.
- **Sicherung:** Alles steckt in einer Datei, `~/.local/share/alaca/tasks.json` (Windows: `%LOCALAPPDATA%\alaca\tasks.json`). Der Ordner `backup` daneben enthält die letzten sieben Tage, an denen du Alaca benutzt hast.
- **Fenster schließen** blendet Alaca nur aus, solange ein Timer läuft oder heute noch eine Erinnerung ansteht. Strg+Q beendet wirklich, dann klingelt nichts mehr.
- **Wayland:** Dort kann sich eine App nicht selbst in den Vordergrund setzen. Ist die Option an, läuft Alaca über XWayland und startet einmal neu.
- **Entfernen:** `sudo dnf remove alaca` oder `sudo apt remove alaca`, unter Windows über *Installierte Apps*.

## Aus dem Quellcode starten

```bash
git clone https://github.com/canyorg/alaca.git
cd alaca
python3 alaca.py
```

Benötigt Python 3.10, PyGObject, pycairo, GTK 4.12 und libadwaita 1.5 oder neuer.

## Lizenz

Der Code steht unter MIT. Die Schriften Bricolage Grotesque und Onest stehen unter der SIL Open Font License, siehe [`fonts`](fonts).
