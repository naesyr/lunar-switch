"""
Alternative smart plug & power-control implementations.

Replace `tapo_set_power()` in `main_linux.py` or `control_plug()` in
`main_windows.py` with the function that matches your hardware, and
install the corresponding optional dependency listed above each function.
"""

import os
import requests


# ---------------------------------------------------------------------------
# 1. TP-Link Tapo (other models: P105, P110, P115)
# Install: pip install tapo
# ---------------------------------------------------------------------------
async def tapo_other_model_set_power(state: bool, ip_plug: str, model: str = "p110"):
    from tapo import ApiClient

    email = os.getenv("TAPO_EMAIL", "")
    password = os.getenv("TAPO_PASSWORD", "")
    client = ApiClient(email, password)

    model = model.lower()
    if model == "p105":
        device = await client.p105(ip_plug)
    elif model == "p110":
        device = await client.p110(ip_plug)
    elif model == "p115":
        device = await client.p115(ip_plug)
    else:
        device = await client.p100(ip_plug)

    if state:
        await device.on()
    else:
        await device.off()


# ---------------------------------------------------------------------------
# 2. TP-Link Kasa (HS100, HS103, HS110, KP105, KP115, EP10, etc.)
# Install: pip install python-kasa
# ---------------------------------------------------------------------------
async def kasa_set_power(state: bool, ip_plug: str):
    from kasa import Discover

    plug = await Discover.discover_single(ip_plug)
    await plug.update()
    if state:
        await plug.turn_on()
    else:
        await plug.turn_off()


# ---------------------------------------------------------------------------
# 3. Shelly Plug / Plug S (Local HTTP API — Gen 1 & Gen 2+)
# Install: pip install requests
# ---------------------------------------------------------------------------
def shelly_set_power(state: bool, ip_plug: str, gen: int = 2):
    if gen == 1:
        action = "on" if state else "off"
        url = f"http://{ip_plug}/relay/0?turn={action}"
        res = requests.get(url, timeout=5)
    else:
        url = f"http://{ip_plug}/rpc/Switch.Set"
        res = requests.post(url, json={"id": 0, "on": state}, timeout=5)
    res.raise_for_status()


# ---------------------------------------------------------------------------
# 4. Tuya / Smart Life (Local control)
# Install: pip install tinytuya
# Requires: TUYA_DEVICE_ID, TUYA_LOCAL_KEY in .env
# ---------------------------------------------------------------------------
def tuya_set_power(state: bool, ip_plug: str, version: float = 3.3):
    import tinytuya

    device_id = os.getenv("TUYA_DEVICE_ID", "")
    local_key = os.getenv("TUYA_LOCAL_KEY", "")

    plug = tinytuya.OutletDevice(
        dev_id=device_id,
        address=ip_plug,
        local_key=local_key,
        version=version,
    )
    if state:
        plug.turn_on()
    else:
        plug.turn_off()


# ---------------------------------------------------------------------------
# 5. Meross (MSS110, MSS210, MSS310, etc. — Works over the Cloud!)
# Install: pip install meross-iot
# Requires: MEROSS_EMAIL, MEROSS_PASSWORD, MEROSS_DEVICE_NAME in .env
# ---------------------------------------------------------------------------
async def meross_set_power(state: bool):
    from meross_iot.http_api import MerossHttpClient
    from meross_iot.manager import MerossManager

    email = os.getenv("MEROSS_EMAIL", "")
    password = os.getenv("MEROSS_PASSWORD", "")
    target_name = os.getenv("MEROSS_DEVICE_NAME", "")

    http_api_client = await MerossHttpClient.async_from_user_password(
        email=email, password=password
    )
    manager = MerossManager(http_client=http_api_client)
    await manager.async_init()
    await manager.async_device_discovery()

    plugs = manager.find_devices(device_name=target_name)
    if not plugs:
        manager.close()
        await http_api_client.async_logout()
        raise ValueError(f"Meross device '{target_name}' not found.")

    plug = plugs[0]
    await plug.async_update()
    if state:
        await plug.async_turn_on(channel=0)
    else:
        await plug.async_turn_off(channel=0)

    manager.close()
    await http_api_client.async_logout()


# ---------------------------------------------------------------------------
# 6. Home Assistant (Any brand: Zigbee, Matter, Z-Wave, Tapo, Aqara, etc.)
# Install: pip install requests
# Requires: HA_URL, HA_TOKEN, HA_ENTITY_ID in .env
# ---------------------------------------------------------------------------
def home_assistant_set_power(state: bool):
    ha_url = os.getenv("HA_URL", "http://homeassistant.local:8123").rstrip("/")
    ha_token = os.getenv("HA_TOKEN", "")
    entity_id = os.getenv("HA_ENTITY_ID", "switch.pc_plug")

    service = "turn_on" if state else "turn_off"
    url = f"{ha_url}/api/services/switch/{service}"
    headers = {
        "Authorization": f"Bearer {ha_token}",
        "Content-Type": "application/json",
    }
    res = requests.post(url, headers=headers, json={"entity_id": entity_id}, timeout=5)
    res.raise_for_status()


# ---------------------------------------------------------------------------
# 7. Wake-on-LAN (No smart plug required)
# Install: pip install wakeonlan
# Requires: PC_MAC_ADDRESS in .env
# Note: Only handles powering ON (shut down Windows via Moonlight/RustDesk).
# ---------------------------------------------------------------------------
def wake_on_lan_power_on():
    from wakeonlan import send_magic_packet

    mac = os.getenv("PC_MAC_ADDRESS", "")
    if not mac:
        raise ValueError("Missing PC_MAC_ADDRESS in your .env file.")
    send_magic_packet(mac)
