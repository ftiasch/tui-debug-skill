#!/usr/bin/env python3
"""
Helper script to manage TUI debugging sessions.
Uses unique session names to avoid conflicts.
"""

import argparse
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path


def generate_session_name(prefix: str = "tui") -> str:
    """Generate a unique session name with timestamp and random suffix."""
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    # Add microseconds for additional uniqueness
    microsecond = datetime.now().strftime("%f")
    return f"{prefix}-{timestamp}-{microsecond[-4:]}"


def run_cmd(cmd: str, capture: bool = False) -> str:
    """Run a shell command."""
    result = subprocess.run(cmd, shell=True, capture_output=capture, text=capture)
    if capture:
        return result.stdout.strip()
    return ""


def session_exists(name: str) -> bool:
    """Check if a tmux session exists."""
    result = subprocess.run(
        f"tmux has-session -t {name} 2>/dev/null", shell=True, capture_output=True
    )
    return result.returncode == 0


def launch(project_dir: str, command: str, prefix: str = "tui", wait: int = 2) -> str:
    """Launch a TUI app in a tmux session. Returns the session name."""
    # Generate unique session name
    session_name = generate_session_name(prefix)

    # Create new session
    result = run_cmd(f"tmux new-session -d -s {session_name}")
    if not session_exists(session_name):
        raise RuntimeError(f"Failed to create tmux session: {session_name}")

    # Send command
    full_cmd = f"cd {project_dir} && {command}"
    run_cmd(f"tmux send-keys -t {session_name} '{full_cmd}' Enter")

    # Wait for app to start
    time.sleep(wait)

    print(f"Launched session: {session_name}")
    return session_name


def capture(session_name: str, lines: int | None = None) -> str:
    """Capture current screen content."""
    if not session_exists(session_name):
        return f"Session {session_name} does not exist"

    cmd = f"tmux capture-pane -t {session_name}"
    if lines:
        cmd += f" -S -{lines}"
    cmd += " -p"

    return run_cmd(cmd, capture=True)


def send_keys(session_name: str, keys: str, wait: float = 0.5):
    """Send keystrokes to the session."""
    if not session_exists(session_name):
        print(f"Session {session_name} does not exist", file=sys.stderr)
        return

    run_cmd(f"tmux send-keys -t {session_name} {keys}")
    time.sleep(wait)


def kill(session_name: str):
    """Kill a tmux session."""
    if not session_exists(session_name):
        print(f"Session {session_name} not found", file=sys.stderr)
        return

    # Safety check: only kill sessions with our prefix pattern
    if not any(prefix in session_name for prefix in ["tui-"]):
        print(
            f"WARNING: Session '{session_name}' doesn't look like a TUI debug session.",
            file=sys.stderr,
        )
        print(
            "Refusing to kill to avoid accidents. Session names should start with 'tui-'"
        )
        return

    run_cmd(f"tmux kill-session -t {session_name}")
    print(f"Killed session: {session_name}")


def mouse_click(session_name: str, x: int, y: int, button: int = 0, wait: float = 0.5):
    """Send mouse click event to the session.

    Args:
        session_name: tmux session name
        x: Column (1-based)
        y: Row (1-based)
        button: 0=left, 1=middle, 2=right
        wait: Seconds to wait after click
    """
    if not session_exists(session_name):
        print(f"Session {session_name} does not exist", file=sys.stderr)
        return

    # Enable mouse mode first (in case it wasn't enabled)
    run_cmd(f"tmux set-option -t {session_name} mouse on")

    # Send mouse press using printf to generate escape sequences
    # Format: \e[<B;X;YM (B=button, X=column, Y=row)
    press_cmd = f"tmux send-keys -t {session_name} $(printf '\\e[<{button};{x};{y}M')"
    run_cmd(press_cmd)

    # Small delay between press and release
    time.sleep(0.1)

    # Send mouse release: \e[<3;X;Ym (3=release)
    release_cmd = f"tmux send-keys -t {session_name} $(printf '\\e[<3;{x};{y}m')"
    run_cmd(release_cmd)

    time.sleep(wait)


def list_sessions(filter_prefix: str | None = "tui-"):
    """List tmux sessions, optionally filtering by prefix."""
    output = run_cmd(
        "tmux list-sessions 2>/dev/null || echo 'No sessions'", capture=True
    )

    if filter_prefix:
        lines = output.split("\n")
        filtered = [
            line for line in lines if filter_prefix in line or "No sessions" in line
        ]
        output = "\n".join(filtered) if filtered else "No TUI debug sessions found"

    print(output)


def main():
    parser = argparse.ArgumentParser(
        description="TUI Debug Helper - Manages TUI apps in isolated tmux sessions"
    )
    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # Launch command
    launch_parser = subparsers.add_parser("launch", help="Launch TUI app")
    launch_parser.add_argument(
        "--prefix",
        "-p",
        default="tui",
        help="Session name prefix (default: tui, generates tui-YYYYMMDD-HHMMSS-XXXX)",
    )
    launch_parser.add_argument("--dir", "-d", default=".", help="Project directory")
    launch_parser.add_argument("--cmd", "-c", required=True, help="Command to run")
    launch_parser.add_argument(
        "--wait", "-w", type=int, default=2, help="Seconds to wait"
    )

    # Capture command
    capture_parser = subparsers.add_parser("capture", help="Capture screen")
    capture_parser.add_argument("--name", "-n", required=True, help="Session name")
    capture_parser.add_argument("--lines", "-l", type=int, help="Number of lines")
    capture_parser.add_argument("--output", "-o", help="Output file")

    # Send command
    send_parser = subparsers.add_parser("send", help="Send keystrokes")
    send_parser.add_argument("--name", "-n", required=True, help="Session name")
    send_parser.add_argument("keys", nargs="+", help="Keys to send")
    send_parser.add_argument(
        "--wait", "-w", type=float, default=0.5, help="Wait after keys"
    )

    # Kill command
    kill_parser = subparsers.add_parser("kill", help="Kill session")
    kill_parser.add_argument("--name", "-n", required=True, help="Session name")

    # Click command (mouse)
    click_parser = subparsers.add_parser("click", help="Send mouse click")
    click_parser.add_argument("--name", "-n", required=True, help="Session name")
    click_parser.add_argument(
        "--x", "-x", type=int, required=True, help="Column (1-based)"
    )
    click_parser.add_argument(
        "--y", "-y", type=int, required=True, help="Row (1-based)"
    )
    click_parser.add_argument(
        "--button",
        "-b",
        type=int,
        default=0,
        choices=[0, 1, 2],
        help="Button: 0=left, 1=middle, 2=right",
    )
    click_parser.add_argument(
        "--wait", "-w", type=float, default=0.5, help="Wait after click"
    )

    # List command
    list_parser = subparsers.add_parser("list", help="List sessions")
    list_parser.add_argument(
        "--all",
        "-a",
        action="store_true",
        help="List all tmux sessions, not just TUI debug sessions",
    )

    args = parser.parse_args()

    if args.command == "launch":
        try:
            session_name = launch(args.dir, args.cmd, args.prefix, args.wait)
            # Print session name for scripts to capture
            print(f"SESSION_NAME={session_name}")
        except RuntimeError as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
    elif args.command == "capture":
        output = capture(args.name, args.lines)
        if args.output:
            Path(args.output).write_text(output)
            print(f"Captured to {args.output}")
        else:
            print(output)
    elif args.command == "send":
        keys = " ".join(args.keys)
        send_keys(args.name, keys, args.wait)
    elif args.command == "click":
        mouse_click(args.name, args.x, args.y, args.button, args.wait)
    elif args.command == "kill":
        kill(args.name)
    elif args.command == "list":
        list_sessions(filter_prefix=None if args.all else "tui-")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
