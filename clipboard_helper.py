import tkinter as tk
import subprocess

def get_clipboard_text():
    try:
        r = tk.Tk()
        r.withdraw()
        val = r.clipboard_get()
        r.destroy()
        return val.strip() if val else ""
    except Exception:
        # Fallback to PowerShell
        try:
            out = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command", "Get-Clipboard"],
                text=True,
                encoding="utf-8",
                errors="replace"
            )
            return out.strip() if out else ""
        except Exception:
            return ""

def set_clipboard_text(text):
    try:
        r = tk.Tk()
        r.withdraw()
        r.clipboard_clear()
        r.clipboard_append(text)
        r.update()
        r.destroy()
        return True
    except Exception:
        try:
            p = subprocess.Popen(["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value $input"],
                                 stdin=subprocess.PIPE, text=True, encoding="utf-8")
            p.communicate(input=text)
            return True
        except Exception:
            return False
