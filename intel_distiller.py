import os
import sys
import msvcrt
import datetime
import winsound
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.table import Table
from rich.live import Live
from rich.text import Text

from clipboard_helper import get_clipboard_text, set_clipboard_text
from ai_engine import AIEngine, AVAILABLE_MODELS, chunk_text
from scout_drill import start_drill_hub
from scout_audio import run_audio_brief
from scout_lab_runner import run_lab_runner

console = Console(force_terminal=True, legacy_windows=False)
ai = AIEngine(default_model="qwen2.5-coder:7b")

DROPZONE_DIR = os.path.join(os.path.dirname(__file__), "dropzone")
NOTES_DIR = os.path.join(os.path.dirname(__file__), "Notes")

os.makedirs(DROPZONE_DIR, exist_ok=True)
os.makedirs(NOTES_DIR, exist_ok=True)

current_text = ""
current_source = "None"
last_output = ""
last_mode_name = ""

def load_from_clipboard():
    global current_text, current_source
    text = get_clipboard_text()
    if text:
        current_text = text
        current_source = "Windows Clipboard"
        return True
    return False

def load_from_dropzone():
    global current_text, current_source
    files = [f for f in os.listdir(DROPZONE_DIR) if f.endswith(('.txt', '.md', '.log'))]
    if not files:
        console.print(f"[yellow][!] No text files found in: {DROPZONE_DIR}[/yellow]")
        console.print("[dim]Drop a .txt or .md file into the folder and try again.[/dim]")
        return False
    
    file_path = os.path.join(DROPZONE_DIR, files[0])
    try:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            current_text = f.read().strip()
            current_source = f"File: {files[0]}"
            return True
    except Exception as e:
        console.print(f"[red][!] Error reading file: {e}[/red]")
        return False

def render_header():
    console.clear()
    header_text = (
        "[bold cyan][INTEL] CYBERSCOUT INTEL[/bold cyan] [white]|[/white] "
        "[bold green]DeVry Coursework & Intel Distiller[/bold green]\n"
        f"[dim]Hardware: NVIDIA RTX 3050 (4GB CUDA) | Dedicated Engine: [bold yellow]{ai.model}[/bold yellow] | Port: 11434[/dim]"
    )
    console.print(Panel(header_text, border_style="cyan"))

    # Ingestion Source Panel
    if current_text:
        word_count = len(current_text.split())
        char_count = len(current_text)
        preview = current_text[:180].replace("\n", " ") + ("..." if len(current_text) > 180 else "")
        source_info = (
            f"[bold green]Ingested Source:[/bold green] {current_source} | "
            f"[bold cyan]Words:[/bold cyan] {word_count:,} | "
            f"[bold cyan]Chars:[/bold cyan] {char_count:,}\n"
            f"[dim]Preview: \"{preview}\"[/dim]"
        )
        console.print(Panel(source_info, border_style="green", title="Active Ingest Buffer"))
    else:
        empty_info = (
            "[bold yellow]No text in buffer.[/bold yellow]\n"
            "[white]Copy (`Ctrl + C`) your DeVry reading, lab guide, or prompt, then hit [bold cyan]\\[c][/bold cyan] to load.[/white]"
        )
        console.print(Panel(empty_info, border_style="yellow", title="Active Ingest Buffer"))

    # Quick Menu
    menu_bar = (
        "[bold white]1-Key Academic Distiller:[/bold white] "
        "[bold cyan][1][/bold cyan] Executive Brief | "
        "[bold green][2][/bold green] Discussion Post | "
        "[bold magenta][3][/bold magenta] CLI Extractor | "
        "[bold yellow][4][/bold yellow] Quiz Drill\n\n"
        "[bold white]Assistive & Cognitive Suite:[/bold white] "
        "[bold cyan][5][/bold cyan] Flash-Drill (Spaced Repetition) | "
        "[bold green][6][/bold green] Audio-Brief (Eyes-Free TTS) | "
        "[bold yellow][7][/bold yellow] Lab Runner (DFIR Scaffolding)\n\n"
        "[bold white]Tools:[/bold white] "
        "[bold cyan]\\[c][/bold cyan] Read Clipboard | "
        "[bold green]\\[f][/bold green] Read Dropzone | "
        "[bold red]\\[x][/bold red] Exit"
    )
    console.print(Panel(menu_bar, border_style="dim white"))

def run_ai_task(mode_key: str, mode_name: str):
    global last_output, last_mode_name
    if not current_text:
        console.print("[bold red][!] No text in buffer to process. Copy text to clipboard and press \\[c].[/bold red]")
        return

    render_header()
    word_count = len(current_text.split())

    if mode_key == "brief":
        chunks = chunk_text(current_text, max_words=1800)
        total_chunks = len(chunks)

        if total_chunks > 1:
            console.print(f"\n[bold cyan]>> Ingest Buffer:[/bold cyan] {word_count:,} words ({total_chunks} sequential chunks).")
            console.print("[bold yellow]>> Initiating Sequential Zero-Loss Academic Extraction (Zero Context Truncation)...[/bold yellow]\n")

            def on_progress(idx, total, msg):
                console.print(f"[bold cyan]>> [{idx}/{total}][/bold cyan] [green]{msg}[/green]")

            formatted_md, _ = ai.process_brief_multichunk(current_text, progress_callback=on_progress)
            last_output = formatted_md
            last_mode_name = mode_name

            render_header()
            console.print(f"\n[bold cyan]>> {mode_name} (Zero-Loss Academic Study Matrix):[/bold cyan]\n")
            console.print(Markdown(last_output))
        else:
            console.print(f"\n[bold cyan]>> Generating {mode_name} using {ai.model}...[/bold cyan]\n")
            formatted_md, _ = ai.process_brief_multichunk(current_text)
            last_output = formatted_md
            last_mode_name = mode_name

            render_header()
            console.print(f"\n[bold cyan]>> {mode_name} (Zero-Loss Academic Study Matrix):[/bold cyan]\n")
            console.print(Markdown(last_output))

    else:
        console.print(f"\n[bold cyan]>> Generating {mode_name} using {ai.model}...[/bold cyan]\n")
        active_input = current_text
        if word_count > 2000:
            console.print(f"[dim yellow]>> Note: Text buffer is {word_count:,} words. Distilling first 2,000 words for focused {mode_name}...[/dim yellow]\n")
            active_input = " ".join(current_text.split()[:2000])

        accumulated = []
        with Live(console=console, refresh_per_second=10) as live:
            for chunk in ai.stream_generate(mode_key, active_input):
                accumulated.append(chunk)
                full_text = "".join(accumulated)
                live.update(Markdown(full_text))

        last_output = "".join(accumulated)
        last_mode_name = mode_name

    # Auditory ping to notify completion
    winsound.MessageBeep()

    console.print("\n[dim]" + "-" * 60 + "[/dim]")
    console.print("[bold green][OK] Generation Complete![/bold green]")
    
    # True 1-Key Automation: Auto-Copy & Auto-Save
    copy_to_clipboard()
    save_last_note()

def save_last_note():
    if not last_output:
        console.print("[yellow][!] No generated output to save yet.[/yellow]")
        return
    
    console.print("[dim]>> Generating smart title...[/dim]")
    smart_title = ai.generate_title(current_text)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{smart_title}_{timestamp}.md"
    file_path = os.path.join(NOTES_DIR, filename)

    content = f"""# {last_mode_name}
**Generated:** {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**Model:** {ai.model}  
**Source:** {current_source}  

---

{last_output}

---
## Raw Ingest Excerpt:
{current_text[:500]}...
"""
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    console.print(f"[bold green][OK] Note saved to: {file_path}[/bold green]")

def copy_to_clipboard():
    if not last_output:
        console.print("[yellow][!] No generated output to copy yet.[/yellow]")
        return
    if set_clipboard_text(last_output):
        console.print("[bold green][OK] Output copied to Windows Clipboard! Ready to paste (Ctrl + V) into DeVry Canvas.[/bold green]")
    else:
        console.print("[red][!] Failed to copy to clipboard.[/red]")

def main():
    load_from_clipboard()

    while True:
        render_header()
        
        # Non-blocking single key wait
        key = msvcrt.getch().decode("utf-8", errors="ignore").lower()

        if key == '1':
            run_ai_task("brief", "Executive Intel Brief (TL;DR)")
            console.print("\n[dim]Press any key to continue...[/dim]")
            msvcrt.getch()
        elif key == '2':
            run_ai_task("discussion", "Discussion Board Post")
            console.print("\n[dim]Press any key to continue...[/dim]")
            msvcrt.getch()
        elif key == '3':
            run_ai_task("commands", "CLI Command & Tool Extractor")
            console.print("\n[dim]Press any key to continue...[/dim]")
            msvcrt.getch()
        elif key == '4':
            run_ai_task("quiz", "Rapid Comprehension Quiz")
            console.print("\n[dim]Press any key to continue...[/dim]")
            msvcrt.getch()
        elif key == '5':
            start_drill_hub(active_markdown=last_output)
        elif key == '6':
            run_audio_brief(active_markdown=last_output)
        elif key == '7':
            run_lab_runner()
        elif key == 'c':
            if load_from_clipboard():
                console.print("[bold green][OK] Ingested fresh text from Windows Clipboard![/bold green]")
            else:
                console.print("[yellow][!] Clipboard is empty or contains non-text data.[/yellow]")
        elif key == 'f':
            if load_from_dropzone():
                console.print("[bold green][OK] Ingested file from dropzone![/bold green]")
        elif key == 'y':
            copy_to_clipboard()
            console.print("[dim]Press any key to continue...[/dim]")
            msvcrt.getch()
        elif key == 's':
            save_last_note()
            console.print("[dim]Press any key to continue...[/dim]")
            msvcrt.getch()
        elif key == 'm':
            console.print(f"[bold cyan]>> Dedicated Engine: {ai.model} (Map-Reduce Academic Distiller)[/bold cyan]")
            console.print("[dim]Press any key to continue...[/dim]")
            msvcrt.getch()
        elif key in ('x', 'q'):
            console.print("\n[cyan]CyberScout Intel shutdown complete. Stay tactical.[/cyan]")
            break

if __name__ == "__main__":
    main()
