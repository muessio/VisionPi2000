# Datei: game_service.py
# Version: 1.6.4
# Service-, WLAN- & Update-Menü im VisionPi2000 Cyber-Circuit-Design (4:3 & 16:9 Support)

import pygame
import json
import os
import sys
import glob
import subprocess
import time
import re
import threading
import http.server
import socketserver
import html as html_lib
import hashlib
from urllib.parse import parse_qs

try:
    import qrcode
except ImportError:
    qrcode = None

VERSION = "1.6.4"
GAMES = ["Service-Menü"]
OPTIONS = ["Einstellungen & Update", "WLAN & Einrichtung", "Display & Lampen", "Matrix", "Sensoren", "Chip-Test"]

DEFAULT_SETTINGS = {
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

_frame_cache = {}


def _build_qr_surface(url, target_size):
    if qrcode is None or not url:
        return None
    try:
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=1,
            border=2
        )
        qr.add_data(url)
        qr.make(fit=True)
        matrix = qr.get_matrix()
        n = len(matrix)
        if n <= 0:
            return None
        cell = max(3, target_size // n)
        real_size = cell * n
        surf = pygame.Surface((real_size, real_size))
        surf.fill((255, 255, 255))
        for r_idx, row in enumerate(matrix):
            y = r_idx * cell
            for c_idx, val in enumerate(row):
                if val:
                    pygame.draw.rect(surf, (8, 16, 24), (c_idx * cell, y, cell, cell))
        return surf
    except Exception:
        return None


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


def draw_cyber_frame(surface, x, y, w, h, cut=24):
    """Zeichnet den gecachten VisionPi2000 Cyber-Tech-Rahmen wie im Online-Manager."""
    key = (w, h, cut)
    if key not in _frame_cache:
        if len(_frame_cache) > 8:
            _frame_cache.clear()
        NEON_GREEN = (0, 255, 157)
        NEON_CYAN = (0, 216, 255)
        NEON_RED = (255, 56, 76)
        GOLD_TRACE = (180, 140, 40)
        PANEL_BG = (8, 20, 32, 225)

        panel_surf = pygame.Surface((w, h), pygame.SRCALPHA)
        pts_local = [
            (cut, 0), (w - cut, 0), (w, cut), (w, h - cut),
            (w - cut, h), (cut, h), (0, h - cut), (0, cut)
        ]
        pygame.draw.polygon(panel_surf, PANEL_BG, pts_local)

        traces = [
            [(cut + 20, 14), (cut + 90, 14), (cut + 110, 34)],
            [(w - cut - 20, 14), (w - cut - 90, 14), (w - cut - 110, 34)],
            [(cut + 20, h - 14), (cut + 90, h - 14), (cut + 110, h - 34)],
            [(w - cut - 20, h - 14), (w - cut - 90, h - 14), (w - cut - 110, h - 34)]
        ]
        for tr in traces:
            pygame.draw.lines(panel_surf, (20, 65, 60, 160), False, tr, 2)
            pygame.draw.circle(panel_surf, (0, 255, 157, 160), tr[-1], 4, 1)

        pygame.draw.polygon(panel_surf, (0, 110, 75), pts_local, 6)
        pygame.draw.polygon(panel_surf, NEON_GREEN, pts_local, 2)

        c_len = int(h * 0.22)
        pygame.draw.line(panel_surf, NEON_RED, (0, cut), (cut, 0), 4)
        pygame.draw.line(panel_surf, NEON_RED, (0, h - cut), (cut, h), 4)
        pygame.draw.line(panel_surf, NEON_CYAN, (0, cut + 12), (0, cut + c_len), 4)
        pygame.draw.line(panel_surf, NEON_CYAN, (0, h - cut - 12), (0, h - cut - c_len), 4)

        pygame.draw.line(panel_surf, NEON_RED, (w - cut, 0), (w, cut), 4)
        pygame.draw.line(panel_surf, NEON_RED, (w - cut, h), (w, h - cut), 4)
        pygame.draw.line(panel_surf, NEON_CYAN, (w - 1, cut + 12), (w - 1, cut + c_len), 4)
        pygame.draw.line(panel_surf, NEON_CYAN, (w - 1, h - cut - 12), (w - 1, h - cut - c_len), 4)

        for cx, cy in [(cut + 10, 8), (w - cut - 10, 8), (cut + 10, h - 8), (w - cut - 10, h - 8)]:
            pygame.draw.circle(panel_surf, GOLD_TRACE, (cx, cy), 4)

        _frame_cache[key] = panel_surf

    surface.blit(_frame_cache[key], (x, y))


def run_sudo(cmd):
    subprocess.run(f'sudo sh -c "{cmd}" >/dev/null 2>&1', shell=True)


def get_boot_dir():
    if os.path.exists("/boot/firmware"): return "/boot/firmware"
    if os.path.exists("/boot"): return "/boot"
    return "."


def get_boot_settings_path():
    return os.path.join(get_boot_dir(), "settings.json")


def load_settings():
    boot_path = get_boot_settings_path()
    if os.path.exists(boot_path):
        try:
            with open(boot_path, "r") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    for k, v in DEFAULT_SETTINGS.items():
                        if k not in data: data[k] = v
                    return data
        except Exception:
            pass
    save_settings(DEFAULT_SETTINGS.copy())
    return DEFAULT_SETTINGS.copy()


def save_settings(settings):
    boot_dir = get_boot_dir()
    boot_path = get_boot_settings_path()
    tmp_path = "/tmp/visionpi_settings.json"

    try:
        with open(tmp_path, "w") as f:
            json.dump(settings, f, indent=4)
    except Exception as e:
        print("TMP Write Error:", e)
        return

    if boot_dir != ".":
        try:
            run_sudo(f'mount -o remount,rw {boot_dir}')
            run_sudo(f'cp -f {tmp_path} {boot_path}')
            run_sudo('sync')
            run_sudo(f'mount -o remount,ro {boot_dir}')
        except Exception:
            pass
    else:
        try:
            run_sudo(f'cp -f {tmp_path} {boot_path}')
        except Exception:
            pass


def get_available_mappers():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    files = [os.path.basename(f) for f in glob.glob(os.path.join(base_dir, "display_mapper*.py"))]
    return sorted(files) if files else ["display_mapper_Vision_Dart.py"]


def _find_bin(name):
    """Findet System-Binaries auch dann, wenn /usr/sbin oder /sbin nicht im Benutzer-PATH liegen."""
    for folder in ("/usr/sbin", "/sbin", "/usr/bin", "/bin"):
        candidate = os.path.join(folder, name)
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return name


def _freq_to_band_channel(freq_mhz):
    """Wandelt eine Frequenz in MHz in Frequenzband und Kanalnummer um."""
    if 2412 <= freq_mhz <= 2472:
        return "2,4 GHz", (freq_mhz - 2407) // 5
    if freq_mhz == 2484:
        return "2,4 GHz", 14
    if 2400 <= freq_mhz <= 2500:
        return "2,4 GHz", None
    if 5180 <= freq_mhz <= 5885:
        return "5 GHz", (freq_mhz - 5000) // 5
    if 5000 <= freq_mhz <= 5900:
        return "5 GHz", None
    if 5955 <= freq_mhz <= 7115:
        return "6 GHz", (freq_mhz - 5950) // 5
    if 5925 <= freq_mhz <= 7125:
        return "6 GHz", None
    return f"{freq_mhz} MHz", None


def _chan_to_band_str(chan_str):
    """Leitet Band und Kanal aus einer Kanalnummer ab, falls keine Frequenz in MHz vorliegt."""
    m = re.search(r'([0-9]+)', str(chan_str or ""))
    if not m:
        return ""
    ch = int(m.group(1))
    if 1 <= ch <= 14:
        return f"2,4 GHz (K{ch})"
    if ch >= 32:
        return f"5 GHz (K{ch})"
    return f"Kanal {ch}"


def _get_iface_ip(iface, allow_fallback=False):
    """Liest die IPv4-Adresse eines bestimmten Netzwerk-Interfaces (ohne Fremd-Interface-Fallback)."""
    try:
        res = subprocess.run(
            [_find_bin("ip"), "-4", "-o", "addr", "show", iface],
            capture_output=True, text=True, timeout=2
        )
        m = re.search(r'inet\s+([0-9]+\.[0-9]+\.[0-9]+\.[0-9]+)', res.stdout or "")
        if m:
            return m.group(1)
    except Exception:
        pass
    if allow_fallback:
        try:
            ip_res = subprocess.run(["hostname", "-I"], capture_output=True, text=True, timeout=2)
            if ip_res.stdout:
                return ip_res.stdout.split()[0]
        except Exception:
            pass
    return "Keine IP"


def _get_active_lan_info():
    """Erkennt ein aktives LAN-Interface (eth* / en*) inkl. IPv4 und Link-Speed (analog web_streamer.py)."""
    net_dir = "/sys/class/net"
    if not os.path.isdir(net_dir):
        return False, "", "Keine IP", ""
    try:
        for iface in sorted(os.listdir(net_dir)):
            if not (iface.startswith("eth") or iface.startswith("en")):
                continue
            state_path = os.path.join(net_dir, iface, "operstate")
            carrier_path = os.path.join(net_dir, iface, "carrier")
            is_up = False
            try:
                with open(state_path, "r", encoding="utf-8", errors="ignore") as f:
                    oper = f.read().strip().lower()
                if oper == "up":
                    is_up = True
                elif oper == "unknown" and os.path.isfile(carrier_path):
                    with open(carrier_path, "r", encoding="utf-8", errors="ignore") as f:
                        if f.read().strip() == "1":
                            is_up = True
            except Exception:
                continue
            if not is_up:
                continue

            lan_ip = _get_iface_ip(iface, allow_fallback=False)
            speed_str = ""
            speed_path = os.path.join(net_dir, iface, "speed")
            if os.path.isfile(speed_path):
                try:
                    with open(speed_path, "r", encoding="utf-8", errors="ignore") as f:
                        spd = int(f.read().strip())
                    if spd > 0:
                        speed_str = f"Link: {spd} MBit/s"
                except Exception:
                    pass
            return True, iface, lan_ip, speed_str
    except Exception:
        pass
    return False, "", "Keine IP", ""


def _read_iface_bytes(iface):
    """Liest RX/TX-Bytezähler direkt aus /sys/class/net (0 ms, ohne Subprozess)."""
    try:
        with open(f"/sys/class/net/{iface}/statistics/rx_bytes", "r") as f:
            rx = int(f.read().strip())
        with open(f"/sys/class/net/{iface}/statistics/tx_bytes", "r") as f:
            tx = int(f.read().strip())
        return rx, tx
    except Exception:
        return None, None


def _format_rate(mbps):
    """Formatiert eine Datenrate in MBit/s oder kBit/s im deutschen Zahlenformat."""
    if mbps < 0.01:
        return "0,0 MBit/s"
    if mbps < 0.1:
        return f"{int(round(mbps * 1000))} kBit/s"
    if mbps < 100:
        return f"{mbps:.1f}".replace(".", ",") + " MBit/s"
    return f"{int(round(mbps))} MBit/s"


def _parse_iw_link(out_txt):
    """Extrahiert SSID, Frequenzband/Kanal, Link-Rate und Signalstärke aus 'iw dev wlan0 link'."""
    ssid = ""
    band_str = ""
    link_str = ""
    signal_str = ""

    m_ssid = re.search(r'^\s*SSID:\s*(.+)$', out_txt, re.MULTILINE)
    if m_ssid:
        ssid = m_ssid.group(1).strip()

    m_freq = re.search(r'freq:\s*([0-9]+(?:\.[0-9]+)?)', out_txt)
    if m_freq:
        freq_mhz = int(round(float(m_freq.group(1))))
        band, ch = _freq_to_band_channel(freq_mhz)
        band_str = f"{band} (K{ch})" if ch is not None else band

    m_tx = re.search(r'tx bitrate:\s*([0-9]+(?:\.[0-9]+)?)\s*([kMG]?Bit/s)', out_txt, re.IGNORECASE)
    m_rx = re.search(r'rx bitrate:\s*([0-9]+(?:\.[0-9]+)?)\s*([kMG]?Bit/s)', out_txt, re.IGNORECASE)
    m_rate = m_tx or m_rx
    if m_rate:
        val = float(m_rate.group(1))
        unit = m_rate.group(2)
        if unit.lower().startswith("m"):
            val_fmt = f"{int(round(val))}" if val >= 10 else f"{val:.1f}".replace(".", ",")
            link_str = f"Link: {val_fmt} MBit/s"
        else:
            link_str = f"Link: {m_rate.group(1).replace('.', ',')} {unit}"

    m_sig = re.search(r'signal:\s*(-?[0-9]+)\s*dBm', out_txt)
    if m_sig:
        signal_str = f"Signal: {m_sig.group(1)} dBm"

    return ssid, band_str, link_str, signal_str


def _parse_nmcli_wifi_line(line):
    """Parst eine aktive Zeile aus 'nmcli -t -f active,freq,chan,rate,signal,security,ssid dev wifi list --rescan no'."""
    parts = line.split(":", 6)
    if len(parts) < 7 or parts[0] != "yes":
        return None

    freq_raw, chan_raw, rate_raw, sig_raw, sec_raw, ssid_raw = parts[1:7]
    ssid = ssid_raw.replace("\\:", ":").strip()
    sec_str = sec_raw.strip()

    band_str = ""
    m_freq = re.search(r'([0-9]+)', freq_raw)
    if m_freq:
        freq_mhz = int(m_freq.group(1))
        band, ch = _freq_to_band_channel(freq_mhz)
        if ch is None and chan_raw.strip().isdigit():
            ch = int(chan_raw.strip())
        band_str = f"{band} (K{ch})" if ch is not None else band
    elif chan_raw.strip():
        band_str = _chan_to_band_str(chan_raw)

    link_str = ""
    m_rate = re.search(r'([0-9]+(?:\.[0-9]+)?)\s*([kMG]?bit/s)', rate_raw, re.IGNORECASE)
    if m_rate:
        val = float(m_rate.group(1))
        unit = m_rate.group(2)
        if unit.lower().startswith("m"):
            val_fmt = f"{int(round(val))}" if val >= 10 else f"{val:.1f}".replace(".", ",")
            link_str = f"Link: {val_fmt} MBit/s"
        else:
            link_str = f"Link: {m_rate.group(1).replace('.', ',')} {unit}"

    signal_str = ""
    if sig_raw.strip().isdigit():
        signal_str = f"Signal: {sig_raw.strip()} %"

    return ssid, band_str, link_str, signal_str, sec_str


def _get_nmcli_wifi_info():
    """Liest SSID, Frequenzband/Kanal, Link-Rate, Signal & Security per nmcli (ohne Scan)."""
    try:
        res = subprocess.run(
            ["nmcli", "-t", "-f", "active,freq,chan,rate,signal,security,ssid", "dev", "wifi", "list", "--rescan", "no"],
            capture_output=True, text=True, timeout=3
        )
        for line in (res.stdout or "").splitlines():
            parsed = _parse_nmcli_wifi_line(line)
            if parsed:
                return parsed
    except Exception:
        pass
    return None


def _classify_wifi_protocol(key_mgmt="", scan_security="", wpa_cli_km=""):
    """Bestimmt das aktive WLAN-Verschlüsselungsprotokoll als (Anzeigename, Level).
    Berücksichtigt, dass NetworkManager 1.52 bei key-mgmt='wpa-psk' auf WPA3-APs automatisch SAE aushandelt.
    """
    wkm = str(wpa_cli_km or "").strip().upper()
    if wkm:
        if "SAE" in wkm:
            return "WPA3 (SAE)", "wpa3"
        if "OWE" in wkm:
            return "WPA3 (OWE)", "wpa3"
        if "WPA2" in wkm:
            return ("WPA2 (PSK)" if "PSK" in wkm else "WPA2"), "wpa2"
        if "WPA" in wkm:
            return ("WPA (PSK)" if "PSK" in wkm else "WPA"), "wpa"
        if wkm == "NONE":
            return "Offen", "open"

    km = str(key_mgmt or "").strip().lower()
    sec_u = str(scan_security or "").strip().upper()
    has_wpa3 = ("WPA3" in sec_u) or ("SAE" in sec_u)
    has_wpa2 = ("WPA2" in sec_u)
    has_wpa1 = ("WPA1" in sec_u)

    if km == "sae":
        return "WPA3 (SAE)", "wpa3"
    if km == "owe":
        return "WPA3 (OWE)", "wpa3"
    if km == "wpa-psk":
        # Wichtig: Ein reiner WPA3-AP unterstützt kein WPA2 – NM/wpa_supplicant hat hier zwingend SAE ausgehandelt!
        if has_wpa3 and not has_wpa2 and not has_wpa1:
            return "WPA3 (SAE)", "wpa3"
        if has_wpa3 and has_wpa2:
            return "WPA2 / WPA3", "wpa3"
        if has_wpa1 and not has_wpa2:
            return "WPA (PSK)", "wpa"
        return "WPA2 (PSK)", "wpa2"
    if km in ("wpa-eap", "wpa-eap-suite-b-192"):
        return "WPA-Enterprise", "wpa2"
    if km == "none":
        return "WEP / Offen", "open"

    if sec_u in ("", "--"):
        return "Offen", "open"
    if has_wpa3 and not has_wpa2 and not has_wpa1:
        return "WPA3 (SAE)", "wpa3"
    if has_wpa3 and has_wpa2:
        return "WPA2 / WPA3", "wpa3"
    if has_wpa2:
        return "WPA2", "wpa2"
    if has_wpa1:
        return "WPA", "wpa"
    return sec_u[:18], "wpa2"


def _get_scan_security_for_ssid(ssid):
    """Liest die vom AP gemeldete Verschlüsselung (WPA/WPA2/WPA3) für eine SSID aus dem nmcli-Cache."""
    if not ssid:
        return ""
    tokens = []
    try:
        res = subprocess.run(
            ["nmcli", "-t", "-f", "SSID,SECURITY", "dev", "wifi", "list", "--rescan", "no"],
            capture_output=True, text=True, timeout=3
        )
        for line in (res.stdout or "").splitlines():
            parts = line.rsplit(":", 1)
            if len(parts) == 2 and parts[0].replace("\\:", ":").strip() == ssid:
                sec = parts[1].strip()
                if sec and sec != "--":
                    tokens.append(sec)
    except Exception:
        pass
    return " ".join(tokens)


def _get_active_wifi_protocol(scan_security="", ssid=""):
    """Ermittelt das aktive WLAN-Protokoll (WPA / WPA2 / WPA3 / Offen) rein über nmcli (ohne wpa_cli-Zugriff)."""
    if not scan_security and ssid:
        scan_security = _get_scan_security_for_ssid(ssid)

    nm_km = ""
    try:
        dev_res = subprocess.run(
            ["nmcli", "-t", "-f", "GENERAL.CONNECTION", "dev", "show", "wlan0"],
            capture_output=True, text=True, timeout=2
        )
        con_name = ""
        for line in (dev_res.stdout or "").splitlines():
            if line.startswith("GENERAL.CONNECTION:"):
                val = line.split(":", 1)[1].strip()
                if val and val != "--":
                    con_name = val
                break
        if con_name:
            km_res = subprocess.run(
                ["nmcli", "-g", "802-11-wireless-security.key-mgmt", "connection", "show", con_name],
                capture_output=True, text=True, timeout=2
            )
            nm_km = (km_res.stdout or "").strip()
    except Exception:
        pass

    return _classify_wifi_protocol(key_mgmt=nm_km, scan_security=scan_security, wpa_cli_km="")

def get_network_details(prev_stats=None):
    """Liefert kompakte Live-Netzwerkdaten (WLAN Protokoll, Band/Kanal/Link/Signal, LAN-Status & Live-Traffic)."""
    now = time.time()
    info = {
        "connected": False,
        "iface": "",
        "ssid": "",
        "ip": "Keine IP",
        "lan_connected": False,
        "lan_iface": "",
        "lan_ip": "Keine IP",
        "protocol": "",
        "protocol_level": "none",
        "headline": "Nicht verbunden",
        "details": "Kein aktives WLAN- oder LAN-Netzwerk erkannt",
        "traffic": "Live-Traffic: --",
        "stats": None
    }

    wifi_connected = False
    ssid = ""
    band_str = ""
    link_str = ""
    signal_str = ""
    scan_sec = ""

    # 1. WLAN per '/usr/sbin/iw dev wlan0 link' prüfen (ohne Scan, < 10 ms)
    try:
        iw_res = subprocess.run(
            [_find_bin("iw"), "dev", "wlan0", "link"],
            capture_output=True, text=True, timeout=2
        )
        out_txt = iw_res.stdout or ""
        if "Connected to " in out_txt:
            ssid, band_str, link_str, signal_str = _parse_iw_link(out_txt)
            wifi_connected = True
    except Exception:
        pass

    # 2. nmcli-Abfrage für Security-Feld sowie Fallback/Ergänzung von SSID, Band, Link & Signal
    nm_info = _get_nmcli_wifi_info()
    if nm_info:
        nm_ssid, nm_band, nm_link, nm_sig, nm_sec = nm_info
        wifi_connected = True
        scan_sec = nm_sec
        if not ssid:
            ssid = nm_ssid
        if not band_str:
            band_str = nm_band
        if not link_str:
            link_str = nm_link
        if not signal_str:
            signal_str = nm_sig

    wifi_ip = "Keine IP"
    proto_label = ""
    proto_level = "none"
    wifi_details = ""
    if wifi_connected:
        wifi_ip = _get_iface_ip("wlan0", allow_fallback=False)
        proto_label, proto_level = _get_active_wifi_protocol(scan_security=scan_sec, ssid=ssid)
        ssid = ssid or "WLAN"
        parts = [p for p in (band_str, link_str, signal_str) if p]
        wifi_details = "  •  ".join(parts) if parts else "WLAN aktiv"

    # 3. LAN-Status (eth* / en*) immer prüfen – auch bei parallelem WLAN (Dual-Homed)
    lan_active, lan_iface, lan_ip, lan_speed_str = _get_active_lan_info()
    info["lan_connected"] = lan_active
    info["lan_iface"] = lan_iface
    info["lan_ip"] = lan_ip

    if lan_active and wifi_connected:
        # LAN hat im Linux-Routing (Metrik) Vorrang -> LAN-IP nach vorn & Live-Traffic auf LAN messen
        info["connected"] = True
        info["iface"] = lan_iface
        info["ssid"] = ssid
        info["ip"] = lan_ip if lan_ip != "Keine IP" else wifi_ip
        info["protocol"] = "LAN (Aktiv)"
        info["protocol_level"] = "lan"
        if lan_ip != "Keine IP":
            info["headline"] = f"Verbunden (LAN): {lan_ip}  •  WLAN ({ssid}): Standby"
        else:
            info["headline"] = f"Verbunden (LAN): {lan_ip}  •  WLAN ({ssid}): {wifi_ip}"
        det_parts = []
        if lan_speed_str:
            det_parts.append(f"LAN {lan_speed_str}")
        else:
            det_parts.append(f"LAN ({lan_iface})")
        if proto_label:
            det_parts.append(f"WLAN: {proto_label}")
        if wifi_details:
            det_parts.append(wifi_details)
        info["details"] = "  •  ".join(det_parts)
    elif lan_active:
        info["connected"] = True
        info["iface"] = lan_iface
        info["ip"] = lan_ip
        info["protocol"] = "LAN (Kabel)"
        info["protocol_level"] = "lan"
        info["headline"] = f"Verbunden (LAN / {lan_iface})  •  IP: {lan_ip}"
        info["details"] = f"Kabelverbindung ({lan_iface})  •  {lan_speed_str}" if lan_speed_str else f"Kabelverbindung ({lan_iface})"
    elif wifi_connected:
        info["connected"] = True
        info["iface"] = "wlan0"
        info["ssid"] = ssid
        info["ip"] = wifi_ip
        info["protocol"] = proto_label
        info["protocol_level"] = proto_level
        info["headline"] = f"Verbunden ({ssid})  •  IP: {wifi_ip}"
        info["details"] = wifi_details

    # 4. Live-Traffic aus /sys/class/net/<iface>/statistics berechnen (bei LAN+WLAN über das aktive LAN-Interface)
    if info["connected"] and info["iface"]:
        rx, tx = _read_iface_bytes(info["iface"])
        if rx is not None and tx is not None:
            info["stats"] = (info["iface"], rx, tx, now)
            if prev_stats and prev_stats[0] == info["iface"]:
                dt = now - prev_stats[3]
                if dt >= 0.2:
                    rx_mbps = max(0.0, (rx - prev_stats[1]) * 8.0 / (dt * 1_000_000.0))
                    tx_mbps = max(0.0, (tx - prev_stats[2]) * 8.0 / (dt * 1_000_000.0))
                    info["traffic"] = f"Live-Traffic: ↓ {_format_rate(rx_mbps)}  ↑ {_format_rate(tx_mbps)}"
                else:
                    info["traffic"] = "Live-Traffic: ↓ 0,0 MBit/s  ↑ 0,0 MBit/s"
            else:
                info["traffic"] = "Live-Traffic: ↓ 0,0 MBit/s  ↑ 0,0 MBit/s"

    return info


def get_wifi_status():
    return get_network_details()["headline"]


def do_speedtest(screen, bg_img, header_img, role_font, font, sub_font, sw, sh):
    """Führt einen kurzen, SD-Karten-freien Netto-Download-Speedtest (nach /dev/null) aus."""
    GOLD = (255, 205, 45)
    NEON_CYAN = (0, 216, 255)

    box_x, box_y, box_w, box_h = render_cyber_shell(
        screen, bg_img, header_img, role_font, "SERVICE-MODUS  •  NETZWERK-SPEEDTEST AKTIV"
    )
    msg1 = font.render("Messe reale Download-Geschwindigkeit & Ping...", True, GOLD)
    msg2 = sub_font.render("Bitte kurz warten (ca. 3–6 Sekunden, kein Schreibzugriff auf SD-Karte)", True, NEON_CYAN)
    screen.blit(msg1, ((sw - msg1.get_width()) // 2, box_y + int(box_h * 0.38)))
    screen.blit(msg2, ((sw - msg2.get_width()) // 2, box_y + int(box_h * 0.50)))
    pygame.display.flip()
    pygame.event.pump()

    test_urls = [
        "https://speed.cloudflare.com/__down?bytes=15000000",
        "https://fsn1-speed.hetzner.com/100MB.bin"
    ]

    for url in test_urls:
        try:
            res = subprocess.run(
                [
                    "curl", "-sS", "-L", "-o", "/dev/null",
                    "--connect-timeout", "4",
                    "--max-time", "6",
                    "-w", "%{http_code} %{speed_download} %{time_connect}",
                    url
                ],
                capture_output=True, text=True, timeout=9
            )
            parts = (res.stdout or "").strip().split()
            if len(parts) >= 3:
                http_code = parts[0]
                speed_bps = float(parts[1].replace(",", "."))
                ping_s = float(parts[2].replace(",", "."))
                if http_code in ("200", "206") and speed_bps > 0:
                    mbps = (speed_bps * 8.0) / 1_000_000.0
                    ping_ms = int(round(ping_s * 1000.0))
                    return f"Speedtest: {_format_rate(mbps)}  •  Ping: {ping_ms} ms"
        except Exception:
            continue

    return "Speedtest fehlgeschlagen (keine Internetverbindung)"


def render_cyber_shell(screen, bg_img, header_img, role_font, title_text):
    """Zeichnet Hintergrund, oberes Logo und den Cyber-Rahmen und gibt (box_x, box_y, box_w, box_h) zurück."""
    sw, sh = screen.get_width(), screen.get_height()
    GOLD = (255, 205, 45)
    NEON_GREEN = (0, 255, 157)

    if bg_img:
        screen.blit(bg_img, (0, 0))
    else:
        screen.fill((6, 17, 28))

    if header_img:
        screen.blit(header_img, ((sw - header_img.get_width()) // 2, 8))
        box_y = int(sh * 0.17)
        box_h = int(sh * 0.78)
    else:
        fallback_surf = role_font.render("VisionPi2000", True, GOLD)
        screen.blit(fallback_surf, ((sw - fallback_surf.get_width()) // 2, 10))
        box_y = int(sh * 0.08)
        box_h = int(sh * 0.86)

    box_w = int(sw * 0.90)
    box_x = (sw - box_w) // 2

    draw_cyber_frame(screen, box_x, box_y, box_w, box_h, cut=22)

    head_surf = role_font.render(title_text, True, GOLD)
    screen.blit(head_surf, ((sw - head_surf.get_width()) // 2, box_y + int(box_h * 0.03)))

    line_y = box_y + int(box_h * 0.115)
    pygame.draw.line(screen, NEON_GREEN, (box_x + 35, line_y), (box_x + box_w - 35, line_y), 2)
    pygame.draw.circle(screen, GOLD, (sw // 2, line_y), 5)

    return box_x, box_y, box_w, box_h


def _run_sudo_logged(cmd, log_lines, timeout=15):
    """Führt einen Root-Befehl aus und protokolliert Exit-Code sowie Ausgabe kompakt."""
    ts = time.strftime("%H:%M:%S")
    try:
        res = subprocess.run(
            ["sudo", "sh", "-c", cmd],
            capture_output=True, text=True, timeout=timeout
        )
        out = (res.stdout or "").strip().replace("\n", " | ")
        err = (res.stderr or "").strip().replace("\n", " | ")
        log_lines.append(f"[{ts}] CMD: {cmd} -> rc={res.returncode} | out='{out[:240]}' | err='{err[:240]}'")
        return res
    except Exception as e:
        log_lines.append(f"[{ts}] CMD: {cmd} -> EXC: {e}")
        return None


def _write_wps_log(log_lines, filename="wps_log.txt"):
    """Schreibt das WPS-Diagnoseprotokoll sicher auf die FAT32-Boot-Partition."""
    boot_dir = get_boot_dir()
    log_path = os.path.join(boot_dir, filename)
    tmp_log = f"/tmp/{filename}"
    try:
        with open(tmp_log, "w", encoding="utf-8") as f:
            f.write("\n".join(log_lines) + "\n")
    except Exception:
        return

    if boot_dir != ".":
        try:
            run_sudo(f'mount -o remount,rw {boot_dir}')
            run_sudo(f'cp -f {tmp_log} {log_path}')
            run_sudo('sync')
            run_sudo(f'mount -o remount,ro {boot_dir}')
        except Exception:
            pass
    else:
        try:
            run_sudo(f'cp -f {tmp_log} {log_path}')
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


def _append_piezo_ref_log(threshold, baseline, peak, max_peak):
    """Hängt einen Referenz-Messpunkt sicher an /boot/firmware/piezo_ref_log.csv an."""
    boot_dir = get_boot_dir()
    log_path = os.path.join(boot_dir, "piezo_ref_log.csv")
    tmp_log = "/tmp/piezo_ref_log.csv"

    ard_info = getattr(pygame, "_vp2000_arduino_info", None) or {}
    vcc_info = getattr(pygame, "_vp2000_vcc_info", None) or {}

    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    port = str(ard_info.get("port") or "")
    fw = str(ard_info.get("version") or "unbekannt")
    vcc_cur = vcc_info.get("current_v")
    vcc_str = f"{float(vcc_cur):.3f}" if vcc_cur is not None else ""

    header = "timestamp;arduino_port;arduino_fw;vcc_v;piezo_threshold;baseline;last_peak;max_peak\n"
    row = (
        f"{ts};{port};{fw};{vcc_str};{threshold};"
        f"{baseline if baseline is not None else ''};"
        f"{peak if peak is not None else ''};"
        f"{max_peak if max_peak is not None else ''}\n"
    )

    try:
        existing = ""
        if os.path.exists(log_path):
            with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
                existing = f.read()
        with open(tmp_log, "w", encoding="utf-8") as f:
            if not existing.strip():
                f.write(header)
            else:
                f.write(existing if existing.endswith("\n") else existing + "\n")
            f.write(row)
    except Exception:
        return False

    if boot_dir != ".":
        try:
            run_sudo(f'mount -o remount,rw {boot_dir}')
            run_sudo(f'cp -f {tmp_log} {log_path}')
            run_sudo('sync')
            run_sudo(f'mount -o remount,ro {boot_dir}')
            return True
        except Exception:
            return False
    else:
        try:
            run_sudo(f'cp -f {tmp_log} {log_path}')
            return True
        except Exception:
            return False





def do_piezo_autocalib(
    screen, bg_img, header_img, role_font, font, sub_font, small_font, big_font,
    sw, sh, ser, clock, has_proxy_piezo, piezo_min=10, piezo_max=750
):
    """Geführter 2-Schritte-Assistent zur automatischen Piezo-Schwellwert-Kalibrierung.
    Gibt den übernommenen Schwellwert (int, strikt begrenzt auf piezo_min..750) zurück oder None bei Abbruch.
    """
    GOLD = (255, 205, 45)
    WHITE = (255, 255, 255)
    NEON_GREEN = (0, 255, 157)
    NEON_CYAN = (0, 216, 255)
    NEON_RED = (255, 56, 76)

    # Harte Obergrenze: Auto-Kalibrierung darf niemals einen Wert über 750 einstellen
    piezo_min = max(10, int(piezo_min))
    piezo_max = min(750, int(piezo_max))
    if piezo_max < piezo_min:
        piezo_max = 750

    def _fit(surf, max_w):
        if surf.get_width() > max_w and max_w > 20:
            new_h = max(10, int(surf.get_height() * (max_w / float(surf.get_width()))))
            return pygame.transform.smoothscale(surf, (int(max_w), new_h))
        return surf

    def _draw_centered(surf, y):
        screen.blit(surf, ((sw - surf.get_width()) // 2, y))

    NOISE_DURATION_S = 3.0
    TARGET_TAPS = 7
    CAPTURE_WINDOW_S = 0.35
    COOLDOWN_S = 0.65
    PDBG_STALE_TIMEOUT_S = 0.8

    init_pz = (getattr(pygame, "_vp2000_piezo_info", None) or {}) if has_proxy_piezo else {}
    last_proxy_update = float(init_pz.get("last_update") or 0.0)
    last_sample_time = 0.0

    phase = "noise"  # "noise" -> "taps" -> "result"
    phase_start = time.time()
    noise_max = 0
    latest_baseline = None
    latest_peak = 0

    taps = []
    capturing = False
    capture_start = 0.0
    capture_peak = 0
    cooldown_until = 0.0
    recommended = None
    tap_basis = 0
    discarded_idx = None
    used_indices = set()
    low_snr_warning = False

    def _reset_calib():
        nonlocal phase, phase_start, noise_max, latest_peak, last_proxy_update, last_sample_time
        nonlocal taps, capturing, capture_start, capture_peak, cooldown_until
        nonlocal recommended, tap_basis, discarded_idx, used_indices, low_snr_warning
        phase = "noise"
        phase_start = time.time()
        noise_max = 0
        latest_peak = 0
        last_sample_time = 0.0
        if has_proxy_piezo:
            cur_pz = getattr(pygame, "_vp2000_piezo_info", None) or {}
            last_proxy_update = float(cur_pz.get("last_update") or 0.0)
        taps = []
        capturing = False
        capture_start = 0.0
        capture_peak = 0
        cooldown_until = 0.0
        recommended = None
        tap_basis = 0
        discarded_idx = None
        used_indices = set()
        low_snr_warning = False

    if ser:
        try:
            ser.reset_input_buffer()
        except Exception:
            pass
    pygame.event.clear()

    while True:
        now = time.time()
        raw_data = None
        sample_fresh = False
        if ser and getattr(ser, "in_waiting", 0) > 0:
            try:
                raw_data = ser.readline().decode("utf-8", "ignore").strip()
            except Exception:
                pass

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return None
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_p):
                    raw_data = "BTN:PLAYER"
                elif ev.key == pygame.K_s:
                    raw_data = "BTN:START"
                elif ev.key == pygame.K_b:
                    raw_data = "BTN:BLUE"

        if raw_data:
            if raw_data.startswith("PDBG:"):
                parts = raw_data.split(":")
                if len(parts) >= 3:
                    try:
                        latest_baseline = int(parts[1])
                        latest_peak = int(parts[2])
                        sample_fresh = True
                        last_sample_time = now
                    except ValueError:
                        pass
            elif raw_data in ("BTN:PLAYER", "BTN:COMBO"):
                return None
            elif raw_data == "BTN:BLUE":
                _reset_calib()
            elif raw_data == "BTN:START" and phase == "result" and recommended is not None:
                return max(piezo_min, min(piezo_max, int(recommended)))

        # Bei Proxy-Modus kommen die Live-PDBG-Daten über pygame._vp2000_piezo_info (nur frische Pakete werten)
        if has_proxy_piezo:
            pz_info = getattr(pygame, "_vp2000_piezo_info", None) or {}
            if "last_update" in pz_info and pz_info.get("last_update") is not None:
                try:
                    upd_ts = float(pz_info["last_update"])
                except (TypeError, ValueError):
                    upd_ts = 0.0
                if upd_ts > last_proxy_update:
                    last_proxy_update = upd_ts
                    if pz_info.get("baseline") is not None:
                        latest_baseline = int(pz_info["baseline"])
                    if pz_info.get("last_peak") is not None:
                        latest_peak = int(pz_info["last_peak"])
                        sample_fresh = True
                        last_sample_time = now
            else:
                if pz_info.get("baseline") is not None:
                    latest_baseline = int(pz_info["baseline"])
                if pz_info.get("last_peak") is not None:
                    latest_peak = int(pz_info["last_peak"])
                    sample_fresh = True
                    last_sample_time = now

        pdbg_stale = (last_sample_time == 0.0) or ((now - last_sample_time) > PDBG_STALE_TIMEOUT_S)

        # --- Zustandsmaschine ---
        if phase == "noise":
            if sample_fresh and latest_peak > noise_max:
                noise_max = latest_peak
            if now - phase_start >= NOISE_DURATION_S:
                phase = "taps"
                phase_start = now
                cooldown_until = now + 0.4

        elif phase == "taps":
            min_tap_trigger = max(noise_max * 2 + 8, noise_max + 15, 20)
            if capturing:
                if sample_fresh and latest_peak > capture_peak:
                    capture_peak = latest_peak
                if now - capture_start >= CAPTURE_WINDOW_S:
                    taps.append(capture_peak)
                    capturing = False
                    capture_peak = 0
                    cooldown_until = now + COOLDOWN_S
                    if len(taps) >= TARGET_TAPS:
                        # Untersten Wert (ranked_indices[0]) verwerfen; 2. und 3. niedrigsten Wert mitteln
                        ranked_indices = sorted(range(len(taps)), key=lambda i: taps[i])
                        discarded_idx = ranked_indices[0]
                        used_indices = {ranked_indices[1], ranked_indices[2]}
                        lower_pair_avg = (taps[ranked_indices[1]] + taps[ranked_indices[2]]) / 2.0
                        tap_basis = int(round(lower_pair_avg))
                        min_safe = max(piezo_min, noise_max * 3, noise_max + 12)
                        rec = int(round(lower_pair_avg * 0.55))
                        if rec < min_safe:
                            rec = min(int(round(lower_pair_avg * 0.75)), min_safe)
                        recommended = max(piezo_min, min(piezo_max, rec))
                        low_snr_warning = (lower_pair_avg < (noise_max * 2 + 12))
                        phase = "result"
            else:
                if now >= cooldown_until and sample_fresh and latest_peak >= min_tap_trigger:
                    capturing = True
                    capture_start = now
                    capture_peak = latest_peak

        # --- Rendering ---
        box_x, box_y, box_w, box_h = render_cyber_shell(
            screen, bg_img, header_img, role_font, "SENSOR-DIAGNOSE  •  PIEZO AUTO-KALIBRIERUNG"
        )
        card_w = int(box_w * 0.86)
        card_x = box_x + (box_w - card_w) // 2

        if phase == "noise":
            progress = min(1.0, max(0.0, (now - phase_start) / NOISE_DURATION_S))
            rem = max(0.0, NOISE_DURATION_S - (now - phase_start))

            _draw_centered(_fit(big_font.render("SCHRITT 1 / 2: RUHE-MESSUNG", True, GOLD), card_w), box_y + int(box_h * 0.18))
            _draw_centered(_fit(font.render("Bitte den Automaten NICHT berühren!", True, NEON_RED), card_w), box_y + int(box_h * 0.31))
            _draw_centered(_fit(sub_font.render(f"Messe Grundrauschen... ({rem:.1f} s)", True, NEON_CYAN), card_w), box_y + int(box_h * 0.41))

            bar_w = int(card_w * 0.72)
            bar_h = int(box_h * 0.055)
            bar_x = (sw - bar_w) // 2
            bar_y = box_y + int(box_h * 0.52)
            pygame.draw.rect(screen, (12, 28, 42), (bar_x, bar_y, bar_w, bar_h), border_radius=8)
            fill_w = max(8, int(bar_w * progress))
            pygame.draw.rect(screen, NEON_GREEN, (bar_x, bar_y, fill_w, bar_h), border_radius=8)
            pygame.draw.rect(screen, GOLD, (bar_x, bar_y, bar_w, bar_h), width=2, border_radius=8)

            base_s = str(latest_baseline) if latest_baseline is not None else "--"
            peak_s = str(latest_peak) if not pdbg_stale else "--"
            _draw_centered(_fit(sub_font.render(
                f"Baseline: {base_s}   |   Aktueller Peak: {peak_s}   |   Ruhe-Max: {noise_max}",
                True, WHITE if not pdbg_stale else GOLD
            ), card_w), box_y + int(box_h * 0.66))

            _draw_centered(_fit(small_font.render(
                "SPIELERWECHSEL / ESC: Abbrechen", True, GOLD
            ), box_w - 40), box_y + box_h - int(box_h * 0.072))

        elif phase == "taps":
            _draw_centered(_fit(big_font.render(f"SCHRITT 2 / 2: REFERENZ-KLOPFEN ({len(taps)} / {TARGET_TAPS})", True, GOLD), card_w), box_y + int(box_h * 0.155))

            hint_y = box_y + int(box_h * 0.255)
            hint_h = int(box_h * 0.235)
            pygame.draw.rect(screen, (14, 34, 50), (card_x, hint_y, card_w, hint_h), border_radius=10)
            pygame.draw.rect(screen, NEON_CYAN, (card_x, hint_y, card_w, hint_h), width=2, border_radius=10)

            h1 = _fit(font.render("Klopfe 7× mit Gefühl (z. B. Schraubendreher-Griff)", True, WHITE), card_w - 28)
            h2 = _fit(font.render("an der WEITEST ENTFERNTEN Stelle vom Piezo", True, NEON_GREEN), card_w - 28)
            h3 = _fit(sub_font.render("(genau gegenüber auf dem Fehlwurfring – ca. 1 Sek. Pause dazwischen)", True, GOLD), card_w - 28)
            _draw_centered(h1, hint_y + int(hint_h * 0.12))
            _draw_centered(h2, hint_y + int(hint_h * 0.43))
            _draw_centered(h3, hint_y + int(hint_h * 0.72))

            slot_gap = int(card_w * 0.025)
            slot_w = (card_w - slot_gap * (TARGET_TAPS - 1)) // TARGET_TAPS
            slot_h = int(box_h * 0.145)
            slot_y = box_y + int(box_h * 0.535)
            for idx in range(TARGET_TAPS):
                sx = card_x + idx * (slot_w + slot_gap)
                if idx < len(taps):
                    bg_s, bd_s, txt_c = (12, 54, 40), NEON_GREEN, NEON_GREEN
                    val_txt = str(taps[idx])
                elif idx == len(taps) and capturing:
                    bg_s, bd_s, txt_c = (52, 42, 12), GOLD, GOLD
                    val_txt = f"{capture_peak}..."
                else:
                    bg_s, bd_s, txt_c = (10, 24, 38), (45, 78, 96), (140, 160, 175)
                    val_txt = "--"
                pygame.draw.rect(screen, bg_s, (sx, slot_y, slot_w, slot_h), border_radius=8)
                pygame.draw.rect(screen, bd_s, (sx, slot_y, slot_w, slot_h), width=2, border_radius=8)
                lbl_n = _fit(small_font.render(f"#{idx + 1}", True, GOLD if idx == len(taps) else (180, 195, 205)), slot_w - 8)
                val_n = _fit(font.render(val_txt, True, txt_c), slot_w - 8)
                screen.blit(lbl_n, (sx + (slot_w - lbl_n.get_width()) // 2, slot_y + int(slot_h * 0.14)))
                screen.blit(val_n, (sx + (slot_w - val_n.get_width()) // 2, slot_y + int(slot_h * 0.52)))

            if capturing:
                st_txt = "Klopfer erkannt – erfasse Peak..."
                st_col = GOLD
            elif now < cooldown_until:
                st_txt = "Kurz warten..."
                st_col = (180, 195, 205)
            elif pdbg_stale:
                st_txt = "Warte auf aktuelle Piezo-Daten vom Arduino..."
                st_col = NEON_RED if last_sample_time > 0.0 else GOLD
            else:
                st_txt = f"Bereit für Klopfer #{len(taps) + 1}   (Live-Peak: {latest_peak}  |  Ruhe-Max: {noise_max})"
                st_col = NEON_GREEN
            _draw_centered(_fit(sub_font.render(st_txt, True, st_col), card_w), box_y + int(box_h * 0.74))

            _draw_centered(_fit(small_font.render(
                "BLAU: Neu starten   |   SPIELERWECHSEL / ESC: Abbrechen", True, GOLD
            ), box_w - 40), box_y + box_h - int(box_h * 0.072))

        else:  # result
            _draw_centered(_fit(big_font.render("KALIBRIERUNG ABGESCHLOSSEN", True, NEON_GREEN), card_w), box_y + int(box_h * 0.155))

            res_y = box_y + int(box_h * 0.255)
            res_h = int(box_h * 0.505)
            pygame.draw.rect(screen, (12, 42, 38), (card_x, res_y, card_w, res_h), border_radius=10)
            pygame.draw.rect(screen, NEON_GREEN if not low_snr_warning else GOLD, (card_x, res_y, card_w, res_h), width=2, border_radius=10)

            rec_mv = (recommended * 1100.0) / 1023.0
            rec_mv_txt = f"{rec_mv:.1f}".replace(".", ",")

            _draw_centered(_fit(big_font.render(
                f"EMPFOHLENER SCHWELLWERT: {recommended}  ({rec_mv_txt} mV)",
                True, GOLD
            ), card_w - 28), res_y + int(res_h * 0.08))

            _draw_centered(_fit(sub_font.render(
                f"Grundrauschen (Max): {noise_max}   |   Basis (2.+3. min Ø): {tap_basis}",
                True, WHITE
            ), card_w - 28), res_y + int(res_h * 0.29))

            # 7 Einzelwerte als farblich markierte Karten anzeigen (Basis grün, kleinster verworfen)
            chip_pad_x = 18
            chip_gap = int((card_w - 2 * chip_pad_x) * 0.022)
            chip_w = ((card_w - 2 * chip_pad_x) - chip_gap * (len(taps) - 1)) // max(1, len(taps))
            chip_h = int(res_h * 0.28)
            chip_y = res_y + int(res_h * 0.42)
            for idx, val in enumerate(taps):
                cx = card_x + chip_pad_x + idx * (chip_w + chip_gap)
                if idx in used_indices:
                    c_bg, c_bd, c_tc, c_lw = (14, 62, 42), NEON_GREEN, NEON_GREEN, 3
                    tag_txt = "BASIS"
                elif idx == discarded_idx:
                    c_bg, c_bd, c_tc, c_lw = (36, 20, 24), (160, 82, 92), (210, 145, 152), 2
                    tag_txt = "MIN"
                else:
                    c_bg, c_bd, c_tc, c_lw = (10, 26, 40), (48, 84, 104), NEON_CYAN, 2
                    tag_txt = f"#{idx + 1}"
                pygame.draw.rect(screen, c_bg, (cx, chip_y, chip_w, chip_h), border_radius=7)
                pygame.draw.rect(screen, c_bd, (cx, chip_y, chip_w, chip_h), width=c_lw, border_radius=7)
                lbl_c = _fit(small_font.render(tag_txt, True, c_tc), chip_w - 8)
                val_c = _fit(font.render(str(val), True, c_tc), chip_w - 8)
                screen.blit(lbl_c, (cx + (chip_w - lbl_c.get_width()) // 2, chip_y + int(chip_h * 0.13)))
                screen.blit(val_c, (cx + (chip_w - val_c.get_width()) // 2, chip_y + int(chip_h * 0.50)))

            _draw_centered(_fit(small_font.render(
                "Grün (BASIS): gemittelter 2.+3. kleinster Wert  •  MIN: verworfen  •  Feinjustierung: ROT (-1) / GRAU (+1)",
                True, NEON_CYAN
            ), card_w - 28), res_y + int(res_h * 0.745))

            if low_snr_warning:
                _draw_centered(_fit(small_font.render(
                    "Hinweis: Signal-Rausch-Abstand gering – ggf. etwas kräftiger klopfen oder neu messen.",
                    True, NEON_RED
                ), card_w - 28), res_y + int(res_h * 0.865))

            _draw_centered(_fit(sub_font.render(
                "START: Wert übernehmen   |   BLAU: Neu messen   |   SPIELERWECHSEL: Abbrechen",
                True, GOLD
            ), box_w - 40), box_y + box_h - int(box_h * 0.075))

        pygame.display.flip()
        clock.tick(30)


def _parse_24g_wps_pbc_candidates(scan_stdout, exclude_bssids=None):
    """Filtert 'wpa_cli scan_results' strikt auf aktive 2,4-GHz-[WPS-PBC]-APs (5/6 GHz werden ignoriert)."""
    exclude = {b.lower() for b in (exclude_bssids or set())}
    candidates_24g = []
    pbc_5g_seen = []
    all_wps_lines = []

    for line in (scan_stdout or "").splitlines():
        if line.startswith("bssid") or "\t" not in line:
            continue
        parts = line.split("\t")
        if len(parts) < 4:
            continue
        bssid = parts[0].strip().lower()
        try:
            freq = int(parts[1].strip())
        except ValueError:
            freq = 0
        try:
            rssi = int(parts[2].strip())
        except ValueError:
            rssi = -100
        flags = parts[3].strip()
        ssid = parts[4].strip() if len(parts) >= 5 else ""

        if "WPS" in flags:
            all_wps_lines.append(f"  {bssid} | {freq} MHz | {rssi} dBm | {flags} | '{ssid}'")

        if "[WPS-PBC]" in flags:
            if 2400 <= freq <= 2500:
                if bssid not in exclude:
                    candidates_24g.append((rssi, bssid, freq, ssid))
            else:
                pbc_5g_seen.append((rssi, bssid, freq, ssid))

    # Stärkstes 2,4-GHz-Signal zuerst
    candidates_24g.sort(key=lambda x: x[0], reverse=True)
    pbc_5g_seen.sort(key=lambda x: x[0], reverse=True)
    return candidates_24g, pbc_5g_seen, all_wps_lines


def _trigger_24g_scan(log_lines=None):
    """Startet einen schnellen 2,4-GHz-Only-Scan (Kanäle 1–13) über wpa_cli."""
    freqs_24g = "2412,2417,2422,2427,2432,2437,2442,2447,2452,2457,2462,2467,2472"
    try:
        res = subprocess.run(
            ["sudo", "wpa_cli", "-i", "wlan0", "scan", f"freq={freqs_24g}"],
            capture_output=True, text=True, timeout=5
        )
        if res.returncode == 0 and "OK" in (res.stdout or ""):
            return True
    except Exception:
        pass
    # Fallback auf regulären Scan (Filterung auf 2,4 GHz erfolgt anschließend trotzdem strikt in Python)
    try:
        res2 = subprocess.run(
            ["sudo", "wpa_cli", "-i", "wlan0", "scan"],
            capture_output=True, text=True, timeout=5
        )
        if log_lines is not None and "OK" not in (res2.stdout or ""):
            log_lines.append(f"[{time.strftime('%H:%M:%S')}] scan fallback -> rc={res2.returncode} out='{(res2.stdout or '').strip()}'")
        return res2.returncode == 0 and "OK" in (res2.stdout or "")
    except Exception:
        return False


def do_wps_connect(screen, bg_img, header_img, role_font, font, sub_font, sw, sh):
    """Führt eine strikte 2,4-GHz-Only-WPS-Kopplung (per gezielter BSSID) durch.
    Nach erfolgreicher Kopplung darf NetworkManager wieder frei 2,4 GHz und 5 GHz nutzen.
    """
    GOLD = (255, 205, 45)
    NEON_CYAN = (0, 216, 255)
    NEON_GREEN = (0, 255, 157)
    WHITE = (255, 255, 255)

    log_lines = [f"=== VisionPi2000 WPS-Diagnose (2,4-GHz-Only) gestartet ({time.strftime('%Y-%m-%d %H:%M:%S')}) | game_service v{VERSION} ==="]
    tmp_wpa = "/tmp/wps_temp.conf"
    wpa_dbg = "/tmp/wpa_wps_debug.log"

    def _write_temp_wpa_conf():
        with open(tmp_wpa, "w") as f:
            f.write(
                "country=DE\n"
                "p2p_disabled=1\n"
                "pmf=0\n"
                "ctrl_interface=DIR=/var/run/wpa_supplicant GROUP=netdev\n"
                "update_config=1\n"
            )

    try:
        _write_temp_wpa_conf()
    except Exception as e:
        log_lines.append(f"FEHLER beim Schreiben von {tmp_wpa}: {e}")
        _write_wps_log(log_lines, "wps_log.txt")
        _write_wps_log(log_lines, "wps_fail_log.txt")
        return False

    def _draw_wps_screen(line1, line2, color1=GOLD):
        box_x, box_y, box_w, box_h = render_cyber_shell(
            screen, bg_img, header_img, role_font, "SERVICE-MODUS  •  WPS-KOPPLUNG (2,4 GHz)"
        )
        m1 = font.render(line1, True, color1)
        m2 = sub_font.render(line2, True, NEON_CYAN)
        screen.blit(m1, ((sw - m1.get_width()) // 2, box_y + int(box_h * 0.38)))
        screen.blit(m2, ((sw - m2.get_width()) // 2, box_y + int(box_h * 0.50)))
        pygame.display.flip()
        pygame.event.pump()

    _draw_wps_screen("WPS-Suche (2,4 GHz) wird initialisiert...", "Bitte kurz warten, WLAN-Interface wird vorbereitet...")

    # Ausgangszustand protokollieren
    _run_sudo_logged("mount | grep -E 'overlay|root-ro|boot'", log_lines, timeout=5)
    _run_sudo_logged("rfkill list", log_lines, timeout=5)
    _run_sudo_logged("iw reg get | head -n 5", log_lines, timeout=5)
    _run_sudo_logged("ip link show wlan0", log_lines, timeout=5)
    _run_sudo_logged("nmcli -t -f DEVICE,TYPE,STATE dev", log_lines, timeout=5)

    def _stop_supplicant_clean():
        _run_sudo_logged("wpa_cli -i wlan0 terminate || true", log_lines, timeout=5)
        time.sleep(0.3)
        _run_sudo_logged("if pgrep -x wpa_supplicant >/dev/null; then pkill -9 -x wpa_supplicant; fi", log_lines, timeout=5)
        _run_sudo_logged("rm -rf /var/run/wpa_supplicant/wlan0 /var/run/wpa_supplicant/* 2>/dev/null || true", log_lines, timeout=5)

    def _start_fresh_temp_supplicant(cycle_label="Start"):
        """Setzt wlan0 sauber down/up und startet eine frische temporäre wpa_supplicant-Instanz."""
        _stop_supplicant_clean()
        _run_sudo_logged("rm -f /tmp/wps_temp.conf /tmp/wpa_wps_debug.log", log_lines, timeout=5)
        _run_sudo_logged("ip link set wlan0 down || true", log_lines, timeout=5)
        time.sleep(0.5)
        _run_sudo_logged("rfkill unblock wifi || true", log_lines, timeout=5)
        _run_sudo_logged("iw reg set DE || true", log_lines, timeout=5)
        _run_sudo_logged("iw dev wlan0 set type managed || true; ip link set wlan0 mode default || true", log_lines, timeout=5)
        _run_sudo_logged("ip link set wlan0 up || true", log_lines, timeout=5)
        _run_sudo_logged("iw dev wlan0 set power_save off || true", log_lines, timeout=5)
        time.sleep(0.8)

        _write_temp_wpa_conf()
        _run_sudo_logged(f"wpa_supplicant -B -D nl80211 -i wlan0 -c {tmp_wpa} -d -t -f {wpa_dbg}", log_lines, timeout=10)

        ready = False
        for _ in range(10):
            ping_res = subprocess.run(["sudo", "wpa_cli", "-i", "wlan0", "ping"], capture_output=True, text=True, timeout=3)
            if "PONG" in (ping_res.stdout or ""):
                ready = True
                break
            time.sleep(0.4)
        log_lines.append(f"wpa_supplicant Socket bereit ({cycle_label}): {ready}")
        return ready

    def _prepare_fresh_boot_like_state():
        """Führt beim WPS-Start still einen Vor-Durchlauf (Start -> Abbau) und direkt danach den echten Durchlauf aus,
        damit alte WPA3/WPA2/Treiber-Zustände zuverlässig geleert sind und WPS direkt beim 1. Versuch greift.
        """
        bg_stop = getattr(pygame, "_vp2000_wifi_stop", None)
        if bg_stop is not None:
            try:
                bg_stop.set()
            except Exception:
                pass
        bg_lock = getattr(pygame, "_vp2000_wifi_lock", None)
        if bg_lock is not None:
            try:
                if bg_lock.acquire(timeout=15):
                    bg_lock.release()
            except Exception:
                pass
        _run_sudo_logged(rf"nmcli connection down {HOTSPOT_CON} 2>/dev/null || true; nmcli connection delete {HOTSPOT_CON} 2>/dev/null || true; nmcli device disconnect wlan0 2>/dev/null || true; pkill -f 'dnsmasq.*10\.42\.0' || true", log_lines, timeout=8)
        _run_sudo_logged("systemctl stop NetworkManager || true", log_lines, timeout=10)
        _run_sudo_logged("systemctl stop wpa_supplicant || true", log_lines, timeout=10)

        # Stiller Vor-Durchlauf (unsichtbar): einmal initialisieren, kurzen 2,4-GHz-Scan anstoßen, sofort wieder sauber abbauen
        pygame.event.pump()
        if _start_fresh_temp_supplicant("Stiller Vor-Durchlauf 1/2"):
            _trigger_24g_scan(log_lines)
            time.sleep(1.0)
            _run_sudo_logged("wpa_cli -i wlan0 wps_cancel || true", log_lines, timeout=5)
            _run_sudo_logged("wpa_cli -i wlan0 disconnect || true", log_lines, timeout=5)

        # Echter Durchlauf (sofort im Anschluss als sauberer 2. Durchlauf)
        pygame.event.pump()
        ready = _start_fresh_temp_supplicant("Aktiver WPS-Durchlauf 2/2")
        _run_sudo_logged("ip link show wlan0", log_lines, timeout=5)
        return ready

    _prepare_fresh_boot_like_state()

    wps_ok = False
    ssid_found = ""
    psk_found = ""
    last_wpa_state = ""

    # Zustandsmaschine: SEARCHING (nur 2,4-GHz-Scan) -> PBC_ACTIVE (gezielt auf 2,4-GHz-BSSID)
    phase = "SEARCHING"
    target_bssid = ""
    target_freq = 0
    target_ssid = ""
    pbc_started_at = 0.0
    last_scan_at = 0.0
    dbg_offset = 0
    failed_m2d_bssids = set()
    status16_count = 0
    driver_reloaded = False
    silent_pbc_retried = False
    pbc_any_fallback = False
    logged_5g_only_hint = False
    logged_scan_snapshot = False

    start_t = time.time()
    while time.time() - start_t < 60:
        pygame.event.pump()
        now_t = time.time()
        remaining = max(0, 60 - int(now_t - start_t))

        if phase == "SEARCHING":
            _draw_wps_screen(
                "Bitte drücke JETZT die WPS-Taste an deinem WLAN-Router!",
                f"Suche aktiven 2,4-GHz-WPS-Router... (Restzeit: {remaining} Sekunden)"
            )
        else:
            _, ch = _freq_to_band_channel(target_freq)
            ch_txt = f"K{ch}" if ch is not None else f"{target_freq} MHz"
            _draw_wps_screen(
                f"2,4-GHz-WPS-Router erkannt ({ch_txt}) – Kopplung läuft...",
                f"Verbinde mit '{target_ssid or target_bssid}'... (Restzeit: {remaining} Sekunden)",
                color1=NEON_GREEN
            )

        # Aktuellen wpa_state abfragen
        res = subprocess.run(["sudo", "wpa_cli", "-i", "wlan0", "status"], capture_output=True, text=True)
        out_txt = res.stdout or ""
        m_state = re.search(r'wpa_state=([^\s]+)', out_txt)
        cur_state = m_state.group(1) if m_state else "UNKNOWN"
        if cur_state != last_wpa_state:
            log_lines.append(f"[{time.strftime('%H:%M:%S')}] wpa_state -> {cur_state} (phase={phase})")
            last_wpa_state = cur_state

        # Erfolg prüfen
        if "wpa_state=COMPLETED" in out_txt:
            _run_sudo_logged("wpa_cli -i wlan0 save_config", log_lines)
            time.sleep(0.5)
            _run_sudo_logged(f"chmod 644 {tmp_wpa}", log_lines)
            try:
                with open(tmp_wpa, "r") as f:
                    content = f.read()
                m_ssid = re.search(r'ssid="([^"]+)"', content)
                m_psk = re.search(r'psk=(?:"([^"]+)"|([0-9a-fA-F]{64}))', content)
                if m_ssid and m_psk:
                    ssid_found = m_ssid.group(1)
                    psk_found = m_psk.group(1) if m_psk.group(1) else m_psk.group(2)
                    wps_ok = True
                    log_lines.append(f"WPS-Daten extrahiert (2,4 GHz): ssid='{ssid_found}', psk_len={len(psk_found)}")
                else:
                    log_lines.append(f"WARNUNG: Regex-Match in {tmp_wpa} fehlgeschlagen (ssid={bool(m_ssid)}, psk={bool(m_psk)})")
            except Exception as e:
                log_lines.append(f"FEHLER beim Lesen von {tmp_wpa}: {e}")
            break

        # Phase 1: SEARCHING -> aktiv auf 2,4 GHz scannen, bis ein [WPS-PBC]-AP auf 2,4 GHz sichtbar ist
        if phase == "SEARCHING":
            if now_t - last_scan_at >= 2.5:
                _trigger_24g_scan(log_lines)
                last_scan_at = time.time()
                time.sleep(1.0)

            sc = subprocess.run(["sudo", "wpa_cli", "-i", "wlan0", "scan_results"], capture_output=True, text=True, timeout=5)
            cands_24g, pbc_5g, all_wps = _parse_24g_wps_pbc_candidates(sc.stdout, exclude_bssids=failed_m2d_bssids)

            if cands_24g:
                rssi, bssid, freq, ssid = cands_24g[0]
                if all_wps and not logged_scan_snapshot:
                    log_lines.append("--- Sichtbare WPS-APs beim Fund ---")
                    log_lines.extend(all_wps[:15])
                    logged_scan_snapshot = True
                log_lines.append(
                    f"[{time.strftime('%H:%M:%S')}] 2,4-GHz-[WPS-PBC] gefunden: {bssid} ({freq} MHz, {rssi} dBm, '{ssid}') -> starte wps_pbc"
                )
                _run_sudo_logged("wpa_cli -i wlan0 bssid_ignore clear || wpa_cli -i wlan0 blacklist clear || true", log_lines, timeout=5)
                _run_sudo_logged("wpa_cli -i wlan0 wps_pbc", log_lines, timeout=5)
                target_bssid = bssid
                target_freq = freq
                target_ssid = ssid
                phase = "PBC_ACTIVE"
                pbc_started_at = time.time()
                status16_count = 0
                # Log-Offset aktualisieren
                try:
                    dbg_cur = subprocess.run(["sudo", "cat", wpa_dbg], capture_output=True, text=True, timeout=3)
                    dbg_offset = len(dbg_cur.stdout or "")
                except Exception:
                    pass
            elif pbc_5g and not logged_5g_only_hint:
                log_lines.append(
                    f"[{time.strftime('%H:%M:%S')}] Hinweis: [WPS-PBC] bisher nur auf 5 GHz sichtbar ({pbc_5g[0][1]} @ {pbc_5g[0][2]} MHz) – ignoriere 5 GHz und warte auf 2,4 GHz"
                )
                logged_5g_only_hint = True
            elif failed_m2d_bssids and remaining <= 25:
                # Falls alle 2,4-GHz-Kandidaten einmal M2D geliefert haben, Ausschlussliste nach einiger Zeit wieder freigeben
                failed_m2d_bssids.clear()

        # Phase 2: PBC_ACTIVE -> Live-Log auf M2D, WPS-FAIL oder brcmfmac status_code=16 überwachen
        else:
            saw_m2d = False
            saw_fail = False
            saw_ignore = False
            try:
                dbg_read = subprocess.run(["sudo", "cat", wpa_dbg], capture_output=True, text=True, timeout=3)
                dbg_txt = dbg_read.stdout or ""
                if len(dbg_txt) > dbg_offset:
                    new_chunk = dbg_txt[dbg_offset:]
                    dbg_offset = len(dbg_txt)
                    for dline in new_chunk.splitlines():
                        if "WPS-M2D" in dline:
                            saw_m2d = True
                        if "WPS-FAIL" in dline or "WPS-TIMEOUT" in dline:
                            saw_fail = True
                        if "ignore list" in dline:
                            saw_ignore = True
                        if "CTRL-EVENT-ASSOC-REJECT" in dline and "status_code=16" in dline:
                            status16_count += 1
            except Exception:
                pass

            if saw_ignore:
                _run_sudo_logged("wpa_cli -i wlan0 bssid_ignore clear || wpa_cli -i wlan0 blacklist clear || true", log_lines, timeout=5)

            # Fix für status_code=16 bei WPA2/SAE-[WPS-PBC]-APs ohne Modul-Neuladen:
            # Stiller Komplett-Reset von wpa_supplicant + wlan0 + frisches wps_pbc, während die Anzeige auf "Kopplung läuft..." bleibt.
            if status16_count >= 2 and not driver_reloaded and remaining >= 8:
                log_lines.append(
                    f"[{time.strftime('%H:%M:%S')}] status_code=16 ({status16_count}x) auf {target_bssid} ({target_freq} MHz) -> stiller Supplicant-Reset + neues wps_pbc"
                )
                driver_reloaded = True
                status16_count = 0
                _start_fresh_temp_supplicant("Stiller Retry nach status_code=16")
                _trigger_24g_scan(log_lines)
                time.sleep(1.0)
                _run_sudo_logged("wpa_cli -i wlan0 bssid_ignore clear || wpa_cli -i wlan0 blacklist clear || true", log_lines, timeout=5)
                _run_sudo_logged("wpa_cli -i wlan0 wps_pbc", log_lines, timeout=5)
                pbc_started_at = time.time()
                try:
                    dbg_cur = subprocess.run(["sudo", "cat", wpa_dbg], capture_output=True, text=True, timeout=3)
                    dbg_offset = len(dbg_cur.stdout or "")
                except Exception:
                    pass
                continue

            if saw_m2d:
                log_lines.append(f"[{time.strftime('%H:%M:%S')}] WPS-M2D auf 2,4-GHz-BSSID {target_bssid} -> suche nächste 2,4-GHz-BSSID")
                if target_bssid:
                    failed_m2d_bssids.add(target_bssid)
                _run_sudo_logged("wpa_cli -i wlan0 wps_cancel || true", log_lines, timeout=5)
                phase = "SEARCHING"
                last_scan_at = 0.0
            elif saw_fail:
                if not silent_pbc_retried and remaining >= 10:
                    log_lines.append(
                        f"[{time.strftime('%H:%M:%S')}] WPS-FAIL/TIMEOUT auf {target_bssid} -> stiller 2. Durchlauf ohne Abbruch-Anzeige"
                    )
                    silent_pbc_retried = True
                    status16_count = 0
                    _start_fresh_temp_supplicant("Stiller 2. Durchlauf nach WPS-FAIL")
                    _trigger_24g_scan(log_lines)
                    time.sleep(1.0)
                    _run_sudo_logged("wpa_cli -i wlan0 bssid_ignore clear || wpa_cli -i wlan0 blacklist clear || true", log_lines, timeout=5)
                    _run_sudo_logged("wpa_cli -i wlan0 wps_pbc", log_lines, timeout=5)
                    pbc_started_at = time.time()
                    try:
                        dbg_cur = subprocess.run(["sudo", "cat", wpa_dbg], capture_output=True, text=True, timeout=3)
                        dbg_offset = len(dbg_cur.stdout or "")
                    except Exception:
                        pass
                else:
                    log_lines.append(f"[{time.strftime('%H:%M:%S')}] WPS-FAIL/TIMEOUT auf {target_bssid} -> zurück in 2,4-GHz-Suche")
                    _run_sudo_logged("wpa_cli -i wlan0 wps_cancel || true", log_lines, timeout=5)
                    _run_sudo_logged("wpa_cli -i wlan0 bssid_ignore clear || wpa_cli -i wlan0 blacklist clear || true", log_lines, timeout=5)
                    phase = "SEARCHING"
                    last_scan_at = 0.0
            elif (now_t - pbc_started_at >= 18) and cur_state in ("DISCONNECTED", "INACTIVE", "SCANNING"):
                log_lines.append(f"[{time.strftime('%H:%M:%S')}] 18s ohne Abschluss auf {target_bssid} (state={cur_state}) -> neuer 2,4-GHz-Scan")
                _run_sudo_logged("wpa_cli -i wlan0 wps_cancel || true", log_lines, timeout=5)
                _run_sudo_logged("wpa_cli -i wlan0 bssid_ignore clear || wpa_cli -i wlan0 blacklist clear || true", log_lines, timeout=5)
                phase = "SEARCHING"
                last_scan_at = 0.0

        time.sleep(0.8)

    # Übergang zu NetworkManager (ab hier wieder freies Dual-Band: 2,4 GHz UND 5 GHz erlaubt!)
    box_x, box_y, box_w, box_h = render_cyber_shell(
        screen, bg_img, header_img, role_font, "SERVICE-MODUS  •  NETZWERK WIRD KONFIGURIERT"
    )
    wait_surf = font.render("Aktiviere WLAN-Verbindung (2,4 & 5 GHz) und speichere Zugangsdaten...", True, WHITE)
    screen.blit(wait_surf, ((sw - wait_surf.get_width()) // 2, box_y + int(box_h * 0.44)))
    pygame.display.flip()

    # Scan-Ergebnisse & wpa_supplicant-Log vor dem Beenden sichern
    if not wps_ok and not logged_scan_snapshot:
        try:
            sc_end = subprocess.run(["sudo", "wpa_cli", "-i", "wlan0", "scan_results"], capture_output=True, text=True, timeout=5)
            _, _, all_wps_end = _parse_24g_wps_pbc_candidates(sc_end.stdout)
            if all_wps_end:
                log_lines.append("--- Sichtbare WPS-APs am Ende (scan_results) ---")
                log_lines.extend(all_wps_end[:15])
        except Exception:
            pass

    wpa_log_tail = []
    try:
        tail_n = "40" if wps_ok else "100"
        dbg = subprocess.run(["sudo", "tail", "-n", tail_n, wpa_dbg], capture_output=True, text=True, timeout=5)
        if dbg.stdout:
            wpa_log_tail = dbg.stdout.splitlines()
    except Exception:
        pass

    _stop_supplicant_clean()
    _run_sudo_logged("ip link set wlan0 mode default || true", log_lines, timeout=5)
    _run_sudo_logged(f"rm -f {tmp_wpa}", log_lines, timeout=5)
    _run_sudo_logged("systemctl start wpa_supplicant", log_lines)
    _run_sudo_logged("systemctl start NetworkManager", log_lines)

    # Aktiv auf bereites wlan0 im NetworkManager warten (max. 15s)
    nm_ready = False
    for attempt in range(15):
        if attempt in (1, 4):
            subprocess.run(["sudo", "nmcli", "radio", "wifi", "on"], stderr=subprocess.DEVNULL)
        st = subprocess.run(["nmcli", "-t", "-f", "DEVICE,STATE", "dev"], capture_output=True, text=True)
        for line in (st.stdout or "").splitlines():
            if line.startswith("wlan0:"):
                state = line.split(":", 1)[1].strip()
                if state in ("disconnected", "connected", "connecting"):
                    nm_ready = True
                    log_lines.append(f"NetworkManager wlan0 bereit nach {attempt + 1}s (state={state})")
                    break
        if nm_ready:
            break
        time.sleep(1)
    if not nm_ready:
        _run_sudo_logged("nmcli -t -f DEVICE,TYPE,STATE dev", log_lines, timeout=5)

    if wps_ok and ssid_found and psk_found:
        settings = load_settings()
        settings["wifi_ssid"] = ssid_found
        settings["wifi_password"] = psk_found
        save_settings(settings)

        subprocess.run(["sudo", "nmcli", "radio", "wifi", "on"], stderr=subprocess.DEVNULL)
        # Explizit OHNE BSSID- und OHNE Band-Sperre speichern -> Router/Pi dürfen im Betrieb frei 5 GHz nutzen
        r = subprocess.run([
            "sudo", "nmcli", "connection", "modify", "VisionPi-Setup",
            "802-11-wireless.ssid", str(ssid_found),
            "802-11-wireless.bssid", "",
            "802-11-wireless.band", "",
            "802-11-wireless.powersave", "2",
            "802-11-wireless-security.key-mgmt", "wpa-psk",
            "802-11-wireless-security.psk", str(psk_found),
            "802-11-wireless-security.pmf", "2",
            "connection.autoconnect", "yes",
            "connection.autoconnect-retries", "0",
            "connection.auth-retries", "0"
        ], capture_output=True, text=True)
        log_lines.append(f"nmcli modify VisionPi-Setup -> rc={r.returncode} err='{(r.stderr or '').strip()[:160]}'")

        if r.returncode != 0:
            r_add = subprocess.run([
                "sudo", "nmcli", "connection", "add", "type", "wifi", "ifname", "wlan0",
                "con-name", "VisionPi-Setup", "ssid", str(ssid_found),
                "802-11-wireless.powersave", "2",
                "wifi-sec.key-mgmt", "wpa-psk", "wifi-sec.psk", str(psk_found),
                "wifi-sec.pmf", "2",
                "autoconnect", "yes",
                "connection.autoconnect-retries", "0",
                "connection.auth-retries", "0"
            ], capture_output=True, text=True)
            log_lines.append(f"nmcli add VisionPi-Setup -> rc={r_add.returncode} err='{(r_add.stderr or '').strip()[:160]}'")

        up_res = subprocess.run(["sudo", "nmcli", "connection", "up", "VisionPi-Setup"], capture_output=True, text=True)
        log_lines.append(f"nmcli up VisionPi-Setup -> rc={up_res.returncode} out='{(up_res.stdout or '').strip()[:160]}' err='{(up_res.stderr or '').strip()[:160]}'")

        if up_res.returncode != 0:
            _run_sudo_logged("nmcli device wifi rescan", log_lines, timeout=10)
            time.sleep(2)
            connect_res = subprocess.run(
                ["sudo", "nmcli", "device", "wifi", "connect", str(ssid_found), "password", str(psk_found)],
                capture_output=True, text=True
            )
            log_lines.append(f"nmcli wifi connect fallback -> rc={connect_res.returncode} err='{(connect_res.stderr or '').strip()[:160]}'")
            if connect_res.returncode != 0:
                subprocess.run(["sudo", "nmcli", "connection", "up", "VisionPi-Setup"], stderr=subprocess.DEVNULL)

        # Kurz warten, bis DHCP eine IP vergeben hat und get_wifi_status() grün anzeigt
        for _ in range(8):
            if "Verbunden" in get_wifi_status():
                break
            time.sleep(1)

        net_after = get_network_details()
        log_lines.append(f"Endstatus: {net_after['headline']} | Protokoll: {net_after.get('protocol', '')} | {net_after['details']}")
        if wpa_log_tail:
            log_lines.append("--- wpa_supplicant (Erfolg) ---")
            log_lines.extend(wpa_log_tail)
        run_sudo(f"rm -f {wpa_dbg}")
        _write_wps_log(log_lines, "wps_log.txt")
        wd_state = getattr(pygame, "_vp2000_wifi_state", None)
        if isinstance(wd_state, dict):
            wd_state["gw_ok"] = None
            wd_state["status_note"] = ""
        bg_stop = getattr(pygame, "_vp2000_wifi_stop", None)
        if bg_stop is not None:
            try: bg_stop.clear()
            except Exception: pass
        return True

    log_lines.append(f"WPS fehlgeschlagen (wps_ok={wps_ok}, ssid='{ssid_found}', driver_reloaded={driver_reloaded}, pbc_any_fallback={pbc_any_fallback})")
    if wpa_log_tail:
        log_lines.append("--- wpa_supplicant tail ---")
        log_lines.extend(wpa_log_tail)
    try:
        dm = subprocess.run(["sudo", "sh", "-c", "dmesg | grep -iE 'brcm|cfg80211|wlan0' | tail -n 20"], capture_output=True, text=True, timeout=5)
        if dm.stdout:
            log_lines.append("--- dmesg (brcmfmac/wlan0) ---")
            log_lines.extend(dm.stdout.splitlines())
    except Exception:
        pass
    _run_sudo_logged(f"rm -f {wpa_dbg}", log_lines)
    _write_wps_log(log_lines, "wps_log.txt")
    _write_wps_log(log_lines, "wps_fail_log.txt")
    bg_stop = getattr(pygame, "_vp2000_wifi_stop", None)
    if bg_stop is not None:
        try: bg_stop.clear()
        except Exception: pass
    return False


HOTSPOT_SSID = "VisionPi2000-Setup"
HOTSPOT_PASS = "dart2000"
HOTSPOT_CON = "VisionPi-Hotspot"
HOTSPOT_PORT = 8081
HOTSPOT_TIMEOUT = 300


def _escape_wifi_qr(val):
    """Maskiert Sonderzeichen für Standard-WLAN-QR-Codes (WIFI:T:WPA;S:...;P:...;;)."""
    s = str(val or "")
    for ch in ("\\", ";", ",", ":", '"'):
        s = s.replace(ch, "\\" + ch)
    return s


def _scan_wifi_networks():
    """Scannt sichtbare WLANs vor dem Start des AP-Modus (brcmfmac scannt im AP-Modus unzuverlässig)."""
    networks = {}
    try:
        subprocess.run(["sudo", "nmcli", "radio", "wifi", "on"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
        res = subprocess.run(
            ["nmcli", "-t", "-f", "SSID,SIGNAL,SECURITY", "dev", "wifi", "list", "--rescan", "yes"],
            capture_output=True, text=True, timeout=12
        )
        for line in (res.stdout or "").splitlines():
            if not line.strip():
                continue
            parts = line.rsplit(":", 2)
            if len(parts) != 3:
                continue
            ssid = parts[0].replace("\\:", ":").strip()
            if not ssid or ssid == HOTSPOT_SSID:
                continue
            try:
                sig = int(parts[1].strip())
            except ValueError:
                sig = 0
            sec = parts[2].strip()
            if ssid not in networks or sig > networks[ssid]["signal"]:
                networks[ssid] = {"ssid": ssid, "signal": sig, "security": sec}
    except Exception:
        pass
    return sorted(networks.values(), key=lambda x: x["signal"], reverse=True)


def _is_raw_hex_psk(password):
    """Prüft, ob ein 64-stelliger Hex-PSK (z. B. aus WPS) statt eines Klartext-Passworts vorliegt."""
    return len(password) == 64 and all(c in "0123456789abcdefABCDEF" for c in password)


def _detect_key_mgmt_order(ssid, password):
    """Ermittelt anhand des WLAN-Scans die passende Reihenfolge für WPA3 (sae) und WPA2 (wpa-psk)."""
    if _is_raw_hex_psk(password):
        return ["wpa-psk"]
    try:
        res = subprocess.run(
            ["nmcli", "-t", "-f", "SSID,SECURITY", "dev", "wifi", "list", "--rescan", "no"],
            capture_output=True, text=True, timeout=4
        )
        sec_flags = set()
        for line in (res.stdout or "").splitlines():
            parts = line.rsplit(":", 1)
            if len(parts) == 2 and parts[0].replace("\\:", ":").strip() == ssid:
                sec_u = parts[1].upper()
                if "WPA3" in sec_u or "SAE" in sec_u:
                    sec_flags.add("sae")
                if "WPA2" in sec_u or "WPA1" in sec_u:
                    sec_flags.add("wpa-psk")
        if "sae" in sec_flags:
            return ["sae", "wpa-psk"]
        if "wpa-psk" in sec_flags:
            return ["wpa-psk", "sae"]
    except Exception:
        pass
    return ["wpa-psk", "sae"]


def _connect_wifi_credentials(ssid, password):
    """Speichert SSID & Passwort in settings.json und verbindet NetworkManager (WPA2, Mixed & WPA3-Only, 2,4 & 5 GHz)."""
    ssid = str(ssid or "").strip()
    password = str(password or "").strip()
    if not ssid:
        return False

    settings = load_settings()
    settings["wifi_ssid"] = ssid
    settings["wifi_password"] = password
    save_settings(settings)

    subprocess.run(["sudo", "nmcli", "radio", "wifi", "on"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
    subprocess.run(["sudo", "nmcli", "device", "wifi", "rescan"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8)
    time.sleep(1.5)

    connected = False
    if password:
        for km in _detect_key_mgmt_order(ssid, password):
            subprocess.run(["sudo", "nmcli", "connection", "delete", "VisionPi-Setup"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
            pmf_val = "3" if km == "sae" else "2"
            add_cmd = [
                "sudo", "nmcli", "connection", "add", "type", "wifi", "ifname", "wlan0",
                "con-name", "VisionPi-Setup", "ssid", ssid,
                "802-11-wireless.hidden", "no",
                "802-11-wireless.powersave", "2",
                "802-11-wireless-security.key-mgmt", km,
                "802-11-wireless-security.psk", password,
                "802-11-wireless-security.pmf", pmf_val,
                "connection.autoconnect", "yes",
                "connection.autoconnect-retries", "0",
                "connection.auth-retries", "0"
            ]
            subprocess.run(add_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
            up_res = subprocess.run(["sudo", "nmcli", "connection", "up", "VisionPi-Setup"], capture_output=True, text=True, timeout=20)
            if up_res.returncode == 0:
                connected = True
                break
    else:
        subprocess.run(["sudo", "nmcli", "connection", "delete", "VisionPi-Setup"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
        add_cmd = [
            "sudo", "nmcli", "connection", "add", "type", "wifi", "ifname", "wlan0",
            "con-name", "VisionPi-Setup", "ssid", ssid,
            "802-11-wireless.powersave", "2",
            "connection.autoconnect", "yes",
            "connection.autoconnect-retries", "0",
            "connection.auth-retries", "0"
        ]
        subprocess.run(add_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        up_res = subprocess.run(["sudo", "nmcli", "connection", "up", "VisionPi-Setup"], capture_output=True, text=True, timeout=20)
        connected = (up_res.returncode == 0)

    if not connected:
        subprocess.run(["sudo", "nmcli", "device", "wifi", "rescan"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8)
        time.sleep(2)
        conn_cmd = ["sudo", "nmcli", "device", "wifi", "connect", ssid]
        if password:
            conn_cmd += ["password", password]
        subprocess.run(conn_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)

    for _ in range(10):
        if "Verbunden" in get_wifi_status():
            return True
        time.sleep(1)
    return "Verbunden" in get_wifi_status()

def _build_hotspot_html(networks, error_msg=""):
    options_html = ['<option value="">-- WLAN aus Liste wählen --</option>']
    for net in networks:
        s_esc = html_lib.escape(net["ssid"], quote=True)
        lock = "🔒 " if (net["security"] and net["security"] != "--") else "🔓 "
        options_html.append(f'<option value="{s_esc}">{lock}{s_esc} ({net["signal"]} %)</option>')

    err_block = f'<div class="err">{html_lib.escape(error_msg)}</div>' if error_msg else ""

    return f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>VisionPi2000 • WLAN-Setup</title>
<style>
* {{ box-sizing: border-box; }}
body {{
    margin: 0; padding: 18px 14px 28px 14px;
    background: #06111c; color: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
    min-height: 100vh; display: flex; flex-direction: column; align-items: center;
}}
.card {{
    width: 100%; max-width: 460px;
    background: #0a1b2c; border: 2px solid #00ff9d; border-radius: 14px;
    padding: 20px 18px; box-shadow: 0 0 24px rgba(0, 255, 157, 0.22);
}}
h1 {{
    margin: 0 0 6px 0; text-align: center; font-size: 1.35rem; color: #ffe066; letter-spacing: 0.8px;
}}
.sub {{
    text-align: center; font-size: 0.85rem; color: #00d8ff; margin-bottom: 18px;
}}
label {{
    display: block; font-size: 0.82rem; font-weight: 700; color: #c7e4f2;
    margin: 12px 0 6px 0;
}}
select, input {{
    width: 100%; padding: 12px 12px; border-radius: 9px;
    border: 1px solid #2b647d; background: #050d16; color: #ffffff;
    font-size: 1rem; outline: none;
}}
select:focus, input:focus {{ border-color: #00ff9d; }}
.pw-row {{ display: flex; gap: 8px; }}
.pw-btn {{
    padding: 0 14px; border-radius: 9px; border: 1px solid #2b647d;
    background: #0e2840; color: #00d8ff; font-weight: 700; cursor: pointer;
    white-space: nowrap;
}}
.submit-btn {{
    width: 100%; margin-top: 20px; padding: 14px; border: none; border-radius: 10px;
    background: linear-gradient(180deg, #00d884 0%, #008a52 100%);
    color: #04121c; font-size: 1.02rem; font-weight: 900; letter-spacing: 0.5px;
    cursor: pointer;
}}
.submit-btn:active {{ transform: scale(0.98); }}
.err {{
    background: rgba(255, 56, 76, 0.18); border: 1px solid #ff384c; color: #ff9aa4;
    padding: 10px; border-radius: 8px; font-size: 0.85rem; margin-bottom: 12px;
}}
.hint {{
    margin-top: 14px; font-size: 0.76rem; color: #8fb1c4; text-align: center; line-height: 1.4;
}}
</style>
</head>
<body>
<div class="card">
    <h1>VisionPi2000 WLAN-Setup</h1>
    <div class="sub">Heim-WLAN auswählen und Zugangsdaten speichern</div>
    {err_block}
    <form method="POST" action="/save">
        <label for="net_select">Gefundene WLAN-Netzwerke ({len(networks)})</label>
        <select id="net_select" onchange="if(this.value) document.getElementById('ssid').value = this.value;">
            {''.join(options_html)}
        </select>

        <label for="ssid">WLAN-Name (SSID)</label>
        <input id="ssid" name="ssid" type="text" required autocomplete="off" placeholder="WLAN-Name eingeben oder oben wählen">

        <label for="password">WLAN-Passwort (leer lassen bei offenem WLAN)</label>
        <div class="pw-row">
            <input id="password" name="password" type="password" autocomplete="off" placeholder="WLAN-Passwort">
            <button type="button" class="pw-btn" onclick="var p=document.getElementById('password'); p.type=p.type==='password'?'text':'password'; this.textContent=p.type==='password'?'Zeigen':'Verbergen';">Zeigen</button>
        </div>

        <button type="submit" class="submit-btn">WLAN speichern &amp; verbinden</button>
    </form>
    <div class="hint">
        Nach dem Speichern wird der Setup-Hotspot automatisch beendet und der Automat verbindet sich mit deinem Router (2,4 &amp; 5 GHz).
    </div>
</div>
</body>
</html>"""


class _ThreadedHotspotServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def _start_hotspot_ap():
    """Startet den temporären 2,4-GHz-Hotspot per NetworkManager und liefert (ok, ap_ip, err_txt)."""
    subprocess.run(["sudo", "rfkill", "unblock", "wifi"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
    subprocess.run(["sudo", "nmcli", "radio", "wifi", "on"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
    subprocess.run(["sudo", "nmcli", "connection", "delete", HOTSPOT_CON], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)

    r_add = subprocess.run([
        "sudo", "nmcli", "connection", "add", "type", "wifi", "ifname", "wlan0",
        "con-name", HOTSPOT_CON, "autoconnect", "no", "ssid", HOTSPOT_SSID,
        "802-11-wireless.mode", "ap", "802-11-wireless.band", "bg",
        "ipv4.method", "shared", "ipv4.addresses", "10.42.0.1/24",
        "wifi-sec.key-mgmt", "wpa-psk", "wifi-sec.psk", HOTSPOT_PASS
    ], capture_output=True, text=True, timeout=10)

    r_up = subprocess.run(["sudo", "nmcli", "connection", "up", HOTSPOT_CON], capture_output=True, text=True, timeout=15)

    if r_add.returncode != 0 or r_up.returncode != 0:
        subprocess.run(["sudo", "nmcli", "connection", "delete", HOTSPOT_CON], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
        r_fb = subprocess.run([
            "sudo", "nmcli", "device", "wifi", "hotspot",
            "ifname", "wlan0", "con-name", HOTSPOT_CON,
            "ssid", HOTSPOT_SSID, "password", HOTSPOT_PASS
        ], capture_output=True, text=True, timeout=15)
        if r_fb.returncode != 0:
            err = (r_fb.stderr or r_up.stderr or r_add.stderr or "Unbekannter NetworkManager-Fehler").strip()
            return False, "", err[:120]

    ap_ip = "10.42.0.1"
    for _ in range(8):
        ip_cur = _get_iface_ip("wlan0")
        if ip_cur and ip_cur != "Keine IP":
            ap_ip = ip_cur
            break
        time.sleep(0.5)

    return True, ap_ip, ""


def _stop_hotspot_ap(reconnect_saved=False):
    """Beendet den temporären Hotspot sauber, räumt AP-Prozesse/Regeln weg und setzt wlan0 in den Station-Modus zurück."""
    subprocess.run(["sudo", "nmcli", "connection", "down", HOTSPOT_CON], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8)
    subprocess.run(["sudo", "nmcli", "connection", "delete", HOTSPOT_CON], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8)
    run_sudo(r"pkill -f 'dnsmasq.*10\.42\.0' || true")
    run_sudo("ip link set wlan0 down || true; iw dev wlan0 set type managed || ip link set wlan0 mode default || true; ip link set wlan0 up || true")
    time.sleep(0.8)
    if reconnect_saved:
        saved = load_settings().get("wifi_ssid", "").strip()
        if saved:
            subprocess.run(["sudo", "nmcli", "connection", "up", "VisionPi-Setup"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=12)


def do_hotspot_setup(screen, bg_img, header_img, role_font, font, sub_font, small_font, sw, sh, ser, clock):
    """Temporärer WLAN-Hotspot-Modus mit QR-Codes & lokaler Setup-Webseite auf Port 8081."""
    GOLD = (255, 205, 45)
    NEON_GREEN = (0, 255, 157)
    NEON_CYAN = (0, 216, 255)
    NEON_RED = (255, 56, 76)
    WHITE = (255, 255, 255)

    def _draw_status(line1, line2, color1=GOLD):
        box_x, box_y, box_w, box_h = render_cyber_shell(
            screen, bg_img, header_img, role_font, "SERVICE-MODUS  •  WLAN-HOTSPOT SETUP"
        )
        m1 = font.render(line1, True, color1)
        m2 = sub_font.render(line2, True, NEON_CYAN)
        screen.blit(m1, ((sw - m1.get_width()) // 2, box_y + int(box_h * 0.38)))
        screen.blit(m2, ((sw - m2.get_width()) // 2, box_y + int(box_h * 0.50)))
        pygame.display.flip()
        pygame.event.pump()

    bg_stop = getattr(pygame, "_vp2000_wifi_stop", None)
    if bg_stop is not None:
        try:
            bg_stop.set()
        except Exception:
            pass
    bg_lock = getattr(pygame, "_vp2000_wifi_lock", None)
    if bg_lock is not None:
        try:
            if bg_lock.acquire(timeout=15):
                bg_lock.release()
        except Exception:
            pass
    _draw_status("Scanne verfügbare WLAN-Netzwerke...", "Bitte kurz warten (ca. 3–5 Sekunden)...")
    scanned_networks = _scan_wifi_networks()

    _draw_status("Starte temporären WLAN-Hotspot...", f"Netzwerk: {HOTSPOT_SSID} (2,4 GHz)")
    ap_ok, ap_ip, ap_err = _start_hotspot_ap()
    if not ap_ok:
        _draw_status("Hotspot konnte nicht gestartet werden!", ap_err or "Prüfe dnsmasq-base / NetworkManager", color1=NEON_RED)
        time.sleep(3.5)
        _stop_hotspot_ap(reconnect_saved=True)
        if bg_stop is not None:
            try: bg_stop.clear()
            except Exception: pass
        return False, "Hotspot-Start fehlgeschlagen"

    creds = {"ssid": None, "password": ""}
    creds_event = threading.Event()
    setup_url = f"http://{ap_ip}:{HOTSPOT_PORT}"

    class _HotspotHandler(http.server.BaseHTTPRequestHandler):
        timeout = 5.0

        def log_message(self, format, *args):
            pass

        def do_GET(self):
            try:
                body = _build_hotspot_html(scanned_networks).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-store, no-cache, max-age=0")
                self.send_header("Connection", "close")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except Exception:
                pass

        def do_POST(self):
            try:
                length = int(self.headers.get("Content-Length", "0") or "0")
                raw = self.rfile.read(min(length, 4096)).decode("utf-8", "ignore")
                form = parse_qs(raw, keep_blank_values=True)
                ssid_in = (form.get("ssid", [""])[0]).strip()
                pw_in = (form.get("password", [""])[0]).strip()

                if not ssid_in:
                    body = _build_hotspot_html(scanned_networks, "Bitte einen WLAN-Namen (SSID) angeben.").encode("utf-8")
                    self.send_response(400)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return

                creds["ssid"] = ssid_in
                creds["password"] = pw_in
                creds_event.set()

                ok_html = f"""<!DOCTYPE html><html lang="de"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Gespeichert</title>
<style>body{{background:#06111c;color:#fff;font-family:Arial,sans-serif;text-align:center;padding:40px 16px;}}
.box{{max-width:420px;margin:0 auto;background:#0a1b2c;border:2px solid #00ff9d;border-radius:14px;padding:24px;}}
h2{{color:#00ff9d;margin-top:0;}}p{{color:#c7e4f2;line-height:1.5;}}</style></head>
<body><div class="box"><h2>Daten empfangen!</h2>
<p>Der Automat beendet jetzt den Hotspot und verbindet sich mit:<br><strong>{html_lib.escape(ssid_in)}</strong></p>
<p>Du kannst dieses Fenster schließen.</p></div></body></html>""".encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(ok_html)))
                self.end_headers()
                self.wfile.write(ok_html)
            except Exception:
                pass

    httpd = None
    try:
        httpd = _ThreadedHotspotServer(("0.0.0.0", HOTSPOT_PORT), _HotspotHandler)
        srv_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        srv_thread.start()
    except Exception as e:
        _draw_status("Setup-Webserver konnte nicht starten!", str(e)[:90], color1=NEON_RED)
        time.sleep(3.0)
        _stop_hotspot_ap(reconnect_saved=True)
        if bg_stop is not None:
            try: bg_stop.clear()
            except Exception: pass
        return False, "Setup-Webserver Fehler"

    wifi_qr_payload = f"WIFI:T:WPA;S:{_escape_wifi_qr(HOTSPOT_SSID)};P:{_escape_wifi_qr(HOTSPOT_PASS)};;"
    qr_size = int(min(sw * 0.21, sh * 0.27))
    qr_wifi_surf = _build_qr_surface(wifi_qr_payload, qr_size)
    qr_url_surf = _build_qr_surface(setup_url, qr_size)

    if ser:
        try:
            ser.reset_input_buffer()
        except Exception:
            pass

    start_t = time.time()
    cancelled = False
    _cached_r_url = _cached_r_info1 = _cached_r_info2 = None
    try:
        while not creds_event.is_set():
            elapsed = time.time() - start_t
            remaining = max(0, HOTSPOT_TIMEOUT - int(elapsed))
            if remaining <= 0:
                cancelled = True
                break

            box_x, box_y, box_w, box_h = render_cyber_shell(
                screen, bg_img, header_img, role_font, "SERVICE-MODUS  •  WLAN-HOTSPOT SETUP"
            )

            col_gap = int(box_w * 0.04)
            col_w = int((box_w * 0.88 - col_gap) // 2)
            col_h = int(box_h * 0.68)
            col_y = box_y + int(box_h * 0.155)
            left_x = box_x + (box_w - (2 * col_w + col_gap)) // 2
            right_x = left_x + col_w + col_gap

            # Karte Links: Schritt 1 - Mit Hotspot verbinden
            pygame.draw.rect(screen, (10, 26, 40), (left_x, col_y, col_w, col_h), border_radius=10)
            pygame.draw.rect(screen, NEON_GREEN, (left_x, col_y, col_w, col_h), width=2, border_radius=10)
            l_title = sub_font.render("1. MIT HOTSPOT VERBINDEN", True, GOLD)
            screen.blit(l_title, (left_x + (col_w - l_title.get_width()) // 2, col_y + int(col_h * 0.05)))
            if qr_wifi_surf is not None:
                qw, qh = qr_wifi_surf.get_size()
                qx = left_x + (col_w - qw) // 2
                qy = col_y + int(col_h * 0.17)
                pygame.draw.rect(screen, NEON_GREEN, (qx - 3, qy - 3, qw + 6, qh + 6), 2, border_radius=5)
                screen.blit(qr_wifi_surf, (qx, qy))
            l_ssid = small_font.render(f"WLAN: {HOTSPOT_SSID}", True, WHITE)
            l_pass = small_font.render(f"Passwort: {HOTSPOT_PASS}", True, NEON_CYAN)
            screen.blit(l_ssid, (left_x + (col_w - l_ssid.get_width()) // 2, col_y + int(col_h * 0.77)))
            screen.blit(l_pass, (left_x + (col_w - l_pass.get_width()) // 2, col_y + int(col_h * 0.87)))

            # Karte Rechts: Schritt 2 - Browser öffnen & WLAN eingeben
            pygame.draw.rect(screen, (10, 26, 40), (right_x, col_y, col_w, col_h), border_radius=10)
            pygame.draw.rect(screen, NEON_CYAN, (right_x, col_y, col_w, col_h), width=2, border_radius=10)
            r_title = sub_font.render("2. SETUP-SEITE ÖFFNEN", True, GOLD)
            screen.blit(r_title, (right_x + (col_w - r_title.get_width()) // 2, col_y + int(col_h * 0.05)))
            if qr_url_surf is not None:
                qw, qh = qr_url_surf.get_size()
                qx = right_x + (col_w - qw) // 2
                qy = col_y + int(col_h * 0.17)
                pygame.draw.rect(screen, NEON_CYAN, (qx - 3, qy - 3, qw + 6, qh + 6), 2, border_radius=5)
                screen.blit(qr_url_surf, (qx, qy))
            if _cached_r_url is None:
                _cached_r_url = small_font.render(setup_url, True, NEON_GREEN)
                _cached_r_info1 = small_font.render("Nach der WLAN-Verbindung diesen Code scannen.", True, WHITE)
                _cached_r_info2 = small_font.render("Bei Problemen die mobilen Daten zeitweise deaktivieren.", True, WHITE)
                max_r_w = col_w - 20
                if _cached_r_info1.get_width() > max_r_w:
                    _cached_r_info1 = pygame.transform.smoothscale(_cached_r_info1, (max_r_w, max(10, int(_cached_r_info1.get_height() * (max_r_w / float(_cached_r_info1.get_width()))))))
                if _cached_r_info2.get_width() > max_r_w:
                    _cached_r_info2 = pygame.transform.smoothscale(_cached_r_info2, (max_r_w, max(10, int(_cached_r_info2.get_height() * (max_r_w / float(_cached_r_info2.get_width()))))))
            r_url, r_info1, r_info2 = _cached_r_url, _cached_r_info1, _cached_r_info2
            screen.blit(r_url, (right_x + (col_w - r_url.get_width()) // 2, col_y + int(col_h * 0.74)))
            screen.blit(r_info1, (right_x + (col_w - r_info1.get_width()) // 2, col_y + int(col_h * 0.83)))
            screen.blit(r_info2, (right_x + (col_w - r_info2.get_width()) // 2, col_y + int(col_h * 0.90)))

            mins, secs = divmod(remaining, 60)
            h_surf = small_font.render(
                f"Hotspot aktiv ({mins:02d}:{secs:02d})   |   SPIELERWECHSEL / ESC: Abbrechen & zurück",
                True, GOLD
            )
            screen.blit(h_surf, ((sw - h_surf.get_width()) // 2, box_y + box_h - int(box_h * 0.075)))

            pygame.display.flip()
            clock.tick(20)

            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    cancelled = True
                    break
                if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_p):
                    cancelled = True
                    break
            if cancelled:
                break

            if ser and getattr(ser, "in_waiting", 0) > 0:
                try:
                    line = ser.readline().decode("utf-8", "ignore").strip()
                    if line in ("BTN:PLAYER", "BTN:COMBO"):
                        cancelled = True
                        break
                except Exception:
                    pass
    finally:
        if httpd is not None:
            try:
                httpd.shutdown()
                httpd.server_close()
            except Exception:
                pass

    if creds_event.is_set() and creds["ssid"]:
        time.sleep(0.8)
        _draw_status(
            f"Verbinde mit '{creds['ssid']}'...",
            "Beende Hotspot, speichere Zugangsdaten und aktiviere 2,4 & 5 GHz...",
            color1=NEON_GREEN
        )
        _stop_hotspot_ap(reconnect_saved=False)
        ok = _connect_wifi_credentials(creds["ssid"], creds["password"])
        if ok:
            wd_state = getattr(pygame, "_vp2000_wifi_state", None)
            if isinstance(wd_state, dict):
                wd_state["gw_ok"] = None
                wd_state["status_note"] = ""
        if bg_stop is not None:
            try: bg_stop.clear()
            except Exception: pass
        if ok:
            return True, f"Verbunden mit {creds['ssid']}"
        return False, f"Gespeichert, aber Verbindung zu '{creds['ssid']}' fehlgeschlagen"

    _draw_status("Hotspot wird beendet...", "Stelle vorherige Netzwerkverbindung wieder her...")
    _stop_hotspot_ap(reconnect_saved=True)
    if bg_stop is not None:
        try: bg_stop.clear()
        except Exception: pass
    return False, "Hotspot-Setup abgebrochen"


def _is_valid_intel_hex(hex_path):
    """Prüft, ob die heruntergeladene Datei eine gültige Intel-HEX-Datei (inkl. EOF-Record) ist."""
    try:
        has_eof = False
        line_count = 0
        with open(hex_path, "r", encoding="ascii") as f:
            for raw_line in f:
                line = raw_line.strip()
                if not line:
                    continue
                if not line.startswith(":") or len(line) < 11:
                    return False
                int(line[1:], 16)
                line_count += 1
                if line.upper() == ":00000001FF":
                    has_eof = True
        return has_eof and line_count >= 5
    except Exception:
        return False


def _detect_arduino_port():
    """Ermittelt den aktiven seriellen Port des Arduino Mega."""
    ard_info = getattr(pygame, "_vp2000_arduino_info", None) or {}
    port = str(ard_info.get("port") or "").strip()
    if port and os.path.exists(port):
        return port
    for cand in sorted(glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*")):
        if os.path.exists(cand):
            return cand
    return ""


def do_arduino_update(screen, bg_img, header_img, role_font, font, sub_font, small_font, sw, sh, ser, display, branch):
    """Lädt die vorkompilierte Arduino-Firmware (.hex + SHA256) von GitHub und flasht den Mega 2560 via avrdude."""
    GOLD = (255, 205, 45)
    NEON_GREEN = (0, 255, 157)
    NEON_CYAN = (0, 216, 255)
    NEON_RED = (255, 56, 76)
    WHITE = (255, 255, 255)

    branch = branch if branch in ("stable", "main") else "stable"
    log_lines = [
        f"=== VisionPi2000 Arduino-Firmware-Update gestartet ({time.strftime('%Y-%m-%d %H:%M:%S')}) | Branch: {branch} ==="
    ]

    def _fit_txt(surf, max_w):
        if surf.get_width() > max_w and max_w > 20:
            new_h = max(10, int(surf.get_height() * (max_w / float(surf.get_width()))))
            return pygame.transform.smoothscale(surf, (int(max_w), new_h))
        return surf

    def _draw_stage(line1, line2, color1=GOLD, color2=NEON_CYAN):
        box_x, box_y, box_w, box_h = render_cyber_shell(
            screen, bg_img, header_img, role_font, f"ARDUINO-UPDATE  •  BRANCH: {branch.upper()}"
        )
        m1 = _fit_txt(font.render(line1, True, color1), box_w - 48)
        m2 = _fit_txt(sub_font.render(line2, True, color2), box_w - 48)
        screen.blit(m1, ((sw - m1.get_width()) // 2, box_y + int(box_h * 0.38)))
        screen.blit(m2, ((sw - m2.get_width()) // 2, box_y + int(box_h * 0.52)))
        pygame.display.flip()
        pygame.event.pump()

    # 1. Prüfen ob avrdude installiert ist
    avrdude_bin = _find_bin("avrdude")
    if not (os.path.isfile(avrdude_bin) and os.access(avrdude_bin, os.X_OK)):
        log_lines.append("FEHLER: avrdude nicht gefunden.")
        _write_wps_log(log_lines, "arduino_update_log.txt")
        _draw_stage(
            "avrdude ist auf diesem Pi noch nicht installiert!",
            "Bitte zuerst ein System-Update (Online via GitHub) ausführen.",
            color1=NEON_RED, color2=GOLD
        )
        time.sleep(4.0)
        return False

    # 2. Aktiven Arduino-Port bestimmen
    port = _detect_arduino_port()
    if not port:
        log_lines.append("FEHLER: Kein Arduino-Port (/dev/ttyUSB* / /dev/ttyACM*) gefunden.")
        _write_wps_log(log_lines, "arduino_update_log.txt")
        _draw_stage(
            "Kein Arduino Mega am USB-Port gefunden!",
            "Bitte USB-Verbindung prüfen und erneut versuchen.",
            color1=NEON_RED, color2=GOLD
        )
        time.sleep(3.5)
        return False

    base_url = f"https://raw.githubusercontent.com/muessio/VisionPi2000/{branch}/Arduino_Mega/build"
    meta_url = f"{base_url}/arduino_version.json"
    meta_path = "/tmp/arduino_version.json"
    hex_path = "/tmp/arduino_fw.hex"

    # 3. Metadaten (Version & SHA256) laden
    _draw_stage(
        f"Prüfe Arduino-Firmware auf GitHub ({branch})...",
        f"Port: {port}  •  Lade Versions- und Prüfsummendaten..."
    )
    try:
        r_meta = subprocess.run(
            ["curl", "-fSL", "--proto", "=https", "--connect-timeout", "10", "--max-time", "20", meta_url, "-o", meta_path],
            capture_output=True, text=True, timeout=25
        )
        if r_meta.returncode != 0 or not os.path.exists(meta_path):
            raise RuntimeError((r_meta.stderr or "Download fehlgeschlagen").strip()[:140])
        with open(meta_path, "r", encoding="utf-8") as f:
            meta = json.load(f)
        target_ver = str(meta.get("version") or "unbekannt").strip()
        expected_sha = str(meta.get("sha256") or "").strip().lower()
        hex_file = str(meta.get("file") or "VisionPi2000.hex").strip()
        if not expected_sha or len(expected_sha) != 64:
            raise RuntimeError("Ungültige SHA256-Prüfsumme in arduino_version.json")
        log_lines.append(f"Metadaten geladen: version={target_ver}, file={hex_file}, sha256={expected_sha}")
    except Exception as e:
        log_lines.append(f"FEHLER bei arduino_version.json: {e}")
        _write_wps_log(log_lines, "arduino_update_log.txt")
        _draw_stage(
            "Arduino-Firmware-Info konnte nicht geladen werden!",
            f"Prüfe Internetverbindung / GitHub-Build ({str(e)[:70]})",
            color1=NEON_RED, color2=GOLD
        )
        time.sleep(4.0)
        return False

    # 4. Kompilierte .hex-Datei in den RAM (/tmp) herunterladen
    hex_url = f"{base_url}/{hex_file}"
    _draw_stage(
        f"Lade Arduino-Firmware v{target_ver} herunter...",
        "Prüfe SHA256-Hash & Intel-HEX-Integrität im RAM..."
    )
    try:
        r_hex = subprocess.run(
            ["curl", "-fSL", "--proto", "=https", "--connect-timeout", "10", "--max-time", "30", hex_url, "-o", hex_path],
            capture_output=True, text=True, timeout=35
        )
        if r_hex.returncode != 0 or not os.path.exists(hex_path):
            raise RuntimeError((r_hex.stderr or "HEX-Download fehlgeschlagen").strip()[:140])

        with open(hex_path, "rb") as f:
            actual_sha = hashlib.sha256(f.read()).hexdigest().lower()

        if actual_sha != expected_sha:
            raise RuntimeError(f"SHA256-Abweichung! Erwartet {expected_sha[:12]}, erhalten {actual_sha[:12]}")

        if not _is_valid_intel_hex(hex_path):
            raise RuntimeError("Datei ist kein gültiges Intel-HEX-Format!")

        log_lines.append(f"HEX-Datei geprüft: OK ({os.path.getsize(hex_path)} Bytes, SHA256 verifiziert)")
    except Exception as e:
        log_lines.append(f"FEHLER bei HEX-Prüfung: {e}")
        _write_wps_log(log_lines, "arduino_update_log.txt")
        _draw_stage(
            "Download- oder Integritätsprüfung fehlgeschlagen!",
            str(e)[:85],
            color1=NEON_RED, color2=GOLD
        )
        time.sleep(4.0)
        return False

    # 5. Seriellen Port exklusiv für avrdude freigeben
    _draw_stage(
        f"Flashe Arduino Mega 2560 auf v{target_ver}...",
        "NICHT AUSSCHALTEN! Vorgang dauert ca. 6–10 Sekunden (inkl. Verify)...",
        color1=NEON_GREEN, color2=GOLD
    )

    if display:
        try:
            display.clear_all()
        except Exception:
            pass
    if ser:
        try:
            ser.write(b"LAMP:START:0\n")
            ser.write(b"LAMP:PLAYER:0\n")
            ser.flush()
        except Exception:
            pass
        try:
            ser.close()
        except Exception:
            pass
    if display and hasattr(display, "ser"):
        try:
            display.ser = None
        except Exception:
            pass

    time.sleep(0.6)

    # 6. Flash-Vorgang über avrdude (STK500v2 / wiring Bootloader @ 115200 Baud)
    cmd = [
        avrdude_bin, "-v", "-p", "atmega2560", "-c", "wiring",
        "-P", port, "-b", "115200", "-D",
        "-U", f"flash:w:{hex_path}:i"
    ]
    log_lines.append("Starte avrdude: " + " ".join(cmd))

    flash_ok = False
    err_hint = ""
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        out_all = ((res.stdout or "") + "\n" + (res.stderr or "")).strip()
        log_lines.append(f"avrdude Exit-Code: {res.returncode}")
        if out_all:
            log_lines.extend(out_all.splitlines()[-40:])
        if res.returncode == 0:
            flash_ok = True
        else:
            err_lines = [l.strip() for l in out_all.splitlines() if l.strip()]
            err_hint = err_lines[-1][:85] if err_lines else f"Exit-Code {res.returncode}"
    except Exception as e:
        log_lines.append(f"avrdude Exception: {e}")
        err_hint = str(e)[:85]

    try:
        os.remove(hex_path)
        os.remove(meta_path)
    except Exception:
        pass

    _write_wps_log(log_lines, "arduino_update_log.txt")

    if flash_ok:
        _draw_stage(
            f"Arduino Mega erfolgreich auf v{target_ver} aktualisiert!",
            "Starte VisionPi2000 neu, um die neue Firmware zu verbinden...",
            color1=NEON_GREEN, color2=WHITE
        )
        time.sleep(2.5)
    else:
        _draw_stage(
            "Arduino-Flash fehlgeschlagen (siehe arduino_update_log.txt)!",
            f"{err_hint}  •  Starte VisionPi2000 neu...",
            color1=NEON_RED, color2=GOLD
        )
        time.sleep(4.5)

    # Da der serielle Port geschlossen wurde, Python sauber neu starten
    pygame.quit()
    os.execv(sys.executable, ['python3'] + sys.argv)


def do_online_update(screen, bg_img, header_img, role_font, font, sub_font, sw, sh, ser, branch):
    GOLD = (255, 205, 45)
    NEON_GREEN = (0, 255, 157)

    # Strikte Branch-Whitelist gegen fehlerhafte oder manipulierte settings.json
    branch = branch if branch in ("stable", "main") else "stable"

    boot_dir = get_boot_dir()
    log_file = os.path.join(boot_dir, "update_log.txt")
    
    box_x, box_y, box_w, box_h = render_cyber_shell(
        screen, bg_img, header_img, role_font, f"SYSTEM-UPDATE  •  BRANCH: {branch.upper()}"
    )
    info1 = font.render(f"Online-Update von Branch '{branch}' wird gestartet...", True, NEON_GREEN)
    info2 = sub_font.render("Bitte den Automaten NICHT ausschalten! Neustart erfolgt automatisch.", True, GOLD)
    screen.blit(info1, ((sw - info1.get_width()) // 2, box_y + int(box_h * 0.38)))
    screen.blit(info2, ((sw - info2.get_width()) // 2, box_y + int(box_h * 0.50)))
    pygame.display.flip()
    time.sleep(1.5)

    if ser:
        try:
            ser.write(b"LAMP:START:2\n")
            ser.write(b"LAMP:PLAYER:2\n")
            ser.flush()
        except Exception:
            pass

    pygame.quit()

    # Boot-Partition kurzzeitig schreibbar machen, damit update_log.txt zuverlässig gespeichert wird
    if boot_dir != ".":
        run_sudo(f'mount -o remount,rw {boot_dir}')

    update_url = f"https://raw.githubusercontent.com/muessio/VisionPi2000/{branch}/Pi_Setup/Update.sh"
    bash_script = (
        f'set -o pipefail; '
        f'{{ '
        f'echo "=== VisionPi2000 Online-Update gestartet ($(date)) | Branch: {branch} ==="; '
        f'curl -fSL --proto "=https" --connect-timeout 15 --max-time 60 --retry 3 --retry-delay 2 '
        f'"{update_url}" -o /tmp/Update.sh '
        f'&& sudo bash /tmp/Update.sh "{branch}"; '
        f'}} 2>&1 | sudo tee "{log_file}" >/dev/null'
    )

    subprocess.run(["bash", "-c", bash_script], check=False)

    # Wenn wir hier ankommen, hat Update.sh keinen Reboot ausgelöst (z. B. Netzwerk-/Download-Fehler):
    # Boot-Partition sauber wieder verriegeln und Hauptmenü neu starten statt im schwarzen Bildschirm hängen zu bleiben!
    if boot_dir != ".":
        run_sudo('sync')
        run_sudo(f'mount -o remount,ro {boot_dir}')

    os.execv(sys.executable, ['python3'] + sys.argv)


def run_game(screen, ser, display, players, game_name, option_name, mode_name):
    clock = pygame.time.Clock()
    sw, sh = screen.get_width(), screen.get_height()
    
    role_font = pygame.font.SysFont("arial", int(sh * 0.028), bold=True)
    font = pygame.font.SysFont("arial", int(sh * 0.026), bold=True)
    sub_font = pygame.font.SysFont("arial", int(sh * 0.022), bold=True)
    small_font = pygame.font.SysFont("arial", int(sh * 0.019), bold=True)
    big_font = pygame.font.SysFont("arial", int(sh * 0.042), bold=True)
    giant_font = pygame.font.SysFont("arial", int(sh * 0.095), bold=True)
    
    GOLD = (255, 205, 45)
    WHITE = (255, 255, 255)
    NEON_GREEN = (0, 255, 157)
    NEON_CYAN = (0, 216, 255)
    NEON_RED = (255, 56, 76)
    
    current_settings = load_settings()
    if not hasattr(pygame, "_vp2000_cache"):
        pygame._vp2000_cache = {}
    _cache = pygame._vp2000_cache
    is_16_9 = str(current_settings.get("format", "4:3")).startswith("16:9") or ((sw / float(sh)) > 1.5)
    bg_key = f"bg_{sw}_{sh}_{is_16_9}"
    bg_img = _cache.get(bg_key)
    if bg_img is None:
        bg_candidates = ["background_16_9.jpg", "background_16_9.png", "background_16_9.PNG"] if is_16_9 else ["background.jpg", "background.png", "Background.png", "background.PNG"]
        bg_file = find_image_file(bg_candidates)
        if bg_file:
            try:
                raw_bg = pygame.image.load(bg_file).convert()
                bg_img = pygame.transform.scale(raw_bg, (sw, sh))
                darker = pygame.Surface((sw, sh))
                darker.set_alpha(165)
                darker.fill((4, 12, 20))
                bg_img.blit(darker, (0, 0))
                _cache[bg_key] = bg_img
            except Exception:
                pass

    hdr_key = f"header_18_{sh}"
    header_img = _cache.get(hdr_key)
    if header_img is None:
        header_file = find_image_file(["header.png", "Header.png", "HEADER.png"])
        if header_file:
            try:
                raw_h = pygame.image.load(header_file).convert_alpha()
                header_h = int(sh * 0.18)
                header_w = int(raw_h.get_width() * (header_h / raw_h.get_height()))
                header_img = pygame.transform.smoothscale(raw_h, (header_w, header_h))
                _cache[hdr_key] = header_img
            except Exception:
                pass

    def draw_centered(surf, y):
        screen.blit(surf, ((sw - surf.get_width()) // 2, y))

    running = True

    if option_name == "Einstellungen & Update":
        settings = load_settings()
        old_format = settings.get("format", "4:3")
        old_mapper = settings.get("mapper", "display_mapper_Vision_Dart").replace(".py", "")
        old_branch = settings.get("branch", "stable")
        old_ir = bool(settings.get("ir_enabled", True))
        settings["ir_enabled"] = old_ir
        old_piezo = bool(settings.get("piezo_enabled", True))
        settings["piezo_enabled"] = old_piezo
        
        available_formats = ["4:3", "16:9_720", "16:9"]
        available_mappers = get_available_mappers()
        available_branches = ["stable", "main"]
        
        if not settings.get("branch") or settings["branch"] not in available_branches:
            settings["branch"] = "stable"
            
        if not settings["mapper"].endswith(".py"): settings["mapper"] += ".py"
        
        if settings["format"] not in available_formats: settings["format"] = available_formats[0]
        if settings["mapper"] not in available_mappers: settings["mapper"] = available_mappers[0] if available_mappers else "display_mapper_Vision_Dart.py"
            
        menu_items = [
            ("Bildschirmformat (Auflösung)", "format"),
            ("Hardware Display-Mapper", "mapper"),
            ("IR-Sensor (Spielerwechsel-Erkennung)", "ir"),
            ("Piezo-Sensor (Fehlwurf-Erkennung)", "piezo"),
            ("GitHub Update-Kanal (Branch)", "branch"),
            ("System-Update (Online via GitHub)", "update"),
            ("Arduino-Firmware (Online via GitHub)", "arduino_update")
        ]
        avrdude_bin_chk = _find_bin("avrdude")
        has_avrdude = os.path.isfile(avrdude_bin_chk) and os.access(avrdude_bin_chk, os.X_OK)
        sel_item = 0
        if display:
            try: display.clear_all()
            except Exception: pass
        
        if ser:
            try: 
                ser.write(b"LAMP:START:1\n")
                ser.write(b"LAMP:PLAYER:1\n")
                ser.flush()
            except Exception:
                pass

        while running:
            raw_data = None
            if ser and ser.in_waiting > 0:
                try: raw_data = ser.readline().decode('utf-8', 'ignore').strip()
                except Exception: pass
                    
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                    running = False
                elif ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_r: raw_data = "BTN:RED"
                    elif ev.key == pygame.K_b: raw_data = "BTN:BLUE"
                    elif ev.key == pygame.K_p: raw_data = "BTN:PLAYER"

            if raw_data:
                if raw_data in ["BTN:PLAYER", "BTN:COMBO"]:
                    running = False
                elif raw_data == "BTN:RED":
                    sel_item = (sel_item + 1) % len(menu_items)
                elif raw_data == "BTN:BLUE":
                    if sel_item == 0:
                        settings["format"] = available_formats[(available_formats.index(settings["format"]) + 1) % len(available_formats)]
                    elif sel_item == 1:
                        settings["mapper"] = available_mappers[(available_mappers.index(settings["mapper"]) + 1) % len(available_mappers)]
                    elif sel_item == 2:
                        settings["ir_enabled"] = not bool(settings.get("ir_enabled", True))
                        if ser:
                            try:
                                if hasattr(ser, "set_ir_enabled"):
                                    ser.set_ir_enabled(settings["ir_enabled"])
                                else:
                                    ser.write(b"IR:ON\n" if settings["ir_enabled"] else b"IR:OFF\n")
                                    ser.flush()
                            except Exception:
                                pass
                        save_settings(settings)
                    elif sel_item == 3:
                        settings["piezo_enabled"] = not bool(settings.get("piezo_enabled", True))
                        if ser:
                            try:
                                if hasattr(ser, "set_piezo_enabled"):
                                    ser.set_piezo_enabled(settings["piezo_enabled"])
                                else:
                                    ser.write(b"PIEZO:ON\n" if settings["piezo_enabled"] else b"PIEZO:OFF\n")
                                    ser.flush()
                            except Exception:
                                pass
                        save_settings(settings)
                    elif sel_item == 4:
                        settings["branch"] = available_branches[(available_branches.index(settings["branch"]) + 1) % len(available_branches)]
                    elif sel_item == 5:
                        save_settings(settings)
                        do_online_update(screen, bg_img, header_img, role_font, font, sub_font, sw, sh, ser, settings["branch"])
                    elif sel_item == 6:
                        save_settings(settings)
                        do_arduino_update(
                            screen, bg_img, header_img, role_font,
                            font, sub_font, small_font, sw, sh,
                            ser, display, settings["branch"]
                        )
            
            box_x, box_y, box_w, box_h = render_cyber_shell(
                screen, bg_img, header_img, role_font, "SERVICE-MENÜ  •  SYSTEM-EINSTELLUNGEN & ONLINE-UPDATE"
            )
            
            card_w = int(box_w * 0.88)
            card_x = box_x + (box_w - card_w) // 2
            start_y = box_y + int(box_h * 0.142)
            slot_h = int(box_h * 0.104)
            ard_info_menu = getattr(pygame, "_vp2000_arduino_info", None) or {}
            ard_conn_menu = bool(ard_info_menu.get("connected"))
            ard_ver_menu = str(ard_info_menu.get("version") or "")

            for i, (label_txt, key_id) in enumerate(menu_items):
                is_sel = (i == sel_item)
                cy = start_y + i * slot_h
                ch = slot_h - 10

                if key_id == "format":
                    if settings['format'] == '16:9':
                        val_str = "16:9  (1920x1080 Full-HD)"
                    elif settings['format'] == '16:9_720':
                        val_str = "16:9  (1280x720 HD)"
                    else:
                        val_str = "4:3  (1024x768 Klassik)"
                elif key_id == "mapper":
                    val_str = settings["mapper"].replace(".py", "")
                elif key_id == "branch":
                    val_str = f"{settings['branch'].upper()}  ({'Empfohlene Release-Version' if settings['branch'] == 'stable' else 'Entwickler-Testversion'})"
                elif key_id == "ir":
                    val_str = "AKTIV (AN)" if settings.get("ir_enabled", True) else "DEAKTIVIERT (AUS)"
                elif key_id == "piezo":
                    val_str = "AKTIV (AN)" if settings.get("piezo_enabled", True) else "DEAKTIVIERT (AUS)"
                elif key_id == "arduino_update":
                    if not has_avrdude:
                        val_str = "avrdude fehlt (erst System-Update)"
                    elif not ard_conn_menu:
                        val_str = "Arduino nicht verbunden"
                    else:
                        ver_lbl = f"v{ard_ver_menu}" if ard_ver_menu else "< v1.7.1"
                        val_str = f"Aktuell: {ver_lbl}  •  [ BLAU: FLASHEN ]"
                else:
                    val_str = "[ BLAUE TASTE DRÜCKEN ZUM STARTEN ]"

                is_action_item = key_id in ("update", "arduino_update")
                bg_c = (14, 52, 44) if is_sel else (10, 24, 38)
                border_c = NEON_GREEN if is_sel else (40, 75, 95)
                if is_action_item and is_sel:
                    border_c = GOLD
                    bg_c = (48, 38, 12)

                pygame.draw.rect(screen, bg_c, (card_x, cy, card_w, ch), border_radius=10)
                pygame.draw.rect(screen, border_c, (card_x, cy, card_w, ch), width=3 if is_sel else 2, border_radius=10)

                prefix = "▶  " if is_sel else "    "
                lbl_surf = font.render(f"{prefix}{label_txt}", True, GOLD if is_sel else (190, 205, 215))
                if key_id == "arduino_update" and (not has_avrdude or not ard_conn_menu):
                    val_col = NEON_RED if not ard_conn_menu else GOLD
                else:
                    val_col = NEON_GREEN if (is_sel and not is_action_item) else (GOLD if is_action_item else NEON_CYAN)
                val_surf = font.render(val_str, True, val_col)
                max_val_w = max(120, card_w - lbl_surf.get_width() - 60)
                if val_surf.get_width() > max_val_w:
                    new_vh = max(10, int(val_surf.get_height() * (max_val_w / float(val_surf.get_width()))))
                    val_surf = pygame.transform.smoothscale(val_surf, (int(max_val_w), new_vh))

                screen.blit(lbl_surf, (card_x + 22, cy + (ch - lbl_surf.get_height()) // 2))
                screen.blit(val_surf, (card_x + card_w - val_surf.get_width() - 24, cy + (ch - val_surf.get_height()) // 2))
                
            hint_str = "ROT: Punkt wählen   |   BLAU: Wert ändern / Update starten   |   SPIELERWECHSEL: Speichern & Zurück"
            h_surf = sub_font.render(hint_str, True, GOLD)
            draw_centered(h_surf, box_y + box_h - int(box_h * 0.075))

            pygame.display.flip()
            clock.tick(30)
            
        settings["mapper"] = settings["mapper"].replace(".py", "")
        
        if bool(settings.get("ir_enabled", True)) != old_ir and ser:
            try:
                if hasattr(ser, "set_ir_enabled"):
                    ser.set_ir_enabled(settings.get("ir_enabled", True))
                else:
                    ser.write(b"IR:ON\n" if settings.get("ir_enabled", True) else b"IR:OFF\n")
                    ser.flush()
            except Exception:
                pass
        if bool(settings.get("piezo_enabled", True)) != old_piezo and ser:
            try:
                if hasattr(ser, "set_piezo_enabled"):
                    ser.set_piezo_enabled(settings.get("piezo_enabled", True))
                else:
                    ser.write(b"PIEZO:ON\n" if settings.get("piezo_enabled", True) else b"PIEZO:OFF\n")
                    ser.flush()
            except Exception:
                pass
        if settings["format"] != old_format or settings["mapper"] != old_mapper or settings.get("branch") != old_branch:
            save_settings(settings)
            pygame.quit()
            os.execv(sys.executable, ['python3'] + sys.argv)
        elif bool(settings.get("ir_enabled", True)) != old_ir or bool(settings.get("piezo_enabled", True)) != old_piezo:
            save_settings(settings)

    elif option_name in ("WLAN & Einrichtung", "WLAN & WPS", "WLAN-Hotspot (Setup)"):
        net_info = get_network_details()
        prev_net_stats = net_info["stats"]
        last_net_refresh = time.time()
        action_msg = ""
        action_ok = None
        speedtest_msg = "GRAUE TASTE: Netto-Speedtest starten"
        saved_ssid = load_settings().get("wifi_ssid", "") or "Keine SSID in settings.json hinterlegt"

        def _fit_surf(surf, max_w):
            if surf.get_width() > max_w and max_w > 20:
                new_h = max(10, int(surf.get_height() * (max_w / float(surf.get_width()))))
                return pygame.transform.smoothscale(surf, (int(max_w), new_h))
            return surf

        def _proto_colors(level):
            if level == "wpa3":
                return NEON_GREEN, (10, 56, 38)
            if level in ("wpa2", "lan"):
                return NEON_CYAN, (10, 42, 58)
            if level == "wpa":
                return GOLD, (52, 42, 10)
            return NEON_RED, (56, 16, 22)

        def _set_wifi_lamps():
            if ser:
                try:
                    ser.write(b"LAMP:START:1\n")
                    ser.write(b"LAMP:PLAYER:1\n")
                    ser.flush()
                except Exception:
                    pass

        if display:
            try: display.clear_all()
            except Exception: pass
        _set_wifi_lamps()

        while running:
            raw_data = None
            if ser and ser.in_waiting > 0:
                try: raw_data = ser.readline().decode('utf-8', 'ignore').strip()
                except Exception: pass

            for ev in pygame.event.get():
                if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                    running = False
                elif ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_r: raw_data = "BTN:RED"
                    elif ev.key == pygame.K_b: raw_data = "BTN:BLUE"
                    elif ev.key == pygame.K_g: raw_data = "BTN:GREY"
                    elif ev.key == pygame.K_p: raw_data = "BTN:PLAYER"

            if raw_data:
                if raw_data in ["BTN:PLAYER", "BTN:COMBO"]:
                    running = False
                elif raw_data == "BTN:RED":
                    success = do_wps_connect(screen, bg_img, header_img, role_font, font, sub_font, sw, sh)
                    net_info = get_network_details()
                    prev_net_stats = net_info["stats"]
                    last_net_refresh = time.time()
                    saved_ssid = load_settings().get("wifi_ssid", "") or "Keine SSID in settings.json hinterlegt"
                    speedtest_msg = "GRAUE TASTE: Netto-Speedtest starten"
                    if success:
                        proto_txt = net_info.get("protocol") or "WLAN"
                        action_msg = f"WPS erfolgreich gekoppelt  •  Aktives Protokoll: {proto_txt}"
                        action_ok = True
                    else:
                        action_msg = "WPS-Zeitüberschreitung / Kopplung fehlgeschlagen"
                        action_ok = False
                    if ser:
                        try: ser.reset_input_buffer()
                        except Exception: pass
                    pygame.event.clear()
                    _set_wifi_lamps()
                elif raw_data == "BTN:BLUE":
                    if ser:
                        try:
                            ser.write(b"LAMP:START:0\n")
                            ser.write(b"LAMP:PLAYER:1\n")
                            ser.flush()
                        except Exception:
                            pass
                    hs_ok, hs_msg = do_hotspot_setup(
                        screen, bg_img, header_img, role_font,
                        font, sub_font, small_font, sw, sh, ser, clock
                    )
                    net_info = get_network_details()
                    prev_net_stats = net_info["stats"]
                    last_net_refresh = time.time()
                    saved_ssid = load_settings().get("wifi_ssid", "") or "Keine SSID in settings.json hinterlegt"
                    speedtest_msg = "GRAUE TASTE: Netto-Speedtest starten"
                    if hs_ok:
                        proto_txt = net_info.get("protocol") or "WLAN"
                        action_msg = f"{hs_msg}  •  Aktives Protokoll: {proto_txt}"
                        action_ok = True
                    else:
                        action_msg = hs_msg
                        action_ok = False
                    if ser:
                        try: ser.reset_input_buffer()
                        except Exception: pass
                    pygame.event.clear()
                    _set_wifi_lamps()
                elif raw_data == "BTN:GREY":
                    if net_info["connected"]:
                        speedtest_msg = do_speedtest(screen, bg_img, header_img, role_font, font, sub_font, sw, sh)
                    else:
                        speedtest_msg = "Speedtest nicht möglich (nicht verbunden)"
                    net_info = get_network_details(prev_net_stats)
                    prev_net_stats = net_info["stats"]
                    last_net_refresh = time.time()
                    if ser:
                        try: ser.reset_input_buffer()
                        except Exception: pass
                    pygame.event.clear()

            # Automatisches Live-Update alle 2,5 Sekunden (ohne blockierenden Scan)
            if time.time() - last_net_refresh >= 2.5:
                net_info = get_network_details(prev_net_stats)
                prev_net_stats = net_info["stats"]
                last_net_refresh = time.time()

            box_x, box_y, box_w, box_h = render_cyber_shell(
                screen, bg_img, header_img, role_font, "SERVICE-MENÜ  •  WLAN & EINRICHTUNG"
            )

            card_w = int(box_w * 0.88)
            card_x = box_x + (box_w - card_w) // 2
            wd_state = getattr(pygame, "_vp2000_wifi_state", None) or {}
            has_lan = bool(net_info.get("lan_connected"))
            is_zombie = bool(net_info["connected"] and net_info.get("iface") == "wlan0" and wd_state.get("gw_ok") is False and not has_lan)
            is_connected = net_info["connected"] and not is_zombie

            # Karte 1: Aktueller Verbindungsstatus inkl. Protokoll-Badge (WPA / WPA2 / WPA3), Funkdaten & Live-Traffic
            c1_y = box_y + int(box_h * 0.145)
            c1_h = int(box_h * 0.365)
            c1_bg = (12, 46, 38) if is_connected else ((50, 36, 12) if is_zombie else (42, 16, 22))
            c1_bd = NEON_GREEN if is_connected else (GOLD if is_zombie else NEON_RED)
            pygame.draw.rect(screen, c1_bg, (card_x, c1_y, card_w, c1_h), border_radius=10)
            pygame.draw.rect(screen, c1_bd, (card_x, c1_y, card_w, c1_h), width=2, border_radius=10)

            s_lbl = _fit_surf(small_font.render("AKTUELLER NETZWERK- & STREAM-STATUS (PORT 8080)", True, GOLD), card_w - 28)
            headline_disp = (
                f"Router nicht erreichbar ({net_info.get('ssid', 'WLAN')})  •  {wd_state.get('status_note') or 'Watchdog prüft...'}"
                if is_zombie else net_info["headline"]
            )
            s_val = _fit_surf(font.render(headline_disp, True, NEON_GREEN if is_connected else (GOLD if is_zombie else NEON_RED)), card_w - 28)
            screen.blit(s_lbl, ((sw - s_lbl.get_width()) // 2, c1_y + int(c1_h * 0.07)))
            screen.blit(s_val, ((sw - s_val.get_width()) // 2, c1_y + int(c1_h * 0.24)))

            # Protokoll-Badge + Frequenzband/Link/Signal sauber in einer Zeile zentriert
            row3_y = c1_y + int(c1_h * 0.48)
            if is_connected and net_info.get("protocol"):
                p_col, p_bg = _proto_colors(net_info.get("protocol_level", "wpa2"))
                p_txt = small_font.render(f"Protokoll: {net_info['protocol']}", True, p_col)
                pad_x, pad_y = 12, 4
                pill_w = p_txt.get_width() + 2 * pad_x
                pill_h = p_txt.get_height() + 2 * pad_y
                det_max_w = max(120, card_w - pill_w - 48)
                s_det = _fit_surf(small_font.render(f"•   {net_info['details']}", True, NEON_CYAN), det_max_w)
                total_w = pill_w + 14 + s_det.get_width()
                start_x = (sw - total_w) // 2
                pygame.draw.rect(screen, p_bg, (start_x, row3_y, pill_w, pill_h), border_radius=7)
                pygame.draw.rect(screen, p_col, (start_x, row3_y, pill_w, pill_h), width=2, border_radius=7)
                screen.blit(p_txt, (start_x + pad_x, row3_y + pad_y))
                screen.blit(s_det, (start_x + pill_w + 14, row3_y + (pill_h - s_det.get_height()) // 2))
            else:
                s_det = _fit_surf(sub_font.render(net_info["details"], True, (200, 150, 155)), card_w - 28)
                screen.blit(s_det, ((sw - s_det.get_width()) // 2, row3_y + 2))

            s_spd_txt = f"{net_info['traffic']}   |   {speedtest_msg}" if is_connected else speedtest_msg
            s_spd_col = GOLD if "Speedtest:" in speedtest_msg else WHITE
            s_spd = _fit_surf(small_font.render(s_spd_txt, True, s_spd_col), card_w - 28)
            screen.blit(s_spd, ((sw - s_spd.get_width()) // 2, c1_y + int(c1_h * 0.76)))

            # Mittlere Leiste: Kopplungs-Ergebnis oder dauerhaft gespeichertes WLAN
            c2_y = box_y + int(box_h * 0.530)
            c2_h = int(box_h * 0.095)
            if action_msg:
                bar_bg = (12, 48, 36) if action_ok else (48, 18, 22)
                bar_bd = NEON_GREEN if action_ok else NEON_RED
                bar_txt = action_msg
                bar_col = NEON_GREEN if action_ok else GOLD
            else:
                bar_bg = (10, 24, 38)
                bar_bd = (55, 95, 115)
                bar_txt = f"Gespeichertes WLAN (settings.json):  {saved_ssid}"
                bar_col = (210, 225, 235)
            pygame.draw.rect(screen, bar_bg, (card_x, c2_y, card_w, c2_h), border_radius=8)
            pygame.draw.rect(screen, bar_bd, (card_x, c2_y, card_w, c2_h), width=2, border_radius=8)
            c2_surf = _fit_surf(small_font.render(bar_txt, True, bar_col), card_w - 28)
            screen.blit(c2_surf, ((sw - c2_surf.get_width()) // 2, c2_y + (c2_h - c2_surf.get_height()) // 2))

            # Untere Aktions-Karten: Links WPS (Rot), Rechts Hotspot-Setup (Blau)
            c3_y = box_y + int(box_h * 0.648)
            c3_h = int(box_h * 0.242)
            act_gap = int(card_w * 0.03)
            act_w = (card_w - act_gap) // 2
            left_x = card_x
            right_x = card_x + act_w + act_gap

            # Karte Links: ROT = WPS-Kopplung
            pygame.draw.rect(screen, (46, 16, 24), (left_x, c3_y, act_w, c3_h), border_radius=10)
            pygame.draw.rect(screen, NEON_RED, (left_x, c3_y, act_w, c3_h), width=2, border_radius=10)
            l_head = _fit_surf(sub_font.render("[ ROTE TASTE ]  WPS-KOPPLUNG", True, GOLD), act_w - 22)
            l_t1 = _fit_surf(small_font.render("Automatisch per Router-Taste", True, WHITE), act_w - 22)
            l_t2 = _fit_surf(small_font.render("Schnell für WPA2-Router (2,4 GHz)", True, (195, 210, 220)), act_w - 22)
            screen.blit(l_head, (left_x + (act_w - l_head.get_width()) // 2, c3_y + int(c3_h * 0.14)))
            screen.blit(l_t1, (left_x + (act_w - l_t1.get_width()) // 2, c3_y + int(c3_h * 0.46)))
            screen.blit(l_t2, (left_x + (act_w - l_t2.get_width()) // 2, c3_y + int(c3_h * 0.70)))

            # Karte Rechts: BLAU = Hotspot-Setup
            pygame.draw.rect(screen, (10, 32, 54), (right_x, c3_y, act_w, c3_h), border_radius=10)
            pygame.draw.rect(screen, NEON_CYAN, (right_x, c3_y, act_w, c3_h), width=2, border_radius=10)
            r_head = _fit_surf(sub_font.render("[ BLAUE TASTE ]  HOTSPOT-SETUP", True, NEON_CYAN), act_w - 22)
            r_t1 = _fit_surf(small_font.render("Einrichtung per Smartphone & QR-Code", True, WHITE), act_w - 22)
            r_t2 = _fit_surf(small_font.render("Unterstützt WPA2 & WPA3-Only", True, (195, 210, 220)), act_w - 22)
            screen.blit(r_head, (right_x + (act_w - r_head.get_width()) // 2, c3_y + int(c3_h * 0.14)))
            screen.blit(r_t1, (right_x + (act_w - r_t1.get_width()) // 2, c3_y + int(c3_h * 0.46)))
            screen.blit(r_t2, (right_x + (act_w - r_t2.get_width()) // 2, c3_y + int(c3_h * 0.70)))

            h_surf = _fit_surf(small_font.render(
                "ROT: WPS-Kopplung   |   BLAU: Hotspot-Setup   |   GRAU: Speedtest   |   SPIELERWECHSEL: Zurück",
                True, GOLD
            ), box_w - 40)
            draw_centered(h_surf, box_y + box_h - int(box_h * 0.072))

            pygame.display.flip()
            clock.tick(30)

    else:
        last_hit = "Warte auf Eingabe..."
        test_chip = 0
        test_digit = 0
        
        sensor_timers = {"BTN:RED": 0, "BTN:BLUE": 0, "BTN:GREY": 0, "BTN:START": 0, "BTN:PLAYER": 0, "MISS:1": 0, "IR:DETECT": 0}
        sensor_names = {
            "BTN:RED": "Roter Taster", 
            "BTN:BLUE": "Blauer Taster", 
            "BTN:GREY": "Grauer Taster", 
            "BTN:START": "Start Taster", 
            "BTN:PLAYER": "Spielerwechsel", 
            "MISS:1": "Fehlwurf (Piezo)", 
            "IR:DETECT": "Infrarot-Sensor"
        }
        PIEZO_MIN, PIEZO_MAX, PIEZO_DEFAULT = 10, 750, 80
        try:
            piezo_threshold = max(PIEZO_MIN, min(PIEZO_MAX, int(current_settings.get("piezo_threshold", PIEZO_DEFAULT))))
        except Exception:
            piezo_threshold = PIEZO_DEFAULT
        old_piezo_threshold = piezo_threshold

        def _send_piezo_threshold(val):
            if ser:
                try:
                    if hasattr(ser, "set_piezo_threshold"):
                        ser.set_piezo_threshold(val)
                    else:
                        ser.write(f"PIEZO:{val}\n".encode("utf-8"))
                        ser.flush()
                except Exception:
                    pass

        piezo_baseline = None
        piezo_last_peak = None
        piezo_max_peak = 0
        snapshot_notice = ""
        snapshot_notice_until = 0

        ard_info_init = getattr(pygame, "_vp2000_arduino_info", None) or {}
        ard_connected_init = bool(ard_info_init.get("connected"))
        ard_ver_init = str(ard_info_init.get("version") or "")
        piezo_fw_ok = _is_version_at_least(ard_ver_init, (1, 9, 0))

        def _fit_sens_surf(surf, max_w):
            if surf.get_width() > max_w and max_w > 20:
                new_h = max(10, int(surf.get_height() * (max_w / float(surf.get_width()))))
                return pygame.transform.smoothscale(surf, (int(max_w), new_h))
            return surf

        has_proxy_piezo = bool(ser and hasattr(ser, "set_piezo_service_debug"))

        def _sync_piezo_diag(dbg_active=True):
            if has_proxy_piezo:
                if hasattr(ser, "set_piezo_snapshot_notice"):
                    ser.set_piezo_snapshot_notice(snapshot_notice)
                return
            pygame._vp2000_piezo_info = {
                "dbg_active": dbg_active,
                "fw_ok": piezo_fw_ok or (piezo_baseline is not None),
                "threshold": piezo_threshold,
                "baseline": piezo_baseline,
                "last_peak": piezo_last_peak,
                "max_peak": piezo_max_peak,
                "last_snapshot": snapshot_notice,
            }

        def _reset_piezo_max():
            nonlocal piezo_max_peak
            piezo_max_peak = 0
            if has_proxy_piezo and hasattr(ser, "reset_piezo_max"):
                ser.reset_piezo_max()
            else:
                _sync_piezo_diag(True)

        if not has_proxy_piezo:
            pygame._vp2000_piezo_reset = _reset_piezo_max

        if option_name == "Sensoren":
            _send_piezo_threshold(piezo_threshold)
            if has_proxy_piezo:
                ser.set_piezo_service_debug(True)
            else:
                _sync_piezo_diag(True)
                if ser and (piezo_fw_ok or not ard_ver_init):
                    try:
                        ser.write(b"PDBG:ON\n")
                        ser.flush()
                    except Exception:
                        pass

        if option_name == "Display & Lampen":
            if display:
                try:
                    display.set_light(True)
                    for c in range(9):
                        for d in range(8):
                            display.buffer[c][d] = 255
                    display.update()
                except Exception:
                    pass
        elif option_name == "Chip-Test":
            if display:
                display.clear_all()
                display.test_single_chip(test_chip, test_digit, 0xFF)

        while running:
            raw_data = None
            if ser and ser.in_waiting > 0:
                try: raw_data = ser.readline().decode('utf-8', 'ignore').strip()
                except Exception: pass

            for e in pygame.event.get():
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_ESCAPE: running = False
                    elif e.key == pygame.K_p: raw_data = "BTN:PLAYER"
                    elif e.key == pygame.K_b: raw_data = "BTN:BLUE"
                    elif e.key == pygame.K_g: raw_data = "BTN:GREY"
                    elif e.key == pygame.K_r: raw_data = "BTN:RED"
                    elif e.key == pygame.K_s: raw_data = "BTN:START"

            if raw_data:
                if option_name == "Matrix" and raw_data.startswith("HIT:"):
                    last_hit = raw_data.split(":")[1]
                    if last_hit == "-": last_hit = "LEERES FELD (-)"
                elif option_name == "Matrix" and raw_data in ["BTN:PLAYER", "BTN:COMBO"]:
                    running = False

                elif option_name == "Chip-Test":
                    if raw_data == "BTN:BLUE":
                        test_chip = (test_chip + 1) % 9
                        if display: display.test_single_chip(test_chip, test_digit, 0xFF)
                    elif raw_data == "BTN:GREY":
                        test_digit = (test_digit + 1) % 8
                        if display: display.test_single_chip(test_chip, test_digit, 0xFF)
                    elif raw_data in ["BTN:PLAYER", "BTN:COMBO"]:
                        running = False

                elif option_name == "Sensoren":
                    if raw_data.startswith("PDBG:"):
                        parts = raw_data.split(":")
                        if len(parts) >= 3:
                            try:
                                piezo_baseline = int(parts[1])
                                piezo_last_peak = int(parts[2])
                                piezo_fw_ok = True
                                if piezo_last_peak > piezo_max_peak:
                                    piezo_max_peak = piezo_last_peak
                                _sync_piezo_diag(True)
                            except ValueError:
                                pass
                    if raw_data in sensor_timers:
                        sensor_timers[raw_data] = pygame.time.get_ticks() + 1000
                    if raw_data == "BTN:RED":
                        if piezo_threshold > PIEZO_MIN:
                            piezo_threshold -= 1
                            _send_piezo_threshold(piezo_threshold)
                            _sync_piezo_diag(True)
                    elif raw_data == "BTN:GREY":
                        if piezo_threshold < PIEZO_MAX:
                            piezo_threshold += 1
                            _send_piezo_threshold(piezo_threshold)
                            _sync_piezo_diag(True)
                    elif raw_data == "BTN:BLUE":
                        if piezo_threshold != PIEZO_DEFAULT:
                            piezo_threshold = PIEZO_DEFAULT
                            _send_piezo_threshold(piezo_threshold)
                        _reset_piezo_max()
                    elif raw_data == "BTN:START":
                        piezo_enabled_now = bool(current_settings.get("piezo_enabled", True))
                        if not piezo_enabled_now:
                            snapshot_notice = "Piezo ist deaktiviert (erst unter Einstellungen aktivieren)"
                            snapshot_notice_until = pygame.time.get_ticks() + 3000
                        else:
                            cal_val = do_piezo_autocalib(
                                screen, bg_img, header_img, role_font,
                                font, sub_font, small_font, big_font,
                                sw, sh, ser, clock, has_proxy_piezo,
                                piezo_min=PIEZO_MIN, piezo_max=PIEZO_MAX
                            )
                            if cal_val is not None:
                                piezo_threshold = max(PIEZO_MIN, min(PIEZO_MAX, int(cal_val)))
                                pz_live = getattr(pygame, "_vp2000_piezo_info", None) or {}
                                cur_b = pz_live.get("baseline") if has_proxy_piezo else piezo_baseline
                                cur_p = pz_live.get("last_peak") if has_proxy_piezo else piezo_last_peak
                                cur_m = pz_live.get("max_peak", 0) if has_proxy_piezo else piezo_max_peak
                                _append_piezo_ref_log(piezo_threshold, cur_b, cur_p, cur_m)
                                _send_piezo_threshold(piezo_threshold)
                                _reset_piezo_max()
                                snapshot_notice = f"Auto-Kalibrierung übernommen: Schwelle = {piezo_threshold}"
                                snapshot_notice_until = pygame.time.get_ticks() + 4000
                                _sync_piezo_diag(True)
                            else:
                                snapshot_notice = "Auto-Kalibrierung abgebrochen"
                                snapshot_notice_until = pygame.time.get_ticks() + 2500
                            if ser:
                                try:
                                    ser.reset_input_buffer()
                                except Exception:
                                    pass
                            pygame.event.clear()
                    elif raw_data in ["BTN:PLAYER", "BTN:COMBO"]:
                        running = False
                else:
                    if raw_data in ["BTN:PLAYER", "BTN:COMBO"]:
                        running = False

            box_x, box_y, box_w, box_h = render_cyber_shell(
                screen, bg_img, header_img, role_font, f"SERVICE-DIAGNOSE  •  {option_name.upper()}"
            )

            if option_name == "Display & Lampen":
                draw_centered(big_font.render("Alle 7-Segment-Anzeigen & LEDs leuchten auf.", True, NEON_GREEN), box_y + int(box_h * 0.30))
                draw_centered(font.render("Scheiben-Beleuchtung (Relais) ist EINGESCHALTET.", True, WHITE), box_y + int(box_h * 0.45))
                draw_centered(sub_font.render("SPIELERWECHSEL drücken: Test beenden & zurück ins Hauptmenü", True, GOLD), box_y + box_h - int(box_h * 0.075))

            elif option_name == "Chip-Test":
                draw_centered(big_font.render(f"MAX7219 / Shift-Register Chip: U{test_chip+1} (Index {test_chip})", True, NEON_GREEN), box_y + int(box_h * 0.28))
                draw_centered(big_font.render(f"Aktive Spalte / Digit: {test_digit} (0–7)", True, NEON_CYAN), box_y + int(box_h * 0.42))
                draw_centered(sub_font.render("BLAU: Chip wechseln   |   GRAU: Spalte wechseln   |   SPIELERWECHSEL: Zurück", True, GOLD), box_y + box_h - int(box_h * 0.075))

            elif option_name == "Matrix":
                draw_centered(font.render("Drücke Segmente auf der Dartscheibe mit dem Finger.", True, WHITE), box_y + int(box_h * 0.22))
                draw_centered(sub_font.render("Prüfung auf tote Felder oder vertauschte Matrix-Leitungen:", True, (170, 190, 205)), box_y + int(box_h * 0.32))
                c = WHITE if last_hit == "Warte auf Eingabe..." else NEON_GREEN
                draw_centered(giant_font.render(last_hit, True, c), box_y + int(box_h * 0.48))
                draw_centered(sub_font.render("SPIELERWECHSEL drücken: Matrix-Test beenden", True, GOLD), box_y + box_h - int(box_h * 0.075))

            elif option_name == "Sensoren":
                ir_enabled = bool(current_settings.get("ir_enabled", True))
                piezo_enabled = bool(current_settings.get("piezo_enabled", True))
                card_w = int(box_w * 0.84)
                card_x = box_x + (box_w - card_w) // 2
                y_sens = box_y + int(box_h * 0.140)
                slot_h = int(box_h * 0.074)
                for key, name in sensor_names.items():
                    if (key == "IR:DETECT" and not ir_enabled) or (key == "MISS:1" and not piezo_enabled):
                        bg_c = (42, 16, 22)
                        bd_c = NEON_RED
                        txt_c = NEON_RED
                        state_text = "DEAKTIVIERT (in Einstellungen)"
                    else:
                        is_active = pygame.time.get_ticks() < sensor_timers[key]
                        bg_c = (12, 52, 40) if is_active else (10, 22, 34)
                        bd_c = NEON_GREEN if is_active else (35, 65, 80)
                        txt_c = NEON_GREEN if is_active else (150, 165, 175)
                        state_text = "AUSGELÖST / AKTIV" if is_active else "Bereit (Inaktiv)"
                    pygame.draw.rect(screen, bg_c, (card_x, y_sens, card_w, slot_h - 5), border_radius=8)
                    pygame.draw.rect(screen, bd_c, (card_x, y_sens, card_w, slot_h - 5), width=2, border_radius=8)
                    s_lbl = _fit_sens_surf(sub_font.render(f"{name} ({key})  •  {state_text}", True, txt_c), card_w - 24)
                    screen.blit(s_lbl, ((sw - s_lbl.get_width()) // 2, y_sens + (slot_h - 5 - s_lbl.get_height()) // 2))
                    y_sens += slot_h

                # Piezo-Empfindlichkeit & Live-Referenz-Box
                pz_y = y_sens + int(box_h * 0.012)
                pz_h = int(box_h * 0.215)
                pz_bg = (14, 34, 48) if piezo_enabled else (42, 16, 22)
                pz_bd = GOLD if piezo_enabled else NEON_RED
                pygame.draw.rect(screen, pz_bg, (card_x, pz_y, card_w, pz_h), border_radius=10)
                pygame.draw.rect(screen, pz_bd, (card_x, pz_y, card_w, pz_h), width=2, border_radius=10)

                ard_live = getattr(pygame, "_vp2000_arduino_info", None) or {}
                ard_conn_now = bool(ard_live.get("connected")) or ard_connected_init
                ard_ver_now = str(ard_live.get("version") or ard_ver_init or "")
                fw_supported = piezo_fw_ok or _is_version_at_least(ard_ver_now, (1, 9, 0)) or (piezo_baseline is not None)

                vcc_info = getattr(pygame, "_vp2000_vcc_info", None) or {}
                vcc_cur = vcc_info.get("current_v")
                vcc_txt = f"{float(vcc_cur):.2f} V".replace(".", ",") if vcc_cur is not None else "--"

                if piezo_enabled:
                    pz_title = _fit_sens_surf(font.render(
                        f"PIEZO-SCHWELLWERT: {piezo_threshold}   (Standard: {PIEZO_DEFAULT}  |  Bereich: {PIEZO_MIN}–{PIEZO_MAX})",
                        True, GOLD
                    ), card_w - 24)
                else:
                    pz_title = _fit_sens_surf(font.render(
                        f"PIEZO DEAKTIVIERT   (Schwellwert: {piezo_threshold}  |  Standard: {PIEZO_DEFAULT})",
                        True, NEON_RED
                    ), card_w - 24)

                pz_live_render = getattr(pygame, "_vp2000_piezo_info", None) or {}
                disp_base = pz_live_render.get("baseline") if has_proxy_piezo else piezo_baseline
                disp_peak = pz_live_render.get("last_peak") if has_proxy_piezo else piezo_last_peak
                disp_max = pz_live_render.get("max_peak", 0) if has_proxy_piezo else piezo_max_peak
                if disp_base is not None:
                    fw_supported = True

                if fw_supported:
                    base_txt = str(disp_base) if disp_base is not None else "--"
                    peak_txt = str(disp_peak) if disp_peak is not None else "--"
                    ref_txt = f"Baseline: {base_txt}   |   Peak: {peak_txt}   |   Max-Peak: {disp_max}   |   Arduino-VCC: {vcc_txt}"
                    ref_col = NEON_GREEN if disp_base is not None else WHITE
                elif not ard_conn_now:
                    ref_txt = "Piezo-Live-Referenz: Arduino nicht verbunden"
                    ref_col = NEON_RED
                else:
                    ver_hint = f"v{ard_ver_now}" if ard_ver_now else "< v1.7.1"
                    ref_txt = f"Live-Baseline/Peak: Arduino Firmware >= v1.9.0 nötig (aktuell: {ver_hint})   |   VCC: {vcc_txt}"
                    ref_col = GOLD

                ref_surf = _fit_sens_surf(sub_font.render(ref_txt, True, ref_col), card_w - 24)

                if pygame.time.get_ticks() < snapshot_notice_until and snapshot_notice:
                    pz_ctrl = _fit_sens_surf(small_font.render(snapshot_notice, True, NEON_GREEN), card_w - 24)
                elif piezo_enabled:
                    pz_ctrl = _fit_sens_surf(small_font.render(
                        f"ROT: -1  |  GRAU: +1  |  BLAU: Reset ({PIEZO_DEFAULT} & Max)  |  START: Auto-Kalibrierung",
                        True, NEON_CYAN
                    ), card_w - 24)
                else:
                    pz_ctrl = _fit_sens_surf(small_font.render(
                        f"Aktivierung unter Einstellungen  |  ROT: -1  |  GRAU: +1  |  BLAU: Reset ({PIEZO_DEFAULT})",
                        True, (220, 180, 185)
                    ), card_w - 24)

                screen.blit(pz_title, ((sw - pz_title.get_width()) // 2, pz_y + int(pz_h * 0.10)))
                screen.blit(ref_surf, ((sw - ref_surf.get_width()) // 2, pz_y + int(pz_h * 0.43)))
                screen.blit(pz_ctrl, ((sw - pz_ctrl.get_width()) // 2, pz_y + int(pz_h * 0.74)))

                draw_centered(_fit_sens_surf(small_font.render("SPIELERWECHSEL drücken: Speichern & Sensor-Diagnose beenden", True, GOLD), box_w - 40), box_y + box_h - int(box_h * 0.068))

            pygame.display.flip()
            clock.tick(30)

        if option_name == "Sensoren":
            if has_proxy_piezo:
                ser.set_piezo_service_debug(False)
            else:
                _sync_piezo_diag(False)
                if ser and (piezo_fw_ok or not ard_ver_init):
                    try:
                        ser.write(b"PDBG:OFF\n")
                        ser.flush()
                    except Exception:
                        pass

        if option_name == "Sensoren" and piezo_threshold != old_piezo_threshold:
            updated_settings = load_settings()
            updated_settings["piezo_threshold"] = piezo_threshold
            save_settings(updated_settings)

        if display:
            try:
                display.clear_all()
            except Exception:
                pass

    return "menu"
