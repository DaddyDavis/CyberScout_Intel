"""
CyberScout Flash-Drill (scout_drill.py)
Assistive Spaced Repetition & Cognitive Scaffolding
- 1-Key Interface (Space to flip, 1 for Easy, 2 for Re-queue)
- Parses Markdown tables and definition lists from Notes/
- Zero typing required
"""

import os
import re
import random
import msvcrt
import winsound
from typing import List, Dict, Optional
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.table import Table

console = Console(force_terminal=True, legacy_windows=False)
NOTES_DIR = os.path.join(os.path.dirname(__file__), "Notes")

def parse_markdown_to_cards(markdown_text: str) -> List[Dict[str, str]]:
    """
    Extracts terms and definitions from Markdown tables and structured bullet lists.
    """
    cards = []
    lines = markdown_text.splitlines()
    current_section = "General Concept"

    # Regex patterns for various Markdown formats
    heading_pattern = re.compile(r"^#{1,4}\s+(?:\[(.*?)\]|(.*))")
    bullet_bold_pattern = re.compile(r"^[-*]\s+\*\*([^*:]+)\*\*[:\-—\s]+(.*)")
    bullet_dash_pattern = re.compile(r"^[-*]\s+([A-Za-z0-9\s/_\-\(\)]+?)[:\-—]\s+(.*)")
    table_row_pattern = re.compile(r"^\|(.+)\|$")

    in_table = False
    table_headers = []

    for line in lines:
        line_str = line.strip()
        if not line_str:
            continue

        # Heading detection
        h_match = heading_pattern.match(line_str)
        if h_match:
            current_section = (h_match.group(1) or h_match.group(2) or "Core Concepts").strip()
            in_table = False
            continue

        # Table detection
        if line_str.startswith("|") and line_str.endswith("|"):
            parts = [p.strip() for p in line_str.split("|")[1:-1]]
            if not parts:
                continue
            
            # Check if divider line like |---|---|
            if all(re.match(r"^:?-+:?$", p) for p in parts):
                in_table = True
                continue
            
            if not in_table:
                table_headers = parts
            else:
                if len(parts) >= 2:
                    term = parts[0]
                    # Combine other columns as definition
                    def_text = " | ".join(parts[1:])
                    if term and def_text and len(term) < 100:
                        cards.append({
                            "category": current_section,
                            "term": term,
                            "definition": def_text
                        })
            continue
        else:
            in_table = False

        # Bold Bullet pattern: - **Term**: Definition
        b_match = bullet_bold_pattern.match(line_str)
        if b_match:
            term = b_match.group(1).strip()
            definition = b_match.group(2).strip()
            if term and definition and len(term) < 100:
                cards.append({
                    "category": current_section,
                    "term": term,
                    "definition": definition
                })
            continue

        # Simple Bullet with delimiter: - Term: Definition
        d_match = bullet_dash_pattern.match(line_str)
        if d_match:
            term = d_match.group(1).strip()
            definition = d_match.group(2).strip()
            if term and definition and len(term) < 60 and not term.lower().startswith("note"):
                cards.append({
                    "category": current_section,
                    "term": term,
                    "definition": definition
                })
            continue

    # Deduplicate cards while preserving order
    seen = set()
    unique_cards = []
    for c in cards:
        key = c["term"].lower()
        if key not in seen and len(c["definition"]) > 4:
            seen.add(key)
            unique_cards.append(c)

    return unique_cards

def get_latest_note_content() -> Optional[tuple[str, str]]:
    """Returns (filename, content) of the most recent Markdown file in Notes/"""
    if not os.path.exists(NOTES_DIR):
        return None
    files = [os.path.join(NOTES_DIR, f) for f in os.listdir(NOTES_DIR) if f.endswith(".md")]
    if not files:
        return None
    latest_file = max(files, key=os.path.getmtime)
    try:
        with open(latest_file, "r", encoding="utf-8", errors="replace") as f:
            return os.path.basename(latest_file), f.read()
    except Exception:
        return None

def run_drill_session(cards: List[Dict[str, str]], source_title: str = "Active Deck"):
    """
    1-Key Spaced Repetition Session:
    - [Space]: Reveal definition
    - [1]: Mastered / Easy
    - [2]: Missed / Hard (re-queues to back of deck)
    - [r]: Shuffle
    - [q] / [x]: Exit
    """
    if not cards:
        console.print("[yellow][!] No extractable flashcard concepts found in source text.[/yellow]")
        console.print("[dim]Press any key to return...[/dim]")
        msvcrt.getch()
        return

    deck = list(cards)
    total_cards = len(deck)
    mastered_count = 0

    while deck:
        card = deck.pop(0)
        category = card.get("category", "General Security")
        term = card.get("term", "")
        definition = card.get("definition", "")

        revealed = False

        while True:
            console.clear()
            header = (
                f"[bold cyan]CYBERSCOUT FLASH-DRILL[/bold cyan] [dim]|[/dim] "
                f"[bold green]{source_title}[/bold green]\n"
                f"[dim]Progress: [bold yellow]{mastered_count}/{total_cards} Mastered[/bold yellow] "
                f"({len(deck) + 1} Remaining in Deck)[/dim]"
            )
            console.print(Panel(header, border_style="cyan"))

            # Card Front (Prompt)
            front_text = (
                f"[bold white]Category:[/bold white] [cyan]{category}[/cyan]\n\n"
                f"[bold yellow]CONCEPT / TERM:[/bold yellow]\n"
                f"[bold white]{term}[/bold white]"
            )

            if not revealed:
                front_text += "\n\n[dim white]Thinking of the answer? Press [bold cyan][SPACE][/bold cyan] to reveal definition...[/dim white]"
                console.print(Panel(front_text, border_style="yellow", title=f"Card Front"))
                console.print("\n[dim]Keys: [SPACE] Reveal | [r] Shuffle Deck | [q] Quit Drill[/dim]")
            else:
                front_text += (
                    f"\n\n[bold green]DEFINITION / SIGNIFICANCE:[/bold green]\n"
                    f"[white]{definition}[/white]"
                )
                console.print(Panel(front_text, border_style="green", title="Card Revealed"))
                console.print(
                    "\n[bold white]Rate Your Recall (1-Key):[/bold white] "
                    "[bold green][1] Mastered (Pass)[/bold green] | "
                    "[bold red][2] Need Review (Re-queue)[/bold red] | "
                    "[dim][q] Quit[/dim]"
                )

            # Wait for 1-key input
            key = msvcrt.getch().decode("utf-8", errors="ignore").lower()

            if not revealed:
                if key == " ":
                    revealed = True
                    winsound.Beep(1200, 70)  # Subtle high pip on flip
                    continue
                elif key == "r":
                    deck.insert(0, card)
                    random.shuffle(deck)
                    winsound.Beep(900, 100)
                    break
                elif key in ("q", "x"):
                    return
            else:
                if key == "1":
                    # Mastered
                    mastered_count += 1
                    winsound.Beep(1500, 100)  # Crisp success tone
                    break
                elif key == "2":
                    # Re-queue card to end of deck
                    deck.append(card)
                    winsound.Beep(600, 150)  # Low reminder tone
                    break
                elif key in ("q", "x"):
                    return

    # Deck finished!
    console.clear()
    finish_panel = (
        "[bold green]DRILL SESSION COMPLETE![/bold green]\n\n"
        f"You have fully mastered all [bold cyan]{total_cards}[/bold cyan] concepts from [bold yellow]{source_title}[/bold yellow].\n"
        "[dim]Zero typing fatigue. 100% concept retention.[/dim]"
    )
    console.print(Panel(finish_panel, border_style="green"))
    winsound.MessageBeep(winsound.MB_ICONASTERISK)
    console.print("\n[dim]Press any key to return to menu...[/dim]")
    msvcrt.getch()

def start_drill_hub(active_markdown: Optional[str] = None):
    """Entry point for Flash-Drill from intel_distiller or CLI."""
    console.clear()
    
    cards = []
    source_name = "Active Distilled Note"

    if active_markdown and len(active_markdown.strip()) > 50:
        cards = parse_markdown_to_cards(active_markdown)
    
    if not cards:
        latest = get_latest_note_content()
        if latest:
            source_name, content = latest
            cards = parse_markdown_to_cards(content)

    if not cards:
        console.print("[yellow][!] No active note or saved notes found in Notes/ to drill.[/yellow]")
        console.print("[white]Run an Executive Brief first ([1]), or drop a note into Notes/.[/white]")
        console.print("\n[dim]Press any key to return...[/dim]")
        msvcrt.getch()
        return

    run_drill_session(cards, source_title=source_name)

if __name__ == "__main__":
    start_drill_hub()
