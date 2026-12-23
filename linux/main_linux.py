import asyncio
import os
import subprocess
import threading
import time
import tkinter as tk

from dotenv import load_dotenv
from tapo import ApiClient

# Load environment variables from .env file
load_dotenv()

TAPO_EMAIL = os.getenv("TAPO_EMAIL", "")
TAPO_PASSWORD = os.getenv("TAPO_PASSWORD", "")
TAPO_IP = os.getenv("TAPO_IP", "192.168.1.XX")
TAILSCALE_IP = os.getenv("TAILSCALE_IP", "100.X.X.X")
MOONLIGHT_APP = os.getenv("MOONLIGHT_APP", "Desktop")
USE_FLATPAK = os.getenv("USE_FLATPAK", "true").lower() == "true"

if USE_FLATPAK:
    MOONLIGHT_CMD = [
        "flatpak",
        "run",
        "com.moonlight_stream.Moonlight",
        "stream",
        TAILSCALE_IP,
        MOONLIGHT_APP,
    ]
else:
    MOONLIGHT_CMD = ["moonlight", "stream", TAILSCALE_IP, MOONLIGHT_APP]


def ping_pc(ip: str) -> bool:
    """Check if the host PC responds over Tailscale."""
    res = subprocess.run(
        ["ping", "-c", "1", "-W", "1", ip],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return res.returncode == 0


# ---------------------------------------------------------------------------
# SMART PLUG CONTROL
# Replace this function with another one from alternatives.py if needed.
# ---------------------------------------------------------------------------
async def tapo_set_power(state: bool, ip_plug: str):
    """Turn the Tapo P100 smart plug on (True) or off (False)."""
    if not TAPO_EMAIL or not TAPO_PASSWORD:
        raise ValueError("Missing TAPO_EMAIL or TAPO_PASSWORD in your .env file.")
    client = ApiClient(TAPO_EMAIL, TAPO_PASSWORD)
    device = await client.p100(ip_plug)
    if state:
        await device.on()
    else:
        await device.off()


def start_boot_sequence(status_var: tk.StringVar, btn_on: tk.Button, btn_off: tk.Button):
    def task():
        try:
            btn_on.config(state=tk.DISABLED)
            btn_off.config(state=tk.DISABLED)
            status_var.set("Checking if the host PC is already online...")

            if not ping_pc(TAILSCALE_IP):
                status_var.set("Powering on Tapo P100 smart plug...")
                asyncio.run(tapo_set_power(True, TAPO_IP))

                status_var.set("Waiting for Windows to boot (max 90s)...")
                ready = False
                for _ in range(45):
                    if ping_pc(TAILSCALE_IP):
                        ready = True
                        break
                    time.sleep(2)

                if not ready:
                    status_var.set("Error: Host PC did not respond on Tailscale.")
                    return

                # Brief buffer to let Sunshine finish starting up
                status_var.set("Host PC is online! Launching Moonlight...")
                time.sleep(5)
            else:
                status_var.set("Host PC is already online! Launching Moonlight...")

            subprocess.Popen(MOONLIGHT_CMD)
            status_var.set("Moonlight launched!")
        except Exception as e:
            status_var.set(f"Error: {e}")
        finally:
            btn_on.config(state=tk.NORMAL)
            btn_off.config(state=tk.NORMAL)

    threading.Thread(target=task, daemon=True).start()


def power_off_plug(status_var: tk.StringVar, btn_on: tk.Button, btn_off: tk.Button):
    def task():
        try:
            btn_on.config(state=tk.DISABLED)
            btn_off.config(state=tk.DISABLED)
            status_var.set("Verifying that Windows is shut down...")

            # Safety check: refuse to cut power if the PC still responds to ping
            if ping_pc(TAILSCALE_IP):
                status_var.set("Aborted: Host PC is still online! Shut down Windows first.")
                return

            status_var.set("Safety check passed. Waiting 10s before cutting power...")
            time.sleep(10)
            status_var.set("Powering off Tapo P100 smart plug...")
            asyncio.run(tapo_set_power(False, TAPO_IP))
            status_var.set("Smart plug powered off. Good night!")
        except Exception as e:
            status_var.set(f"Error: {e}")
        finally:
            btn_on.config(state=tk.NORMAL)
            btn_off.config(state=tk.NORMAL)

    threading.Thread(target=task, daemon=True).start()


def main():
    root = tk.Tk()
    root.title("Remote PC Control (Linux)")
    root.geometry("360x240")
    root.resizable(False, False)

    status_var = tk.StringVar(value="Ready")

    label = tk.Label(
        root,
        text="Windows Host (Moonlight + Tapo P100)",
        font=("Arial", 11, "bold"),
    )
    label.pack(pady=12)

    btn_on = tk.Button(
        root,
        text="Power On & Launch Moonlight",
        bg="#2e7d32",
        fg="white",
        font=("Arial", 10, "bold"),
        width=28,
        height=2,
        command=lambda: start_boot_sequence(status_var, btn_on, btn_off),
    )
    btn_on.pack(pady=5)

    btn_off = tk.Button(
        root,
        text="Power Off Smart Plug",
        bg="#c62828",
        fg="white",
        font=("Arial", 10, "bold"),
        width=28,
        height=2,
        command=lambda: power_off_plug(status_var, btn_on, btn_off),
    )
    btn_off.pack(pady=5)

    status_label = tk.Label(root, textvariable=status_var, fg="#333", wraplength=320)
    status_label.pack(pady=10)

    root.mainloop()


if __name__ == "__main__":
    main()
