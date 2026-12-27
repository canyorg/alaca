# Alaca

**English** | [Türkçe](README.tr.md) | [Deutsch](README.de.md) | [Русский](README.ru.md)

A to-do list under a sky that follows the time of day. The sun comes up at 7 in the east and sets at 19 in the west; then the moon rises and the light in the house goes on.

![Morning, evening and night](docs/en/day.png)

## What it does

- **Just type it.** `Friday 18:30 dinner with Emma #friends !` becomes a task with a date, a time, a tag and a red exclamation mark.
- **Goals for the week, the month and the year.** `Go running 3x every week` counts to three, and comes back next week. Plan a step for today straight from a goal; finishing it moves the goal forward. What you did not manage can be carried over.
- **A new day starts by itself.** At midnight tomorrow's tasks become today's, unfinished ones come along under *Left over*, and finished ones move to *Done* with the time you finished them.
- **Timers.** Right-click a task and give it 10 minutes, an hour or an end time like `17:30`. You get a notice 10 and 5 minutes before the end, then a bell.
- **Move to tomorrow** with a right-click, and undo it if you change your mind.
- **Repeating tasks:** every day, every week, every month.
- **Always on top**, and on Linux also pinned to all workspaces.
- **Four languages:** English, Turkish, German and Russian. It follows your system; you can change it in the menu.
- **Private.** Your tasks stay in a file on your computer. No account, no network.

![Goals, typing a goal, planning a step for today](docs/en/goals.png)

![Left over from yesterday, finished tasks with their time](docs/en/days.png)

![Context menu, timer, typing a task](docs/en/features.png)

## Install

**Fedora 40+**

```bash
sudo dnf install https://github.com/canyorg/alaca/raw/main/dist/alaca-1.5-1.noarch.rpm
```

**Ubuntu 24.04, 25.10, 26.04**

```bash
wget https://github.com/canyorg/alaca/raw/main/dist/alaca_1.5_all.deb
sudo apt install ./alaca_1.5_all.deb
```

Ubuntu 22.04 is not supported: its libadwaita (1.1) is too old, Alaca needs 1.5.

**Windows 10, 11**

Download `Alaca-Setup.exe` from [Releases](https://github.com/canyorg/alaca/releases/latest). It is not signed, so Windows may ask: choose *More info*, then *Run anyway*.

![Alaca, Windows](docs/en/windows.png)

## What you can type

| Meaning | Examples |
| --- | --- |
| Date | `today`, `tomorrow`, `friday`, `next tuesday`, `3 january`, `in 5 days` |
| Time | `15:30`, `at 9`, `3pm` |
| Repeat | `every day`, `every week`, `every month`, `every monday` |
| Tag | `#school` |
| Important | `!` |
| Goals | `3x`, `12 books`, `this month`, `every week`, `next year` |

Alaca understands the language it is set to. If it picks out something you meant as text, click the × on it.

## Shortcuts

| Keys | Action |
| --- | --- |
| Ctrl+N | New task |
| Ctrl+F | Search |
| Alt+1–6 | Switch view |
| Shift+F10 | Menu of the selected task |
| Delete | Delete the selected task |
| Ctrl+Shift+Z | Undo delete or move |
| Ctrl+Q | Quit |

## Good to know

- Tasks are saved in `~/.local/share/alaca/tasks.json` (Windows: `%LOCALAPPDATA%\alaca\tasks.json`).
- If you close the window while a timer runs, Alaca stays in the background and opens again when the time is up.
- Reminders for tasks with a time, such as 15:30, arrive only while Alaca is open.
- Wayland does not let an app put itself on top. With that option on, Alaca runs through XWayland and restarts once.

## Run from source

```bash
git clone https://github.com/canyorg/alaca.git
cd alaca
python3 alaca.py
```

## License

The code is MIT. The headline fonts Bricolage Grotesque and Onest are under the SIL Open Font License, see [`fonts`](fonts).
