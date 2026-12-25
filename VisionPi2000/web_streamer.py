# Datei: web_streamer.py
# Version: 1.3.2
# Ultra-leichter HTTP-Streamer (Hybrid, Triple-Buffered, aktiver Stream-Watchdog, 503-freier Slot-Handover, Bedarfs-Zombie-Sweep, Web-Remote, Adaptive Netzwerk-Skalierung & Live-Systemdiagnose)

import http.server
import socketserver
import socket
import subprocess
import threading
import time
import json
import re
import io
import os
from collections import deque
from urllib.parse import urlparse, parse_qs
import pygame

VERSION = "1.3.2"
PORT = 8080

# 4-stufige netzwerkabhängige Stream-Profile (unabhängig vom Pi-Modell)
# Stufe 1 = Maximal (LAN / starkes 5 GHz), Stufe 4 = Notbetrieb (schwaches WLAN)
STREAM_TIERS = {
    1: {
        "name": "Maximal",
        "size_16_9": (1280, 720),
        "size_4_3": (1024, 768),
        "interval": 0.09,   # ~11 FPS
        "fps_text": "~11 FPS",
    },
    2: {
        "name": "Standard",
        "size_16_9": (960, 540),
        "size_4_3": (800, 600),
        "interval": 0.125,  # ~8 FPS
        "fps_text": "~8 FPS",
    },
    3: {
        "name": "Sparsam",
        "size_16_9": (800, 450),
        "size_4_3": (640, 480),
        "interval": 0.20,   # ~5 FPS
        "fps_text": "~5 FPS",
    },
    4: {
        "name": "Notbetrieb",
        "size_16_9": (640, 360),
        "size_4_3": (640, 480),
        "interval": 0.33,   # ~3 FPS
        "fps_text": "~3 FPS",
    },
}

NET_CHECK_INTERVAL = 10.0      # Sekunden zwischen Netzwerk-Checks (nur bei aktiven Clients)
UPGRADE_HYSTERESIS_COUNT = 2   # Erst nach 2 stabilen Messungen hochstufen (Runterstufen sofort)
STREAM_SOCKET_TIMEOUT = 8.0    # Schreib-Timeout für MJPEG-Clients (tolerant bei TV-Browser-Pausen)
STREAM_ZOMBIE_IDLE_SEC = 6.5   # Ab dieser Idle-Zeit gilt ein Slot bei Platzmangel als hängender Zombie


def _detect_pi_model(model_override=None):
    """Liest das Raspberry-Pi-Modell einmalig (Read-Only) für Diagnosezwecke aus."""
    model = str(model_override or "").strip()
    if not model:
        try:
            with open("/proc/device-tree/model", "r", encoding="utf-8", errors="ignore") as f:
                model = f.read().replace("\x00", "").strip()
        except Exception:
            model = ""

    low = model.lower()
    is_low_power = any(tag in low for tag in ("pi 3", "pi 2", "pi zero"))
    return (model or ("Raspberry Pi 3" if is_low_power else "Raspberry Pi 4+")), is_low_power


PI_MODEL_NAME, IS_LOW_POWER_PI = _detect_pi_model()
FRAME_INTERVAL_NORMAL = STREAM_TIERS[2]["interval"]
FRAME_INTERVAL_REMOTE = 0.16
PI_STREAM_PROFILE_TEXT = "Auto • Initialisierung..."
REMOTE_PRIORITY_WINDOW = 5.0   # Sekunden mit gedrosseltem Stream für flüssige Bedienung
MAX_CLIENTS = 2

PIEZO_VREF_MV = 1100.0         # Interne 1,1V-Referenz am Arduino Mega (INTERNAL1V1)
ADC_MAX_STEPS = 1023.0         # 10-Bit-ADC: 0..1023

latest_jpeg = None
frame_id = 0
frame_condition = threading.Condition()

active_clients = 0
clients_lock = threading.Lock()
_stream_clients = {}           # sid -> {"last_ts": float, "cid": str, "stop": Event, "sock": socket, "token": object}

_net_lock = threading.Lock()
_net_wakeup = threading.Event()
_net_state = {
    "base_tier": 2,
    "upgrade_streak": 0,
    "is_lan": False,
    "link_desc": "Initialisierung...",
    "last_probe": 0.0,
}

_write_surface = None
_ready_surface = None
_encode_surface = None
_ready_fresh = False
_raw_event = threading.Event()
_raw_lock = threading.Lock()
_last_capture_time = 0.0
_last_remote_press_time = 0.0
_force_next_frame = False

_cached_header_bytes = None

# Virtuelle Tasten-Queue für die Web-Fernbedienung (100% Thread-sicher)
VALID_REMOTE_BUTTONS = {"RED", "BLUE", "GREY", "START", "PLAYER", "COMBO"}
_remote_btn_queue = deque(maxlen=16)
_remote_btn_lock = threading.Lock()

REMOTE_BTN_DEBOUNCE_SEC = 0.22  # Serverseitige Entprellung gegen Doppel-Auslösung


def _piezo_digits_to_mv_text(val, scale=1.0):
    if val is None:
        return None
    try:
        mv = (float(val) * PIEZO_VREF_MV / ADC_MAX_STEPS) * scale
        return f"{mv:.1f} mV".replace(".", ",")
    except Exception:
        return None


def push_remote_button(key_name):
    global _last_remote_press_time, _force_next_frame
    k = str(key_name or "").strip().upper()
    if k not in VALID_REMOTE_BUTTONS:
        return False
    now = time.time()
    with _remote_btn_lock:
        if (now - _last_remote_press_time) < REMOTE_BTN_DEBOUNCE_SEC:
            return True
        _remote_btn_queue.append(f"BTN:{k}")
        _last_remote_press_time = now
    _force_next_frame = True
    return True


def has_remote_buttons():
    with _remote_btn_lock:
        return len(_remote_btn_queue) > 0


def pop_remote_button():
    with _remote_btn_lock:
        if _remote_btn_queue:
            return _remote_btn_queue.popleft()
    return None


def clear_remote_buttons():
    with _remote_btn_lock:
        _remote_btn_queue.clear()


def get_header_bytes():
    global _cached_header_bytes
    if _cached_header_bytes is not None:
        return _cached_header_bytes
    for name in ["header.png", "Header.png", "HEADER.png"]:
        if os.path.exists(name):
            try:
                with open(name, "rb") as f:
                    _cached_header_bytes = f.read()
                return _cached_header_bytes
            except Exception:
                pass
    try:
        for f in os.listdir("."):
            if f.lower() == "header.png":
                with open(f, "rb") as fp:
                    _cached_header_bytes = fp.read()
                return _cached_header_bytes
    except Exception:
        pass
    return None


def _is_version_at_least(ver_str, min_tuple=(1, 9, 0)):
    nums = re.findall(r'\d+', str(ver_str or ""))
    if not nums:
        return False
    parsed = tuple(int(n) for n in nums[:3])
    while len(parsed) < len(min_tuple):
        parsed = parsed + (0,)
    return parsed >= min_tuple


def _find_sys_bin(name):
    for folder in ("/usr/bin", "/usr/sbin", "/bin", "/sbin"):
        cand = os.path.join(folder, name)
        if os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
    return name


def _is_lan_active():
    """Prüft rein Read-Only über /sys/class/net, ob ein kabelgebundenes LAN-Interface aktiv ist."""
    net_dir = "/sys/class/net"
    if not os.path.isdir(net_dir):
        return False
    try:
        for iface in os.listdir(net_dir):
            if not (iface.startswith("eth") or iface.startswith("en")):
                continue
            state_path = os.path.join(net_dir, iface, "operstate")
            carrier_path = os.path.join(net_dir, iface, "carrier")
            try:
                with open(state_path, "r", encoding="utf-8", errors="ignore") as f:
                    oper = f.read().strip().lower()
                if oper == "up":
                    return True
                if oper == "unknown" and os.path.isfile(carrier_path):
                    with open(carrier_path, "r", encoding="utf-8", errors="ignore") as f:
                        if f.read().strip() == "1":
                            return True
            except Exception:
                pass
    except Exception:
        pass
    return False


def _parse_iw_link_metrics(iw_stdout):
    """Extrahiert Frequenz (MHz), Signal (dBm) und TX-Bitrate (MBit/s) aus 'iw dev wlan0 link'."""
    out = str(iw_stdout or "")
    if "Connected to " not in out:
        return None

    freq_mhz = None
    signal_dbm = None
    tx_mbps = None

    m_freq = re.search(r'freq:\s*([0-9]+)', out)
    if m_freq:
        freq_mhz = int(m_freq.group(1))

    m_sig = re.search(r'signal:\s*(-?[0-9]+)\s*dBm', out)
    if m_sig:
        signal_dbm = int(m_sig.group(1))

    m_tx = re.search(r'tx bitrate:\s*([0-9]+(?:\.[0-9]+)?)\s*([kMG])?Bit/s', out, re.IGNORECASE)
    if m_tx:
        val = float(m_tx.group(1))
        unit = (m_tx.group(2) or "M").upper()
        if unit == "K":
            tx_mbps = val / 1000.0
        elif unit == "G":
            tx_mbps = val * 1000.0
        else:
            tx_mbps = val

    return {
        "freq_mhz": freq_mhz,
        "signal_dbm": signal_dbm,
        "tx_mbps": tx_mbps,
    }


def _classify_network_tier(is_lan, wifi_metrics):
    """Bestimmt die Basis-Stufe (1..4) und eine kompakte Link-Beschreibung anhand LAN/WLAN-Messwerten."""
    if is_lan:
        return 1, "LAN"

    if not wifi_metrics:
        return 2, "Standard"

    freq_mhz = wifi_metrics.get("freq_mhz")
    signal_dbm = wifi_metrics.get("signal_dbm")
    tx_mbps = wifi_metrics.get("tx_mbps")
    is_5ghz = (freq_mhz is not None and freq_mhz >= 5000)

    band_txt = "5 GHz" if is_5ghz else "2,4 GHz"
    details = []
    if tx_mbps is not None:
        tx_str = f"{int(round(tx_mbps))} MBit/s" if tx_mbps >= 10.0 else f"{tx_mbps:.1f} MBit/s".replace(".", ",")
        details.append(tx_str)
    if signal_dbm is not None:
        details.append(f"{signal_dbm} dBm")
    link_desc = f"{band_txt} ({', '.join(details)})" if details else band_txt

    if (tx_mbps is not None and tx_mbps < 24.0) or (signal_dbm is not None and signal_dbm < -75):
        return 4, link_desc

    if is_5ghz:
        if (tx_mbps is not None and tx_mbps >= 150.0) and (signal_dbm is None or signal_dbm >= -68):
            return 1, link_desc
        if (tx_mbps is None or tx_mbps >= 54.0) and (signal_dbm is None or signal_dbm >= -75):
            return 2, link_desc
        return 3, link_desc

    # 2,4 GHz
    if (tx_mbps is None or tx_mbps >= 54.0) and (signal_dbm is None or signal_dbm >= -65):
        return 2, link_desc
    return 3, link_desc


def _probe_network_once(force_apply=False):
    """Führt genau eine Read-Only-Netzwerkmessung durch und aktualisiert die Basis-Stufe mit Hysterese."""
    is_lan = _is_lan_active()
    wifi_metrics = None
    if not is_lan:
        try:
            iw_res = subprocess.run(
                [_find_sys_bin("iw"), "dev", "wlan0", "link"],
                capture_output=True, text=True, timeout=2
            )
            wifi_metrics = _parse_iw_link_metrics(iw_res.stdout or "")
        except Exception:
            wifi_metrics = None

    raw_tier, link_desc = _classify_network_tier(is_lan, wifi_metrics)
    now = time.time()

    with _net_lock:
        cur_tier = _net_state["base_tier"]
        if force_apply or _net_state["last_probe"] == 0.0:
            _net_state["base_tier"] = raw_tier
            _net_state["upgrade_streak"] = 0
        elif raw_tier > cur_tier:
            # Runterstufen sofort
            _net_state["base_tier"] = raw_tier
            _net_state["upgrade_streak"] = 0
        elif raw_tier < cur_tier:
            # Hochstufen erst nach UPGRADE_HYSTERESIS_COUNT stabilen Messungen
            _net_state["upgrade_streak"] += 1
            if _net_state["upgrade_streak"] >= UPGRADE_HYSTERESIS_COUNT:
                _net_state["base_tier"] = raw_tier
                _net_state["upgrade_streak"] = 0
        else:
            _net_state["upgrade_streak"] = 0

        _net_state["is_lan"] = is_lan
        _net_state["link_desc"] = link_desc
        _net_state["last_probe"] = now

    return _get_effective_stream_config()


def _get_effective_stream_config():
    """Liefert (tier_id, tier_dict, profile_text) inkl. automatischer 2-Client-Drosselung im WLAN."""
    with _net_lock:
        base_tier = _net_state["base_tier"]
        is_lan = _net_state["is_lan"]
        link_desc = _net_state["link_desc"]

    clients = active_clients
    eff_tier = base_tier
    multi_client_downshift = False
    if (not is_lan) and clients >= 2 and eff_tier < 4:
        eff_tier += 1
        multi_client_downshift = True

    tier_cfg = STREAM_TIERS[eff_tier]
    w16, h16 = tier_cfg["size_16_9"]
    w43, h43 = tier_cfg["size_4_3"]
    extra_txt = ", 2 Clients" if multi_client_downshift else ""
    profile_text = (
        f"Auto • {link_desc}{extra_txt} → "
        f"{w16}x{h16} / {w43}x{h43} @ {tier_cfg['fps_text']}"
    )
    return eff_tier, tier_cfg, profile_text


def _net_monitor_worker():
    """Hintergrund-Thread für adaptive Skalierung: prüft nur alle 10s, solange Clients aktiv sind."""
    try:
        _probe_network_once(force_apply=True)
    except Exception:
        pass

    while True:
        if active_clients <= 0:
            _net_wakeup.wait(timeout=5.0)
            _net_wakeup.clear()
            if active_clients <= 0:
                continue
            # Beim ersten neuen Client direkt frisch messen, falls letzte Messung älter als 10s
            with _net_lock:
                age = time.time() - _net_state["last_probe"]
            if age >= NET_CHECK_INTERVAL:
                try:
                    _probe_network_once(force_apply=False)
                except Exception:
                    pass
            continue

        _net_wakeup.wait(timeout=NET_CHECK_INTERVAL)
        _net_wakeup.clear()
        if active_clients > 0:
            try:
                _probe_network_once(force_apply=False)
            except Exception:
                pass


def _format_uptime(seconds):
    sec = max(0, int(seconds))
    days, rem = divmod(sec, 86400)
    hours, rem = divmod(rem, 3600)
    mins, _ = divmod(rem, 60)
    if days > 0:
        return f"{days} T {hours} Std. {mins} Min."
    if hours > 0:
        return f"{hours} Std. {mins} Min."
    return f"{mins} Min."


def _decode_throttled(hex_val):
    try:
        flags = int(hex_val, 16)
    except Exception:
        return "Unbekannt", "warn"
    if flags == 0:
        return "OK (Spannung & Takt stabil)", "ok"
    issues = []
    if flags & (1 << 0):
        issues.append("Unterspannung AKTIV")
    elif flags & (1 << 16):
        issues.append("Unterspannung aufgetreten")
    if flags & (1 << 1):
        issues.append("ARM-Takt begrenzt AKTIV")
    elif flags & (1 << 17):
        issues.append("ARM-Takt zeitweise begrenzt")
    if flags & (1 << 2):
        issues.append("CPU gedrosselt AKTIV")
    elif flags & (1 << 18):
        issues.append("CPU zeitweise gedrosselt")
    if flags & (1 << 3):
        issues.append("Temperaturlimit AKTIV")
    elif flags & (1 << 19):
        issues.append("Temperaturlimit erreicht")
    if not issues:
        issues.append(f"Flags {hex_val}")
    lvl = "err" if (flags & 0xF) else "warn"
    return " • ".join(issues), lvl


def collect_system_diagnostics():
    """Sammelt reine Live-Telemetrie des Raspberry Pi & Automaten (100% Read-Only, 0 SD-Schreibzugriffe)."""
    with _net_lock:
        probe_age = time.time() - _net_state["last_probe"]
    if probe_age >= NET_CHECK_INTERVAL:
        try:
            _probe_network_once(force_apply=(_net_state["last_probe"] == 0.0))
        except Exception:
            pass
    _, _, current_profile_text = _get_effective_stream_config()

    diag = {
        "cpu_temp_c": None,
        "cpu_temp_text": "--",
        "cpu_temp_level": "ok",
        "load_avg": "--",
        "uptime": "--",
        "ram_used_mb": 0,
        "ram_total_mb": 0,
        "ram_pct": 0,
        "ram_text": "--",
        "ram_level": "ok",
        "power_text": "Nicht verfügbar",
        "power_level": "ok",
        "overlay_text": "Unbekannt",
        "overlay_level": "warn",
        "wifi_ssid": "",
        "wifi_signal": "--",
        "wifi_freq": "--",
        "wifi_link": "--",
        "wifi_gw_ok": None,
        "wifi_restarts": 0,
        "arduino_connected": False,
        "arduino_port": "",
        "arduino_version": "Nicht verbunden",
        "arduino_level": "err",
        "vcc_available": False,
        "vcc_current_text": "--",
        "vcc_min_text": "--",
        "vcc_persisted_text": "--",
        "vcc_level": "warn",
        "vcc_events": [],
        "piezo_fw_ok": False,
        "piezo_dbg_active": False,
        "piezo_status_text": "--",
        "piezo_level": "",
        "piezo_threshold": None,
        "piezo_threshold_mv": None,
        "piezo_baseline": None,
        "piezo_baseline_mv": None,
        "piezo_last_peak": None,
        "piezo_last_peak_mv": None,
        "piezo_max_peak": None,
        "piezo_max_peak_mv": None,
        "piezo_last_snapshot": "",
        "pi_model": PI_MODEL_NAME,
        "stream_profile": current_profile_text,
        "stream_clients": active_clients,
        "stream_max_clients": MAX_CLIENTS,
        "versions": {}
    }

    # 1. CPU-Temperatur
    try:
        with open("/sys/class/thermal/thermal_zone0/temp", "r") as f:
            temp_c = round(int(f.read().strip()) / 1000.0, 1)
        diag["cpu_temp_c"] = temp_c
        diag["cpu_temp_text"] = f"{temp_c:.1f} °C".replace(".", ",")
        diag["cpu_temp_level"] = "err" if temp_c >= 78.0 else ("warn" if temp_c >= 65.0 else "ok")
    except Exception:
        pass

    # 2. CPU-Last
    try:
        with open("/proc/loadavg", "r") as f:
            parts = f.read().split()
            if len(parts) >= 3:
                diag["load_avg"] = f"{parts[0]} / {parts[1]} / {parts[2]}"
    except Exception:
        pass

    # 3. Laufzeit (Uptime)
    try:
        with open("/proc/uptime", "r") as f:
            up_sec = float(f.read().split()[0])
            diag["uptime"] = _format_uptime(up_sec)
    except Exception:
        pass

    # 4. RAM-Auslastung
    try:
        mem_info = {}
        with open("/proc/meminfo", "r") as f:
            for line in f:
                if ":" in line:
                    k, v = line.split(":", 1)
                    nums = v.strip().split()
                    if nums and nums[0].isdigit():
                        mem_info[k.strip()] = int(nums[0])
        total_kb = mem_info.get("MemTotal", 0)
        avail_kb = mem_info.get("MemAvailable", mem_info.get("MemFree", 0))
        if total_kb > 0:
            used_kb = max(0, total_kb - avail_kb)
            total_mb = int(round(total_kb / 1024.0))
            used_mb = int(round(used_kb / 1024.0))
            pct = int(round((used_kb / float(total_kb)) * 100.0))
            diag["ram_used_mb"] = used_mb
            diag["ram_total_mb"] = total_mb
            diag["ram_pct"] = pct
            diag["ram_text"] = f"{used_mb} / {total_mb} MB ({pct} %)"
            diag["ram_level"] = "err" if pct >= 88 else ("warn" if pct >= 72 else "ok")
    except Exception:
        pass

    # 5. Netzteil & Throttling (vcgencmd)
    try:
        vc = subprocess.run(
            [_find_sys_bin("vcgencmd"), "get_throttled"],
            capture_output=True, text=True, timeout=2
        )
        m = re.search(r'throttled=(0x[0-9a-fA-F]+)', vc.stdout or "")
        if m:
            txt, lvl = _decode_throttled(m.group(1))
            diag["power_text"] = txt
            diag["power_level"] = lvl
    except Exception:
        pass

    # 6. OverlayFS-Schreibschutz
    try:
        with open("/proc/mounts", "r") as f:
            mounts_txt = f.read()
        if re.search(r'^(overlay|overlayroot)\s+/\s+overlay', mounts_txt, re.MULTILINE):
            diag["overlay_text"] = "Aktiv (Read-Only geschützt)"
            diag["overlay_level"] = "ok"
        else:
            diag["overlay_text"] = "Inaktiv (Dateisystem schreibbar)"
            diag["overlay_level"] = "warn"
    except Exception:
        pass

    # 7. WLAN-Live-Werte & Watchdog
    try:
        iw_res = subprocess.run(
            [_find_sys_bin("iw"), "dev", "wlan0", "link"],
            capture_output=True, text=True, timeout=2
        )
        out = iw_res.stdout or ""
        if "Connected to " in out:
            m_ssid = re.search(r'^\s*SSID:\s*(.+)$', out, re.MULTILINE)
            if m_ssid:
                diag["wifi_ssid"] = m_ssid.group(1).strip()
            m_sig = re.search(r'signal:\s*(-?[0-9]+)\s*dBm', out)
            if m_sig:
                diag["wifi_signal"] = f"{m_sig.group(1)} dBm"
            m_freq = re.search(r'freq:\s*([0-9]+)', out)
            if m_freq:
                fmhz = int(m_freq.group(1))
                band = "5 GHz" if fmhz >= 5000 else "2,4 GHz"
                diag["wifi_freq"] = f"{band} ({fmhz} MHz)"
            m_tx = re.search(r'tx bitrate:\s*([0-9]+(?:\.[0-9]+)?\s*[kMG]?Bit/s)', out, re.IGNORECASE)
            if m_tx:
                diag["wifi_link"] = m_tx.group(1)
    except Exception:
        pass

    wd_state = getattr(pygame, "_vp2000_wifi_state", None)
    if isinstance(wd_state, dict):
        diag["wifi_gw_ok"] = wd_state.get("gw_ok")
        diag["wifi_restarts"] = int(wd_state.get("restarts", 0) or 0)

    # 8. Arduino-Firmware & Verbindung
    ard_info = getattr(pygame, "_vp2000_arduino_info", None)
    if isinstance(ard_info, dict):
        conn = bool(ard_info.get("connected"))
        port = str(ard_info.get("port") or "")
        ver = str(ard_info.get("version") or "")
        diag["arduino_connected"] = conn
        diag["arduino_port"] = port
        if not conn:
            diag["arduino_version"] = "Nicht verbunden"
            diag["arduino_level"] = "err"
        elif ver:
            diag["arduino_version"] = f"v{ver} ({port})" if port else f"v{ver}"
            diag["arduino_level"] = "ok"
        else:
            diag["arduino_version"] = f"Älter als v1.7.1 ({port})" if port else "Älter als v1.7.1"
            diag["arduino_level"] = "warn"

    # 8b. 5V-Versorgungsspannung & gespeicherter Tiefstwert (via Arduino Mega)
    vcc_info = getattr(pygame, "_vp2000_vcc_info", None)
    if isinstance(vcc_info, dict) and vcc_info.get("current_v") is not None:
        cur_v = float(vcc_info["current_v"])
        min_v = float(vcc_info.get("min_v") or cur_v)
        min_t = str(vcc_info.get("min_time") or "")
        p_min_v = vcc_info.get("persisted_min_v")
        p_min_t = str(vcc_info.get("persisted_min_time") or "")

        diag["vcc_available"] = True
        cur_v_s = f"{cur_v:.2f} V".replace(".", ",")
        min_v_s = f"{min_v:.2f} V".replace(".", ",")
        diag["vcc_current_text"] = cur_v_s
        diag["vcc_min_text"] = f"{min_v_s} ({min_t})" if min_t else min_v_s
        if p_min_v is not None:
            pv_s = f"{float(p_min_v):.2f} V".replace(".", ",")
            diag["vcc_persisted_text"] = f"{pv_s} ({p_min_t})" if p_min_t else pv_s
        else:
            diag["vcc_persisted_text"] = diag["vcc_min_text"]

        worst = min(cur_v, min_v)
        diag["vcc_level"] = "err" if worst < 4.65 else ("warn" if worst < 4.80 else "ok")
        evs = vcc_info.get("persisted_events") or vcc_info.get("events") or []
        formatted_evs = []
        for e in evs[-6:]:
            if isinstance(e, dict) and "v" in e:
                ev_v_s = f"{float(e['v']):.2f} V".replace(".", ",")
                ev_t_s = str(e.get("time", "") or "")
                formatted_evs.append(f"{ev_v_s} ({ev_t_s})" if ev_t_s else ev_v_s)
        diag["vcc_events"] = formatted_evs
    else:
        q_fn = getattr(pygame, "_vp2000_vcc_query", None)
        if callable(q_fn):
            try:
                q_fn()
            except Exception:
                pass
        if diag["arduino_connected"]:
            diag["vcc_current_text"] = "Arduino >= v1.8.0 nötig"
            diag["vcc_level"] = "warn"
        else:
            diag["vcc_current_text"] = "Arduino nicht verbunden"
            diag["vcc_level"] = "err"

    # 8c. Piezo-Referenzwerte (automatisch aktiv im Menü, Spiel & Service-Menü ab Arduino >= v1.9.0)
    touch_fn = getattr(pygame, "_vp2000_piezo_touch", None)
    if callable(touch_fn):
        try:
            touch_fn(12.0)
        except Exception:
            pass

    pz_info = getattr(pygame, "_vp2000_piezo_info", None)
    ard_ver_raw = str((ard_info or {}).get("version") or "") if isinstance(ard_info, dict) else ""
    has_live_pz = isinstance(pz_info, dict) and (pz_info.get("baseline") is not None)
    pz_fw_ok = _is_version_at_least(ard_ver_raw, (1, 9, 0)) or has_live_pz
    diag["piezo_fw_ok"] = pz_fw_ok

    if isinstance(pz_info, dict):
        diag["piezo_dbg_active"] = bool(pz_info.get("dbg_active"))
        diag["piezo_threshold"] = pz_info.get("threshold")
        diag["piezo_threshold_mv"] = _piezo_digits_to_mv_text(pz_info.get("threshold"))
        diag["piezo_baseline"] = pz_info.get("baseline")
        diag["piezo_baseline_mv"] = _piezo_digits_to_mv_text(pz_info.get("baseline"))
        diag["piezo_last_peak"] = pz_info.get("last_peak")
        diag["piezo_last_peak_mv"] = _piezo_digits_to_mv_text(pz_info.get("last_peak"))
        diag["piezo_max_peak"] = pz_info.get("max_peak")
        diag["piezo_max_peak_mv"] = _piezo_digits_to_mv_text(pz_info.get("max_peak"))
        diag["piezo_last_snapshot"] = str(pz_info.get("last_snapshot") or "")

    if not diag["arduino_connected"]:
        diag["piezo_status_text"] = "Arduino nicht verbunden"
        diag["piezo_level"] = "err"
    elif not pz_fw_ok:
        diag["piezo_status_text"] = "Arduino >= v1.9.0 nötig"
        diag["piezo_level"] = "warn"
    elif diag["piezo_dbg_active"]:
        thr_val = diag["piezo_threshold"]
        thr_mv = diag["piezo_threshold_mv"]
        thr_txt = f"{thr_val} ({thr_mv})" if (thr_val is not None and thr_mv) else (str(thr_val) if thr_val is not None else "--")
        diag["piezo_status_text"] = f"Live aktiv (Schwelle: {thr_txt})"
        diag["piezo_level"] = "ok"
    else:
        thr_val = diag["piezo_threshold"]
        thr_mv = diag["piezo_threshold_mv"]
        thr_txt = f"{thr_val} ({thr_mv})" if (thr_val is not None and thr_mv) else (str(thr_val) if thr_val is not None else "--")
        diag["piezo_status_text"] = f"Starte Live-Messung... (Schwelle: {thr_txt})"
        diag["piezo_level"] = ""

    # 9. Geladene Modul-Versionen
    vers = getattr(pygame, "_vp2000_versions", None)
    if isinstance(vers, dict):
        diag["versions"] = dict(vers)

    return diag


def _encoder_worker():
    """Hintergrund-Thread mit sauberem Triple-Buffering (encodiert nur echte neue Frames, kein Ping-Pong)."""
    global latest_jpeg, frame_id, _ready_surface, _encode_surface, _ready_fresh
    scaled_surface = None
    jpeg_buffer = io.BytesIO()

    while True:
        _raw_event.wait(timeout=1.0)
        _raw_event.clear()

        if active_clients <= 0:
            continue

        with _raw_lock:
            if _ready_fresh and _ready_surface is not None:
                _encode_surface, _ready_surface = _ready_surface, _encode_surface
                _ready_fresh = False
                src = _encode_surface
            else:
                src = None

        if src is None:
            continue

        try:
            sw, sh = src.get_width(), src.get_height()
            is_16_9 = (sw / float(sh)) > 1.5

            _, tier_cfg, _ = _get_effective_stream_config()
            max_w, max_h = tier_cfg["size_16_9"] if is_16_9 else tier_cfg["size_4_3"]

            if sw > max_w or sh > max_h:
                target_size = (max_w, max_h)
            else:
                target_size = None

            if target_size is not None:
                if scaled_surface is None or scaled_surface.get_size() != target_size:
                    scaled_surface = pygame.Surface(target_size, 0, 24)
                pygame.transform.scale(src, target_size, scaled_surface)
                encode_surf = scaled_surface
            else:
                encode_surf = src

            jpeg_buffer.seek(0)
            jpeg_buffer.truncate(0)
            pygame.image.save(encode_surf, jpeg_buffer, "frame.jpg")
            jpg_bytes = jpeg_buffer.getvalue()

            with frame_condition:
                latest_jpeg = jpg_bytes
                frame_id += 1
                frame_condition.notify_all()
        except Exception:
            pass


def _configure_stream_socket(sock):
    """Aktiviert NODELAY, begrenzten Sendepuffer und schnelles Linux-TCP-Keepalive für MJPEG-Sockets."""
    sock.settimeout(STREAM_SOCKET_TIMEOUT)
    sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        if hasattr(socket, "TCP_KEEPIDLE"):
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPIDLE, 5)
        if hasattr(socket, "TCP_KEEPINTVL"):
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPINTVL, 2)
        if hasattr(socket, "TCP_KEEPCNT"):
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPCNT, 2)
    except Exception:
        pass
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 65536)
    except Exception:
        pass


class StreamHandler(http.server.BaseHTTPRequestHandler):
    timeout = STREAM_SOCKET_TIMEOUT

    def setup(self):
        super().setup()
        try:
            self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except Exception:
            pass

    def log_message(self, format, *args):
        pass

    def do_GET(self):
        global active_clients
        try:
            parsed = urlparse(self.path)
            path = parsed.path

            if path == "/" or path.startswith("/stream.html"):
                html = """<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <title>VisionPi2000 • Live, Remote &amp; Diagnose</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <style>
        :root {
            --bg-deep: #06111c;
            --neon-green: #00ff9d;
            --neon-cyan: #00d8ff;
            --neon-red: #ff384c;
            --gold-bright: #ffe066;
        }
        * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
        body {
            background-color: var(--bg-deep);
            background-image:
                radial-gradient(circle at 50% 45%, rgba(0, 180, 120, 0.16) 0%, rgba(6, 17, 28, 0.96) 70%),
                repeating-linear-gradient(0deg, rgba(0, 255, 157, 0.03) 0px, rgba(0, 255, 157, 0.03) 1px, transparent 1px, transparent 40px),
                repeating-linear-gradient(90deg, rgba(0, 216, 255, 0.03) 0px, rgba(0, 216, 255, 0.03) 1px, transparent 1px, transparent 40px);
            color: #ffffff;
            font-family: 'Segoe UI', Arial, sans-serif;
            margin: 0;
            padding: 8px 14px 14px 14px;
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            justify-content: flex-start;
            align-items: center;
        }
        .header-wrap {
            width: 100%;
            max-width: 1280px;
            display: flex;
            flex-direction: column;
            align-items: center;
            margin-bottom: 8px;
        }
        .live-pill {
            display: inline-flex;
            align-items: center;
            gap: 9px;
            padding: 5px 16px;
            border-radius: 999px;
            background: rgba(8, 28, 44, 0.88);
            border: 2px solid var(--neon-green);
            box-shadow: 0 0 14px rgba(0, 255, 157, 0.35);
            font-weight: 800;
            font-size: 0.86rem;
            letter-spacing: 0.4px;
            color: var(--gold-bright);
        }
        .live-dot {
            width: 9px;
            height: 9px;
            border-radius: 50%;
            background: var(--neon-red);
            box-shadow: 0 0 10px var(--neon-red);
            animation: pulse 1.2s infinite ease-in-out;
        }
        @keyframes pulse {
            0%, 100% { transform: scale(1); opacity: 1; }
            50% { transform: scale(1.35); opacity: 0.55; }
        }
        .cyber-frame {
            position: relative;
            padding: 8px;
            background: linear-gradient(135deg, var(--neon-red) 0%, var(--neon-green) 28%, var(--neon-cyan) 72%, var(--neon-red) 100%);
            clip-path: polygon(
                18px 0, calc(100% - 18px) 0,
                100% 18px, 100% calc(100% - 18px),
                calc(100% - 18px) 100%, 18px 100%,
                0 calc(100% - 18px), 0 18px
            );
            box-shadow: 0 0 30px rgba(0, 255, 157, 0.30);
            max-width: 96vw;
        }
        .cyber-inner {
            background: #050c14;
            padding: 6px;
            clip-path: polygon(
                14px 0, calc(100% - 14px) 0,
                100% 14px, 100% calc(100% - 14px),
                calc(100% - 14px) 100%, 14px 100%,
                0 calc(100% - 14px), 0 14px
            );
        }
        img.stream-view {
            display: block;
            max-width: 94vw;
            max-height: calc(100vh - 122px);
            width: auto;
            height: auto;
            border-radius: 6px;
            transition: max-height 0.2s ease;
        }
        body.panel-open img.stream-view {
            max-height: 50vh;
        }
        body.tv-mode .remote-panel {
            display: none;
        }
        .toggle-bar {
            display: flex;
            flex-wrap: wrap;
            justify-content: center;
            gap: 8px;
            margin-top: 10px;
        }
        .toggle-remote-btn {
            padding: 6px 15px;
            border-radius: 999px;
            border: 1px solid rgba(0, 216, 255, 0.65);
            background: rgba(8, 28, 44, 0.88);
            color: var(--neon-cyan);
            font-size: 0.76rem;
            font-weight: 800;
            letter-spacing: 0.7px;
            cursor: pointer;
            touch-action: manipulation;
            transition: background 0.12s ease, transform 0.08s ease;
        }
        .toggle-diag-btn {
            border-color: rgba(0, 255, 157, 0.65);
            color: var(--neon-green);
        }
        .toggle-remote-btn:active {
            transform: scale(0.96);
        }
        .remote-panel, .diag-panel {
            width: 100%;
            max-width: 640px;
            margin-top: 14px;
            padding: 12px;
            background: rgba(8, 22, 36, 0.92);
            border: 2px solid rgba(0, 255, 157, 0.55);
            border-radius: 14px;
            box-shadow: 0 0 20px rgba(0, 216, 255, 0.18);
        }
        .diag-panel {
            border-color: rgba(0, 216, 255, 0.60);
            display: none;
        }
        .diag-panel.open {
            display: block;
        }
        .remote-title {
            text-align: center;
            font-size: 0.78rem;
            font-weight: 800;
            letter-spacing: 1.2px;
            color: var(--gold-bright);
            margin-bottom: 10px;
        }
        .btn-grid-top, .btn-grid-bottom {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 10px;
        }
        .btn-grid-top { margin-bottom: 10px; }
        .arc-btn {
            border: 2px solid rgba(255, 255, 255, 0.25);
            border-radius: 10px;
            padding: 13px 6px;
            font-size: 0.92rem;
            font-weight: 800;
            color: #ffffff;
            cursor: pointer;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            transition: transform 0.06s ease, filter 0.06s ease;
            user-select: none;
            touch-action: manipulation;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            line-height: 1.15;
        }
        .arc-btn small {
            font-size: 0.63rem;
            font-weight: 600;
            opacity: 0.90;
            margin-top: 3px;
            text-transform: none;
        }
        .arc-btn:active, .arc-btn.pressed {
            transform: scale(0.95);
            filter: brightness(1.3);
        }
        .btn-red    { background: linear-gradient(180deg, #d92638 0%, #8f1421 100%); border-color: #ff6b7a; }
        .btn-blue   { background: linear-gradient(180deg, #1f6feb 0%, #11408a 100%); border-color: #6cb0ff; }
        .btn-grey   { background: linear-gradient(180deg, #64707d 0%, #3a424a 100%); border-color: #aeb8c2; }
        .btn-start  { background: linear-gradient(180deg, #00b86b 0%, #006e40 100%); border-color: var(--neon-green); }
        .btn-player { background: linear-gradient(180deg, #d48806 0%, #875200 100%); border-color: var(--gold-bright); }
        .btn-combo  { background: linear-gradient(180deg, #2d3e50 0%, #15202b 100%); border-color: var(--neon-cyan); }
        .remote-status {
            text-align: center;
            margin-top: 8px;
            font-size: 0.72rem;
            color: var(--neon-cyan);
            min-height: 16px;
        }
        .diag-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 8px;
        }
        @media (max-width: 480px) {
            .diag-grid { grid-template-columns: 1fr; }
        }
        .diag-card {
            background: rgba(5, 14, 24, 0.90);
            border: 1px solid rgba(0, 216, 255, 0.30);
            border-radius: 9px;
            padding: 8px 10px;
        }
        .diag-card.wide {
            grid-column: 1 / -1;
        }
        .diag-lbl {
            font-size: 0.68rem;
            font-weight: 700;
            color: #9ec0d4;
            letter-spacing: 0.5px;
            text-transform: uppercase;
            margin-bottom: 3px;
        }
        .diag-val {
            font-size: 0.88rem;
            font-weight: 800;
            color: #ffffff;
            word-break: break-word;
        }
        .lvl-ok   { color: var(--neon-green); }
        .lvl-warn { color: var(--gold-bright); }
        .lvl-err  { color: var(--neon-red); }
        .ver-list {
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
            margin-top: 4px;
        }
        .ver-chip {
            font-size: 0.70rem;
            font-weight: 700;
            padding: 3px 8px;
            border-radius: 6px;
            background: rgba(14, 38, 56, 0.90);
            border: 1px solid rgba(0, 255, 157, 0.35);
            color: #d8f5ea;
        }
        .diag-row-split {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
        }
        .vcc-metrics {
            display: flex;
            flex-wrap: wrap;
            gap: 14px;
            align-items: baseline;
        }
        .vcc-sub {
            font-size: 0.76rem;
            font-weight: 700;
            color: #b8d6e8;
        }
        .reset-vcc-btn {
            padding: 5px 11px;
            border-radius: 7px;
            border: 1px solid rgba(255, 224, 102, 0.65);
            background: rgba(45, 36, 12, 0.85);
            color: var(--gold-bright);
            font-size: 0.72rem;
            font-weight: 800;
            cursor: pointer;
            touch-action: manipulation;
        }
        .reset-vcc-btn:active { transform: scale(0.95); }
    </style>
</head>
<body class="tv-mode">
    <header class="header-wrap">
        <div class="live-pill">
            <span class="live-dot"></span>
            <span>VisionPi2000 &bull; Live-Stream, Fernbedienung &amp; Diagnose</span>
        </div>
    </header>

    <main class="cyber-frame">
        <div class="cyber-inner">
            <img id="stream-img" class="stream-view" alt="VisionPi2000 Live Stream" />
        </div>
    </main>

    <div class="toggle-bar">
        <button id="toggle-remote-btn" class="toggle-remote-btn" onclick="toggleRemote()">Fernbedienung einblenden (Steuerung)</button>
        <button id="toggle-diag-btn" class="toggle-remote-btn toggle-diag-btn" onclick="toggleDiag()">System-Diagnose einblenden</button>
    </div>

    <section class="remote-panel">
        <div class="remote-title">AUTOMATEN-TASTEN (WEB-REMOTE)</div>
        <div class="btn-grid-top">
            <button class="arc-btn btn-red" onpointerdown="sendBtn('RED', this, event)">Rot<small>Spiel</small></button>
            <button class="arc-btn btn-blue" onpointerdown="sendBtn('BLUE', this, event)">Blau<small>Option</small></button>
            <button class="arc-btn btn-grey" onpointerdown="sendBtn('GREY', this, event)">Grau<small>Modus</small></button>
        </div>
        <div class="btn-grid-bottom">
            <button class="arc-btn btn-start" onpointerdown="sendBtn('START', this, event)">Start<small>Bestätigen</small></button>
            <button class="arc-btn btn-player" onpointerdown="sendBtn('PLAYER', this, event)">Spieler<small>Wechsel / Zurück</small></button>
            <button class="arc-btn btn-combo" onpointerdown="sendBtn('COMBO', this, event)">Menü<small>3er-Kombi</small></button>
        </div>
        <div id="remote-status" class="remote-status">Bereit</div>
    </section>

    <section id="diag-panel" class="diag-panel">
        <div class="remote-title">RASPBERRY PI &amp; AUTOMATEN-DIAGNOSE (LIVE)</div>
        <div class="diag-grid">
            <div class="diag-card"><div class="diag-lbl">CPU-Temperatur</div><div id="d-temp" class="diag-val">--</div></div>
            <div class="diag-card"><div class="diag-lbl">RAM-Auslastung</div><div id="d-ram" class="diag-val">--</div></div>
            <div class="diag-card"><div class="diag-lbl">CPU-Last (1 / 5 / 15 Min.)</div><div id="d-load" class="diag-val">--</div></div>
            <div class="diag-card"><div class="diag-lbl">Laufzeit (Uptime)</div><div id="d-uptime" class="diag-val">--</div></div>
            <div class="diag-card wide"><div class="diag-lbl">Hardware &amp; Stream-Profil</div><div id="d-pi" class="diag-val">--</div></div>
            <div class="diag-card wide"><div class="diag-lbl">Netzteil &amp; Takt-Status</div><div id="d-power" class="diag-val">--</div></div>
            <div class="diag-card wide">
                <div class="diag-row-split">
                    <div>
                        <div class="diag-lbl">5V-Spannung &amp; Tiefstwert (USB-Bus / voltage_log.json)</div>
                        <div class="vcc-metrics">
                            <span id="d-vcc-cur" class="diag-val">--</span>
                            <span id="d-vcc-min" class="vcc-sub">Sitzung Min: --</span>
                            <span id="d-vcc-pers" class="vcc-sub">Gespeichert Min: --</span>
                        </div>
                    </div>
                    <button type="button" class="reset-vcc-btn" onclick="resetVccMin()">Min. zurücksetzen</button>
                </div>
                <div id="d-vcc-evs" class="ver-list" style="margin-top:6px;"></div>
            </div>
            <div class="diag-card wide">
                <div class="diag-row-split">
                    <div>
                        <div class="diag-lbl">Piezo-Live-Referenz (Menü, Spiel &amp; Service)</div>
                        <div class="vcc-metrics">
                            <span id="d-pz-status" class="diag-val">--</span>
                            <span id="d-pz-base" class="vcc-sub">Baseline: --</span>
                            <span id="d-pz-peak" class="vcc-sub">Peak: --</span>
                            <span id="d-pz-max" class="vcc-sub">Max-Peak: --</span>
                        </div>
                    </div>
                    <button type="button" class="reset-vcc-btn" onclick="resetPiezoMax()">Max zurücksetzen</button>
                </div>
            </div>
            <div class="diag-card"><div class="diag-lbl">Arduino Mega Firmware</div><div id="d-ard" class="diag-val">--</div></div>
            <div class="diag-card"><div class="diag-lbl">OverlayFS-Schreibschutz</div><div id="d-ovl" class="diag-val">--</div></div>
            <div class="diag-card wide"><div class="diag-lbl">WLAN &amp; Watchdog</div><div id="d-wifi" class="diag-val">--</div></div>
            <div class="diag-card wide">
                <div class="diag-lbl">Software-Stände</div>
                <div id="d-vers" class="ver-list"></div>
            </div>
        </div>
    </section>

    <script>
        const img = document.getElementById('stream-img');
        let diagTimer = null;

        // Ultraleichter Stream-Watchdog + 503-freier Slot-Handover (v. a. für Smart-TV-Browser & 2 Clients)
        const STREAM_HEALTH_INTERVAL_MS = 6000;
        const STREAM_MAX_IDLE_SEC = 6.5;
        const STREAM_PREVENTIVE_REFRESH_MS = 15 * 60 * 1000;
        let currentSid = '';
        let streamStartedAt = 0;
        let lastReconnectAt = 0;
        let healthCheckBusy = false;

        function makeSid() {
            return Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 6);
        }

        function getClientId() {
            try {
                let cid = sessionStorage.getItem('vp2000_cid');
                if (!cid) {
                    cid = 'c_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 6);
                    sessionStorage.setItem('vp2000_cid', cid);
                }
                return cid;
            } catch (e) {
                return 'c_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 6);
            }
        }
        const clientId = getClientId();

        function startStream(force) {
            const now = Date.now();
            if (!force && (now - lastReconnectAt) < 2000) return;
            lastReconnectAt = now;
            streamStartedAt = now;
            const prevSid = currentSid;
            currentSid = makeSid();
            let url = '/stream.mjpg?sid=' + encodeURIComponent(currentSid)
                + '&cid=' + encodeURIComponent(clientId);
            if (prevSid) {
                url += '&prev=' + encodeURIComponent(prevSid);
            }
            url += '&t=' + now;
            img.src = url;
        }

        function checkStreamHealth() {
            if (document.hidden || healthCheckBusy || !currentSid) return;
            const now = Date.now();
            if ((now - streamStartedAt) >= STREAM_PREVENTIVE_REFRESH_MS) {
                startStream(false);
                return;
            }
            healthCheckBusy = true;
            fetch('/api/stream_health?sid=' + encodeURIComponent(currentSid) + '&t=' + now, { cache: 'no-store' })
                .then(r => r.ok ? r.json() : null)
                .then(d => {
                    if (!d || !d.ok || d.idle_s > STREAM_MAX_IDLE_SEC) {
                        startStream(false);
                    }
                })
                .catch(() => {})
                .finally(() => { healthCheckBusy = false; });
        }

        img.onerror = function() {
            setTimeout(() => startStream(false), 1500);
        };

        document.addEventListener('visibilitychange', () => {
            if (!document.hidden) checkStreamHealth();
        });

        startStream(true);
        setInterval(checkStreamHealth, STREAM_HEALTH_INTERVAL_MS);

        function fmtPiezoWithMv(val, mvStr) {
            if (val == null) return '--';
            return mvStr ? (val + ' (' + mvStr + ')') : String(val);
        }

        function syncPanelLayout() {
            const remoteOpen = !document.body.classList.contains('tv-mode');
            const diagPanel = document.getElementById('diag-panel');
            const diagOpen = !!(diagPanel && diagPanel.classList.contains('open'));
            document.body.classList.toggle('panel-open', remoteOpen || diagOpen);
        }
        function updateRemoteToggleUi() {
            const hidden = document.body.classList.contains('tv-mode');
            const btn = document.getElementById('toggle-remote-btn');
            if (btn) {
                btn.textContent = hidden
                    ? 'Fernbedienung einblenden (Steuerung)'
                    : 'Fernbedienung ausblenden (TV-Modus)';
            }
            syncPanelLayout();
        }
        function toggleRemote() {
            const hidden = document.body.classList.toggle('tv-mode');
            updateRemoteToggleUi();
            try { localStorage.setItem('vp2000_remote_open', hidden ? '0' : '1'); } catch (e) {}
        }

        function setDiagVal(id, txt, lvl) {
            const el = document.getElementById(id);
            if (!el) return;
            el.textContent = txt || '--';
            el.className = 'diag-val' + (lvl ? (' lvl-' + lvl) : '');
        }

        function fetchDiag() {
            fetch('/api/status?t=' + Date.now(), { cache: 'no-store' })
                .then(r => r.json())
                .then(d => {
                    setDiagVal('d-temp', d.cpu_temp_text, d.cpu_temp_level);
                    setDiagVal('d-ram', d.ram_text, d.ram_level);
                    setDiagVal('d-load', d.load_avg, '');
                    setDiagVal('d-uptime', d.uptime, '');
                    const piParts = [];
                    if (d.pi_model) piParts.push(d.pi_model);
                    if (d.stream_profile) piParts.push('Stream: ' + d.stream_profile);
                    if (d.stream_clients != null) {
                        piParts.push('Clients: ' + d.stream_clients + '/' + (d.stream_max_clients || 2));
                    }
                    setDiagVal('d-pi', piParts.join('  •  ') || '--', 'ok');
                    setDiagVal('d-power', d.power_text, d.power_level);
                    setDiagVal('d-vcc-cur', 'Aktuell: ' + (d.vcc_current_text || '--'), d.vcc_level);
                    const minEl = document.getElementById('d-vcc-min');
                    if (minEl) minEl.textContent = 'Sitzung Min: ' + (d.vcc_min_text || '--');
                    const persEl = document.getElementById('d-vcc-pers');
                    if (persEl) persEl.textContent = 'Gespeichert Min: ' + (d.vcc_persisted_text || '--');
                    const evWrap = document.getElementById('d-vcc-evs');
                    if (evWrap) {
                        evWrap.innerHTML = '';
                        (d.vcc_events || []).forEach(evTxt => {
                            const chip = document.createElement('span');
                            chip.className = 'ver-chip';
                            chip.textContent = 'Min: ' + evTxt;
                            evWrap.appendChild(chip);
                        });
                    }
                    setDiagVal('d-pz-status', d.piezo_status_text || '--', d.piezo_level || '');
                    const pzBase = document.getElementById('d-pz-base');
                    const pzPeak = document.getElementById('d-pz-peak');
                    const pzMax = document.getElementById('d-pz-max');
                    if (d.piezo_fw_ok) {
                        if (pzBase) { pzBase.style.display = ''; pzBase.textContent = 'Baseline: ' + fmtPiezoWithMv(d.piezo_baseline, d.piezo_baseline_mv); }
                        if (pzPeak) { pzPeak.style.display = ''; pzPeak.textContent = 'Peak: ' + fmtPiezoWithMv(d.piezo_last_peak, d.piezo_last_peak_mv); }
                        if (pzMax) { pzMax.style.display = ''; pzMax.textContent = 'Max-Peak: ' + fmtPiezoWithMv(d.piezo_max_peak, d.piezo_max_peak_mv); }
                    } else {
                        if (pzBase) pzBase.style.display = 'none';
                        if (pzPeak) pzPeak.style.display = 'none';
                        if (pzMax) pzMax.style.display = 'none';
                    }
                    setDiagVal('d-ard', d.arduino_version, d.arduino_level);
                    setDiagVal('d-ovl', d.overlay_text, d.overlay_level);

                    const wifiParts = [];
                    if (d.wifi_ssid) wifiParts.push(d.wifi_ssid);
                    if (d.wifi_freq && d.wifi_freq !== '--') wifiParts.push(d.wifi_freq);
                    if (d.wifi_signal && d.wifi_signal !== '--') wifiParts.push(d.wifi_signal);
                    if (d.wifi_link && d.wifi_link !== '--') wifiParts.push(d.wifi_link);
                    wifiParts.push('Watchdog-Reconnects: ' + (d.wifi_restarts || 0));
                    const wifiLvl = d.wifi_gw_ok === false ? 'warn' : (d.wifi_ssid ? 'ok' : '');
                    setDiagVal('d-wifi', wifiParts.join('  •  ') || 'LAN / Nicht verbunden', wifiLvl);

                    const vWrap = document.getElementById('d-vers');
                    if (vWrap && d.versions) {
                        vWrap.innerHTML = '';
                        Object.keys(d.versions).forEach(k => {
                            const chip = document.createElement('span');
                            chip.className = 'ver-chip';
                            chip.textContent = k + ': v' + d.versions[k];
                            vWrap.appendChild(chip);
                        });
                    }
                })
                .catch(() => {});
        }

        function toggleDiag() {
            const panel = document.getElementById('diag-panel');
            const btn = document.getElementById('toggle-diag-btn');
            const isOpen = panel.classList.toggle('open');
            btn.textContent = isOpen ? 'System-Diagnose ausblenden' : 'System-Diagnose einblenden';
            syncPanelLayout();
            if (isOpen) {
                fetchDiag();
                if (!diagTimer) diagTimer = setInterval(fetchDiag, 3000);
            } else if (diagTimer) {
                clearInterval(diagTimer);
                diagTimer = null;
            }
        }

        function resetVccMin() {
            fetch('/api/vcc_reset?t=' + Date.now(), { cache: 'no-store' })
                .then(() => fetchDiag())
                .catch(() => {});
        }

        function resetPiezoMax() {
            fetch('/api/piezo_reset?t=' + Date.now(), { cache: 'no-store' })
                .then(() => fetchDiag())
                .catch(() => {});
        }

        try {
            if (localStorage.getItem('vp2000_remote_open') === '1') {
                document.body.classList.remove('tv-mode');
            }
        } catch (e) {}
        updateRemoteToggleUi();

        let statusTimer = null;
        let lastTapTime = 0;
        function sendBtn(key, el, ev) {
            if (ev) ev.preventDefault();
            const now = Date.now();
            if (now - lastTapTime < 250) return;
            lastTapTime = now;

            if (el) {
                el.classList.add('pressed');
                setTimeout(() => el.classList.remove('pressed'), 100);
            }
            const st = document.getElementById('remote-status');
            fetch('/api/btn?key=' + encodeURIComponent(key) + '&t=' + now, {
                cache: 'no-store',
                keepalive: true
            })
                .then(r => {
                    if (r.ok) {
                        st.textContent = 'Taste gesendet: ' + key;
                    } else {
                        st.textContent = 'Fehler beim Senden';
                    }
                })
                .catch(() => {
                    st.textContent = 'Keine Verbindung zum Automaten';
                });
            if (statusTimer) clearTimeout(statusTimer);
            statusTimer = setTimeout(() => { st.textContent = 'Bereit'; }, 1200);
        }
    </script>
</body>
</html>"""
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(html.encode("utf-8"))

            elif path == "/api/stream_health":
                qs = parse_qs(parsed.query)
                sid = (qs.get("sid", [""])[0] or "").strip()
                now_m = time.monotonic()
                with clients_lock:
                    entry = _stream_clients.get(sid) if sid else None
                    last_ts = entry["last_ts"] if entry else None
                    cnt = active_clients
                if last_ts is not None:
                    idle_s = round(max(0.0, now_m - last_ts), 2)
                    ok_val = True
                else:
                    idle_s = 999.0
                    ok_val = False
                body = json.dumps({"ok": ok_val, "clients": cnt, "idle_s": idle_s}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store, no-cache, max-age=0")
                self.send_header("Connection", "close")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            elif path == "/api/status":
                body = json.dumps(collect_system_diagnostics()).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store, no-cache, max-age=0")
                self.send_header("Connection", "close")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            elif path == "/api/vcc_reset":
                rst_fn = getattr(pygame, "_vp2000_vcc_reset", None)
                if callable(rst_fn):
                    try:
                        rst_fn()
                    except Exception:
                        pass
                body = b'{"ok":true}'
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store, no-cache, max-age=0")
                self.send_header("Connection", "close")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            elif path == "/api/piezo_reset":
                rst_fn = getattr(pygame, "_vp2000_piezo_reset", None)
                if callable(rst_fn):
                    try:
                        rst_fn()
                    except Exception:
                        pass
                body = b'{"ok":true}'
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store, no-cache, max-age=0")
                self.send_header("Connection", "close")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            elif path == "/api/btn":
                qs = parse_qs(parsed.query)
                key = qs.get("key", [""])[0]
                if push_remote_button(key):
                    body = f'{{"ok":true,"btn":"BTN:{key.upper()}"}}'.encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Cache-Control", "no-store, no-cache, max-age=0")
                    self.send_header("Connection", "close")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                else:
                    self.send_response(400)
                    self.send_header("Connection", "close")
                    self.end_headers()

            elif path == "/header.png":
                data = get_header_bytes()
                if data:
                    self.send_response(200)
                    self.send_header("Content-Type", "image/png")
                    self.send_header("Content-Length", str(len(data)))
                    self.send_header("Cache-Control", "public, max-age=3600")
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.wfile.write(data)
                    return
                self.send_response(404)
                self.end_headers()

            elif path == "/stream.mjpg":
                qs = parse_qs(parsed.query)
                sid = (qs.get("sid", [""])[0] or "").strip() or f"anon_{id(self)}"
                prev_sid = (qs.get("prev", [""])[0] or "").strip()
                cid = (qs.get("cid", [""])[0] or "").strip()

                stop_ev = threading.Event()
                my_token = object()
                evicted = []
                now_m = time.monotonic()

                with clients_lock:
                    # 1. 503-freier Slot-Handover: Eigene Vorgänger-Verbindung (gleiche prev-SID oder Client-ID) direkt ablösen
                    for existing_sid in list(_stream_clients.keys()):
                        ex = _stream_clients[existing_sid]
                        if (prev_sid and existing_sid == prev_sid) or (cid and ex.get("cid") == cid):
                            evicted.append(_stream_clients.pop(existing_sid))

                    # 2. Bedarfs-Zombie-Sweep ausschließlich bei Platzmangel (vor 503)
                    if len(_stream_clients) >= MAX_CLIENTS:
                        for existing_sid in list(_stream_clients.keys()):
                            ex = _stream_clients[existing_sid]
                            if (now_m - ex["last_ts"]) > STREAM_ZOMBIE_IDLE_SEC:
                                evicted.append(_stream_clients.pop(existing_sid))

                    if len(_stream_clients) >= MAX_CLIENTS:
                        active_clients = len(_stream_clients)
                        self.send_response(503)
                        self.send_header("Connection", "close")
                        self.end_headers()
                        return

                    my_entry = {
                        "last_ts": now_m,
                        "cid": cid,
                        "stop": stop_ev,
                        "sock": self.connection,
                        "token": my_token,
                    }
                    _stream_clients[sid] = my_entry
                    active_clients = len(_stream_clients)

                if evicted:
                    for old in evicted:
                        try:
                            old["stop"].set()
                        except Exception:
                            pass
                        try:
                            old["sock"].shutdown(socket.SHUT_RDWR)
                        except Exception:
                            pass
                    with frame_condition:
                        frame_condition.notify_all()

                _net_wakeup.set()

                try:
                    _configure_stream_socket(self.connection)

                    self.send_response(200)
                    self.send_header("Age", "0")
                    self.send_header("Cache-Control", "no-cache, private")
                    self.send_header("Pragma", "no-cache")
                    self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=FRAME")
                    self.end_headers()

                    my_last_id = -1
                    while not stop_ev.is_set():
                        with frame_condition:
                            if frame_id == my_last_id:
                                frame_condition.wait(timeout=0.5)
                            if stop_ev.is_set():
                                break
                            if latest_jpeg is None:
                                continue
                            frame = latest_jpeg
                            my_last_id = frame_id

                        header = (
                            f"--FRAME\r\n"
                            f"Content-Type: image/jpeg\r\n"
                            f"Content-Length: {len(frame)}\r\n\r\n"
                        ).encode("ascii")
                        self.wfile.write(header + frame + b"\r\n")
                        self.wfile.flush()
                        my_entry["last_ts"] = time.monotonic()
                except Exception:
                    pass
                finally:
                    with clients_lock:
                        cur = _stream_clients.get(sid)
                        if cur is not None and cur.get("token") is my_token:
                            _stream_clients.pop(sid, None)
                        active_clients = len(_stream_clients)
            else:
                self.send_response(404)
                self.end_headers()
        except Exception:
            pass


class ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def background_server():
    try:
        server = ThreadedHTTPServer(("0.0.0.0", PORT), StreamHandler)
        server.serve_forever()
    except Exception as e:
        print(f"Web-Streamer Fehler auf Port {PORT}: {e}")


def start_streaming_thread():
    t_net = threading.Thread(target=_net_monitor_worker, daemon=True)
    t_net.start()
    t_enc = threading.Thread(target=_encoder_worker, daemon=True)
    t_enc.start()
    t_srv = threading.Thread(target=background_server, daemon=True)
    t_srv.start()


def update_stream_frame(screen):
    global _write_surface, _ready_surface, _ready_fresh, _last_capture_time, _force_next_frame
    if active_clients <= 0 or screen is None:
        return

    now = time.time()
    _, tier_cfg, _ = _get_effective_stream_config()
    in_remote_window = (now - _last_remote_press_time) < REMOTE_PRIORITY_WINDOW
    interval = max(tier_cfg["interval"], FRAME_INTERVAL_REMOTE) if in_remote_window else tier_cfg["interval"]

    if (not _force_next_frame) and (now - _last_capture_time < interval):
        return
    _last_capture_time = now
    _force_next_frame = False

    try:
        sw, sh = screen.get_width(), screen.get_height()
        if _write_surface is None or _write_surface.get_size() != (sw, sh):
            _write_surface = pygame.Surface((sw, sh), 0, 24)

        _write_surface.blit(screen, (0, 0))

        with _raw_lock:
            _write_surface, _ready_surface = _ready_surface, _write_surface
            _ready_fresh = True

        _raw_event.set()
    except Exception:
        pass
