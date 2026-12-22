# Datei: visionpi.py
# Version: 1.3.8-stable
# VisionPi2000 - Hauptmenü im Cyber-Circuit-Design mit farbigen Spalten-Hintergründen, gebündeltem System-Menü & ArduinoSerialProxy

import pygame
import serial
import sys
import os
import gc
import glob
import random
import time
import json
import re
import importlib
import subprocess
import threading

os.environ['SDL_RENDER_SCALE_QUALITY'] = '0'

try: import game_x01
except ImportError: game_x01 = None
try: import game_cricket
except ImportError: game_cricket = None
try: import game_elimination
except ImportError: game_elimination = None
try: import game_splitscore
except ImportError: game_splitscore = None
try: import game_shanghai
except ImportError: game_shanghai = None
try: import game_aroundclock
except ImportError: game_aroundclock = None
try: import game_fruit_splasher
except ImportError: game_fruit_splasher = None
try: import game_cyber_rallye
except ImportError: game_cyber_rallye = None
try: import game_circuit_stack
except ImportError: game_circuit_stack = None
try: import game_spieleanleitung
except ImportError: game_spieleanleitung = None
try: import game_service
except ImportError: game_service = None
try: import game_about
except ImportError: game_about = None
try: import online_manager
except ImportError: online_manager = None
try: import web_streamer
except ImportError: web_streamer = None

VERSION = "1.3.8-stable"

# Globaler RAM-schonender Asset-Cache für 0ms Spielstart auf dem Pi 4B (1GB RAM)
GLOBAL_FONT_CACHE = {}
GLOBAL_SOUND_CACHE = {}
GLOBAL_IMAGE_CACHE = {}
SHARED_GAME_ASSETS = {}
_frame_cache = {}

_orig_sysfont = pygame.font.SysFont
_orig_sound = None


def draw_cyber_frame_colored(surface, x, y, w, h, bg_color, cut=18):
    """Zeichnet den Cyber-Tech-Rahmen mit einer spezifischen Hintergrundfarbe für die Spalten."""
    key = ("cyber_frame_col", w, h, bg_color, cut)
    if key not in _frame_cache:
        if len(_frame_cache) > 24:
            _frame_cache.clear()
        NEON_GREEN = (0, 255, 157)
        NEON_CYAN = (0, 216, 255)
        NEON_RED = (255, 56, 76)
        GOLD_TRACE = (180, 140, 40)

        panel_surf = pygame.Surface((w, h), pygame.SRCALPHA)
        r = w - 2
        b = h - 2
        pts_local = [
            (cut, 1), (r - cut, 1), (r, cut), (r, b - cut),
            (r - cut, b), (cut, b), (1, b - cut), (1, cut)
        ]
        
        col_with_alpha = (bg_color[0], bg_color[1], bg_color[2], 210)
        pygame.draw.polygon(panel_surf, col_with_alpha, pts_local)

        traces = [
            [(cut + 15, 12), (cut + 60, 12), (cut + 75, 26)],
            [(r - cut - 15, 12), (r - cut - 60, 12), (r - cut - 75, 26)],
            [(cut + 15, b - 12), (cut + 60, b - 12), (cut + 75, b - 26)]
        ]
        for tr in traces:
            pygame.draw.lines(panel_surf, (255, 255, 255, 70), False, tr, 1)
            pygame.draw.circle(panel_surf, (0, 255, 157, 120), tr[-1], 3, 1)

        pygame.draw.polygon(panel_surf, (0, 110, 75), pts_local, 5)
        pygame.draw.polygon(panel_surf, NEON_GREEN, pts_local, 2)

        c_len = int(h * 0.20)
        pygame.draw.line(panel_surf, NEON_RED, (1, cut), (cut, 1), 3)
        pygame.draw.line(panel_surf, NEON_RED, (1, b - cut), (cut, b), 3)
        pygame.draw.line(panel_surf, NEON_CYAN, (2, cut + 10), (2, cut + c_len), 3)
        pygame.draw.line(panel_surf, NEON_CYAN, (2, b - cut - 10), (2, b - cut - c_len), 3)

        pygame.draw.line(panel_surf, NEON_RED, (r - cut, 1), (r, cut), 3)
        pygame.draw.line(panel_surf, NEON_RED, (r - cut, b), (r, b - cut), 3)
        pygame.draw.line(panel_surf, NEON_CYAN, (r - 1, cut + 10), (r - 1, cut + c_len), 3)
        pygame.draw.line(panel_surf, NEON_CYAN, (r - 1, b - cut - 10), (r - 1, b - cut - c_len), 3)

        for cx, cy in [(cut + 8, 6), (r - cut - 8, 6), (cut + 8, b - 6), (r - cut - 8, b - 6)]:
            pygame.draw.circle(panel_surf, GOLD_TRACE, (cx, cy), 3)

        _frame_cache[key] = panel_surf

    surface.blit(_frame_cache[key], (x, y))


def draw_cyber_frame(surface, x, y, w, h, cut=22):
    """Standard Cyber-Rahmen für Popups und Infos."""
    key = ("cyber_frame_v2", w, h, cut)
    if key not in _frame_cache:
        if len(_frame_cache) > 16:
            _frame_cache.clear()
        NEON_GREEN = (0, 255, 157)
        NEON_CYAN = (0, 216, 255)
        NEON_RED = (255, 56, 76)
        GOLD_TRACE = (180, 140, 40)
        PANEL_BG = (8, 20, 32, 225)

        panel_surf = pygame.Surface((w, h), pygame.SRCALPHA)
        r = w - 2
        b = h - 2
        pts_local = [
            (cut, 1), (r - cut, 1), (r, cut), (r, b - cut),
            (r - cut, b), (cut, b), (1, b - cut), (1, cut)
        ]
        pygame.draw.polygon(panel_surf, PANEL_BG, pts_local)

        traces = [
            [(cut + 20, 14), (cut + 90, 14), (cut + 110, 34)],
            [(r - cut - 20, 14), (r - cut - 90, 14), (r - cut - 110, 34)],
            [(cut + 20, b - 14), (cut + 90, b - 14), (cut + 110, b - 34)],
            [(r - cut - 20, b - 14), (r - cut - 90, b - 14), (r - cut - 110, b - 34)]
        ]
        for tr in traces:
            pygame.draw.lines(panel_surf, (20, 65, 60, 160), False, tr, 2)
            pygame.draw.circle(panel_surf, (0, 255, 157, 160), tr[-1], 4, 1)

        pygame.draw.polygon(panel_surf, (0, 110, 75), pts_local, 6)
        pygame.draw.polygon(panel_surf, NEON_GREEN, pts_local, 2)

        c_len = int(h * 0.22)
        pygame.draw.line(panel_surf, NEON_RED, (1, cut), (cut, 1), 4)
        pygame.draw.line(panel_surf, NEON_RED, (1, b - cut), (cut, b), 4)
        pygame.draw.line(panel_surf, NEON_CYAN, (2, cut + 12), (2, cut + c_len), 4)
        pygame.draw.line(panel_surf, NEON_CYAN, (2, b - cut - 12), (2, b - cut - c_len), 4)

        pygame.draw.line(panel_surf, NEON_RED, (r - cut, 1), (r, cut), 4)
        pygame.draw.line(panel_surf, NEON_RED, (r - cut, b), (r, b - cut), 4)
        pygame.draw.line(panel_surf, NEON_CYAN, (r - 1, cut + 12), (r - 1, cut + c_len), 4)
        pygame.draw.line(panel_surf, NEON_CYAN, (r - 1, b - cut - 12), (r - 1, b - cut - c_len), 4)

        for cx, cy in [(cut + 10, 8), (r - cut - 10, 8), (cut + 10, b - 8), (r - cut - 10, b - 8)]:
            pygame.draw.circle(panel_surf, GOLD_TRACE, (cx, cy), 4)

        _frame_cache[key] = panel_surf

    surface.blit(_frame_cache[key], (x, y))


def _cached_sysfont(name, size, bold=False, italic=False):
    key = (str(name).lower(), int(size), bool(bold), bool(italic))
    if key not in GLOBAL_FONT_CACHE:
        GLOBAL_FONT_CACHE[key] = _orig_sysfont(name, int(size), bold=bold, italic=italic)
    return GLOBAL_FONT_CACHE[key]


def _cached_sound(file_path):
    if isinstance(file_path, str):
        if file_path not in GLOBAL_SOUND_CACHE:
            GLOBAL_SOUND_CACHE[file_path] = _orig_sound(file_path)
        return GLOBAL_SOUND_CACHE[file_path]
    return _orig_sound(file_path)


def get_settings_path():
    if os.path.exists("/boot/firmware"): return "/boot/firmware/settings.json"
    if os.path.exists("/boot"): return "/boot/settings.json"
    return "settings.json"


def load_settings():
    default_settings = {
        "format": "4:3", 
        "mapper": "display_mapper_Vision_Dart", 
        "branch": "stable",
        "ir_enabled": True,
        "piezo_enabled": True,
        "piezo_threshold": 80,
        "wifi_ssid": "", 
        "wifi_password": "",
        "mqtt_broker": "broker.emqx.io",
        "mqtt_room": "VP2000-Raum-1"
    }
    path = get_settings_path()
    if not os.path.exists(path): return default_settings
    try:
        with open(path, "r") as f:
            data = json.load(f)
            if isinstance(data, dict):
                for k, v in default_settings.items():
                    if k not in data: data[k] = v
                data["mapper"] = data["mapper"].replace(".py", "")
                return data
    except Exception:
        pass
    return default_settings


def _find_sys_bin(name):
    for folder in ("/usr/sbin", "/sbin", "/usr/bin", "/bin"):
        candidate = os.path.join(folder, name)
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return name


_WIFI_BG_STOP = threading.Event()
_WIFI_BG_LOCK = threading.Lock()
_WIFI_WATCHDOG_STATE = {
    "gw_ip": "",
    "gw_ok": None,
    "last_check": 0.0,
    "restarts": 0,
    "status_note": ""
}


def _get_active_wifi_ssid():
    """Liest die aktuell verbundene WLAN-SSID direkt über iw (ohne Scan-Cache), mit nmcli-Fallback."""
    try:
        iw_res = subprocess.run(
            [_find_sys_bin("iw"), "dev", "wlan0", "link"],
            capture_output=True, text=True, timeout=2
        )
        out = iw_res.stdout or ""
        if "Connected to " in out:
            for line in out.splitlines():
                s = line.strip()
                if s.startswith("SSID:"):
                    val = s.split(":", 1)[1].strip()
                    if val:
                        return val
    except Exception:
        pass

    try:
        res = subprocess.run(
            ["nmcli", "-t", "-f", "active,ssid", "dev", "wifi", "list", "--rescan", "no"],
            capture_output=True, text=True, timeout=3
        )
        for line in res.stdout.splitlines():
            if line.startswith("yes:"):
                return line.split(":", 1)[1].replace("\\:", ":").strip()
    except Exception:
        pass
    return ""


def _has_valid_wlan_ip():
    """Prüft, ob wlan0 eine gültige IPv4-Adresse (keine 169.254.x.x Link-Local) besitzt."""
    try:
        res = subprocess.run(
            [_find_sys_bin("ip"), "-4", "-o", "addr", "show", "wlan0"],
            capture_output=True, text=True, timeout=2
        )
        for line in (res.stdout or "").splitlines():
            parts = line.split()
            for idx, tok in enumerate(parts):
                if tok == "inet" and idx + 1 < len(parts):
                    ip_addr = parts[idx + 1].split("/", 1)[0]
                    if ip_addr and not ip_addr.startswith("169.254.") and not ip_addr.startswith("127."):
                        return True
    except Exception:
        pass
    return False


def _get_wlan_gateway():
    """Liest die Default-Gateway-IPv4 von wlan0 (z. B. Router-IP 192.168.178.1)."""
    try:
        res = subprocess.run(
            [_find_sys_bin("ip"), "-4", "route", "show", "dev", "wlan0", "default"],
            capture_output=True, text=True, timeout=2
        )
        for line in (res.stdout or "").splitlines():
            parts = line.split()
            if "via" in parts:
                idx = parts.index("via")
                if idx + 1 < len(parts):
                    return parts[idx + 1].strip()
    except Exception:
        pass
    return ""


def _can_reach_gateway():
    """Prüft echte Layer-3-Erreichbarkeit per kurzem Ping an den Router (erkennt Zombie-Links trotz 'Connected')."""
    gw = _get_wlan_gateway()
    _WIFI_WATCHDOG_STATE["gw_ip"] = gw
    if not gw:
        _WIFI_WATCHDOG_STATE["gw_ok"] = False
        _WIFI_WATCHDOG_STATE["last_check"] = time.time()
        return False

    ping_bin = _find_sys_bin("ping")
    for attempt in range(2):
        if _WIFI_BG_STOP.is_set():
            return True
        try:
            res = subprocess.run(
                [ping_bin, "-I", "wlan0", "-c", "1", "-W", "2", gw],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=4
            )
            if res.returncode == 0:
                _WIFI_WATCHDOG_STATE["gw_ok"] = True
                _WIFI_WATCHDOG_STATE["last_check"] = time.time()
                return True
        except Exception:
            pass
        if attempt == 0:
            time.sleep(1.0)

    _WIFI_WATCHDOG_STATE["gw_ok"] = False
    _WIFI_WATCHDOG_STATE["last_check"] = time.time()
    return False


def _is_hotspot_active():
    """Prüft, ob der temporäre Setup-Hotspot aktiv ist (dann darf der Watchdog nicht eingreifen)."""
    try:
        res = subprocess.run(
            ["nmcli", "-t", "-f", "NAME", "connection", "show", "--active"],
            capture_output=True, text=True, timeout=2
        )
        for line in (res.stdout or "").splitlines():
            if line.strip() == "VisionPi-Hotspot":
                return True
    except Exception:
        pass
    return False


def _is_wifi_healthy(target_ssid, check_gateway=True):
    """True, wenn wlan0 mit der Ziel-SSID verbunden ist, eine IPv4 hat und der Router erreichbar ist."""
    if not target_ssid:
        return True
    if _get_active_wifi_ssid() != target_ssid:
        _WIFI_WATCHDOG_STATE["gw_ok"] = False
        _WIFI_WATCHDOG_STATE["last_check"] = time.time()
        return False
    if not _has_valid_wlan_ip():
        _WIFI_WATCHDOG_STATE["gw_ok"] = False
        _WIFI_WATCHDOG_STATE["last_check"] = time.time()
        return False
    if check_gateway:
        return _can_reach_gateway()
    return True


def _is_raw_hex_psk(password):
    """Prüft, ob ein 64-stelliger Hex-PSK (z. B. aus WPS) statt eines Klartext-Passworts vorliegt."""
    return len(password) == 64 and all(c in "0123456789abcdefABCDEF" for c in password)


def _scan_ssid_security_flags(ssid):
    """Liest die vom AP beworbenen Security-Flags ('sae', 'wpa-psk') für eine SSID ohne neuen Scan."""
    sec_flags = set()
    try:
        res = subprocess.run(
            ["nmcli", "-t", "-f", "SSID,SECURITY", "dev", "wifi", "list", "--rescan", "no"],
            capture_output=True, text=True, timeout=4
        )
        for line in (res.stdout or "").splitlines():
            parts = line.rsplit(":", 1)
            if len(parts) == 2 and parts[0].replace("\\:", ":").strip() == ssid:
                sec_upper = parts[1].upper()
                if "WPA3" in sec_upper or "SAE" in sec_upper:
                    sec_flags.add("sae")
                if "WPA2" in sec_upper or "WPA1" in sec_upper:
                    sec_flags.add("wpa-psk")
    except Exception:
        pass
    return sec_flags


def _detect_wifi_key_mgmt_order(ssid, password):
    """Ermittelt anhand des WLAN-Scans die passende Reihenfolge für WPA3 (sae) und WPA2 (wpa-psk)."""
    if _is_raw_hex_psk(password):
        return ["wpa-psk"]

    sec_flags = _scan_ssid_security_flags(ssid)
    if "sae" in sec_flags and "wpa-psk" not in sec_flags:
        return ["sae"]
    if "sae" in sec_flags:
        return ["sae", "wpa-psk"]
    if "wpa-psk" in sec_flags:
        return ["wpa-psk", "sae"]
    return ["wpa-psk", "sae"]


def _harden_active_wifi_profile(ssid="", password=""):
    """Härtet das aktive WLAN-Profil. Bei einem reinen WPA3-AP wird ein altes wpa-psk-Profil sauber auf sae + pmf=3 umgestellt."""
    try:
        dev_res = subprocess.run(
            ["nmcli", "-t", "-f", "GENERAL.CONNECTION", "dev", "show", "wlan0"],
            capture_output=True, text=True, timeout=2
        )
        con_name = ""
        for line in (dev_res.stdout or "").splitlines():
            if line.startswith("GENERAL.CONNECTION:"):
                val = line.split(":", 1)[1].strip()
                if val and val != "--" and val != "VisionPi-Hotspot":
                    con_name = val
                break
        if not con_name:
            return

        km_res = subprocess.run(
            ["nmcli", "-g", "802-11-wireless-security.key-mgmt", "connection", "show", con_name],
            capture_output=True, text=True, timeout=2
        )
        km = (km_res.stdout or "").strip().lower()
        sec_flags = _scan_ssid_security_flags(ssid) if ssid else set()
        ap_is_wpa3_only = ("sae" in sec_flags) and ("wpa-psk" not in sec_flags)

        if ap_is_wpa3_only and km != "sae" and password and not _is_raw_hex_psk(password):
            print(f"WLAN-Härtung: Upgrade '{con_name}' von '{km}' auf natives WPA3 (sae + pmf=3)...")
            _apply_nmcli_wifi_profile(ssid, password, "sae")
            return

        cmd = [
            "sudo", "nmcli", "connection", "modify", con_name,
            "connection.autoconnect", "yes",
            "connection.autoconnect-retries", "0",
            "connection.auth-retries", "0",
            "802-11-wireless.hidden", "no",
            "802-11-wireless.powersave", "2"
        ]
        if km == "sae":
            cmd += ["802-11-wireless-security.pmf", "3"]
        elif km == "wpa-psk":
            cmd += ["802-11-wireless-security.pmf", "2"]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
    except Exception:
        pass


def _apply_nmcli_wifi_profile(ssid, password, key_mgmt):
    """Legt das Profil VisionPi-Setup sauber für WPA2 (wpa-psk, PMF optional) oder WPA3 (sae, PMF required) an und aktiviert es."""
    pmf_val = "3" if key_mgmt == "sae" else "2"
    r = subprocess.run(
        [
            "sudo", "nmcli", "connection", "modify", "VisionPi-Setup",
            "802-11-wireless.ssid", ssid,
            "802-11-wireless.bssid", "",
            "802-11-wireless.band", "",
            "802-11-wireless.hidden", "no",
            "802-11-wireless.powersave", "2",
            "802-11-wireless-security.key-mgmt", key_mgmt,
            "802-11-wireless-security.psk", password,
            "802-11-wireless-security.pmf", pmf_val,
            "connection.autoconnect", "yes",
            "connection.autoconnect-retries", "0",
            "connection.auth-retries", "0"
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5
    )
    if r.returncode != 0:
        subprocess.run(
            ["sudo", "nmcli", "connection", "delete", "VisionPi-Setup"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5
        )
        subprocess.run(
            [
                "sudo", "nmcli", "connection", "add", "type", "wifi", "ifname", "wlan0",
                "con-name", "VisionPi-Setup", "ssid", ssid,
                "802-11-wireless.hidden", "no",
                "802-11-wireless.powersave", "2",
                "802-11-wireless-security.key-mgmt", key_mgmt,
                "802-11-wireless-security.psk", password,
                "802-11-wireless-security.pmf", pmf_val,
                "connection.autoconnect", "yes",
                "connection.autoconnect-retries", "0",
                "connection.auth-retries", "0"
            ],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5
        )
    up_res = subprocess.run(
        ["sudo", "nmcli", "connection", "up", "VisionPi-Setup"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15
    )
    return up_res.returncode == 0


def _connect_target_wifi(ssid, password, force_disconnect=False):
    """Stellt die Verbindung zur Ziel-SSID her (WPA2, Mixed & WPA3-Only)."""
    if _WIFI_BG_STOP.is_set() or _is_hotspot_active():
        return False

    if force_disconnect:
        subprocess.run(["sudo", "nmcli", "device", "disconnect", "wlan0"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
        time.sleep(0.8)

    subprocess.run(["sudo", "nmcli", "radio", "wifi", "on"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
    subprocess.run(["sudo", "nmcli", "device", "wifi", "rescan"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=6)
    if _WIFI_BG_STOP.wait(2.0):
        return False

    if password:
        for km in _detect_wifi_key_mgmt_order(ssid, password):
            if _WIFI_BG_STOP.is_set() or _is_hotspot_active():
                return False
            if _apply_nmcli_wifi_profile(ssid, password, km):
                return True
        if not _WIFI_BG_STOP.is_set() and not _is_hotspot_active():
            res = subprocess.run(
                ["sudo", "nmcli", "device", "wifi", "connect", ssid, "password", password],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15
            )
            if res.returncode == 0:
                _harden_active_wifi_profile(ssid, password)
                return True
        return False
    else:
        if not _WIFI_BG_STOP.is_set() and not _is_hotspot_active():
            res = subprocess.run(
                ["sudo", "nmcli", "device", "wifi", "connect", ssid],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=12
            )
            if res.returncode == 0:
                _harden_active_wifi_profile(ssid, password)
                return True
        return False


def _reload_brcmfmac_driver():
    """Lädt das Broadcom-WLAN-Modul sauber neu, falls die Firmware nach einem WPA3-SAE-Abbruch hängt."""
    if _WIFI_BG_STOP.is_set() or _is_hotspot_active():
        return False
    try:
        print("WLAN-Watchdog: Lade brcmfmac-Treiber nach Verbindungsabbruch sauber neu...")
        subprocess.run(
            ["sudo", "sh", "-c", "modprobe -r brcmfmac_cyw brcmfmac 2>/dev/null || modprobe -r brcmfmac 2>/dev/null || true"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10
        )
        time.sleep(1.2)
        subprocess.run(
            ["sudo", "modprobe", "brcmfmac"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10
        )
        for _ in range(16):
            if _WIFI_BG_STOP.is_set():
                return False
            if os.path.exists("/sys/class/net/wlan0"):
                break
            time.sleep(0.5)
        subprocess.run(
            ["sudo", _find_sys_bin("iw"), "dev", "wlan0", "set", "power_save", "off"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=4
        )
        time.sleep(2.0)
        return os.path.exists("/sys/class/net/wlan0")
    except Exception:
        return False


def _watchdog_sleep(seconds):
    """Wartet in 1-Sekunden-Schritten und pausiert sofort, sobald WPS oder Hotspot aktiv sind."""
    end_t = time.time() + seconds
    while time.time() < end_t:
        if _WIFI_BG_STOP.is_set():
            return False
        time.sleep(min(1.0, max(0.1, end_t - time.time())))
    return not _WIFI_BG_STOP.is_set()


def ensure_wifi_connection(settings):
    """Boot-Verbindung + dauerhafter Layer-3-WLAN-Watchdog (WPA2, Mixed & WPA3-Only, ohne SD-Schreibzugriffe).
    Pausiert automatisch (inkl. Lock) während WPS oder Hotspot-Setup im Service-Menü.
    """
    try:
        ssid = settings.get("wifi_ssid", "").strip()
        password = settings.get("wifi_password", "").strip()

        if ssid and not _WIFI_BG_STOP.is_set():
            with _WIFI_BG_LOCK:
                if not _WIFI_BG_STOP.is_set() and not _is_hotspot_active():
                    if _is_wifi_healthy(ssid, check_gateway=True):
                        _harden_active_wifi_profile(ssid, password)
                    else:
                        pass
            if not _is_wifi_healthy(ssid, check_gateway=True):
                if _watchdog_sleep(4.0):
                    with _WIFI_BG_LOCK:
                        if not _WIFI_BG_STOP.is_set() and not _is_hotspot_active():
                            current_ssid = _get_active_wifi_ssid()
                            if current_ssid == ssid and _has_valid_wlan_ip() and _can_reach_gateway():
                                _harden_active_wifi_profile(ssid, password)
                            else:
                                print(f"Erzwinge Verbindung mit WLAN aus settings.json: {ssid}...")
                                if current_ssid and current_ssid != ssid:
                                    subprocess.run(
                                        ["sudo", "nmcli", "connection", "modify", "id", current_ssid, "connection.autoconnect", "no"],
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5
                                    )
                                _connect_target_wifi(ssid, password, force_disconnect=bool(current_ssid))

        fail_streak = 0
        last_driver_reload = 0.0

        while True:
            if _WIFI_BG_STOP.is_set():
                fail_streak = 0
                time.sleep(1.5)
                continue

            if not _watchdog_sleep(30.0):
                fail_streak = 0
                continue

            if _WIFI_BG_STOP.is_set() or _is_hotspot_active():
                fail_streak = 0
                continue

            cur_settings = load_settings()
            ssid = cur_settings.get("wifi_ssid", "").strip()
            password = cur_settings.get("wifi_password", "").strip()
            if not ssid:
                fail_streak = 0
                continue

            if _is_wifi_healthy(ssid, check_gateway=True):
                fail_streak = 0
                _WIFI_WATCHDOG_STATE["status_note"] = ""
                continue

            fail_streak += 1
            if fail_streak == 1:
                _WIFI_WATCHDOG_STATE["status_note"] = "Router kurzzeitig nicht erreichbar – prüfe erneut..."
                continue

            with _WIFI_BG_LOCK:
                if _WIFI_BG_STOP.is_set() or _is_hotspot_active():
                    fail_streak = 0
                    continue

                if fail_streak == 2:
                    print(f"WLAN-Watchdog: Verbindung/Router '{ssid}' nicht erreichbar – starte Reconnect...")
                    _WIFI_WATCHDOG_STATE["status_note"] = "Reconnect läuft..."
                    if _connect_target_wifi(ssid, password, force_disconnect=True) and _is_wifi_healthy(ssid, check_gateway=True):
                        fail_streak = 0
                        _WIFI_WATCHDOG_STATE["restarts"] += 1
                        _WIFI_WATCHDOG_STATE["status_note"] = ""
                        continue

                if fail_streak >= 3:
                    now_t = time.time()
                    if now_t - last_driver_reload >= 180.0:
                        last_driver_reload = now_t
                        _WIFI_WATCHDOG_STATE["status_note"] = "Lade WLAN-Treiber neu..."
                        if _reload_brcmfmac_driver():
                            _connect_target_wifi(ssid, password, force_disconnect=False)
                            if _is_wifi_healthy(ssid, check_gateway=True):
                                fail_streak = 0
                                _WIFI_WATCHDOG_STATE["restarts"] += 1
                                _WIFI_WATCHDOG_STATE["status_note"] = ""
                                continue
                    else:
                        _WIFI_WATCHDOG_STATE["status_note"] = "Reconnect läuft..."
                        if _connect_target_wifi(ssid, password, force_disconnect=True) and _is_wifi_healthy(ssid, check_gateway=True):
                            fail_streak = 0
                            _WIFI_WATCHDOG_STATE["restarts"] += 1
                            _WIFI_WATCHDOG_STATE["status_note"] = ""
    except Exception as e:
        print(f"WLAN Auto-Connect / Watchdog Fehler: {e}")


def find_image_file(preferred_names):
    if isinstance(preferred_names, str):
        preferred_names = [preferred_names]
    
    for name in preferred_names:
        if os.path.exists(name):
            return name
            
    try:
        files = os.listdir('.')
        files_lower = {f.lower(): f for f in files}
        for name in preferred_names:
            if name.lower() in files_lower:
                return files_lower[name.lower()]
    except Exception:
        pass
    return None


def preload_all_game_assets(sw, sh, is_16_9, raw_bg_surface):
    """Lädt und skaliert alle Spiel- & Menü-Ressourcen einmalig während des Boot-Splashscreens."""
    if raw_bg_surface is not None:
        game_bg = raw_bg_surface.copy()
        darker_overlay = pygame.Surface((sw, sh))
        darker_overlay.set_alpha(165)
        darker_overlay.fill((4, 12, 20))
        game_bg.blit(darker_overlay, (0, 0))
        SHARED_GAME_ASSETS[f"bg_{sw}_{sh}_{is_16_9}"] = game_bg
        SHARED_GAME_ASSETS[f"bg_dark160_{sw}_{sh}_{is_16_9}"] = game_bg

    h_file = find_image_file(["header.png", "Header.png", "HEADER.png"])
    if h_file:
        try:
            raw_h = pygame.image.load(h_file).convert_alpha()
            GLOBAL_IMAGE_CACHE["header.png"] = raw_h
            for pct, key_tag in ((0.18, "header_18"), (0.16, "header_16")):
                hh = int(sh * pct)
                hw = int(raw_h.get_width() * (hh / float(raw_h.get_height())))
                SHARED_GAME_ASSETS[f"{key_tag}_{sh}"] = pygame.transform.smoothscale(raw_h, (hw, hh))
        except Exception:
            pass

    sound_files = [
        "sounds/click.wav", "sounds/start.wav", "sounds/victory.wav",
        "sounds/champ.wav", "sounds/hit_single.wav", "sounds/hit_double.wav",
        "sounds/hit_triple.wav", "sounds/switch_player.wav",
        "sounds/miss.wav", "sounds/bust.wav"
    ]
    for snd_path in sound_files:
        if os.path.exists(snd_path):
            try:
                snd_obj = pygame.mixer.Sound(snd_path)
                SHARED_GAME_ASSETS[f"snd_{snd_path}"] = snd_obj
            except Exception:
                SHARED_GAME_ASSETS[f"snd_{snd_path}"] = None

    ss_imgs = []
    berry_files = [
        "Bullseye-Berry_Original.png",
        "Bullseye-Berry_Cyber.png",
        "Bullseye-Berry_Ninja.png",
        "Bullseye-Berry_Champ.png"
    ]
    for b_file in berry_files:
        f_found = find_image_file(b_file)
        if f_found:
            try:
                raw_av = pygame.image.load(f_found).convert_alpha()
                GLOBAL_IMAGE_CACHE[b_file] = raw_av
                ss_imgs.append(pygame.transform.smoothscale(raw_av, (100, 100)))

                if b_file != "Bullseye-Berry_Champ.png":
                    base_28 = int(sh * 0.28)
                    SHARED_GAME_ASSETS[f"av28_{b_file}_{sh}"] = [
                        pygame.transform.smoothscale(raw_av, (base_28 + off, base_28 + off))
                        for off in [-10, -5, 0, 5, 10]
                    ]
                    base_25 = int(sh * 0.25)
                    SHARED_GAME_ASSETS[f"av_{b_file}_{sh}"] = [
                        pygame.transform.smoothscale(raw_av, (base_25 + off, base_25 + off))
                        for off in [-8, -4, 0, 4, 8]
                    ]
                else:
                    SHARED_GAME_ASSETS[f"champ45_{sh}"] = pygame.transform.smoothscale(
                        raw_av, (int(sh * 0.45), int(sh * 0.45))
                    )
                    SHARED_GAME_ASSETS[f"champ_{sh}"] = pygame.transform.smoothscale(
                        raw_av, (int(sh * 0.42), int(sh * 0.42))
                    )
            except Exception:
                pass
    SHARED_GAME_ASSETS["ss_avatars"] = ss_imgs
    SHARED_GAME_ASSETS["ss_avatars_100"] = ss_imgs

    font_ratios = [0.018, 0.020, 0.021, 0.022, 0.024, 0.025, 0.026, 0.028, 0.030, 0.032, 0.033, 0.034, 0.040, 0.044, 0.045, 0.12, 0.20]
    for r in font_ratios:
        sz = int(sh * r)
        SHARED_GAME_ASSETS[f"font_{sz}"] = pygame.font.SysFont("arial", sz, bold=True)

    if not hasattr(pygame, "_vp2000_cache"):
        pygame._vp2000_cache = {}
    pygame._vp2000_cache.update(SHARED_GAME_ASSETS)

    for mod in [game_x01, game_cricket, game_elimination, game_splitscore, game_shanghai, game_aroundclock, game_fruit_splasher, game_cyber_rallye, game_circuit_stack, game_service, game_about, game_spieleanleitung, online_manager]:
        if mod is not None:
            if hasattr(mod, "_ASSET_CACHE") and isinstance(mod._ASSET_CACHE, dict):
                mod._ASSET_CACHE.update(SHARED_GAME_ASSETS)
            else:
                setattr(mod, "_ASSET_CACHE", pygame._vp2000_cache)
            if hasattr(mod, "_CACHE") and isinstance(mod._CACHE, dict):
                mod._CACHE.update(SHARED_GAME_ASSETS)


class ScreenSaver:
    def __init__(self, width, height, is_16_9=False):
        self.width, self.height = width, height
        self.timeout = 10 * 60 * 1000  
        self.last_activity = pygame.time.get_ticks()
        self.active = False
        
        self.state = "ANIMATION"
        self.state_timer = pygame.time.get_ticks()
        
        self.avatars = []
        av_size = int(min(width, height) * 0.13)
        berry_files = ["Bullseye-Berry_Original.png", "Bullseye-Berry_Cyber.png", "Bullseye-Berry_Ninja.png", "Bullseye-Berry_Champ.png"]
        for file in berry_files:
            raw_av = GLOBAL_IMAGE_CACHE.get(file)
            if raw_av is None:
                f_found = find_image_file(file)
                if f_found:
                    try:
                        raw_av = pygame.image.load(f_found).convert_alpha()
                    except Exception:
                        raw_av = None
            if raw_av is not None:
                try:
                    img = pygame.transform.smoothscale(raw_av, (av_size, av_size))
                    self.avatars.append({
                        "img": img,
                        "size": av_size,
                        "x": random.randint(50, max(60, width - av_size - 50)),
                        "y": random.randint(50, max(60, height - av_size - 50)),
                        "vx": random.choice([-3, 3]),
                        "vy": random.choice([-3, 3])
                    })
                except Exception:
                    pass
        self.font = pygame.font.SysFont("arial", int(height * 0.026), bold=True)
        self.hint_surf = self.font.render("STANDBY – Beliebige Taste drücken zum Fortfahren", True, (140, 140, 140))
        self.hint_rect = self.hint_surf.get_rect(center=(self.width // 2, self.height - int(self.height * 0.05)))

        if is_16_9:
            candidates = [
                "screensaver_16_9.jpg", "Screensaver_16_9.jpg",
                "screensaver_16_9.png", "Screensaver_16_9.png",
                "screensaver.jpg", "Screensaver.jpg",
                "screensaver.png", "Screensaver.png"
            ]
        else:
            candidates = [
                "screensaver.jpg", "Screensaver.jpg",
                "screensaver.png", "Screensaver.png",
                "screensaver_16_9.jpg", "Screensaver_16_9.jpg"
            ]

        self.static_img = None
        img_found = find_image_file(candidates)
        if img_found:
            try:
                raw_img = pygame.image.load(img_found).convert()
                self.static_img = pygame.transform.scale(raw_img, (width, height))
            except Exception:
                pass

    def reset_timer(self):
        self.last_activity = pygame.time.get_ticks()
        if self.active:
            self.active = False
            self.state = "ANIMATION"
            self.state_timer = pygame.time.get_ticks()
            return True
        return False

    def check(self):
        now = pygame.time.get_ticks()
        if not self.active and (now - self.last_activity > self.timeout):
            self.active = True
            self.state = "IMAGE" if (self.static_img is not None and not self.avatars) else "ANIMATION"
            self.state_timer = now
        return self.active

    def update_and_draw(self, screen):
        if not self.active:
            return
        
        current_time = pygame.time.get_ticks()
        
        if self.state == "ANIMATION":
            if self.static_img is not None and (current_time - self.state_timer > 60000):
                self.state = "IMAGE"
                self.state_timer = current_time
        elif self.state == "IMAGE":
            if self.avatars and (current_time - self.state_timer > 30000):
                self.state = "ANIMATION"
                self.state_timer = current_time

        if self.state == "IMAGE" and self.static_img is not None:
            screen.blit(self.static_img, (0, 0))
        else:
            screen.fill((0, 0, 0))
            for av in self.avatars:
                sz = av["size"]
                av["x"] += av["vx"]
                av["y"] += av["vy"]
                if av["x"] <= 0 or av["x"] >= self.width - sz:
                    av["vx"] *= -1
                if av["y"] <= 0 or av["y"] >= self.height - sz:
                    av["vy"] *= -1
                screen.blit(av["img"], (av["x"], av["y"]))
            screen.blit(self.hint_surf, self.hint_rect)


def init_serial():
    for port in glob.glob('/dev/ttyUSB*') + glob.glob('/dev/ttyACM*'):
        try:
            ser = serial.Serial(port, 115200, timeout=0.01)
            time.sleep(2.5) 
            return ser
        except Exception:
            continue
    return None


def get_voltage_log_path():
    if os.path.exists("/boot/firmware"):
        return "/boot/firmware/voltage_log.json"
    if os.path.exists("/boot"):
        return "/boot/voltage_log.json"
    return "voltage_log.json"


def _load_persisted_vcc():
    path = get_voltage_log_path()
    if not os.path.exists(path):
        return {"min_v": None, "min_time": "", "events": []}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return {
                "min_v": data.get("min_v"),
                "min_time": str(data.get("min_time") or ""),
                "events": list(data.get("events") or [])[-20:]
            }
    except Exception:
        pass
    return {"min_v": None, "min_time": "", "events": []}


def _save_persisted_vcc(payload):
    """Speichert den historischen Tiefstwert SD-schonend auf der FAT32-Boot-Partition."""
    path = get_voltage_log_path()
    boot_dir = os.path.dirname(path) or "."
    tmp_path = "/tmp/visionpi_voltage_log.json"
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
    except Exception:
        return

    if boot_dir in ("/boot/firmware", "/boot"):
        try:
            subprocess.run(f'sudo sh -c "mount -o remount,rw {boot_dir}" >/dev/null 2>&1', shell=True)
            subprocess.run(f'sudo sh -c "cp -f {tmp_path} {path}" >/dev/null 2>&1', shell=True)
            subprocess.run('sudo sh -c "sync" >/dev/null 2>&1', shell=True)
            subprocess.run(f'sudo sh -c "mount -o remount,ro {boot_dir}" >/dev/null 2>&1', shell=True)
        except Exception:
            pass
    else:
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)
        except Exception:
            pass


def _is_version_at_least(ver_str, min_tuple=(1, 9, 0)):
    """Prüft semantische Versionsstrings wie '1.9.0' gegen ein Mindest-Tupel."""
    nums = re.findall(r'\d+', str(ver_str or ""))
    if not nums:
        return False
    parsed = tuple(int(n) for n in nums[:3])
    while len(parsed) < len(min_tuple):
        parsed = parsed + (0,)
    return parsed >= min_tuple


class ArduinoSerialProxy:
    """Zentrale serielle Schnittstelle zwischen Arduino Mega und allen Spielmodulen.
    Übernimmt Stuck-Dart-Erkennung, IR-Sensor-Filterung, Piezo-Schwellwert-Synchronisation,
    Firmware-Versionsabfrage (VER?), 5V-Spannungsüberwachung (VCC) & Web-Remote-Tasten.
    """
    def __init__(self, ser, display, ir_enabled=True, piezo_enabled=True):
        self._ser = ser
        self._display = display
        self._io_lock = threading.Lock()
        self.ir_enabled = bool(ir_enabled)
        self.piezo_enabled = bool(piezo_enabled)
        self.firmware_version = ""
        self.port_name = getattr(ser, "port", "") if ser is not None else ""

        self.vcc_current_v = None
        self.vcc_min_v = None
        self.vcc_min_time = ""
        self.vcc_last_update = 0.0
        self.vcc_events = []

        persisted = _load_persisted_vcc()
        self.vcc_persisted_min_v = persisted.get("min_v")
        self.vcc_persisted_min_time = persisted.get("min_time", "")
        self.vcc_persisted_events = list(persisted.get("events") or [])[-20:]
        self._last_vcc_disk_save = 0.0

        self.piezo_threshold = 80
        self.piezo_baseline = None
        self.piezo_last_peak = None
        self.piezo_max_peak = 0
        self.piezo_last_snapshot = ""
        self.piezo_last_update = 0.0
        self._piezo_dbg_active = False
        self._piezo_dbg_service_lock = False
        self._piezo_dbg_web_until = 0.0

        self._sync_vcc_info()
        self._sync_piezo_info()

    def _sync_arduino_info(self):
        try:
            pygame._vp2000_arduino_info = {
                "connected": self._ser is not None,
                "port": self.port_name,
                "version": self.firmware_version
            }
        except Exception:
            pass

    def _sync_vcc_info(self):
        try:
            pygame._vp2000_vcc_info = {
                "current_v": self.vcc_current_v,
                "min_v": self.vcc_min_v,
                "min_time": self.vcc_min_time,
                "persisted_min_v": self.vcc_persisted_min_v,
                "persisted_min_time": self.vcc_persisted_min_time,
                "events": list(self.vcc_events[-12:]),
                "persisted_events": list(self.vcc_persisted_events[-12:]),
                "last_update": self.vcc_last_update
            }
            pygame._vp2000_vcc_reset = self.reset_vcc_min
            pygame._vp2000_vcc_query = self.query_vcc
        except Exception:
            pass

    def _is_piezo_dbg_supported(self):
        return _is_version_at_least(self.firmware_version, (1, 9, 0)) or (self.piezo_baseline is not None)

    def _sync_piezo_info(self):
        try:
            pygame._vp2000_piezo_info = {
                "dbg_active": self._piezo_dbg_active,
                "fw_ok": self._is_piezo_dbg_supported(),
                "threshold": self.piezo_threshold,
                "baseline": self.piezo_baseline,
                "last_peak": self.piezo_last_peak,
                "max_peak": self.piezo_max_peak,
                "last_snapshot": self.piezo_last_snapshot,
                "last_update": self.piezo_last_update
            }
            pygame._vp2000_piezo_reset = self.reset_piezo_max
            pygame._vp2000_piezo_touch = self.touch_piezo_web_debug
            pygame._vp2000_piezo_set_service = self.set_piezo_service_debug
            pygame._vp2000_piezo_set_snapshot = self.set_piezo_snapshot_notice
        except Exception:
            pass

    def _update_piezo_dbg_state(self):
        if self._ser is None:
            if self._piezo_dbg_active:
                self._piezo_dbg_active = False
                self._sync_piezo_info()
            return
        want_on = self._piezo_dbg_service_lock or (time.time() < self._piezo_dbg_web_until)
        can_send_on = self._is_piezo_dbg_supported() or (self._piezo_dbg_service_lock and not self.firmware_version)
        if want_on and can_send_on and not self._piezo_dbg_active:
            with self._io_lock:
                if self._ser is not None:
                    try:
                        self._ser.write(b"PDBG:ON\n")
                        self._ser.flush()
                        self._piezo_dbg_active = True
                    except Exception:
                        pass
            self._sync_piezo_info()
        elif (not want_on) and self._piezo_dbg_active:
            with self._io_lock:
                if self._ser is not None:
                    try:
                        self._ser.write(b"PDBG:OFF\n")
                        self._ser.flush()
                    except Exception:
                        pass
            self._piezo_dbg_active = False
            self._sync_piezo_info()

    def touch_piezo_web_debug(self, ttl=12.0):
        """Aktiviert PDBG:ON automatisch solange das Web-Diagnose-Panel offen ist."""
        self._piezo_dbg_web_until = time.time() + float(ttl)
        self._update_piezo_dbg_state()

    def set_piezo_service_debug(self, enabled):
        """Hält PDBG:ON während des Service-Menüs 'Sensoren' aktiv."""
        self._piezo_dbg_service_lock = bool(enabled)
        self._update_piezo_dbg_state()

    def reset_piezo_max(self):
        self.piezo_max_peak = 0
        self._sync_piezo_info()

    def set_piezo_snapshot_notice(self, msg):
        self.piezo_last_snapshot = str(msg or "")
        self._sync_piezo_info()

    def _record_vcc_reading(self, cur_mv, ard_min_mv=0):
        try:
            cur_v = round(int(cur_mv) / 1000.0, 3)
            if not (2.5 <= cur_v <= 6.5):
                return
            now_t = time.time()
            ts_short = time.strftime("%H:%M:%S")
            ts_full = time.strftime("%d.%m.%Y %H:%M:%S")

            self.vcc_current_v = cur_v
            self.vcc_last_update = now_t

            cand_min_v = cur_v
            if ard_min_mv and int(ard_min_mv) > 0:
                amin = round(int(ard_min_mv) / 1000.0, 3)
                if 2.5 <= amin <= cand_min_v:
                    cand_min_v = amin

            if self.vcc_min_v is None or cand_min_v < self.vcc_min_v:
                self.vcc_min_v = cand_min_v
                self.vcc_min_time = ts_short
                self.vcc_events.append({"v": cand_min_v, "time": ts_short})
                if len(self.vcc_events) > 20:
                    self.vcc_events = self.vcc_events[-20:]

            need_save = False
            if self.vcc_persisted_min_v is None:
                self.vcc_persisted_min_v = cand_min_v
                self.vcc_persisted_min_time = ts_full
                self.vcc_persisted_events.append({"v": cand_min_v, "time": ts_full})
                need_save = True
            elif cand_min_v <= (float(self.vcc_persisted_min_v) - 0.02):
                self.vcc_persisted_min_v = cand_min_v
                self.vcc_persisted_min_time = ts_full
                self.vcc_persisted_events.append({"v": cand_min_v, "time": ts_full})
                if len(self.vcc_persisted_events) > 20:
                    self.vcc_persisted_events = self.vcc_persisted_events[-20:]
                need_save = True

            if need_save and (now_t - self._last_vcc_disk_save >= 10.0):
                self._last_vcc_disk_save = now_t
                payload = {
                    "min_v": self.vcc_persisted_min_v,
                    "min_time": self.vcc_persisted_min_time,
                    "events": self.vcc_persisted_events[-20:]
                }
                threading.Thread(target=_save_persisted_vcc, args=(payload,), daemon=True).start()

            self._sync_vcc_info()
        except Exception:
            pass

    def _consume_telemetry_line(self, line):
        """Verarbeitet interne Telemetrie-Zeilen (VER:, VCC:, PIEZO:, STUCK:, SYSTEM:READY). Gibt True zurück, wenn konsumiert."""
        if line.startswith("VER:"):
            self.firmware_version = line.split(":", 1)[1].strip()
            self._sync_arduino_info()
            self._sync_piezo_info()
            return True
        if line.startswith("VCC:"):
            parts = line.split(":")
            if len(parts) >= 3 and parts[1].isdigit() and parts[2].isdigit():
                self._record_vcc_reading(int(parts[1]), int(parts[2]))
            elif len(parts) == 2 and parts[1].isdigit():
                self._record_vcc_reading(int(parts[1]), int(parts[1]))
            return True
        if line.startswith("PDBG:"):
            parts = line.split(":")
            if len(parts) >= 3:
                try:
                    base_val = int(parts[1])
                    peak_val = int(parts[2])
                    self.piezo_baseline = base_val
                    self.piezo_last_peak = peak_val
                    if peak_val > self.piezo_max_peak:
                        self.piezo_max_peak = peak_val
                    self.piezo_last_update = time.time()
                    self._sync_piezo_info()
                except ValueError:
                    pass
            return True
        if line.startswith("PIEZO:"):
            return True
        if line == "SYSTEM:READY":
            self._piezo_dbg_active = False
            if not hasattr(self, "_last_ready_sync_t") or (time.time() - self._last_ready_sync_t) > 5.0:
                self._last_ready_sync_t = time.time()
                def _reapply_after_ready():
                    self.apply_piezo_threshold_from_settings()
                    self._update_piezo_dbg_state()
                threading.Thread(target=_reapply_after_ready, daemon=True).start()
            return True
        if line == "STUCK:CLEAR":
            if hasattr(self._display, "clear_stuck"):
                self._display.clear_stuck()
            return True
        if line.startswith("STUCK:"):
            if hasattr(self._display, "show_stuck"):
                self._display.show_stuck(line.split(":", 1)[1])
            return True
        return False

    def query_vcc(self):
        """Fordert bei Bedarf eine aktuelle 5V-Messung vom Arduino an (nicht-blockierend)."""
        if self._ser is None:
            return
        with self._io_lock:
            try:
                self._ser.write(b"VCC?\n")
                self._ser.flush()
            except Exception:
                pass

    def reset_vcc_min(self):
        """Setzt Sitzungs- und gespeicherten Tiefstwert auf den aktuellen Spannungswert zurück."""
        now_short = time.strftime("%H:%M:%S")
        now_full = time.strftime("%d.%m.%Y %H:%M:%S")
        if self._ser is not None:
            with self._io_lock:
                try:
                    self._ser.write(b"VCC:RESET\n")
                    self._ser.flush()
                except Exception:
                    pass
        cur = self.vcc_current_v
        self.vcc_min_v = cur
        self.vcc_min_time = now_short if cur is not None else ""
        self.vcc_events = [{"v": cur, "time": now_short}] if cur is not None else []
        self.vcc_persisted_min_v = cur
        self.vcc_persisted_min_time = now_full if cur is not None else ""
        self.vcc_persisted_events = [{"v": cur, "time": now_full}] if cur is not None else []
        self._last_vcc_disk_save = time.time()
        payload = {
            "min_v": self.vcc_persisted_min_v,
            "min_time": self.vcc_persisted_min_time,
            "events": self.vcc_persisted_events
        }
        threading.Thread(target=_save_persisted_vcc, args=(payload,), daemon=True).start()
        self._sync_vcc_info()

    def query_firmware_version(self, timeout=0.35):
        """Fragt die Arduino-Firmware-Version per 'VER?' ab (rückwärtskompatibel: ältere Firmwares ignorieren VER?)."""
        if self._ser is None:
            self._sync_arduino_info()
            return ""
        with self._io_lock:
            try:
                while getattr(self._ser, "in_waiting", 0) > 0:
                    raw = self._ser.readline()
                    if not raw:
                        break
                    line = raw.decode("utf-8", "ignore").strip()
                    self._consume_telemetry_line(line)

                if not self.firmware_version:
                    self._ser.write(b"VER?\n")
                    self._ser.flush()
                    deadline = time.time() + float(timeout)
                    while time.time() < deadline:
                        if getattr(self._ser, "in_waiting", 0) > 0:
                            raw = self._ser.readline()
                            if raw:
                                line = raw.decode("utf-8", "ignore").strip()
                                self._consume_telemetry_line(line)
                                if self.firmware_version:
                                    break
                        else:
                            time.sleep(0.02)
            except Exception:
                pass
        self._sync_arduino_info()
        return self.firmware_version

    def set_ir_enabled(self, enabled):
        self.ir_enabled = bool(enabled)
        if self._ser is not None:
            with self._io_lock:
                try:
                    self._ser.write(b"IR:ON\n" if self.ir_enabled else b"IR:OFF\n")
                    self._ser.flush()
                except Exception:
                    pass

    def set_piezo_enabled(self, enabled):
        self.piezo_enabled = bool(enabled)
        if self._ser is not None:
            acquired = self._io_lock.acquire(timeout=0.5)
            try:
                self._ser.write(b"PIEZO:ON\n" if self.piezo_enabled else b"PIEZO:OFF\n")
                self._ser.flush()
            except Exception:
                pass
            finally:
                if acquired:
                    self._io_lock.release()

    def set_piezo_threshold(self, threshold):
        try:
            val = max(10, min(750, int(threshold)))
        except Exception:
            val = 80
        self.piezo_threshold = val
        self._sync_piezo_info()
        if self._ser is not None:
            acquired = self._io_lock.acquire(timeout=0.5)
            try:
                self._ser.write(f"PIEZO:{val}\n".encode("utf-8"))
                self._ser.flush()
            except Exception:
                pass
            finally:
                if acquired:
                    self._io_lock.release()
        return val

    def apply_piezo_threshold_from_settings(self):
        cur_settings = load_settings()
        self.set_piezo_enabled(bool(cur_settings.get("piezo_enabled", True)))
        return self.set_piezo_threshold(cur_settings.get("piezo_threshold", 80))

    @property
    def in_waiting(self):
        if web_streamer and hasattr(web_streamer, "has_remote_buttons") and web_streamer.has_remote_buttons():
            return 1
        if self._ser is not None:
            try:
                return self._ser.in_waiting
            except Exception:
                return 0
        return 0

    def readline(self, *args, **kwargs):
        if web_streamer and hasattr(web_streamer, "pop_remote_button"):
            btn = web_streamer.pop_remote_button()
            if btn:
                return (btn + "\n").encode("utf-8")

        if self._ser is None:
            return b""

        with self._io_lock:
            raw = self._ser.readline(*args, **kwargs)
        if raw:
            try:
                line = raw.decode('utf-8', 'ignore').strip()
                if line == "IR:DETECT" and not self.ir_enabled:
                    return b""
                if line == "MISS:1" and not self.piezo_enabled:
                    return b""
                if self._consume_telemetry_line(line):
                    if self._piezo_dbg_active and (not self._piezo_dbg_service_lock) and (time.time() >= self._piezo_dbg_web_until):
                        self._update_piezo_dbg_state()
                    return b""
            except Exception:
                pass
        if self._piezo_dbg_active and (not self._piezo_dbg_service_lock) and (time.time() >= self._piezo_dbg_web_until):
            self._update_piezo_dbg_state()
        return raw

    def write(self, data):
        if self._ser is not None:
            with self._io_lock:
                return self._ser.write(data)
        return 0

    def flush(self):
        if self._ser is not None:
            with self._io_lock:
                self._ser.flush()

    def reset_input_buffer(self):
        if web_streamer and hasattr(web_streamer, "clear_remote_buttons"):
            web_streamer.clear_remote_buttons()
        if self._ser is not None:
            with self._io_lock:
                self._ser.reset_input_buffer()

    def close(self):
        """Schließt die serielle Verbindung sauber (z. B. vor einem avrdude-Firmware-Update)."""
        with self._io_lock:
            if self._ser is not None:
                try:
                    self._ser.close()
                except Exception:
                    pass
                self._ser = None
        if self._display is not None and hasattr(self._display, "ser"):
            try:
                self._display.ser = None
            except Exception:
                pass
        self._piezo_dbg_active = False
        self._piezo_dbg_service_lock = False
        self._piezo_dbg_web_until = 0.0
        self._sync_arduino_info()
        self._sync_piezo_info()

    def __getattr__(self, name):
        if self._ser is not None:
            return getattr(self._ser, name)
        raise AttributeError(name)


def draw_column(screen, font, title_font, x, y, w, h, color, title, items, sel_idx):
    NEON_GREEN = (0, 255, 157)
    GOLD_ACCENT = (255, 205, 45)

    cut_sz = max(10, int(h * 0.035))
    pad_x = max(8, int(w * 0.028))
    title_y = y + max(6, int(h * 0.027))
    line_y = y + max(24, int(h * 0.089))

    draw_cyber_frame_colored(screen, x, y, w, h, color, cut=cut_sz)

    t_surf = title_font.render(title, True, GOLD_ACCENT)
    screen.blit(t_surf, (x + (w - t_surf.get_width()) // 2, title_y))
    pygame.draw.line(screen, NEON_GREEN, (x + pad_x, line_y), (x + w - pad_x, line_y), 2)

    if not items:
        return

    top_padding = max(30, int(h * 0.108))
    bottom_padding = max(8, int(h * 0.031))
    font_h = font.get_height()
    usable_h = max(font_h, h - top_padding - bottom_padding)

    max_gap = max(4, int(h * 0.019))
    min_gap = max(1, int(h * 0.004))
    total_items = len(items)
    line_height = min(font_h + max_gap, max(font_h + min_gap, usable_h // max(1, total_items)))
    safe_sel = sel_idx % total_items

    y_off = y + top_padding
    for i, item in enumerate(items):
        is_sel = (i == safe_sel)
        item_color = NEON_GREEN if is_sel else (255, 255, 255)
        prefix = "▶  " if is_sel else "    "
        screen.blit(font.render(prefix + item, True, item_color), (x + pad_x, y_off))
        y_off += line_height


def main():
    global _orig_sound
    pygame.init(); pygame.mixer.init()
    pygame.mouse.set_visible(False)

    _orig_sound = pygame.mixer.Sound
    pygame.font.SysFont = _cached_sysfont
    pygame.mixer.Sound = _cached_sound
    
    settings = load_settings()
    pygame._vp2000_wifi_stop = _WIFI_BG_STOP
    pygame._vp2000_wifi_lock = _WIFI_BG_LOCK
    pygame._vp2000_wifi_state = _WIFI_WATCHDOG_STATE
    threading.Thread(target=ensure_wifi_connection, args=(settings,), daemon=True).start()
    
    screen_format = str(settings.get("format", "4:3"))
    is_16_9 = screen_format in ("16:9", "16:9_720")
    mapper_name = settings.get("mapper", "display_mapper_Vision_Dart")
    
    try:
        mapper_mod = importlib.import_module(mapper_name)
        LoewenDisplay = mapper_mod.LoewenDisplay
    except Exception as e:
        print(f"Fehler beim Laden des Mappers {mapper_name}: {e}. Nutze Fallback.")
        import display_mapper_Vision_Dart
        LoewenDisplay = display_mapper_Vision_Dart.LoewenDisplay
        
    if screen_format == "16:9":
        TARGET_WIDTH, TARGET_HEIGHT = 1920, 1080
    elif screen_format == "16:9_720":
        TARGET_WIDTH, TARGET_HEIGHT = 1280, 720
    else:
        TARGET_WIDTH, TARGET_HEIGHT = 1024, 768

    screen = pygame.display.set_mode((TARGET_WIDTH, TARGET_HEIGHT), pygame.FULLSCREEN | pygame.SCALED)

    if web_streamer:
        web_streamer.start_streaming_thread()
        orig_flip = pygame.display.flip
        def hooked_flip():
            web_streamer.update_stream_frame(pygame.display.get_surface())
            orig_flip()
        pygame.display.flip = hooked_flip

    splash_start = pygame.time.get_ticks()
    start_candidates = ["Start_16_9.jpg", "start_16_9.jpg", "Start_16_9.JPG", "Start16_9.jpg"] if is_16_9 else ["Start.jpg", "start.jpg", "Start.JPG"]
    start_file = find_image_file(start_candidates)
    has_splash = False
    if start_file:
        try:
            screen.blit(pygame.transform.scale(pygame.image.load(start_file).convert(), (TARGET_WIDTH, TARGET_HEIGHT)), (0, 0))
            pygame.display.flip()
            has_splash = True
        except Exception:
            pass
    
    ir_enabled = bool(settings.get("ir_enabled", True))
    piezo_enabled = bool(settings.get("piezo_enabled", True))
    raw_ser = init_serial()
    display = LoewenDisplay(raw_ser)
    ser = ArduinoSerialProxy(raw_ser, display, ir_enabled=ir_enabled, piezo_enabled=piezo_enabled)
    ser.set_ir_enabled(ir_enabled)
    ser.set_piezo_enabled(piezo_enabled)
    ser.set_piezo_threshold(settings.get("piezo_threshold", 80))
    ser.query_firmware_version(timeout=0.45)
    pygame._vp2000_versions = {
        "Hauptmenü (visionpi.py)": VERSION,
        "X01": getattr(game_x01, "VERSION", "-") if game_x01 else "-",
        "Cricket": getattr(game_cricket, "VERSION", "-") if game_cricket else "-",
        "Elimination": getattr(game_elimination, "VERSION", "-") if game_elimination else "-",
        "Split Score": getattr(game_splitscore, "VERSION", "-") if game_splitscore else "-",
        "Shanghai": getattr(game_shanghai, "VERSION", "-") if game_shanghai else "-",
        "Around the Clock": getattr(game_aroundclock, "VERSION", "-") if game_aroundclock else "-",
        "Fruit Splasher": getattr(game_fruit_splasher, "VERSION", "-") if game_fruit_splasher else "-",
        "Cyber Rallye": getattr(game_cyber_rallye, "VERSION", "-") if game_cyber_rallye else "-",
        "Circuit Stack": getattr(game_circuit_stack, "VERSION", "-") if game_circuit_stack else "-",
        "Online-Engine": getattr(online_manager, "VERSION", "-") if online_manager else "-",
        "Web-Streamer": getattr(web_streamer, "VERSION", "-") if web_streamer else "-",
        "Service-Menü": getattr(game_service, "VERSION", "-") if game_service else "-",
        "Spieleanleitung": getattr(game_spieleanleitung, "VERSION", "-") if game_spieleanleitung else "-",
        "Über das Projekt": getattr(game_about, "VERSION", "-") if game_about else "-"
    }
    display.set_light(True)      
    display.clear_all()

    bg_candidates = ["background_16_9.jpg", "background_16_9.png", "background_16_9.PNG"] if is_16_9 else ["background.jpg", "background.png", "Background.png", "background.PNG"]
    bg_file = find_image_file(bg_candidates)
    bg_img = None
    raw_scaled_bg = None
    if bg_file:
        try:
            raw_bg = pygame.image.load(bg_file).convert()
            raw_scaled_bg = pygame.transform.scale(raw_bg, (TARGET_WIDTH, TARGET_HEIGHT))
            bg_img = raw_scaled_bg.copy()
            darker_overlay = pygame.Surface((TARGET_WIDTH, TARGET_HEIGHT))
            darker_overlay.set_alpha(165); darker_overlay.fill((4, 12, 20))
            bg_img.blit(darker_overlay, (0, 0))
        except Exception:
            pass

    preload_all_game_assets(TARGET_WIDTH, TARGET_HEIGHT, is_16_9, raw_scaled_bg)

    sound_click = pygame.mixer.Sound("sounds/click.wav") if os.path.exists("sounds/click.wav") else None
    sound_start = pygame.mixer.Sound("sounds/start.wav") if os.path.exists("sounds/start.wav") else None

    screensaver = ScreenSaver(TARGET_WIDTH, TARGET_HEIGHT, is_16_9)

    header_img = None
    raw_h = GLOBAL_IMAGE_CACHE.get("header.png")
    if raw_h is None:
        header_file = find_image_file(["header.png", "Header.png", "HEADER.png"])
        if header_file:
            try:
                raw_h = pygame.image.load(header_file).convert_alpha()
            except Exception:
                raw_h = None
    if raw_h is not None:
        try:
            header_h = int(TARGET_HEIGHT * 0.36 * 1.15)
            header_w = int(raw_h.get_width() * (header_h / raw_h.get_height()))
            header_img = pygame.transform.smoothscale(raw_h, (header_w, header_h))
        except Exception:
            pass

    if has_splash:
        try:
            if ser:
                try: ser.reset_input_buffer()
                except Exception: pass
            waiting = True
            splash_clock = pygame.time.Clock()
            while waiting:
                if pygame.time.get_ticks() - splash_start > 7000:
                    waiting = False
                    break
                if ser and ser.in_waiting > 0:
                    try:
                        line = ser.readline().decode('utf-8', 'ignore').strip()
                        if line == "BTN:START":
                            waiting = False
                            break
                    except Exception:
                        pass
                for e in pygame.event.get():
                    if e.type == pygame.QUIT:
                        waiting = False
                        running = False
                        break
                    if e.type == pygame.KEYDOWN and e.key in [pygame.K_SPACE, pygame.K_ESCAPE, pygame.K_RETURN]:
                        waiting = False
                        break
                splash_clock.tick(30)
        except Exception:
            pass

    clock = pygame.time.Clock()
    font = pygame.font.SysFont("arial", int(TARGET_HEIGHT * 0.02), bold=True)
    title_font = pygame.font.SysFont("arial", int(TARGET_HEIGHT * 0.026), bold=True)
    big_font = pygame.font.SysFont("arial", int(TARGET_HEIGHT * 0.04), bold=True)
    
    info_title_font = pygame.font.SysFont("arial", int(TARGET_HEIGHT * 0.034), bold=True)
    info_font = pygame.font.SysFont("arial", int(TARGET_HEIGHT * 0.032), bold=True)
    info_hint_font = pygame.font.SysFont("arial", int(TARGET_HEIGHT * 0.033), bold=True)

    game_registry = []
    for m in [game_x01, game_cricket, game_elimination, game_splitscore, game_shanghai, game_aroundclock, game_fruit_splasher, game_cyber_rallye, game_circuit_stack]:
        if m and hasattr(m, 'GAMES') and hasattr(m, 'OPTIONS'):
            for g in m.GAMES: 
                game_registry.append({"name": g, "options": m.OPTIONS, "module": m})
        elif m:
            print(f"Warnung: Modul {m.__name__} übersprungen (GAMES oder OPTIONS fehlt)")

    system_entries = []
    if game_service:
        system_entries.append(("Service-Menü", game_service, getattr(game_service, "OPTIONS", ["Einstellungen"])))
    if game_spieleanleitung:
        system_entries.append(("Spieleanleitung", game_spieleanleitung, getattr(game_spieleanleitung, "OPTIONS", ["Anleitung"])))
    if game_about:
        system_entries.append(("Über das Projekt", game_about, getattr(game_about, "OPTIONS", ["Infos"])))
    if system_entries:
        game_registry.append({
            "name": "System & Hilfe",
            "options": [e[0] for e in system_entries],
            "module": None
        })

    standard_modes_no_team = [
        "Normales Spiel",
        "Bullseye-Berry (Stufe 1)",
        "Bullseye-Berry (Stufe 2)",
        "Bullseye-Berry (Stufe 3)",
        "Online: Host (Lobby)",
        "Online: Gast (Beitreten)"
    ]

    standard_modes_with_team = [
        "Normales Spiel",
        "Bullseye-Berry (Stufe 1)",
        "Bullseye-Berry (Stufe 2)",
        "Bullseye-Berry (Stufe 3)",
        "Team-Modus",
        "Online: Host (Lobby)",
        "Online: Gast (Beitreten)"
    ]

    sel_game, sel_option, sel_mode, players, running = 0, 0, 0, 1, True
    combo_press_start = 0
    last_gc_collect = time.time()

    def update_menu_hardware_display():
        g_name = game_registry[sel_game]["name"] if game_registry else "301"
        is_system_menu = (g_name == "System & Hilfe")
        
        is_x01_game = (g_name in ["301", "501", "701"])
        active_modes = standard_modes_with_team if is_x01_game else standard_modes_no_team
        mode_str = active_modes[sel_mode] if sel_mode < len(active_modes) else ""

        tot_pl = 1 if is_system_menu else min(8, players + 1 if "Bullseye-Berry" in mode_str else players)
        preview_score = int(g_name) if g_name in ["301", "501", "701"] else (40 if g_name == "Split Score" else (1 if g_name == "Around the Clock" else 0))
        display.clear_buffer()
        for i in range(8):
            if not is_system_menu and i < tot_pl: display.set_score(i, preview_score); display.set_pl_lamp(i + 1, True)
            else: display.set_score(i, None); display.set_pl_lamp(i + 1, False)
        display.set_temp_score(None); display.set_turn(tot_pl if not is_system_menu else 0); display.set_dart_arrows(0)
        display.update()
        if ser:
            try:
                ser.write(b"LAMP:START:2\n")
                ser.write(b"LAMP:PLAYER:2\n")
                ser.flush()
            except Exception:
                pass

    display.clear_all()
    update_menu_hardware_display()
    screensaver.reset_timer()
    menu_dirty = True
    prev_stream_clients = 0

    while running:
        if time.time() - last_gc_collect > 60.0:
            last_gc_collect = time.time()
            gc.collect()

        g_list = [g["name"] for g in game_registry]
        current_game_name = g_list[sel_game] if g_list else ""

        if current_game_name == "System & Hilfe":
            c_opts = [e[0] for e in system_entries]
            if sel_option >= len(c_opts): sel_option = 0
            modes = system_entries[sel_option][2] if system_entries else ["Einstellungen"]
        else:
            c_opts = game_registry[sel_game]["options"]
            if current_game_name in ["301", "501", "701"]:
                modes = standard_modes_with_team
            else:
                modes = standard_modes_no_team

        if sel_option >= len(c_opts): sel_option = 0
        if sel_mode >= len(modes): sel_mode = 0

        raw_data = None
        if ser and ser.in_waiting > 0:
            try:
                while ser.in_waiting > 0:
                    line = ser.readline().decode('utf-8', 'ignore').strip()
                    if line.startswith(("BTN:", "HIT:")):
                        raw_data = line
                        break
            except Exception:
                raw_data = None
            
        for e in pygame.event.get():
            if e.type in [pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN]:
                if screensaver.reset_timer():
                    menu_dirty = True
                    raw_data = None
                    continue
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                running = False
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_r: raw_data = "BTN:RED"
                elif e.key == pygame.K_b: raw_data = "BTN:BLUE"
                elif e.key == pygame.K_g: raw_data = "BTN:GREY"
                elif e.key == pygame.K_p: raw_data = "BTN:PLAYER"
                elif e.key == pygame.K_SPACE: raw_data = "BTN:START"

        if raw_data:
            if screensaver.reset_timer():
                menu_dirty = True
                raw_data = None
                continue

        keys = pygame.key.get_pressed()
        if raw_data == "BTN:COMBO":
            trigger_info = True
            raw_data = None
        elif keys[pygame.K_r] and keys[pygame.K_b] and keys[pygame.K_g]:
            if combo_press_start == 0:
                combo_press_start = pygame.time.get_ticks()
            elif pygame.time.get_ticks() - combo_press_start >= 2000:
                trigger_info = True
                combo_press_start = 0
        else:
            combo_press_start = 0
            trigger_info = False

        if trigger_info:
            screensaver.reset_timer()
            showing_info = True
            if ser:
                try: ser.reset_input_buffer()
                except Exception: pass
                if getattr(ser, "_ser", None) is not None and not getattr(ser, "firmware_version", ""):
                    ser.query_firmware_version(timeout=0.35)
            while showing_info:
                if bg_img: screen.blit(bg_img, (0, 0))
                else: screen.fill((0,0,0))
                
                box_w = int(TARGET_WIDTH * 0.78)
                box_h = int(TARGET_HEIGHT * 0.87)
                box_x = (TARGET_WIDTH - box_w) // 2
                box_y = (TARGET_HEIGHT - box_h) // 2
                
                draw_cyber_frame(screen, box_x, box_y, box_w, box_h, cut=22)

                cur_y = box_y + int(box_h * 0.035)
                
                t_surf = info_title_font.render("SYSTEM-INFORMATIONEN & SOFTWARE-STÄNDE", True, (255,205,45))
                screen.blit(t_surf, (box_x + (box_w - t_surf.get_width()) // 2, cur_y))
                cur_y += int(box_h * 0.072)

                main_surf = info_font.render(f"Hauptmenü (visionpi.py): v{VERSION}", True, (0,216,255))
                screen.blit(main_surf, (box_x + int(box_w * 0.08), cur_y))
                cur_y += int(box_h * 0.048)

                if getattr(ser, "_ser", None) is None:
                    ard_txt = "Arduino Mega Firmware: Nicht verbunden"
                    ard_col = (255, 56, 76)
                elif getattr(ser, "firmware_version", ""):
                    ard_txt = f"Arduino Mega Firmware: v{ser.firmware_version} ({ser.port_name})"
                    ard_col = (0, 216, 255)
                else:
                    ard_txt = f"Arduino Mega Firmware: Älter als v1.7.1 ({ser.port_name})"
                    ard_col = (255, 205, 45)
                ard_surf = info_font.render(ard_txt, True, ard_col)
                screen.blit(ard_surf, (box_x + int(box_w * 0.08), cur_y))
                cur_y += int(box_h * 0.046)

                if getattr(ser, "vcc_current_v", None) is not None:
                    v_cur_s = f"{ser.vcc_current_v:.2f}".replace(".", ",")
                    v_min_s = f"{ser.vcc_min_v:.2f}".replace(".", ",") if ser.vcc_min_v is not None else "--"
                    v_col = (0, 255, 157) if (ser.vcc_min_v or 5.0) >= 4.80 else ((255, 205, 45) if (ser.vcc_min_v or 5.0) >= 4.65 else (255, 56, 76))
                    v_surf = info_font.render(f"5V-Spannung (USB-Bus): {v_cur_s} V  (Min: {v_min_s} V)", True, v_col)
                    screen.blit(v_surf, (box_x + int(box_w * 0.08), cur_y))
                    cur_y += int(box_h * 0.050)
                else:
                    cur_y += int(box_h * 0.008)

                modules_to_check = [
                    ("X01", game_x01),
                    ("Cricket", game_cricket),
                    ("Elimination", game_elimination),
                    ("Split Score", game_splitscore),
                    ("Shanghai", game_shanghai),
                    ("Around the Clock", game_aroundclock),
                    ("Fruit Splasher", game_fruit_splasher),
                    ("Cyber Rallye", game_cyber_rallye),
                    ("Circuit Stack", game_circuit_stack),
                    ("Online-Engine", online_manager),
                    ("Web-Streamer", web_streamer),
                    ("Spieleanleitung", game_spieleanleitung),
                    ("Service-Menü", game_service),
                    ("Über das Projekt", game_about)
                ]

                for mod_name, mod_obj in modules_to_check:
                    mod_ver = getattr(mod_obj, 'VERSION', 'Unbekannt') if mod_obj else 'Nicht geladen'
                    color = (0, 216, 255) if mod_obj else (255, 56, 76)
                    text_str = f"• {mod_name}: v{mod_ver}" if mod_obj else f"• {mod_name}: Modul fehlt"
                    mod_surf = info_font.render(text_str, True, color)
                    screen.blit(mod_surf, (box_x + int(box_w * 0.12), cur_y))
                    cur_y += int(box_h * 0.043)

                hint_surf = info_hint_font.render("Zum Schließen: Spielerwechsel-Taste drücken", True, (255, 205, 45))
                screen.blit(hint_surf, (box_x + (box_w - hint_surf.get_width()) // 2, box_y + box_h - int(box_h * 0.08)))

                pygame.display.flip()
                clock.tick(20)
                for ev in pygame.event.get():
                    if ev.type == pygame.KEYDOWN and ev.key in [pygame.K_p, pygame.K_ESCAPE]:
                        showing_info = False
                if ser and ser.in_waiting > 0:
                    try:
                        if ser.readline().decode('utf-8','ignore').strip() == "BTN:PLAYER":
                            showing_info = False
                    except Exception:
                        pass
            trigger_info = False
            raw_data = None
            screensaver.reset_timer()
            menu_dirty = True

        if raw_data:
            if raw_data in ["BTN:RED", "BTN:BLUE", "BTN:GREY", "BTN:PLAYER"]:
                if sound_click: sound_click.play()
                if raw_data == "BTN:RED": 
                    sel_game, sel_option, sel_mode = (sel_game + 1) % len(g_list), 0, 0
                elif raw_data == "BTN:BLUE": 
                    sel_option = (sel_option + 1) % len(c_opts)
                    if current_game_name == "System & Hilfe":
                        sel_mode = 0
                elif raw_data == "BTN:GREY": 
                    if current_game_name == "System & Hilfe":
                        sel_mode = (sel_mode + 1) % len(modes)
                    else:
                        sel_mode = (sel_mode + 1) % len(modes)
                        if players == 8:
                            while "Berry" in modes[sel_mode]: sel_mode = (sel_mode + 1) % len(modes)
                elif raw_data == "BTN:PLAYER": 
                    if current_game_name != "System & Hilfe":
                        players = players + 1 if players < 8 else 1
                        if players == 8 and "Berry" in modes[sel_mode]: sel_mode = 0
                update_menu_hardware_display()
                menu_dirty = True
            elif raw_data == "BTN:START":
                if sound_start: sound_start.play()
                if ser:
                    try:
                        ser.write(b"LAMP:START:0\n")
                        ser.write(b"LAMP:PLAYER:0\n")
                        ser.flush()
                    except Exception:
                        pass
                if current_game_name == "System & Hilfe" and system_entries:
                    sys_name, mod, sys_opts = system_entries[sel_option % len(system_entries)]
                    chosen_opt = sys_opts[sel_mode % len(sys_opts)]
                    chosen_mode = "System"
                    start_game_name = sys_name
                else:
                    mod = game_registry[sel_game]["module"]
                    chosen_opt = c_opts[sel_option]
                    chosen_mode = modes[sel_mode]
                    start_game_name = g_list[sel_game]

                if mod:
                    if chosen_mode.startswith("Online:") and online_manager:
                        is_host_mode = ("Host" in chosen_mode)
                        online_manager.run_online_lobby_and_match(
                            screen, ser, display, players,
                            start_game_name, chosen_opt,
                            is_host_mode, mod, settings
                        )
                    else:
                        mod.run_game(screen, ser, display, players, start_game_name, chosen_opt, chosen_mode)
                    _WIFI_BG_STOP.clear()
                    settings = load_settings()
                    ser.set_ir_enabled(bool(settings.get("ir_enabled", True)))
                    ser.set_piezo_enabled(bool(settings.get("piezo_enabled", True)))
                    ser.set_piezo_threshold(settings.get("piezo_threshold", 80))
                    display.set_light(True)
                    display.clear_all() 
                    update_menu_hardware_display()
                    if ser:
                        try: ser.reset_input_buffer()
                        except Exception: pass
                    pygame.event.clear()
                    gc.collect()
                    screensaver.reset_timer()
                    menu_dirty = True

        if screensaver.check():
            screensaver.update_and_draw(screen)
            pygame.display.flip()
            clock.tick(30)
            continue

        if menu_dirty:
            current_game_name = g_list[sel_game] if g_list else ""
            if current_game_name == "System & Hilfe":
                c_opts = [e[0] for e in system_entries]
                if sel_option >= len(c_opts): sel_option = 0
                modes = system_entries[sel_option][2] if system_entries else ["Einstellungen"]
            else:
                c_opts = game_registry[sel_game]["options"]
                if current_game_name in ["301", "501", "701"]:
                    modes = standard_modes_with_team
                else:
                    modes = standard_modes_no_team
            if sel_option >= len(c_opts): sel_option = 0
            if sel_mode >= len(modes): sel_mode = 0

            if bg_img: screen.blit(bg_img, (0, 0))
            else: screen.fill((0,0,0))
            
            header_y_pos = 0 
            if header_img: 
                screen.blit(header_img, ((TARGET_WIDTH - header_img.get_width()) // 2, header_y_pos))
            else:
                hx = (TARGET_WIDTH - big_font.render("VisionPi2000", True, (255,205,45)).get_width()) // 2
                screen.blit(big_font.render("VisionPi2000", True, (255,205,45)), (hx, header_y_pos + 10))
            
            cw = int(TARGET_WIDTH * 0.28)
            ch = int(TARGET_HEIGHT * 0.48)  
            pad = int(TARGET_WIDTH * 0.03)
            sx = (TARGET_WIDTH - (3 * cw + 2 * pad)) // 2
            
            sy = int(TARGET_HEIGHT * 0.38)  
            
            draw_column(screen, font, title_font, sx, sy, cw, ch, (180, 30, 30), "SPIEL", g_list, sel_game)
            draw_column(screen, font, title_font, sx + cw + pad, sy, cw, ch, (30, 80, 180), "OPTION", c_opts, sel_option)
            draw_column(screen, font, title_font, sx + 2 * (cw + pad), sy, cw, ch, (80, 80, 80), "MODUS", modes, sel_mode)

            if current_game_name == "System & Hilfe":
                footer_title_txt = "System & Hilfe"
                footer_hint_txt = "Blau: Bereich wählen   |   Grau: Unterpunkt wählen   |   START: Öffnen"
            else:
                berry_suffix = " + Berry" if "Bullseye-Berry" in modes[sel_mode] else ""
                footer_title_txt = f"Spieleranzahl: {players}{berry_suffix}"
                footer_hint_txt = "Tasten Rot, Blau, Grau zur Auswahl   |   Spielerwechsel für Spieleranzahl   |   START zum Beginnen"

            footer_title_surf = big_font.render(footer_title_txt, True, (255, 255, 255))
            footer_hint_surf = font.render(footer_hint_txt, True, (150, 150, 150))
            footer_title_y = sy + ch + int(TARGET_HEIGHT * 0.018)
            footer_hint_y = footer_title_y + footer_title_surf.get_height() + int(TARGET_HEIGHT * 0.014)
            screen.blit(footer_title_surf, (sx, footer_title_y))
            screen.blit(footer_hint_surf, (sx, footer_hint_y))

            if web_streamer:
                web_streamer._force_next_frame = True
            pygame.display.flip()
            menu_dirty = False
        elif web_streamer:
            cur_clients = getattr(web_streamer, "active_clients", 0)
            if cur_clients > 0 and (cur_clients > prev_stream_clients or getattr(web_streamer, "latest_jpeg", None) is None):
                web_streamer._force_next_frame = True
                web_streamer.update_stream_frame(screen)
            prev_stream_clients = cur_clients
        clock.tick(30)

    display.set_light(False) 
    pygame.quit(); sys.exit()

if __name__ == "__main__": main()
