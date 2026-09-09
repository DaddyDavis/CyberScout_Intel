"""
CyberScout Lab Runner (scout_lab_runner.py)
Assistive DFIR & Lab Command Scaffolding
- 1-Key execution & auto-clipboard injection for complex terminal syntax
- Eliminates syntax typing errors and hand fatigue
- Covers Nmap, Wireshark/tshark, PowerShell IR, Sysinternals, WSL2/Kali, and usbipd
"""

import os
import sys
import subprocess
import msvcrt
import winsound
from typing import Dict, List, Optional
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.syntax import Syntax

from clipboard_helper import set_clipboard_text

console = Console(force_terminal=True, legacy_windows=False)

# Command Catalog
LAB_CATALOG: Dict[str, Dict] = {
    "1": {
        "title": "Network Recon & Vulnerability Scanning (Nmap)",
        "items": [
            {
                "name": "Stealth SYN Scan with OS & Version Detection",
                "cmd": "nmap -sS -sV -O -T4 127.0.0.1",
                "desc": "Fast SYN scan detecting open ports, running daemon versions, and OS fingerprint."
            },
            {
                "name": "Comprehensive Vulnerability Script Engine (NSE)",
                "cmd": "nmap -sV --script=vuln -T4 127.0.0.1",
                "desc": "Executes automated vulnerability checks against detected service versions."
            },
            {
                "name": "Subnet Ping Sweep (Live Host Discovery)",
                "cmd": "nmap -sn -PR 192.168.1.0/24",
                "desc": "Discovers active hosts on the local subnet without triggering full port scans."
            },
            {
                "name": "Fast UDP Top Ports Audit",
                "cmd": "nmap -sU --top-ports 20 -T4 127.0.0.1",
                "desc": "Audits high-risk UDP daemons (DNS, DHCP, SNMP, NTP)."
            }
        ]
    },
    "2": {
        "title": "Packet Inspection & PCAP Extraction (Wireshark / tshark)",
        "items": [
            {
                "name": "Live HTTP Request & Host Sniffer",
                "cmd": 'tshark -i 1 -Y "http.request" -T fields -e ip.src -e http.host -e http.request.uri',
                "desc": "Extracts outbound web targets and URI paths in real-time."
            },
            {
                "name": "DNS Query Resolution Monitor",
                "cmd": 'tshark -i 1 -Y "dns.flags.response == 0" -T fields -e ip.src -e dns.qry.name',
                "desc": "Captures all outbound domain resolution requests to identify beaconing or exfil."
            },
            {
                "name": "Cleartext Authentication & Form POST Sniffer",
                "cmd": 'tshark -i 1 -Y "http.request.method == POST and http contains password"',
                "desc": "Isolates unencrypted credentials or sensitive parameters submitted via HTTP."
            },
            {
                "name": "Standard Tactical Wireshark Capture Filter",
                "cmd": "tcp port 80 or tcp port 443 or udp port 53",
                "desc": "Pre-filtering string for Wireshark capture setup."
            }
        ]
    },
    "3": {
        "title": "Windows Incident Response & Forensics (PowerShell)",
        "items": [
            {
                "name": "Audit Failed Logins (Security Event ID 4625)",
                "cmd": "Get-WinEvent -FilterHashtable @{LogName='Security';Id=4625} -MaxEvents 20 | Format-Table TimeCreated, Message -Wrap",
                "desc": "Reveals brute-force or unauthorized logon attempts with timestamps."
            },
            {
                "name": "Audit Successful Interactive Logins (Event ID 4624)",
                "cmd": "Get-WinEvent -FilterHashtable @{LogName='Security';Id=4624} -MaxEvents 25 | Format-Table TimeCreated, Id, Message -Wrap",
                "desc": "Audits successful local and remote desktop (RDP) authentications."
            },
            {
                "name": "Established TCP Connections with Process Names",
                "cmd": 'Get-NetTCPConnection -State Established | Select-Object LocalAddress, LocalPort, RemoteAddress, RemotePort, OwningProcess, @{N="Process";E={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}} | Format-Table -AutoSize',
                "desc": "Correlates active socket connections directly with local Windows binary names."
            },
            {
                "name": "Unquoted Service Paths Vulnerability Audit",
                "cmd": "Get-CimInstance win32_service | Where-Object {$_.PathName -notmatch '^\"' -and $_.PathName -match '\\s' -and $_.PathName -notmatch 'C:\\\\Windows'} | Select-Object Name, PathName, StartMode",
                "desc": "Identifies privilege escalation opportunities caused by unquoted spaces in paths."
            }
        ]
    },
    "4": {
        "title": "Linux & WSL2 Incident Response (Kali / Ubuntu)",
        "items": [
            {
                "name": "Active Listening Sockets with Process Names",
                "cmd": "ss -tulpn",
                "desc": "Displays all listening TCP/UDP endpoints with owning PIDs."
            },
            {
                "name": "Live Authentication Log Monitor (Failed SSH)",
                "cmd": "tail -f /var/log/auth.log | grep -i 'failed'",
                "desc": "Real-time surveillance of remote authentication rejections."
            },
            {
                "name": "SUID Binaries Privilege Escalation Audit",
                "cmd": "find / -perm -4000 -type f 2>/dev/null",
                "desc": "Discovers root-owned binaries with the SUID bit set for escalation analysis."
            },
            {
                "name": "ADS-B Radar (readsb & tar1090) Pipeline Health",
                "cmd": "sudo systemctl status readsb nginx",
                "desc": "Verifies local reverse proxy and ADS-B aircraft decoder daemons."
            }
        ]
    },
    "5": {
        "title": "Hardware Routing & Peripheral Scaffolding (usbipd & ADB)",
        "items": [
            {
                "name": "List All Host USB Devices (Hardware Bus IDs)",
                "cmd": "usbipd list",
                "desc": "Discovers Bus IDs for SDRs, phones, and microcontroller interfaces."
            },
            {
                "name": "Attach USB Hardware Directly to WSL2",
                "cmd": "usbipd attach --wsl --busid 1-1",
                "desc": "Routes physical radio/USB peripherals into the Kali WSL environment."
            },
            {
                "name": "Launch scrcpy High-Performance Wireless Mirror",
                "cmd": "scrcpy --max-fps=60 --video-bit-rate=8M --stay-awake",
                "desc": "Zero-latency Android HUD mirror with host control."
            }
        ]
    }
}

def execute_command_inline(cmd_str: str):
    """Executes the command locally and prints stdout/stderr."""
    console.print(f"\n[bold cyan]>> Executing:[/bold cyan] [yellow]{cmd_str}[/yellow]\n")
    try:
        # Determine shell: PowerShell for PS syntax, else cmd
        is_powershell = "Get-" in cmd_str or "Select-Object" in cmd_str
        shell_cmd = ["powershell.exe", "-NoProfile", "-Command", cmd_str] if is_powershell else cmd_str
        
        proc = subprocess.run(shell_cmd, capture_output=True, text=True, timeout=60)
        
        if proc.stdout:
            console.print(Panel(proc.stdout.strip(), border_style="green", title="Execution Output"))
        if proc.stderr:
            console.print(Panel(proc.stderr.strip(), border_style="red", title="Execution Errors"))
        
        winsound.MessageBeep(winsound.MB_OK)
    except Exception as e:
        console.print(f"[bold red][!] Execution failed: {e}[/bold red]")
    
    console.print("\n[dim]Press any key to return to category...[/dim]")
    msvcrt.getch()

def show_category_menu(cat_key: str):
    cat_data = LAB_CATALOG[cat_key]
    items = cat_data["items"]

    while True:
        console.clear()
        header = (
            f"[bold cyan]CYBERSCOUT LAB RUNNER[/bold cyan] [dim]|[/dim] "
            f"[bold green]{cat_data['title']}[/bold green]\n"
            "[dim]Select recipe number to instantly copy syntax to clipboard with zero typing.[/dim]"
        )
        console.print(Panel(header, border_style="cyan"))

        table = Table(border_style="dim cyan", show_header=True, header_style="bold yellow")
        table.add_column("Key", style="bold cyan", width=6)
        table.add_column("Recipe / Objective", style="bold white", width=34)
        table.add_column("Command Preview", style="dim green")

        for idx, item in enumerate(items, start=1):
            table.add_row(f"[{idx}]", item["name"], item["cmd"][:70] + ("..." if len(item["cmd"]) > 70 else ""))

        console.print(table)
        console.print("\n[bold white]Actions:[/bold white] Press [bold cyan][1 - " + str(len(items)) + "][/bold cyan] to select | [bold red][b][/bold red] Back to Categories")

        key = msvcrt.getch().decode("utf-8", errors="ignore").lower()

        if key in ("b", "q", "x"):
            break

        if key.isdigit():
            idx = int(key)
            if 1 <= idx <= len(items):
                selected = items[idx - 1]
                
                # Auto-copy to clipboard immediately
                set_clipboard_text(selected["cmd"])
                winsound.MessageBeep(winsound.MB_ICONASTERISK)

                console.clear()
                action_box = (
                    f"[bold green][OK] COMMAND PRIMED ON WINDOWS CLIPBOARD![/bold green]\n\n"
                    f"[bold white]Objective:[/bold white] {selected['name']}\n"
                    f"[dim]{selected['desc']}[/dim]\n\n"
                    f"[bold yellow]Syntax:[/bold yellow]\n"
                    f"[bold cyan]{selected['cmd']}[/bold cyan]\n\n"
                    f"[white]Clipboard is loaded—simply press [bold green]Ctrl + V[/bold green] in your lab terminal.[/white]"
                )
                console.print(Panel(action_box, border_style="green", title="Zero-Typing Scaffolding"))
                console.print(
                    "[bold white]Options (1-Key):[/bold white] "
                    "[bold yellow][e] Execute Directly Here[/bold yellow] | "
                    "[bold cyan][c] Re-copy[/bold cyan] | "
                    "[dim][Any Other Key] Back[/dim]"
                )

                sub_key = msvcrt.getch().decode("utf-8", errors="ignore").lower()
                if sub_key == "e":
                    execute_command_inline(selected["cmd"])
                elif sub_key == "c":
                    set_clipboard_text(selected["cmd"])
                    winsound.Beep(1200, 100)

def run_lab_runner():
    """Main hub for Lab Runner."""
    while True:
        console.clear()
        menu_text = (
            "[bold cyan]CYBERSCOUT LAB RUNNER (DFIR COMMAND SCAFFOLDING)[/bold cyan]\n"
            "[dim]Assistive 1-key terminal launcher mitigating typing fatigue for security labs.[/dim]\n\n"
            "[bold white]Select Command Category (1-Key):[/bold white]\n"
            "  [bold cyan][1][/bold cyan] Network Recon & Scanning (Nmap)\n"
            "  [bold green][2][/bold green] Packet Inspection & Extraction (Wireshark / tshark)\n"
            "  [bold yellow][3][/bold yellow] Windows Incident Response & Forensics (PowerShell)\n"
            "  [bold magenta][4][/bold magenta] Linux & WSL2 Tactical Commands (Kali)\n"
            "  [bold blue][5][/bold blue] Hardware Routing & Peripherals (usbipd & ADB)\n"
            "  [bold red][q][/bold red] Return to CyberScout Hub\n\n"
            "[dim]Every recipe auto-copies to Windows Clipboard with syntax flags pre-configured.[/dim]"
        )
        console.print(Panel(menu_text, border_style="cyan"))

        key = msvcrt.getch().decode("utf-8", errors="ignore").lower()

        if key in LAB_CATALOG:
            show_category_menu(key)
        elif key in ("q", "x", "b"):
            break

if __name__ == "__main__":
    run_lab_runner()
