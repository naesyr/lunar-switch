import asyncio
import json
import os
import subprocess
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

import requests

CONFIG_FILE = "config.json"
DEFAULT_MOONLIGHT_EXE = r"C:\Program Files\Moonlight Game Streaming\Moonlight.exe"

# Definition of each supported plug type and its required config fields
PLUG_OPTIONS = {
    "Tapo P100": [
        ("Tapo Email:", "tapo_email", "", ""),
        ("Tapo Password:", "tapo_password", "", "*"),
        ("Plug Local IP:", "plug_ip", "192.168.1.XX", ""),
    ],
    "Tapo P105": [
        ("Tapo Email:", "tapo_email", "", ""),
        ("Tapo Password:", "tapo_password", "", "*"),
        ("Plug Local IP:", "plug_ip", "192.168.1.XX", ""),
    ],
    "Tapo P110": [
        ("Tapo Email:", "tapo_email", "", ""),
        ("Tapo Password:", "tapo_password", "", "*"),
        ("Plug Local IP:", "plug_ip", "192.168.1.XX", ""),
    ],
    "Tapo P115": [
        ("Tapo Email:", "tapo_email", "", ""),
        ("Tapo Password:", "tapo_password", "", "*"),
        ("Plug Local IP:", "plug_ip", "192.168.1.XX", ""),
    ],
    "TP-Link Kasa": [
        ("Plug Local IP:", "plug_ip", "192.168.1.XX", ""),
    ],
    "Shelly (Gen 1)": [
        ("Plug Local IP:", "plug_ip", "192.168.1.XX", ""),
    ],
    "Shelly (Gen 2 / Gen 3)": [
        ("Plug Local IP:", "plug_ip", "192.168.1.XX", ""),
    ],
    "Tuya / Smart Life": [
        ("Plug Local IP:", "plug_ip", "192.168.1.XX", ""),
        ("Tuya Device ID:", "tuya_device_id", "", ""),
        ("Tuya Local Key:", "tuya_local_key", "", "*"),
    ],
    "Meross (Cloud)": [
        ("Meross Email:", "meross_email", "", ""),
        ("Meross Password:", "meross_password", "", "*"),
        ("Device Name:", "meross_device_name", "", ""),
    ],
    "Home Assistant": [
        ("HA URL:", "ha_url", "http://homeassistant.local:8123", ""),
        ("HA Token:", "ha_token", "", "*"),
        ("Entity ID:", "ha_entity_id", "switch.pc_plug", ""),
    ],
    "Wake-on-LAN (No plug)": [
        ("PC MAC Address:", "pc_mac_address", "AA:BB:CC:DD:EE:FF", ""),
    ],
}

COMMON_FIELDS = [
    ("Host PC Tailscale IP:", "tailscale_ip", "100.X.X.X", ""),
    ("Moonlight App Name:", "moonlight_app", "Desktop", ""),
    ("Moonlight.exe Path:", "moonlight_exe", DEFAULT_MOONLIGHT_EXE, ""),
]


def load_config() -> dict:
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_config(cfg: dict):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)


def prompt_config(root: tk.Tk, existing: dict | None = None) -> dict | None:
    """Setup dialog with a smart plug selector and dynamic fields."""
    existing = existing or {}
    dialog = tk.Toplevel(root)
    dialog.title("Setup - Remote PC Control")
    dialog.geometry("460x420")
    dialog.resizable(False, False)
    dialog.grab_set()

    # Smart plug selector
    top_frame = tk.Frame(dialog)
    top_frame.pack(fill="x", padx=12, pady=(12, 4))
    tk.Label(top_frame, text="Smart Plug / Method:", width=20, anchor="w", font=("Segoe UI", 9, "bold")).pack(side="left")

    plug_var = tk.StringVar(value=existing.get("plug_type", "Tapo P100"))
    plug_combo = ttk.Combobox(
        top_frame,
        textvariable=plug_var,
        values=list(PLUG_OPTIONS.keys()),
        state="readonly",
        width=28,
    )
    plug_combo.pack(side="left", padx=6)

    # Dynamic plug-specific fields frame
    plug_fields_frame = tk.LabelFrame(dialog, text="Smart Plug Settings", padx=10, pady=8)
    plug_fields_frame.pack(fill="x", padx=12, pady=8)

    # Common fields frame
    common_frame = tk.LabelFrame(dialog, text="PC & Moonlight Settings", padx=10, pady=8)
    common_frame.pack(fill="x", padx=12, pady=4)

    plug_entries = {}
    common_entries = {}

    for row, (label_text, key, default_val, show_char) in enumerate(COMMON_FIELDS):
        tk.Label(common_frame, text=label_text, width=20, anchor="w").grid(row=row, column=0, pady=4, sticky="w")
        entry = tk.Entry(common_frame, width=30, show=show_char)
        entry.insert(0, existing.get(key, default_val))
        entry.grid(row=row, column=1, padx=6, pady=4)
        common_entries[key] = entry

    def render_plug_fields(*_args):
        for widget in plug_fields_frame.winfo_children():
            widget.destroy()
        plug_entries.clear()

        selected = plug_var.get()
        fields = PLUG_OPTIONS.get(selected, [])
        for row, (label_text, key, default_val, show_char) in enumerate(fields):
            tk.Label(plug_fields_frame, text=label_text, width=20, anchor="w").grid(row=row, column=0, pady=4, sticky="w")
            entry = tk.Entry(plug_fields_frame, width=30, show=show_char)
            entry.insert(0, existing.get(key, default_val))
            entry.grid(row=row, column=1, padx=6, pady=4)
            plug_entries[key] = entry

    plug_combo.bind("<<ComboboxSelected>>", render_plug_fields)
    render_plug_fields()

    result = {}

    def on_save():
        selected = plug_var.get()
        new_cfg = dict(existing)
        new_cfg["plug_type"] = selected

        for entries_dict in (plug_entries, common_entries):
            for key, entry in entries_dict.items():
                val = entry.get().strip()
                if not val:
                    messagebox.showerror("Missing Field", f"Please fill in '{key}'.", parent=dialog)
                    return
                new_cfg[key] = val

        save_config(new_cfg)
        result.update(new_cfg)
        dialog.destroy()

    tk.Button(dialog, text="Save Settings", bg="#1976d2", fg="white", width=20, command=on_save).pack(pady=14)

    root.wait_window(dialog)
    return result if result else None


def ping_pc(ip: str) -> bool:
    res = subprocess.run(
        ["ping", "-n", "1", "-w", "1000", ip],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    return res.returncode == 0


async def control_plug(state: bool, cfg: dict):
    """Dispatch power control based on the selected plug_type."""
    plug_type = cfg.get("plug_type", "Tapo P100")

    if plug_type.startswith("Tapo"):
        from tapo import ApiClient
        client = ApiClient(cfg["tapo_email"], cfg["tapo_password"])
        ip = cfg["plug_ip"]
        if plug_type == "Tapo P105":
            device = await client.p105(ip)
        elif plug_type == "Tapo P110":
            device = await client.p110(ip)
        elif plug_type == "Tapo P115":
            device = await client.p115(ip)
        else:
            device = await client.p100(ip)
        await (device.on() if state else device.off())

    elif plug_type == "TP-Link Kasa":
        from kasa import Discover
        plug = await Discover.discover_single(cfg["plug_ip"])
        await plug.update()
        await (plug.turn_on() if state else plug.turn_off())

    elif plug_type == "Shelly (Gen 1)":
        action = "on" if state else "off"
        res = requests.get(f"http://{cfg['plug_ip']}/relay/0?turn={action}", timeout=5)
        res.raise_for_status()

    elif plug_type == "Shelly (Gen 2 / Gen 3)":
        res = requests.post(
            f"http://{cfg['plug_ip']}/rpc/Switch.Set",
            json={"id": 0, "on": state},
            timeout=5,
        )
        res.raise_for_status()

    elif plug_type == "Tuya / Smart Life":
        import tinytuya
        plug = tinytuya.OutletDevice(
            dev_id=cfg["tuya_device_id"],
            address=cfg["plug_ip"],
            local_key=cfg["tuya_local_key"],
            version=3.3,
        )
        plug.turn_on() if state else plug.turn_off()

    elif plug_type == "Meross (Cloud)":
        from meross_iot.http_api import MerossHttpClient
        from meross_iot.manager import MerossManager
        http_api = await MerossHttpClient.async_from_user_password(
            email=cfg["meross_email"], password=cfg["meross_password"]
        )
        manager = MerossManager(http_client=http_api)
        await manager.async_init()
        await manager.async_device_discovery()
        plugs = manager.find_devices(device_name=cfg["meross_device_name"])
        if not plugs:
            manager.close()
            await http_api.async_logout()
            raise ValueError(f"Meross device '{cfg['meross_device_name']}' not found.")
        plug = plugs[0]
        await plug.async_update()
        await (plug.async_turn_on(channel=0) if state else plug.async_turn_off(channel=0))
        manager.close()
        await http_api.async_logout()

    elif plug_type == "Home Assistant":
        ha_url = cfg["ha_url"].rstrip("/")
        service = "turn_on" if state else "turn_off"
        headers = {
            "Authorization": f"Bearer {cfg['ha_token']}",
            "Content-Type": "application/json",
        }
        res = requests.post(
            f"{ha_url}/api/services/switch/{service}",
            headers=headers,
            json={"entity_id": cfg["ha_entity_id"]},
            timeout=5,
        )
        res.raise_for_status()

    elif plug_type == "Wake-on-LAN (No plug)":
        if not state:
            raise ValueError("Wake-on-LAN only supports powering ON. Shut down Windows via Moonlight.")
        from wakeonlan import send_magic_packet
        send_magic_packet(cfg["pc_mac_address"])


def start_boot_sequence(cfg: dict, status_var: tk.StringVar, buttons: list[tk.Button]):
    def task():
        try:
            for b in buttons:
                b.config(state=tk.DISABLED)

            tailscale_ip = cfg["tailscale_ip"]
            status_var.set("Checking if host PC is already online...")

            if not ping_pc(tailscale_ip):
                status_var.set(f"Powering on via {cfg.get('plug_type', 'Tapo P100')}...")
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
            status_var.set(f"Powering off via {cfg.get('plug_type', 'Tapo P100')}...")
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
    root.geometry("380x290")
    root.resizable(False, False)

    cfg = load_config()
    if not cfg:
        cfg = prompt_config(root)
        if not cfg:
            root.destroy()
            return

    status_var = tk.StringVar(value="Ready")
    header_var = tk.StringVar(value=f"Windows Host ({cfg.get('plug_type', 'Tapo P100')})")

    tk.Label(root, textvariable=header_var, font=("Segoe UI", 11, "bold")).pack(pady=12)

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

    btn_settings = tk.Button(root, text="Settings (Plug, IDs & IPs)", width=24)
    btn_settings.pack(pady=6)

    buttons = [btn_on, btn_off, btn_settings]

    btn_on.config(command=lambda: start_boot_sequence(cfg, status_var, buttons))
    btn_off.config(command=lambda: power_off_plug(cfg, status_var, buttons))

    def open_settings():
        nonlocal cfg
        updated = prompt_config(root, cfg)
        if updated:
            cfg = updated
            header_var.set(f"Windows Host ({cfg.get('plug_type', 'Tapo P100')})")
            status_var.set("Settings updated.")

    btn_settings.config(command=open_settings)

    tk.Label(root, textvariable=status_var, fg="#333", wraplength=340).pack(pady=6)
    root.mainloop()


if __name__ == "__main__":
    main()
