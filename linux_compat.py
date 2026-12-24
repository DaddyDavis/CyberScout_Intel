"""
Native Linux compatibility layer for CyberScout Intel.
Replaces Windows-only msvcrt, winsound, and SAPI win32com.client.
"""

import os
import select
import shutil
import signal
import subprocess
import sys
import termios
import tty
from typing import Optional

PIPER_BIN = "/home/austin/Tools/piper/piper/piper"
PIPER_LIB_DIR = "/home/austin/Tools/piper/piper"
ALBA_VOICE = "/home/austin/Tools/piper/voices/en_GB-alba-medium.onnx"


def getch() -> bytes:
    """Reads a single keypress without requiring Enter (returns b'' on EOF)."""
    if not sys.stdin.isatty():
        ch = sys.stdin.read(1)
        return ch.encode("utf-8", errors="ignore")
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        ch = sys.stdin.read(1)
        return ch.encode("utf-8", errors="ignore")
    except (KeyboardInterrupt, EOFError):
        return b"\x03"
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)


def kbhit() -> bool:
    """Non-blocking check for pending keyboard input."""
    if not sys.stdin.isatty():
        return False
    ready, _, _ = select.select([sys.stdin], [], [], 0)
    return bool(ready)


def beep(freq: Optional[int] = None, duration_ms: Optional[int] = None) -> None:
    """Soft terminal bell (no-op when not attached to a TTY)."""
    if sys.stdout.isatty():
        sys.stdout.write("\a")
        sys.stdout.flush()


class LinuxSpeaker:
    """Offline async TTS wrapper using Piper + PipeWire (fallback: espeak-ng)."""

    def __init__(self) -> None:
        self.rate: int = 1  # -10 (slow) .. +10 (fast)
        self._piper: Optional[subprocess.Popen] = None
        self._player: Optional[subprocess.Popen] = None
        self._paused: bool = False
        piper_exe = PIPER_BIN if os.path.exists(PIPER_BIN) else shutil.which("piper")
        self._piper_exe = piper_exe
        self.backend: str = (
            "piper"
            if piper_exe and shutil.which("pw-play") and os.path.exists(ALBA_VOICE)
            else ("espeak-ng" if shutil.which("espeak-ng") else "none")
        )

    def _length_scale(self) -> float:
        # Map rate -10..+10 to Piper length_scale 1.6..0.6 (smaller = faster)
        return max(0.55, min(1.65, 1.0 - (self.rate * 0.045)))

    def _espeak_wpm(self) -> int:
        return max(100, min(320, 175 + self.rate * 12))

    def speak(self, text: str) -> None:
        self.stop()
        if not text.strip():
            return
        if self.backend == "piper" and self._piper_exe:
            env = os.environ.copy()
            if os.path.isdir(PIPER_LIB_DIR):
                env["LD_LIBRARY_PATH"] = f"{PIPER_LIB_DIR}:{env.get('LD_LIBRARY_PATH', '')}"
            self._piper = subprocess.Popen(
                [
                    self._piper_exe,
                    "--model", ALBA_VOICE,
                    "--length_scale", f"{self._length_scale():.2f}",
                    "--output-raw",
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                env=env,
            )
            self._player = subprocess.Popen(
                ["pw-play", "--rate", "22050", "--channels", "1", "--format", "s16le", "-"],
                stdin=self._piper.stdout,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            if self._piper.stdout is not None:
                self._piper.stdout.close()
            if self._piper.stdin is not None:
                self._piper.stdin.write((text + "\n").encode("utf-8", errors="ignore"))
                self._piper.stdin.close()
            self._paused = False
        elif self.backend == "espeak-ng":
            self._player = subprocess.Popen(
                ["espeak-ng", "-s", str(self._espeak_wpm()), text],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self._paused = False

    def is_playing(self) -> bool:
        if self._paused:
            return True
        if self._player is None:
            return False
        return self._player.poll() is None

    def pause(self) -> None:
        if self._player and self._player.poll() is None and not self._paused:
            try:
                os.kill(self._player.pid, signal.SIGSTOP)
                self._paused = True
            except OSError:
                pass

    def resume(self) -> None:
        if self._player and self._player.poll() is None and self._paused:
            try:
                os.kill(self._player.pid, signal.SIGCONT)
                self._paused = False
            except OSError:
                pass

    def stop(self) -> None:
        for proc in (self._player, self._piper):
            if proc is None:
                continue
            try:
                if self._paused:
                    os.kill(proc.pid, signal.SIGCONT)
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=1.5)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        self._player = None
        self._piper = None
        self._paused = False
