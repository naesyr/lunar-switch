import asyncio
import json
import os
import subprocess
import threading
import time
import tkinter as tk
from tkinter import messagebox

from tapo import ApiClient

CONFIG_FILE = "config.json"
DEFAULT_MOONLIGHT_EXE = r"C:\Program Files\Moonlight Game Streaming\Moonlight.exe"


def load_config() -> dict:
    """Load saved configuration from config.json."""
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_config(cfg: dict):
    """Save configuration to config.json."""
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)


def prompt_config(root: tk.Tk, existing: dict | None = None) -> dict | None:
    """Open a simple setup dialog to ask for credentials and IPs."""
    existing = existing or {}
    dialog = tk.Toplevel(root)
    dialog.title("Setup - Remote PC Control")
    dialog.geometry("420x320")
    dialog.resizable(False, False)
    dialog.grab_set()

    fields = [
        ("Tapo Email:", "tapo_email", existing.get("tapo_email", ""), ""),
        ("Tapo Password:", "tapo_password", existing.get("tapo_password", ""), "*"),
        ("Smart Plug Local IP:", "plug_ip", existing.get("plug_ip", "192.168.1.XX"), ""),
        ("Host PC Tailscale IP:", "tailscale_ip", existing.get("tailscale_ip", "100.X.X.X"), ""),
        ("Moonlight App Name:", "moonlight_app", existing.get("moonlight_app", "Desktop"), ""),
        ("Moonlight.exe Path:", "moonlight_exe", existing.get("moonlight_exe", DEFAULT_MOONLIGHT_EXE), ""),
    ]

    entries = {}
    for row, (label_text, key, default_val, show_char) in enumerate(fields):
        tk.Label(dialog, text=label_text, anchor="w").grid(row=row, column=0, padx=12, pady=6, sticky="w")
        entry = tk.Entry(dialog, width=32, show=show_char)
        entry.insert(0, default_val)
        entry.grid(row=row, column=1, padx=10, pady=6)
        entries[key] = entry

    result = {}

    def on_save():
        for _, key, _, _ in fields:
            val = entries[key].get().strip()
            if not val:
                messagebox.showerror("Missing Field", f"Please fill in '{key}'.", parent=dialog)
                return
            result[key] = val
        save_config(result)
        dialog.destroy()

    btn_save = tk.Button(dialog, text="Save Settings", bg="#1976d2", fg="white", width=18, command=on_save)
    btn_save.grid(row=len(fields), column=0, columnspan=2, pady=18)

    root.wait_window(dialog)
    return result if result else None


def ping_pc(ip: str) -> bool:
    """Check if the host PC responds over Tailscale on Windows."""
    res = subprocess.run(
        ["ping", "-n", "1", "-w", "1000", ip],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    return res.returncode == 0


# ---------------------------------------------------------------------------
# SMART PLUG CONTROL
# Replace this function with another one from alternatives.py if needed.
# ---------------------------------------------------------------------------
async def control_plug(state: bool, cfg: dict):
    """Turn the TP-Link Tapo P100 smart plug on (True) or off (False)."""
    client = ApiClient(cfg["tapo_email"], cfg["tapo_password"])
    device = await client.p100(cfg["plug_ip"])
    if state:
        await device.on()
    else:
        await device.off()


def start_boot_sequence(cfg: dict, status_var: tk.StringVar, buttons: list[tk.Button]):
    def task():
        try:
            for b in buttons:
                b.config(state=tk.DISABLED)

            tailscale_ip = cfg["tailscale_ip"]
            status_var.set("Checking if host PC is already online...")

            if not ping_pc(tailscale_ip):
                status_var.set("Powering on smart plug...")
                asyncio.run(control_plug(True, cfg))

                status_var.set("Waiting for Windows to boot (max 90s)...")
                ready = False
                for _ in range(45):
                    if ping_pc(tailscale_ip):
                        ready = True
                        break
                    time.sleep(2)

                if not ready:
                    status_var.set("Error: Host PC did not respond on Tailscale.")
                    return

                status_var.set("Host PC online! Launching Moonlight...")
                time.sleep(5)
            else:
                status_var.set("Host PC already online! Launching Moonlight...")

            cmd = [cfg["moonlight_exe"], "stream", tailscale_ip, cfg["moonlight_app"]]
            subprocess.Popen(cmd)
            status_var.set("Moonlight launched!")
        except Exception as e:
            status_var.set(f"Error: {e}")
        finally:
            for b in buttons:
                b.config(state=tk.NORMAL)

    threading.Thread(target=task, daemon=True).start()


def power_off_plug(cfg: dict, status_var: tk.StringVar, buttons: list[tk.Button]):
    def task():
        try:
            for b in buttons:
                b.config(state=tk.DISABLED)

            status_var.set("Verifying Windows is shut down...")
            if ping_pc(cfg["tailscale_ip"]):
                status_var.set("Aborted: Host PC is still online! Shut down Windows first.")
                return

            status_var.set("Safety check passed. Waiting 10s...")
            time.sleep(10)
            status_var.set("Powering off smart plug...")
            asyncio.run(control_plug(False, cfg))
            status_var.set("Smart plug powered off. Good night!")
        except Exception as e:
            status_var.set(f"Error: {e}")
        finally:
            for b in buttons:
                b.config(state=tk.NORMAL)

    threading.Thread(target=task, daemon=True).start()


def main():
    root = tk.Tk()
    root.title("Remote PC Control (Windows)")
    root.geometry("380x280")
    root.resizable(False, False)

    cfg = load_config()
    if not cfg:
        cfg = prompt_config(root)
        if not cfg:
            root.destroy()
            return

    status_var = tk.StringVar(value="Ready")

    tk.Label(
        root,
        text="Windows Host (Moonlight + Tapo P100)",
        font=("Segoe UI", 11, "bold"),
    ).pack(pady=12)

    btn_on = tk.Button(
        root,
        text="Power On & Launch Moonlight",
        bg="#2e7d32",
        fg="white",
        font=("Segoe UI", 10, "bold"),
        width=28,
        height=2,
    )
    btn_on.pack(pady=5)

    btn_off = tk.Button(
        root,
        text="Power Off Smart Plug",
        bg="#c62828",
        fg="white",
        font=("Segoe UI", 10, "bold"),
        width=28,
        height=2,
    )
    btn_off.pack(pady=5)

    btn_settings = tk.Button(
        root,
        text="Settings (IDs & IPs)",
        width=20,
    )
    btn_settings.pack(pady=6)

    buttons = [btn_on, btn_off, btn_settings]

    btn_on.config(command=lambda: start_boot_sequence(cfg, status_var, buttons))
    btn_off.config(command=lambda: power_off_plug(cfg, status_var, buttons))

    def open_settings():
        nonlocal cfg
        updated = prompt_config(root, cfg)
        if updated:
            cfg = updated
            status_var.set("Settings updated.")

    btn_settings.config(command=open_settings)

    tk.Label(root, textvariable=status_var, fg="#333", wraplength=340).pack(pady=6)
    root.mainloop()


if __name__ == "__main__":
    main()
