"""
CyberScout Audio-Brief (scout_audio.py)
Assistive Voice Synthesis & Screen-Free Scaffolding
- Offline Windows SAPI Text-to-Speech engine
- Strips Markdown into clean spoken-word audio
- 1-Key Controls (Space: Pause/Resume, +: Faster, -: Slower, s: Stop)
- Zero typing required
"""

import os
import re
import time
import glob
import msvcrt
import winsound
import win32com.client
from typing import Optional, List, Dict
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

console = Console(force_terminal=True, legacy_windows=False)
NOTES_DIR = os.path.join(os.path.dirname(__file__), "Notes")

# SAPI Flag Constants
SVSFlagsAsync = 1
SVSFPurgeBeforeSpeak = 2

def get_speaker():
    try:
        sp = win32com.client.Dispatch("SAPI.SpVoice")
        sp.Rate = 1  # Brisk, engaging cadence for ADHD retention
        return sp
    except Exception as e:
        console.print(f"[red][!] Error initializing Windows SAPI Speech Engine: {e}[/red]")
        return None

def clean_markdown_for_speech(md_text: str) -> str:
    """
    Transforms dense Markdown formatting into natural spoken prose.
    """
    text = md_text

    # Replace section headers with clean spoken pauses
    text = re.sub(r"^#{1,4}\s+\[?(.*?)\]?$", r"\nSection: \1.\n", text, flags=re.MULTILINE)

    # Convert Markdown table rows to spoken statements
    clean_lines = []
    in_table = False
    for line in text.splitlines():
        line_str = line.strip()
        if line_str.startswith("|") and line_str.endswith("|"):
            parts = [p.strip() for p in line_str.split("|")[1:-1]]
            if not parts or all(re.match(r"^:?-+:?$", p) for p in parts):
                in_table = True
                continue
            if in_table and len(parts) >= 2:
                term = parts[0]
                desc = " ".join(parts[1:])
                clean_lines.append(f"{term}: {desc}.")
                continue
        else:
            in_table = False
            clean_lines.append(line)

    text = "\n".join(clean_lines)

    # Strip code blocks and backticks
    text = re.sub(r"```[\s\S]*?```", " Code snippet omitted for audio brief. ", text)
    text = re.sub(r"`(.*?)`", r"\1", text)

    # Convert bold/italics
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"\*([^*]+)\*", r"\1", text)

    # Clean bullet points into pause markers
    text = re.sub(r"^[-*]\s+", "\nItem: ", text, flags=re.MULTILINE)

    # Remove horizontal dividers
    text = re.sub(r"^-{3,}$", "", text, flags=re.MULTILINE)

    # Expand common security acronyms for clearer audio pronunciation
    acronym_map = {
        r"\bAUP\b": "Acceptable Use Policy",
        r"\bMOU\b": "Memorandum of Understanding",
        r"\bSLA\b": "Service Level Agreement",
        r"\bNIST\b": "NIST",
        r"\bSCAP\b": "S-CAP",
        r"\bCVE\b": "C-V-E",
        r"\bCVSS\b": "C-V-S-S",
        r"\bOSINT\b": "O-SINT",
        r"\bBEC\b": "Business Email Compromise",
        r"\bLMS\b": "Learning Management System",
        r"\bIR\b": "Incident Response",
        r"\bROE\b": "Rules of Engagement",
        r"\bDFIR\b": "D-F-I-R",
        r"\bTL;DR\b": "Summary",
    }
    for pattern, replacement in acronym_map.items():
        text = re.sub(pattern, replacement, text)

    # Normalize whitespace
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

def extract_section(md_text: str, section_keywords: List[str]) -> str:
    """Extracts lines under matching section headings."""
    lines = md_text.splitlines()
    capturing = False
    extracted = []

    for line in lines:
        if line.strip().startswith("#"):
            match = any(kw.lower() in line.lower() for kw in section_keywords)
            capturing = match
            if match:
                extracted.append(line)
            continue
        if capturing:
            extracted.append(line)

    if not extracted:
        return md_text
    return "\n".join(extracted)

def get_latest_note() -> Optional[tuple[str, str]]:
    """Returns (filename, content) of latest note."""
    if not os.path.exists(NOTES_DIR):
        return None
    files = glob.glob(os.path.join(NOTES_DIR, "*.md"))
    if not files:
        return None
    latest = max(files, key=os.path.getmtime)
    try:
        with open(latest, "r", encoding="utf-8", errors="replace") as f:
            return os.path.basename(latest), f.read()
    except Exception:
        return None

def play_audio_stream(text_to_speak: str, title: str = "Audio Brief"):
    speaker = get_speaker()
    if not speaker:
        return

    spoken_text = clean_markdown_for_speech(text_to_speak)
    if not spoken_text:
        console.print("[yellow][!] No readable speech text found.[/yellow]")
        return

    # Start playback asynchronously
    speaker.Speak(spoken_text, SVSFlagsAsync | SVSFPurgeBeforeSpeak)
    is_paused = False

    while True:
        console.clear()
        state = "[bold green]PLAYING[/bold green]" if not is_paused else "[bold yellow]PAUSED[/bold yellow]"
        status_panel = (
            f"[bold cyan]CYBERSCOUT AUDIO-BRIEF[/bold cyan] [dim]|[/dim] [bold green]{title}[/bold green]\n"
            f"Playback State: {state} | Voice Speed: [bold yellow]{speaker.Rate}[/bold yellow] (-10 to +10)\n\n"
            "[bold white]1-Key Controls:[/bold white]\n"
            "  [bold cyan][SPACE][/bold cyan]  Pause / Resume\n"
            "  [bold yellow][+][/bold yellow]      Speed Up Voice Rate\n"
            "  [bold yellow][-][/bold yellow]      Slow Down Voice Rate\n"
            "  [bold red][s] or [q][/bold red] Stop Audio and Return\n\n"
            "[dim]Mitigating physical strain: Complete hands-free, screen-free study listening.[/dim]"
        )
        console.print(Panel(status_panel, border_style="cyan"))

        # Check if playback finished on its own
        # RunningState: 1 = Stopped / Done, 2 = Speaking
        if speaker.Status.RunningState == 1 and not is_paused:
            console.print("\n[bold green][OK] Audio Brief completed![/bold green]")
            winsound.MessageBeep(winsound.MB_OK)
            time.sleep(1)
            break

        # Check if user pressed a key
        if msvcrt.kbhit():
            key = msvcrt.getch().decode("utf-8", errors="ignore").lower()

            if key == " ":
                if not is_paused:
                    speaker.Pause()
                    is_paused = True
                else:
                    speaker.Resume()
                    is_paused = False
            elif key in ("+", "="):
                if speaker.Rate < 10:
                    speaker.Rate += 1
            elif key in ("-", "_"):
                if speaker.Rate > -10:
                    speaker.Rate -= 1
            elif key in ("s", "q", "x"):
                speaker.Speak("", SVSFPurgeBeforeSpeak)  # Stop immediately
                break

        time.sleep(0.15)

def run_audio_brief(active_markdown: Optional[str] = None):
    """Entry point for Audio-Brief."""
    source_title = "Active Note"
    content = active_markdown

    if not content or len(content.strip()) < 50:
        latest = get_latest_note()
        if latest:
            source_title, content = latest
        else:
            console.print("[yellow][!] No active note or saved notes in Notes/ to read.[/yellow]")
            console.print("[dim]Press any key to return...[/dim]")
            msvcrt.getch()
            return

    while True:
        console.clear()
        menu_text = (
            f"[bold cyan]CYBERSCOUT AUDIO-BRIEF (OFFLINE TTS)[/bold cyan]\n"
            f"[dim]Source: [bold green]{source_title}[/bold green][/dim]\n\n"
            "[bold white]Select Briefing Mode (1-Key):[/bold white]\n"
            "  [bold cyan][1][/bold cyan] Full Audio Brief (Complete Synthesis)\n"
            "  [bold green][2][/bold green] Core Taxonomy & Definitions Only\n"
            "  [bold yellow][3][/bold yellow] Exam Gotchas & Rules of Engagement Only\n"
            "  [bold red][q][/bold red] Return to Main Hub\n\n"
            "[dim]All voice synthesis runs 100% offline via native Windows Speech API.[/dim]"
        )
        console.print(Panel(menu_text, border_style="cyan"))

        key = msvcrt.getch().decode("utf-8", errors="ignore").lower()

        if key == "1":
            play_audio_stream(content, title=f"Full Brief - {source_title}")
        elif key == "2":
            sec_text = extract_section(content, ["taxonomy", "definition", "concepts", "framework"])
            play_audio_stream(sec_text, title=f"Taxonomy Brief - {source_title}")
        elif key == "3":
            sec_text = extract_section(content, ["gotcha", "rules of engagement", "roe", "exam"])
            play_audio_stream(sec_text, title=f"Exam Gotchas - {source_title}")
        elif key in ("q", "x"):
            break

if __name__ == "__main__":
    run_audio_brief()
