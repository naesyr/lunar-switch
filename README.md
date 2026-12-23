# lunar-switch
python script creating a link between moonlight/sunshine and a connected electrical outlet (like tapo-100)

# Remote PC Control (Smart Plug + Tailscale + Moonlight)

> New here? Follow the step-by-step **[HOW_TO_INSTALL.md](./HOW_TO_INSTALL.md)** guide.

A lightweight Python/Tkinter desktop app for **Linux** and **Windows** that unifies remote power management and game streaming into two buttons:
- **Power On & Launch Moonlight**: turns on a smart plug (TP-Link Tapo P100 by default), waits for the host PC to come online over Tailscale, and launches Moonlight.
- **Power Off Smart Plug**: includes a ping safety check to prevent cutting power while Windows is still running.

## Repository Structure

```text
Lunar-switch/
├── linux/
│   ├── main_linux.py          # Linux client script (reads .env)
│   ├── alternatives.py        # Alternative smart plug & Wake-on-LAN drivers
│   ├── .env.example           # Environment variable template
│   └── requirements.txt
├── windows/
│   ├── main_windows.py        # Modifiable Windows script (GUI setup -> config.json)
│   ├── alternatives.py        # Alternative smart plug & Wake-on-LAN drivers
│   ├── requirements.txt
│   └── build_exe.bat          # One-click script to compile RemotePCControl.exe
├── .gitignore
├── HOW_TO_INSTALL.md
└── README.md
```

## Features

- Tapo P100 smart plug control via Python (`tapo`)
- Separate scripts for **Linux** (`.env`-based) and **Windows** (first-launch setup dialog + `config.json`)
- Alternative drivers included in `alternatives.py` for popular smart plugs & Wake-on-LAN
- Tailscale connectivity check (ping polling before launching Moonlight)
- Automatic Moonlight launch (supports Flatpak, native Linux, and Windows `.exe`)
- Safety guard before shutting off the smart plug
- Simple GUI built with `tkinter`

## Requirements

### Host PC (Windows)
- [Sunshine](https://github.com/LizardByte/Sunshine) installed and set to auto-start
- [Tailscale](https://tailscale.com/) installed and connected
- BIOS configured to power on after AC power loss (required for smart plug boot)
- Sleep mode disabled

### Client Requirements
- **Linux**: Python 3.10+, `tkinter` (`python3-tk`), `ping`, [Tailscale](https://tailscale.com/), [Moonlight](https://moonlight-stream.org/)
- **Windows**: Python 3.10+ (`tkinter` included) or compiled `RemotePCControl.exe`, [Tailscale](https://tailscale.com/), [Moonlight](https://moonlight-stream.org/)

### Python Dependencies (`requirements.txt`)
- **Core (default Tapo P100 setup):** `tapo`, `python-dotenv` (Linux)
- **Optional (`alternatives.py`):** `python-kasa`, `requests`, `tinytuya`, `meross-iot`, `wakeonlan`

## Customization & Modification Options

- **Different smart plug / Wake-on-LAN:** Open `alternatives.py` and replace `tapo_set_power()` (Linux) or `control_plug()` (Windows).
- **Moonlight mode / app:** Toggle `USE_FLATPAK` and `MOONLIGHT_APP` in `linux/.env`, or use the **Settings** dialog on Windows.
- **Timers:** Adjust `range(45)` (boot timeout), `time.sleep(5)` (Sunshine buffer), and `time.sleep(10)` (power-off safety delay).

## Safety Warning

Always shut down Windows properly (via Moonlight or RustDesk) before cutting power to the smart plug. The **Power Off Smart Plug** button refuses to run if the host PC still responds to ping.

## License

MIT
