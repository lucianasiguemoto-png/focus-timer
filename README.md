# Focus Timer 🍅

A Pomodoro-style productivity timer for the terminal, with session logging.

## Features

- Guided Pomodoro sessions (focus + short/long breaks)
- Custom timer with any label and duration
- Session history with total focus time
- Progress bar and countdown in the terminal

## Usage

```bash
python3 timer.py
```

Choose from the menu:

| Option | Action |
|--------|--------|
| `1` | Start a Pomodoro session (25 min focus / 5 min break) |
| `2` | Start a custom timer |
| `3` | View session history |
| `q` | Quit |

## Requirements

Python 3.7+. No external dependencies.

## Session Log

Completed sessions are saved to `sessions.json` in the same folder.
