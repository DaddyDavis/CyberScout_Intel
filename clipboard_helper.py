"""Native Wayland/X11 clipboard helper for CyberScout Intel."""

import shutil
import subprocess


def get_clipboard_text() -> str:
    """Reads clipboard text via wl-paste (Wayland) or xclip/xsel (X11)."""
    candidates = []
    if shutil.which("wl-paste"):
        candidates.append(["wl-paste", "--no-newline"])
    if shutil.which("xclip"):
        candidates.append(["xclip", "-selection", "clipboard", "-o"])
    if shutil.which("xsel"):
        candidates.append(["xsel", "--clipboard", "--output"])

    for cmd in candidates:
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=2)
            if proc.returncode == 0 and proc.stdout:
                return proc.stdout.strip()
        except Exception:
            continue
    return ""


def set_clipboard_text(text: str) -> bool:
    """Writes text to clipboard via wl-copy (Wayland) or xclip/xsel (X11)."""
    candidates = []
    if shutil.which("wl-copy"):
        candidates.append(["wl-copy"])
    if shutil.which("xclip"):
        candidates.append(["xclip", "-selection", "clipboard"])
    if shutil.which("xsel"):
        candidates.append(["xsel", "--clipboard", "--input"])

    for cmd in candidates:
        try:
            proc = subprocess.run(cmd, input=text, text=True, timeout=2)
            if proc.returncode == 0:
                return True
        except Exception:
            continue
    return False
