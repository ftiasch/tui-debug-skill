---
name: tui-debug
description: |
  Debug TUI (Text User Interface) applications by launching them in isolated tmux sessions,
  capturing output, interacting with them programmatically, and analyzing their behavior.
  
  Use this skill when:
  - Running and debugging Textual or other TUI applications
  - Capturing TUI screenshots or output logs
  - Interacting with TUI apps programmatically (sending keystrokes)
  - Testing TUI behavior in isolated environments
  - Debugging rendering issues or event handling
---

# TUI Debug Skill

Debug TUI applications safely using tmux sessions with automatic unique naming.

## Overview

This skill provides a workflow for debugging TUI applications:
1. **Launch** TUI app in an isolated tmux session (auto-generates unique name)
2. **Interact** with it (send keystrokes, capture output)
3. **Capture** state (screenshots, logs, widget tree)
4. **Clean shutdown** by killing only the specific tmux session

## Prerequisites

- tmux must be installed
- Python with textual (or other TUI framework) in virtual environment

## Safety Features

### Automatic Unique Session Names

Session names are auto-generated with pattern: `tui-YYYYMMDD-HHMMSS-XXXX`

```
tui-20250316-121530-8742
tui-20250316-121535-1234
```

This prevents:
- Accidentally killing other users' tmux sessions
- Conflicts between multiple debug sessions
- Session name collisions

### Kill Safety Check

The script refuses to kill sessions that don't match the expected `tui-` prefix:

```bash
$ python tui_debug.py kill -n my-other-session
WARNING: Session 'my-other-session' doesn't look like a TUI debug session.
Refusing to kill to avoid accidents.
```

## Workflow

### 1. Launch TUI App

```bash
# Launch with auto-generated unique session name
$ python tui_debug.py launch -d /path/to/project -c "python app.py"
Launched session: tui-20250316-121530-8742
SESSION_NAME=tui-20250316-121530-8742

# Capture the session name for later use
SESSION=$(python tui_debug.py launch -d . -c "python stopwatch.py" | grep SESSION_NAME | cut -d= -f2)
```

**Manual fallback** (if you must use custom names):

```bash
# Generate your own unique name
SESSION_NAME="tui-$(date +%s)-$$"  # timestamp + PID

# Create detached tmux session
tmux new-session -d -s "$SESSION_NAME"

# Send command to the session
tmux send-keys -t "$SESSION_NAME" 'cd <project-dir> && source .venv/bin/activate && python <app.py>' Enter

# Wait for app to start
sleep 2
```

### 2. Check Session Status

```bash
# List only TUI debug sessions (default)
$ python tui_debug.py list
tui-20250316-121530-8742: 1 windows (created Mon Mar 16 12:15:30 2026)

# List ALL tmux sessions
$ python tui_debug.py list --all
```

Or manually:

```bash
# List all tmux sessions
tmux list-sessions

# Check if specific session exists
tmux has-session -t <session-name> 2>/dev/null && echo "Running" || echo "Not running"
```

### 3. Capture Output

```bash
# Capture current screen content
python tui_debug.py capture -n tui-20250316-121530-8742 -o capture.txt

# Capture with history (last 1000 lines)
python tui_debug.py capture -n tui-20250316-121530-8742 -l 1000
```

Manual:

```bash
# Capture current screen content
tmux capture-pane -t <session-name> -p > capture.txt

# Capture with history
tmux capture-pane -t <session-name> -S -1000 -p > capture_with_history.txt
```

### 4. Send Keystrokes

```bash
# Send a key
python tui_debug.py send -n tui-20250316-121530-8742 'a'

# Send special keys
python tui_debug.py send -n <session-name> 'Enter'
python tui_debug.py send -n <session-name> 'Escape'
python tui_debug.py send -n <session-name> 'C-c'  # Ctrl+C

# Send a sequence
python tui_debug.py send -n <session-name> 'a' 'r' 'd' 'q'
```

Manual:

```bash
# Send a key
tmux send-keys -t <session-name> 'a'

# Send special keys
tmux send-keys -t <session-name> Enter
tmux send-keys -t <session-name> Escape
tmux send-keys -t <session-name> C-c  # Ctrl+C

# Send a sequence
tmux send-keys -t <session-name> 'a' 'r' 'd' 'q'
```

### 5. Mouse Click (Experimental)

For TUI apps that support mouse interaction (Textual apps do by default):

```bash
# Click at coordinates (column 8, row 5) - left button
python tui_debug.py click -n <session-name> -x 8 -y 5

# Right click
python tui_debug.py click -n <session-name> -x 10 -y 3 --button 2

# Middle click
python tui_debug.py click -n <session-name> -x 15 -y 7 -b 1
```

**Example - Clicking a button in stopwatch:**

```bash
# The "Start" button is roughly at column 8, row 5
python tui_debug.py click -n tui-20250316-121530-8742 -x 8 -y 5

# Verify the button changed from "Start" to "Stop"
python tui_debug.py capture -n tui-20250316-121530-8742
```

**Note:** Mouse coordinates are 1-based (first row/column is 1, not 0). You may need to experiment to find the exact coordinates for your target.

Manual (advanced):

```bash
# Enable mouse mode
tmux set-option -t <session-name> mouse on

# Send mouse press (0=left, X=column, Y=row)
tmux send-keys -t <session-name> $'\e[<0;8;5M'

# Send mouse release
tmux send-keys -t <session-name> $'\e[<3;8;5m'
```

### 6. Debug Helpers

For Textual apps specifically, you can enable debug mode:

```bash
# Send Ctrl+Shift+D to toggle debug console (if app supports it)
tmux send-keys -t <session-name> C-D

# Or add debug output to your app before starting
TEXTUAL_DEBUG=1 python <app.py>
```

### 6. Clean Shutdown

Kill only the specific session you created:

```bash
# Kill the specific session (safe - won't kill other sessions)
python tui_debug.py kill -n tui-20250316-121530-8742

# Verify it's gone
python tui_debug.py list
```

Manual (with caution):

```bash
# Double-check the session name before killing!
echo "About to kill: $SESSION_NAME"
tmux list-sessions | grep "$SESSION_NAME"

# Kill the specific session
tmux kill-session -t "$SESSION_NAME"
```

**⚠️ NEVER use wildcards or patterns that could match multiple sessions:**

```bash
# DANGEROUS - don't do this!
tmux kill-session -t 'tui-*'     # Wrong!
tmux kill-session -a             # Kills ALL sessions!
```

## Complete Example

```python
import subprocess
import time

# Configuration
PROJECT_DIR = "/home/ftiasch/Documents/tui-debug"
APP_FILE = "stopwatch.py"

# 1. Launch - get auto-generated session name
result = subprocess.run(
    ["python", "tui_debug.py", "launch", "-d", PROJECT_DIR, "-c", f"python {APP_FILE}"],
    capture_output=True, text=True
)

# Parse session name from output
for line in result.stdout.split('\n'):
    if line.startswith('SESSION_NAME='):
        SESSION_NAME = line.split('=')[1]
        break
else:
    raise RuntimeError("Failed to get session name")

print(f"Started session: {SESSION_NAME}")
time.sleep(2)

# 2. Interact - add a stopwatch
subprocess.run(["python", "tui_debug.py", "send", "-n", SESSION_NAME, "a"])
time.sleep(0.5)

# 3. Capture output
subprocess.run([
    "python", "tui_debug.py", "capture", 
    "-n", SESSION_NAME, 
    "-o", "screenshot.txt"
])

# 4. Clean shutdown
subprocess.run(["python", "tui_debug.py", "kill", "-n", SESSION_NAME])
```

## Session Naming Convention

### ✅ Good (Safe)

```bash
# Auto-generated (recommended)
tui-20250316-121530-8742

# Manual with unique ID
tui-$(date +%s)-$$
tui-debug-$(uuidgen | cut -d- -f1)
```

### ❌ Bad (Unsafe)

```bash
# Too generic - might conflict or kill wrong session
tui
test
myapp

# Sequential without date - collisions likely
tui-1
tui-2
```

## Common Issues

### TUI app not rendering
- Check if tmux session is alive: `python tui_debug.py list`
- Try capturing pane to see current state: `python tui_debug.py capture -n <name>`

### "Session does not exist"
- Session may have crashed or been killed
- Use `python tui_debug.py list --all` to see all sessions
- Check for typos in session name

### Output capture is empty
- TUI apps render to terminal, not stdout
- Use `capture-pane` instead of redirecting output
- Wait a moment after launching before capturing

### Accidentally created sessions
```bash
# Find and kill all stale TUI sessions (be careful!)
python tui_debug.py list
for session in $(tmux list-sessions -F '#{session_name}' | grep '^tui-'); do
    echo "Killing: $session"
    tmux kill-session -t "$session"
done
```

## Tips

- **Always capture the session name** from launch output
- **Use the helper script** for safety checks
- **Wait after sending keys** (use `-w` flag) to let TUI process them
- **Kill sessions when done** to prevent resource leaks
- **For debugging**, you can attach manually: `tmux attach -t <name>`
- **Prefix filtering**: The helper script only shows `tui-*` sessions by default
