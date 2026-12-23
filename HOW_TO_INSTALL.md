# How to Install — Remote PC Control

This guide walks you through setting up the complete remote gaming & power-management stack from scratch:
1. **Host PC (Windows)** — Sunshine, Tailscale, and BIOS power-on settings
2. **Linux Client** — `main_linux.py` setup and optional terminal alias
3. **Windows Client** — `main_windows.py` or standalone `.exe` setup

---

## 1. Host PC Setup (Windows)

1. **Configure BIOS for Smart Plug Boot**
   - Enter BIOS/UEFI (`Del`, `F2`, or `F10` at startup).
   - Set **Restore on AC/Power Loss** (or **AC Power Recovery**) to **Power On**.
   - Save and exit.

2. **Disable Windows Sleep Mode**
   - **Settings > System > Power & sleep** -> Set **Sleep** to **Never**.

3. **Install and Configure Tailscale**
   - Install [Tailscale](https://tailscale.com/download/windows), sign in, and enable auto-start.
   - Note your host PC's **Tailscale IP** (`100.x.x.x`).

4. **Install and Configure Sunshine**
   - Install [Sunshine](https://github.com/LizardByte/Sunshine/releases) and enable auto-start.
   - Open `https://localhost:47990`, create your login, and verify your apps (`Desktop`, `Steam`, etc.).

5. **Set Up Your Smart Plug**
   - Plug your PC into the smart plug (e.g., **TP-Link Tapo P100**).
   - Configure it in the mobile app and note its **Local IP address** (e.g., `192.168.1.42`).

---

## 2. Linux Client Setup (`linux/`)

1. **Install System Dependencies**
   ```bash
   sudo apt update && sudo apt install python3-tk iputils-ping
   ```

2. **Install Tailscale & Moonlight**
   - Install Tailscale (same account) and Moonlight, then pair using the 4-digit PIN in Sunshine.

3. **Clone & Install Python Dependencies**
   ```bash
   git clone https://github.com/<your-username>/<your-repo>.git
   cd <your-repo>/linux
   pip install -r requirements.txt
   ```

4. **Configure Environment Variables**
   ```bash
   cp .env.example .env
   nano .env
   ```

5. **Run the App**
   ```bash
   python3 main_linux.py
   ```

---

## 3. Windows Client Setup (`windows/`)

### Option A — Run the Modifiable Python Script
```bat
cd windows
pip install -r requirements.txt
python main_windows.py
```
On first launch, fill in the setup popup; settings are saved locally in `config.json`.

### Option B — Build the Standalone `.exe`
Double-click `windows/build_exe.bat` on a Windows PC to generate `windows/dist/RemotePCControl.exe`.

---

## 4. Verification & First Test

1. Shut down your Windows host cleanly (**Start > Power > Shut down**).
2. Wait 20 seconds, then cut power to the smart plug using its mobile app.
3. Click **Power On & Launch Moonlight** on your client device.
