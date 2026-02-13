"""
Runner Control Module
Manages the background RFP processing runner (main.py as subprocess)
"""

import subprocess
import os
import signal
from pathlib import Path
from typing import Dict, Any, Optional

# Path to runner script and log file
# main.py is in Server directory, one level up from backend
RUNNER_SCRIPT = Path(__file__).parent.parent / "main.py"
LOG_FILE = Path(__file__).parent / "runner.log"
PID_FILE = Path(__file__).parent / "runner.pid"

def start_runner(urls: list[str] = None, show_logs: bool = True) -> Dict[str, Any]:
    """
    Start the RFP analysis runner as a background subprocess.
    
    Args:
        urls: List of RFP URLs to analyze (optional)
        show_logs: If True, logs appear in current terminal. If False, redirect to file.
    
    Returns:
        {
            "status": "started" | "running" | "error",
            "pid": <int or null>,
            "log_file": <path>,
            "message": <str>
        }
    """
    # Check if already running
    if is_runner_running():
        pid = _read_pid()
        return {
            "status": "running",
            "pid": pid,
            "log_file": str(LOG_FILE),
            "message": f"Runner already running with PID {pid}"
        }
    
    try:
        # Build command with URLs if provided
        cmd = ["python", str(RUNNER_SCRIPT)]
        if urls:
            cmd.extend(urls)
        
        # Always redirect to log file so frontend can poll it
        # Clear previous log file
        if LOG_FILE.exists():
            LOG_FILE.unlink()
        
        log_handle = open(LOG_FILE, "w")
        
        # Start the runner process
        process = subprocess.Popen(
            cmd,
            stdout=log_handle,
            stderr=subprocess.STDOUT,  # Combine stderr with stdout
            cwd=RUNNER_SCRIPT.parent,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == 'nt' else 0
        )
        
        # Save PID
        _write_pid(process.pid)
        
        return {
            "status": "started",
            "pid": process.pid,
            "log_file": str(LOG_FILE),
            "message": f"Runner started successfully with PID {process.pid}. Check {LOG_FILE} for logs."
        }
    
    except Exception as e:
        return {
            "status": "error",
            "pid": None,
            "log_file": str(LOG_FILE),
            "message": f"Failed to start runner: {str(e)}"
        }


def get_status() -> Dict[str, Any]:
    """
    Get the status of the runner process.
    
    Returns:
        {
            "status": "running" | "stopped",
            "pid": <int or null>,
            "log_file": <path>,
            "is_running": <bool>
        }
    """
    is_running = is_runner_running()
    pid = _read_pid() if is_running else None
    
    return {
        "status": "running" if is_running else "stopped",
        "pid": pid,
        "log_file": str(LOG_FILE),
        "is_running": is_running
    }


def get_logs(lines: int = 200) -> Dict[str, Any]:
    """
    Get the last N lines from the runner log file.
    
    Args:
        lines: Number of lines to return (default 200)
    
    Returns:
        {
            "lines": [<str>, ...],
            "log_file": <path>,
            "total_lines": <int>
        }
    """
    try:
        if not LOG_FILE.exists():
            return {
                "lines": [],
                "log_file": str(LOG_FILE),
                "total_lines": 0
            }
        
        with open(LOG_FILE, "r", encoding="utf-8", errors="ignore") as f:
            all_lines = f.readlines()
        
        # Get last N lines
        last_lines = all_lines[-lines:] if len(all_lines) > lines else all_lines
        
        return {
            "lines": [line.rstrip() for line in last_lines],
            "log_file": str(LOG_FILE),
            "total_lines": len(all_lines)
        }
    
    except Exception as e:
        return {
            "lines": [f"Error reading logs: {str(e)}"],
            "log_file": str(LOG_FILE),
            "total_lines": 0
        }


def stop_runner() -> Dict[str, Any]:
    """
    Stop the runner process gracefully.
    
    Returns:
        {
            "status": "stopped" | "error",
            "message": <str>
        }
    """
    if not is_runner_running():
        _cleanup_pid_file()
        return {
            "status": "stopped",
            "message": "Runner is not running"
        }
    
    try:
        pid = _read_pid()
        
        # Terminate the process
        if os.name == 'nt':
            # Windows
            os.kill(pid, signal.CTRL_BREAK_EVENT)
        else:
            # Unix/Linux
            os.kill(pid, signal.SIGTERM)
        
        _cleanup_pid_file()
        
        return {
            "status": "stopped",
            "message": f"Runner stopped successfully (PID {pid})"
        }
    
    except Exception as e:
        return {
            "status": "error",
            "message": f"Failed to stop runner: {str(e)}"
        }


# ─────────────────────────────────────────────────────────────────────────────
# Helper Functions
# ─────────────────────────────────────────────────────────────────────────────

def is_runner_running() -> bool:
    """Check if the runner process is currently running."""
    pid = _read_pid()
    if pid is None:
        return False
    
    try:
        # Check if process exists (works on both Windows and Unix)
        if os.name == 'nt':
            # Windows - use tasklist
            result = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}"],
                capture_output=True,
                text=True
            )
            return str(pid) in result.stdout
        else:
            # Unix/Linux - send signal 0 (doesn't actually kill, just checks)
            os.kill(pid, 0)
            return True
    except (OSError, subprocess.SubprocessError):
        _cleanup_pid_file()
        return False


def _read_pid() -> Optional[int]:
    """Read PID from file."""
    try:
        if PID_FILE.exists():
            with open(PID_FILE, "r") as f:
                return int(f.read().strip())
    except (ValueError, IOError):
        pass
    return None


def _write_pid(pid: int):
    """Write PID to file."""
    with open(PID_FILE, "w") as f:
        f.write(str(pid))


def _cleanup_pid_file():
    """Remove PID file."""
    try:
        if PID_FILE.exists():
            PID_FILE.unlink()
    except Exception:
        pass
