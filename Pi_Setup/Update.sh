#!/bin/bash
# =====================================================================
# VisionPi2000 - Öffentliches UPDATE-Skript (Debian Trixie & OverlayFS)
# Fester Ziel-Branch: stable (funktioniert per Service-Menü & curl | bash)
# Inkl. Timeouts, Retries, OverlayFS-Firmware-Fix & WLAN-Autostart-Restore
# Hauptnutzer: visionpi2000
# =====================================================================

BRANCH="stable"

# Hilfsfunktion für robustes git clone mit Timeout & Wiederholungen
safe_git_clone() {
    local url="$1"
    local dest="$2"
    local clone_branch="$3"
    local attempt
    for attempt in 1 2 3; do
        rm -rf "$dest"
        if [ -n "$clone_branch" ]; then
            GIT_TERMINAL_PROMPT=0 timeout 90 git clone --branch "$clone_branch" --depth 1 "$url" "$dest"
        else
            GIT_TERMINAL_PROMPT=0 timeout 90 git clone --depth 1 "$url" "$dest"
        fi
        if [ $? -eq 0 ] && [ -d "$dest" ]; then
            return 0
        fi
        echo "WARNUNG: git clone fehlgeschlagen (Versuch $attempt/3) für $url ..."
        sleep 3
    done
    return 1
}

# 1. WICHTIG: Vorherige Dateileichen im tmp-Ordner (RAM) löschen!
rm -rf /tmp/VisionPiRepoUpdate
rm -rf /tmp/paho_temp
rm -rf /tmp/qrcode_temp
rm -f /tmp/cyfmac43455-sdio-standard.bin

# 1.1 Auf stabile WLAN-/GitHub-Verbindung warten (behebt Kaltstart-Timing-Probleme)
echo "Prüfe Netzwerk- und GitHub-Verbindung (Branch: $BRANCH)..."
NET_OK=0
for i in $(seq 1 10); do
    if curl -fsS --proto "=https" --connect-timeout 5 --max-time 10 -I https://github.com >/dev/null 2>&1; then
        NET_OK=1
        break
    fi
    echo "Warte auf WLAN/Internet (Versuch $i/10)..."
    sleep 2
done

if [ "$NET_OK" -ne 1 ]; then
    echo "FEHLER: GitHub ist nicht erreichbar (keine Internetverbindung). Das Update wird abgebrochen."
    exit 1
fi

# 2. Neueste Dateien von GitHub in den RAM herunterladen
echo "Lade neueste Dateien von GitHub (Zweig: $BRANCH) in den RAM herunter..."
if ! safe_git_clone "https://github.com/muessio/VisionPi2000.git" "/tmp/VisionPiRepoUpdate" "$BRANCH"; then
    echo "FEHLER: Download fehlgeschlagen! Das Update wird abgebrochen."
    rm -rf /tmp/VisionPiRepoUpdate
    exit 1
fi

# SICHERHEITS-CHECK: Wurde wirklich etwas heruntergeladen?
if [ ! -d "/tmp/VisionPiRepoUpdate/VisionPi2000" ]; then
    echo "FEHLER: Spielverzeichnis fehlt im Download! Das Update wird abgebrochen."
    rm -rf /tmp/VisionPiRepoUpdate
    exit 1
fi

# 3. paho-mqtt direkt als reines Python-Modul in den Spielordner einbetten (Trixie-sicher ohne apt/pip!)
if [ ! -d "/tmp/VisionPiRepoUpdate/VisionPi2000/paho" ]; then
    echo "Bette paho-mqtt Bibliothek direkt in das Spielverzeichnis ein..."
    if safe_git_clone "https://github.com/eclipse-paho/paho.mqtt.python.git" "/tmp/paho_temp" "" && [ -d "/tmp/paho_temp/src/paho" ]; then
        cp -r /tmp/paho_temp/src/paho /tmp/VisionPiRepoUpdate/VisionPi2000/paho
        echo "paho-mqtt erfolgreich eingebettet!"
    else
        echo "WARNUNG: Konnte paho-mqtt nicht von GitHub laden."
    fi
    rm -rf /tmp/paho_temp
fi

# 4. qrcode direkt als reines Python-Modul in den Spielordner einbetten (Trixie-sicher ohne apt/pip!)
if [ ! -d "/tmp/VisionPiRepoUpdate/VisionPi2000/qrcode" ]; then
    echo "Bette qrcode Bibliothek direkt in das Spielverzeichnis ein..."
    if safe_git_clone "https://github.com/lincolnloop/python-qrcode.git" "/tmp/qrcode_temp" "" && [ -d "/tmp/qrcode_temp/qrcode" ]; then
        cp -r /tmp/qrcode_temp/qrcode /tmp/VisionPiRepoUpdate/VisionPi2000/qrcode
        echo "qrcode erfolgreich eingebettet!"
    else
        echo "WARNUNG: Konnte qrcode nicht von GitHub laden."
    fi
    rm -rf /tmp/qrcode_temp
fi

# 5. Sounds direkt im schnellen RAM vorab generieren
echo "Generiere Sounds im RAM..."
cd /tmp/VisionPiRepoUpdate/VisionPi2000 || exit 1
mkdir -p sounds
if [ -f "generate_sounds.py" ]; then
    python3 generate_sounds.py
fi

# 6. Boot-Verzeichnis für settings.json und cmdline.txt ermitteln & kurzzeitig beschreibbar machen
BOOT_DIR="/boot/firmware"
if [ ! -d "$BOOT_DIR" ]; then BOOT_DIR="/boot"; fi
sudo mount -o remount,rw "$BOOT_DIR" 2>/dev/null || true

if [ ! -f "$BOOT_DIR/settings.json" ]; then
    echo '{"format": "4:3", "mapper": "display_mapper_Vision_Dart", "branch": "'"$BRANCH"'", "mqtt_broker": "broker.emqx.io"}' | sudo tee "$BOOT_DIR/settings.json" > /dev/null
    sudo chmod 666 "$BOOT_DIR/settings.json"
fi

# 7. PRÜFUNG: Ist das System im OverlayFS-Modus (/media/root-ro existiert) oder offen?
if mountpoint -q /media/root-ro; then
    echo "OverlayFS erkannt! Öffne /media/root-ro dauerhaft für das Update zum Schreiben..."
    sudo mount -o remount,rw /media/root-ro
    if [ $? -ne 0 ]; then
        echo "FEHLER: Konnte /media/root-ro nicht entsperren!"
        rm -rf /tmp/VisionPiRepoUpdate
        exit 1
    fi
    SYS_ROOT="/media/root-ro"
    TARGET_DIR="/media/root-ro/home/visionpi2000/VisionPi2000"
    OVERLAY_ACTIVE=1
else
    echo "Standard-Dateisystem erkannt. Schreibe direkt..."
    SYS_ROOT=""
    TARGET_DIR="/home/visionpi2000/VisionPi2000"
    OVERLAY_ACTIVE=0
fi

# 7b. Broadcom-WLAN-Firmware (BCM43455) direkt im Ziel-Dateisystem (${SYS_ROOT}) auf 7.45.265 setzen
echo "Aktualisiere WLAN-Firmware auf stabile Version 7.45.265 (gegen status_code=16)..."
FW_VER_TARGET="1:20260519-1~bpo13+1+rpt2"
if [ "$OVERLAY_ACTIVE" -eq 1 ]; then
    sudo chroot /media/root-ro apt-mark unhold firmware-brcm80211 2>/dev/null || true
    if sudo chroot /media/root-ro apt-cache show "firmware-brcm80211=${FW_VER_TARGET}" >/dev/null 2>&1; then
        sudo DEBIAN_FRONTEND=noninteractive chroot /media/root-ro apt-get install -y --allow-downgrades "firmware-brcm80211=${FW_VER_TARGET}" 2>/dev/null || true
    fi
    sudo chroot /media/root-ro apt-mark hold firmware-brcm80211 2>/dev/null || true
else
    sudo apt-mark unhold firmware-brcm80211 2>/dev/null || true
    if apt-cache show "firmware-brcm80211=${FW_VER_TARGET}" >/dev/null 2>&1; then
        sudo DEBIAN_FRONTEND=noninteractive apt-get install -y --allow-downgrades "firmware-brcm80211=${FW_VER_TARGET}" 2>/dev/null || true
    fi
    sudo apt-mark hold firmware-brcm80211 2>/dev/null || true
fi

# Direktes Einspielen der geprüften 7.45.265-Firmware auf die SD-Karte (${SYS_ROOT}/lib/firmware),
# falls auf dem Zielsystem noch 7.45.286 vorhanden ist
FW_BIN_CYPRESS="${SYS_ROOT}/lib/firmware/cypress/cyfmac43455-sdio-standard.bin"
FW_BIN_BRCM="${SYS_ROOT}/lib/firmware/brcm/brcmfmac43455-sdio.bin"
FW_URL_265="https://raw.githubusercontent.com/RPi-Distro/firmware-nonfree/741a2a234e44b6d8a64d1441b87cd4e577e28761/debian/config/brcm80211/cypress/cyfmac43455-sdio-standard.bin"

if [ -f "$FW_BIN_CYPRESS" ] && strings "$FW_BIN_CYPRESS" 2>/dev/null | grep -q "7\.45\.286"; then
    echo "7.45.286 im Zielsystem erkannt -> lade 7.45.265 nach ${FW_BIN_CYPRESS}..."
    if curl -fsSL --connect-timeout 15 --max-time 45 "$FW_URL_265" -o /tmp/cyfmac43455-sdio-standard.bin && [ -s /tmp/cyfmac43455-sdio-standard.bin ]; then
        sudo cp -f /tmp/cyfmac43455-sdio-standard.bin "$FW_BIN_CYPRESS"
        sudo chmod 0644 "$FW_BIN_CYPRESS"
        if [ -f "$FW_BIN_BRCM" ] || [ -L "$FW_BIN_BRCM" ]; then
            sudo rm -f "$FW_BIN_BRCM"
            sudo cp -f /tmp/cyfmac43455-sdio-standard.bin "$FW_BIN_BRCM"
            sudo chmod 0644 "$FW_BIN_BRCM"
        fi
        echo "Firmware 7.45.265 erfolgreich auf Zielsystem geschrieben!"
    else
        echo "WARNUNG: Konnte 7.45.265-Firmware nicht herunterladen."
    fi
    rm -f /tmp/cyfmac43455-sdio-standard.bin
else
    echo "Firmware-Check: 7.45.286 nicht im Zielsystem gefunden (oder 'strings' nicht installiert)."
fi

# 8. Spieldateien (inkl. eingebettetem paho-mqtt & qrcode) aktualisieren
echo "Aktualisiere Spieldateien (inkl. eingebettetem paho-mqtt & qrcode) in $TARGET_DIR..."
sudo mkdir -p "$TARGET_DIR"
sudo rm -rf "$TARGET_DIR"/*
sudo cp -r /tmp/VisionPiRepoUpdate/VisionPi2000/* "$TARGET_DIR"/

# 9. Symlink zur settings.json auf der Boot-Partition wiederherstellen
sudo rm -f "$TARGET_DIR/settings.json"
sudo ln -s "$BOOT_DIR/settings.json" "$TARGET_DIR/settings.json"

# 10. Dateiberechtigungen auf dem Zielsystem glattziehen
sudo chown -R visionpi2000:visionpi2000 "$TARGET_DIR"

# =====================================================================
# 11. SYSTEM- & WLAN-OPTIMIERUNGEN FÜR BESTANDSAUTOMATEN PERMANENT NACHRÜSTEN
# =====================================================================
echo "Wende RAM-, Journal- und WLAN-Optimierungen dauerhaft auf das System an..."

# 11.1 WLAN-Ländercode (DE) fest in cmdline.txt auf der Boot-Partition verankern
CMDLINE_FILE="$BOOT_DIR/cmdline.txt"
if [ -f "$CMDLINE_FILE" ]; then
    if ! grep -q "cfg80211.ieee80211_regdom=" "$CMDLINE_FILE"; then
        echo "Setze WLAN-Ländercode (DE) fest in $CMDLINE_FILE..."
        sudo sed -i 's/$/ cfg80211.ieee80211_regdom=DE/' "$CMDLINE_FILE"
    fi
fi

# 11.2 Persistente systemd-rfkill Sperren auf der echten SD-Karte auf 0 (entsperrt) setzen
if [ -d "${SYS_ROOT}/var/lib/systemd/rfkill" ]; then
    for rf in "${SYS_ROOT}"/var/lib/systemd/rfkill/*; do
        [ -f "$rf" ] && echo 0 | sudo tee "$rf" > /dev/null
    done
fi

# 11.3 NetworkManager State-Datei direkt auf der echten SD-Karte auf WirelessEnabled=true setzen
sudo mkdir -p "${SYS_ROOT}/var/lib/NetworkManager"
cat << 'EOF' | sudo tee "${SYS_ROOT}/var/lib/NetworkManager/NetworkManager.state" > /dev/null
[main]
NetworkingEnabled=true
WirelessEnabled=true
WWANEnabled=true
EOF

# 11.4 WPS-Dummy-Profil direkt als echte Datei auf die SD-Karte schreiben, falls noch kein WLAN existiert
NM_CONN_DIR="${SYS_ROOT}/etc/NetworkManager/system-connections"
sudo mkdir -p "$NM_CONN_DIR"
if [ -z "$(sudo ls -A "$NM_CONN_DIR"/*.nmconnection 2>/dev/null)" ]; then
    echo "[INFO] Bestandsautomat hat kein WLAN-Profil. Schreibe permanentes WPS-Dummy-Profil..."
    cat << 'EOF' | sudo tee "$NM_CONN_DIR/VisionPi-Setup.nmconnection" > /dev/null
[connection]
id=VisionPi-Setup
uuid=8f8b4e2a-1b3c-4d5e-9f0a-123456789abc
type=wifi
interface-name=wlan0
autoconnect=false

[wifi]
mode=infrastructure
ssid=VisionPi-Setup

[wifi-security]
key-mgmt=wpa-psk
psk=DummyPassword12345678

[ipv4]
method=auto

[ipv6]
addr-gen-mode=default
method=auto
EOF
    sudo chmod 600 "$NM_CONN_DIR/VisionPi-Setup.nmconnection"
    sudo chown root:root "$NM_CONN_DIR/VisionPi-Setup.nmconnection"
    echo "[INFO] WPS-Dummy-Profil erfolgreich auf SD-Karte hinterlegt."
else
    echo "[INFO] WLAN-Profil bereits auf SD-Karte vorhanden."
fi

# 11.5 Openbox-Autostart auf der SD-Karte aktualisieren (WLAN-Restore ohne blockierenden Scan)
OPENBOX_DIR="${SYS_ROOT}/home/visionpi2000/.config/openbox"
sudo mkdir -p "$OPENBOX_DIR"
cat << 'EOF' | sudo tee "$OPENBOX_DIR/autostart" > /dev/null
# Mauszeiger nach 0,1 Sekunden Inaktivität komplett ausblenden
unclutter -idle 0.1 -root &

# Bildschirmschoner und Stromsparmodus von X11 deaktivieren
xset s off
xset -dpms
xset s noblank

# Gespeichertes WLAN aus settings.json beim Booten automatisch wiederherstellen (ohne Scan-Timeout!)
python3 -c '
import json, subprocess, os
for p in ["/boot/firmware/settings.json", "/boot/settings.json"]:
    if os.path.exists(p):
        try:
            d = json.load(open(p))
            ssid = (d.get("wifi_ssid") or d.get("ssid") or d.get("wlan_ssid") or "").strip()
            psk = (d.get("wifi_psk") or d.get("psk") or d.get("wifi_password") or d.get("password") or d.get("wlan_psk") or "").strip()
            if ssid and psk:
                cur = ""
                try:
                    chk = subprocess.run(["nmcli", "-t", "-f", "active,ssid", "dev", "wifi", "list", "--rescan", "no"], capture_output=True, text=True, timeout=3)
                    for line in chk.stdout.splitlines():
                        if line.startswith("yes:"):
                            cur = line.split(":", 1)[1].strip()
                            break
                except Exception:
                    cur = ""
                if cur != ssid:
                    subprocess.run(["sudo", "nmcli", "radio", "wifi", "on"], stderr=subprocess.DEVNULL)
                    r = subprocess.run(["sudo", "nmcli", "connection", "modify", "VisionPi-Setup", "802-11-wireless.ssid", str(ssid), "802-11-wireless-security.key-mgmt", "wpa-psk", "802-11-wireless-security.psk", str(psk), "connection.autoconnect", "yes"], stderr=subprocess.DEVNULL)
                    if r.returncode != 0:
                        subprocess.run(["sudo", "nmcli", "connection", "add", "type", "wifi", "ifname", "wlan0", "con-name", "VisionPi-Setup", "ssid", str(ssid), "wifi-sec.key-mgmt", "wpa-psk", "wifi-sec.psk", str(psk), "autoconnect", "yes"], stderr=subprocess.DEVNULL)
                    subprocess.run(["sudo", "nmcli", "connection", "up", "VisionPi-Setup"], stderr=subprocess.DEVNULL)
        except Exception:
            pass
        break
' &

# In den Spielordner wechseln und starten
cd /home/visionpi2000/VisionPi2000
python3 visionpi.py &
EOF
sudo chown -R visionpi2000:visionpi2000 "${SYS_ROOT}/home/visionpi2000/.config"

# 11.6 Systemd-Journal im RAM auf max. 16 MB deckeln (verhindert Volllaufen des 1GB RAM!)
sudo mkdir -p "${SYS_ROOT}/etc/systemd/journald.conf.d"
cat << 'EOF' | sudo tee "${SYS_ROOT}/etc/systemd/journald.conf.d/size-limit.conf" > /dev/null
[Journal]
Storage=volatile
RuntimeMaxUse=16M
RuntimeMaxFileSize=4M
EOF

# 11.7 WLAN-Powersave dauerhaft abschalten (stabile Online-Matches & Webstream)
sudo mkdir -p "${SYS_ROOT}/etc/NetworkManager/conf.d"
cat << 'EOF' | sudo tee "${SYS_ROOT}/etc/NetworkManager/conf.d/default-wifi-powersave-off.conf" > /dev/null
[connection]
wifi.powersave = 2
EOF

# 11.8 Unnötige Hintergrunddienste permanent auf der SD-Karte deaktivieren
UNUSED_SERVICES=(
    "bluetooth.service"
    "hciuart.service"
    "ModemManager.service"
    "avahi-daemon.service"
    "avahi-daemon.socket"
    "cups.service"
    "cups-browsed.service"
    "triggerhappy.service"
    "triggerhappy.socket"
    "apt-daily.timer"
    "apt-daily-upgrade.timer"
    "man-db.timer"
)

if [ "$OVERLAY_ACTIVE" -eq 1 ]; then
    for svc in "${UNUSED_SERVICES[@]}"; do
        sudo chroot /media/root-ro systemctl disable "$svc" 2>/dev/null
    done
else
    for svc in "${UNUSED_SERVICES[@]}"; do
        sudo systemctl stop "$svc" 2>/dev/null
        sudo systemctl disable "$svc" 2>/dev/null
    done
fi

# 12. RAM aufräumen und Schreibpuffer zwingend auf die SD-Karte leeren
rm -rf /tmp/VisionPiRepoUpdate
sync

# 13. Falls OverlayFS aktiv war, die echte SD-Karte sofort wieder verriegeln
if [ "$OVERLAY_ACTIVE" -eq 1 ]; then
    echo "Verriegle /media/root-ro wieder (Read-Only)..."
    sudo mount -o remount,ro /media/root-ro
fi

echo "========================================================================="
echo "Update ($BRANCH) & System-Optimierung erfolgreich! Permanent gespeichert."
echo "Das System wird in 5 Sekunden neu gestartet..."
echo "========================================================================="
sleep 5
sudo reboot
