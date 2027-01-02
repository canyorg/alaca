# Alaca

**English** | [Türkçe](README.tr.md) | [Deutsch](README.de.md) | [Русский](README.ru.md)

A to-do list for Linux and Windows, under a sky that follows the time of day. The sun comes up at 7 in the east and sets at 19 in the west; then the moon rises and the light in the house goes on.

![Morning, evening and night](docs/en/day.png)

## At a glance

- Type a task the way you would say it; date, time and tag are picked out for you
- Urgent tasks always stand at the very top
- Timers that count down next to the task and ring at the end
- Goals for the week, the month and the year, linked to what you do today
- Unfinished tasks come along to the next day, finished ones keep their time
- A PDF report of what you finished and which goals you reached
- English, Turkish, German and Russian
- Your tasks stay on your computer: no account, no internet

## Install

**Fedora 40+**

```bash
sudo dnf install https://github.com/canyorg/alaca/raw/main/dist/alaca-1.9.1-1.noarch.rpm
```

**Ubuntu 24.04, 25.10, 26.04**

```bash
wget https://github.com/canyorg/alaca/raw/main/dist/alaca_1.9.1_all.deb
sudo apt install ./alaca_1.9.1_all.deb
```

Ubuntu 22.04 is not supported, its system libraries are too old.

**Windows 10, 11**

Download `Alaca-Setup.exe` from [Releases](https://github.com/canyorg/alaca/releases/latest). The file is not signed, so Windows may ask: choose *More info*, then *Run anyway*.

![Alaca, Windows](docs/en/windows.png)

## How to use it

### 1. Add a task

Type into the box at the bottom and press Enter:

```
Friday 18:30 dinner with Emma #friends !
```

While you type, Alaca shows what it understood above the box: the day, the time, the tag, and whether it is important. Click the × on anything that should stay text. Without a date the task goes to the tab you are in, so in **Tomorrow** it is added to tomorrow.

### 2. When it is urgent

Press the siren next to **+** while typing, write `!!` or the word `urgent`, or press Ctrl+U. For a task you already have, move the mouse over it and click the siren.

Urgent tasks stand at the very top under **Urgent**, before everything else, and come along the next day until they are done. **Important** is a step below that: the red `!` puts a task ahead of the others of its day.

![Adding an urgent task, urgent tasks at the top](docs/en/urgent.png)

### 3. Work through the day

- **Finish:** click the circle. Click it again to take it back.
- **Important:** move the mouse over the task and click the `!` on the right.
- **Change:** click the task to edit its date, time, repeat, tag or note.
- **Everything else:** right-click for **Move to tomorrow**, **Set a timer** and **Delete**. Deleting and moving can be undone.

![Context menu, timer, typing a task](docs/en/features.png)

### 4. Give a task a timer

Right-click it, choose **Set a timer** and pick 10 to 60 minutes. Under **Other…** you can type any number of minutes, or the time it should end, like `17:30`. Click the countdown to pause it. You get a notice 10 and 5 minutes before the end, then the bell rings.

### 5. When the day is over

At midnight the tasks for tomorrow become today's. Whatever you did not finish comes along at the top, under **Left over**. What you finished is kept in **Done**, day by day, with the time.

![Left over from yesterday, finished tasks with their time](docs/en/days.png)

### 6. Set goals

Open **Goals**, choose **Week**, **Month** or **Year** and type:

```
Go running 3x every week
Read 12 books this year
Learn Spanish next year
```

1. Click the ring each time you have done it once.
2. Click **+** to plan a step for today. When you finish that task, the goal moves forward too.
3. A goal you did not reach in time waits under **Left over**. **Carry over** brings it into the current week, month or year.

Turn on **Next** to plan ahead. A goal with `every week` starts again by itself and shows how many weeks in a row you made it.

![Goals, typing a goal, planning a step for today](docs/en/goals.png)

### 7. Get a report

Open the menu at the top right, choose **Get a report** and then **Everything so far**, **This week**, **This month** or **This year**. Alaca asks where to save the PDF. It holds the goals you reached, those in progress and those you missed, every finished task with day and time, and what is still open.

Tasks you removed with **Clear finished tasks** are gone from the report too, so get the report first.

![The report](docs/en/report.png)

### 8. Keep it in sight

Click the pushpin at the top left. Red means pinned: the window stays exactly where it is and cannot be dragged, above every other window and, on Linux, on every workspace. It also comes back to that place after a restart. To move it, click the pushpin again and drag the window by any part of the sky.

In the menu at the top right you can also set the parts one by one: **Always on top**, **Pin to all workspaces** (Linux only), **Start with the computer** and **Language**.

## What you can type

| Meaning | Examples |
| --- | --- |
| Date | `today`, `tomorrow`, `friday`, `next tuesday`, `3 january`, `in 5 days` |
| Time | `15:30`, `at 9`, `3pm` |
| Repeat | `every day`, `every week`, `every month`, `every monday` |
| Tag | `#school` |
| Urgent | `!!`, `urgent` |
| Important | `!` |
| In Goals | `3x`, `12 books`, `this month`, `every week`, `next year` |

Alaca understands the language it is set to.

## Shortcuts

| Keys | Action |
| --- | --- |
| Ctrl+N | New task |
| Ctrl+F | Search |
| Ctrl+U | Mark as urgent |
| Ctrl+P | Pin to the screen |
| Alt+1–6 | Switch view |
| Shift+F10 | Menu of selected task |
| Delete | Delete selected task |
| Ctrl+Shift+Z | Undo delete or move |
| Ctrl+Q | Quit |

## Good to know

- **Update:** quit with Ctrl+Q and install the new version the same way. Your tasks stay.
- **Backup:** everything is in one file, `~/.local/share/alaca/tasks.json` (Windows: `%LOCALAPPDATA%\alaca\tasks.json`). The `backup` folder next to it keeps the last seven days you used Alaca.
- **Closing the window** only hides Alaca while a timer runs or a reminder is still to come today. Ctrl+Q really quits, and then nothing rings.
- **Wayland** does not let an app put itself on top. With that option on, Alaca runs through XWayland and restarts once.
- **Remove:** `sudo dnf remove alaca` or `sudo apt remove alaca`, on Windows under *Installed apps*.

## Run from source

```bash
git clone https://github.com/canyorg/alaca.git
cd alaca
python3 alaca.py
```

Needs Python 3.10, PyGObject, pycairo, GTK 4.12 and libadwaita 1.5 or newer.

## License

The code is MIT. The headline fonts Bricolage Grotesque and Onest are under the SIL Open Font License, see [`fonts`](fonts).
