"""
CyberScout Audio-Brief (scout_audio.py)
Assistive Voice Synthesis & Screen-Free Scaffolding
- Offline Piper / PipeWire (fallback: espeak-ng) Text-to-Speech engine
- Strips Markdown into clean spoken-word audio
- 1-Key Controls (Space: Pause/Resume, +: Faster, -: Slower, s: Stop)
- Zero typing required
"""

import os
import re
import time
import glob
from typing import Optional, List
from rich.console import Console
from rich.panel import Panel
from linux_compat import LinuxSpeaker, beep, getch, kbhit

console = Console(force_terminal=True)
NOTES_DIR = os.path.join(os.path.dirname(__file__), "Notes")

def get_speaker():
    sp = LinuxSpeaker()
    if sp.backend == "none":
        console.print("[red][!] No TTS engine found (install piper/pw-play or espeak-ng).[/red]")
        return None
    return sp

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
    speaker.speak(spoken_text)
    is_paused = False

    while True:
        console.clear()
        state = "[bold green]PLAYING[/bold green]" if not is_paused else "[bold yellow]PAUSED[/bold yellow]"
        status_panel = (
            f"[bold cyan]CYBERSCOUT AUDIO-BRIEF[/bold cyan] [dim]|[/dim] [bold green]{title}[/bold green]\n"
            f"Playback State: {state} | Engine: [cyan]{speaker.backend}[/cyan] | Speed: [bold yellow]{speaker.rate}[/bold yellow] (-10 to +10)\n\n"
            "[bold white]1-Key Controls:[/bold white]\n"
            "  [bold cyan][SPACE][/bold cyan]  Pause / Resume\n"
            "  [bold yellow][+][/bold yellow]      Speed Up (applies next brief)\n"
            "  [bold yellow][-][/bold yellow]      Slow Down (applies next brief)\n"
            "  [bold red][s] or [q][/bold red] Stop Audio and Return\n\n"
            "[dim]Mitigating physical strain: Complete hands-free, screen-free study listening.[/dim]"
        )
        console.print(Panel(status_panel, border_style="cyan"))

        if not speaker.is_playing() and not is_paused:
            console.print("\n[bold green][OK] Audio Brief completed![/bold green]")
            beep()
            time.sleep(1)
            break

        if kbhit():
            key = getch().decode("utf-8", errors="ignore").lower()

            if key == " ":
                if not is_paused:
                    speaker.pause()
                    is_paused = True
                else:
                    speaker.resume()
                    is_paused = False
            elif key in ("+", "="):
                if speaker.rate < 10:
                    speaker.rate += 1
            elif key in ("-", "_"):
                if speaker.rate > -10:
                    speaker.rate -= 1
            elif key in ("s", "q", "x", "\x03"):
                speaker.stop()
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
            getch()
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
            "[dim]All voice synthesis runs 100% offline via Piper / PipeWire.[/dim]"
        )
        console.print(Panel(menu_text, border_style="cyan"))

        key = getch().decode("utf-8", errors="ignore").lower()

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
