# TUI Debug Skill

Debug TUI (Text User Interface) applications in isolated tmux sessions with automated interaction and screen capture capabilities.

## Features

- 🔒 **Safe Session Management**: Auto-generated unique session names prevent accidental conflicts
- 🖱️ **Mouse Support**: Click on TUI elements programmatically
- 📸 **Screen Capture**: Capture and analyze TUI output
- ⌨️ **Keystroke Injection**: Send keyboard inputs to TUI apps
- 🛡️ **Safety Checks**: Refuses to kill non-TUI sessions to prevent accidents

## Installation

```bash
git clone git@github.com:ftiasch/tui-debug-skill.git
cd tui-debug-skill

# Install dependencies (example with uv)
uv sync
source .venv/bin/activate
```

## Quick Start

```bash
# Launch a TUI app
python tui-debug-skill/scripts/tui_debug.py launch \
  -d /path/to/project \
  -c "python my_tui_app.py"

# Capture screen output
python tui-debug-skill/scripts/tui_debug.py capture \
  -n tui-20250316-121530-8742 \
  -o screenshot.txt

# Send keystrokes
python tui-debug-skill/scripts/tui_debug.py send \
  -n tui-20250316-121530-8742 \
  'a' 'Enter' 'C-c'

# Clean up
python tui-debug-skill/scripts/tui_debug.py kill \
  -n tui-20250316-121530-8742
```

## Example: Testing Textual Stopwatch

```bash
# 1. Launch the stopwatch app
SESSION=$(python tui-debug-skill/scripts/tui_debug.py launch \
  -d . \
  -c "python stopwatch.py" 2>&1 | grep SESSION_NAME | cut -d= -f2)

echo "Started session: $SESSION"

# 2. Click the Start button (coordinates: x=8, y=5)
python tui-debug-skill/scripts/tui_debug.py click -n $SESSION -x 8 -y 5

# 3. Wait a bit and capture the running timer
sleep 2
python tui-debug-skill/scripts/tui_debug.py capture -n $SESSION -o running.txt

# 4. Click Stop
python tui-debug-skill/scripts/tui_debug.py click -n $SESSION -x 8 -y 5

# 5. Click Reset
python tui-debug-skill/scripts/tui_debug.py click -n $SESSION -x 67 -y 5

# 6. Clean up
python tui-debug-skill/scripts/tui_debug.py kill -n $SESSION
```

## Commands

### Launch
```bash
python tui_debug.py launch -d <project-dir> -c <command> [--prefix <prefix>] [--wait <seconds>]
```

### Capture Screen
```bash
python tui_debug.py capture -n <session-name> [-l <lines>] [-o <output-file>]
```

### Send Keys
```bash
python tui_debug.py send -n <session-name> <keys...> [--wait <seconds>]
```

### Mouse Click
```bash
python tui_debug.py click -n <session-name> -x <column> -y <row> [-b <button>]
```

Buttons: 0=left (default), 1=middle, 2=right

### List Sessions
```bash
python tui_debug.py list [--all]
```

### Kill Session
```bash
python tui_debug.py kill -n <session-name>
```

## Project Structure

```
tui-debug/
├── tui-debug-skill/
│   ├── SKILL.md                    # Skill documentation
│   ├── scripts/
│   │   └── tui_debug.py           # Main helper script
│   └── evals/
│       └── evals.json             # Test cases
├── stopwatch.py                    # Example Textual app
├── stopwatch.tcss                  # CSS for example app
├── pyproject.toml                  # Project configuration
└── README.md                       # This file
```

## Safety Features

### Unique Session Names
Sessions are auto-named with timestamps:
```
tui-20250316-121530-8742
tui-YYYYMMDD-HHMMSS-XXXX
```

### Kill Protection
```bash
$ python tui_debug.py kill -n my-important-work
WARNING: Session 'my-important-work' doesn't look like a TUI debug session.
Refusing to kill to avoid accidents.
```

## Requirements

- Python 3.8+
- tmux
- For the example: textual

## License

MIT
