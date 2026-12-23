#!/bin/bash
# =====================================================================
# VisionPi2000 - Öffentliches Master Installations- und Setup-Skript
# (Standard-Edition mit automatischem OverlayFS-Schreibschutz & MQTT Online)
# Hauptnutzer: visionpi2000
# =====================================================================

# 1. Paketlisten aktualisieren (KEIN volles apt upgrade, um WLAN nicht zu zerstören!)
sudo apt update

# 2. Sudo-Passwortabfrage für den Benutzer visionpi2000 direkt am Anfang deaktivieren,
# damit alle nachfolgenden sudo-Befehle im Skript ohne Blockade durchlaufen!
echo "Konfiguriere passwortlose Sudo-Rechte für visionpi2000..."
echo "visionpi2000 ALL=(ALL) NOPASSWD: ALL" | sudo tee /etc/sudoers.d/visionpi2000
sudo chmod 0440 /etc/sudoers.d/visionpi2000

# 3. USB-Stromlimit (Pi 1-4 & Pi 5), Pi-3-Fixes ([pi3]-Filter), USB-Stabilität, HDMI-Hotplug & WLAN-Ländercode im Kernel verankern
CONFIG_FILE="/boot/firmware/config.txt"
if [ ! -f "$CONFIG_FILE" ] && [ -f "/boot/config.txt" ]; then
    CONFIG_FILE="/boot/config.txt"
fi

if [ -f "$CONFIG_FILE" ]; then
    # Vorhandenes audio_pwm_mode=2 ggf. auf Modus 1 (mit Dither-Aus) umstellen
    if grep -q "^audio_pwm_mode=2" "$CONFIG_FILE"; then
        sudo sed -i 's/^audio_pwm_mode=2/audio_pwm_mode=1/' "$CONFIG_FILE"
    fi

    # USB-Stromfreigabe für alle Pi-Modelle (Pi 1-4 & Pi 5) unter [all]
    if ! grep -q "^max_usb_current=1" "$CONFIG_FILE" || ! grep -q "^usb_max_current_enable=1" "$CONFIG_FILE"; then
        echo "" | sudo tee -a "$CONFIG_FILE" > /dev/null
        echo "[all]" | sudo tee -a "$CONFIG_FILE" > /dev/null
        if ! grep -q "^max_usb_current=1" "$CONFIG_FILE"; then
            echo "Füge max_usb_current=1 (Pi 1-4) zur $CONFIG_FILE hinzu..."
            echo "max_usb_current=1" | sudo tee -a "$CONFIG_FILE" > /dev/null
        fi
        if ! grep -q "^usb_max_current_enable=1" "$CONFIG_FILE"; then
            echo "Füge usb_max_current_enable=1 (Pi 5) zur $CONFIG_FILE hinzu..."
            echo "usb_max_current_enable=1" | sudo tee -a "$CONFIG_FILE" > /dev/null
        fi
    fi

    # Pi-3B/3B+-spezifische Boot-Parameter im [pi3]-Abschnitt (Audio-Fix & Hardware-Bluetooth-Aus für freie 2,4-GHz-Antenne; wird vom Bootloader nur auf Pi 3 ausgewertet, lässt Pi 4B/5 unberührt)
    if ! grep -q "^audio_pwm_mode=1" "$CONFIG_FILE" || ! grep -q "^disable_audio_dither=1" "$CONFIG_FILE" || ! grep -q "^dtoverlay=disable-bt" "$CONFIG_FILE"; then
        echo "Konfiguriere Pi-3-Parameter (audio_pwm_mode=1, disable_audio_dither=1, dtoverlay=disable-bt) im [pi3]-Abschnitt von $CONFIG_FILE..."
        {
            echo ""
            echo "[pi3]"
            grep -q "^audio_pwm_mode=1" "$CONFIG_FILE" || echo "audio_pwm_mode=1"
            grep -q "^disable_audio_dither=1" "$CONFIG_FILE" || echo "disable_audio_dither=1"
            grep -q "^dtoverlay=disable-bt" "$CONFIG_FILE" || echo "dtoverlay=disable-bt"
            echo "[all]"
        } | sudo tee -a "$CONFIG_FILE" > /dev/null
    fi
fi

CMDLINE_FILE="/boot/firmware/cmdline.txt"
if [ ! -f "$CMDLINE_FILE" ] && [ -f "/boot/cmdline.txt" ]; then
    CMDLINE_FILE="/boot/cmdline.txt"
fi

if [ -f "$CMDLINE_FILE" ]; then
    # Vorhandenes vc4.force_hotplug ggf. auf 3 (beide HDMI-Ports) aktualisieren
    if grep -q "vc4\.force_hotplug=" "$CMDLINE_FILE"; then
        sudo sed -i '1 s/vc4\.force_hotplug=[^[:space:]]*/vc4.force_hotplug=3/g' "$CMDLINE_FILE"
    fi

    # dwc_otg.fiq_enable=0 / dwc_otg.fiq_fsm_enable=0 ggf. entfernen (Hardware-USB-FIQ bleibt auf Pi 3B/3B+ aktiv -> weniger SoftIRQ-Last & bessere WLAN-Latenz; dwc_otg wird auf Pi 4B/5 ohnehin nicht genutzt)
    if grep -qE "dwc_otg\.fiq_(fsm_)?enable=0" "$CMDLINE_FILE"; then
        echo "Entferne dwc_otg.fiq_enable=0 / dwc_otg.fiq_fsm_enable=0 aus $CMDLINE_FILE..."
        sudo sed -i -E '1 s/[[:space:]]*dwc_otg\.fiq_(fsm_)?enable=0//g; 1 s/[[:space:]]+/ /g; 1 s/^[[:space:]]+//; 1 s/[[:space:]]+$//' "$CMDLINE_FILE"
    fi

    for param in "usbcore.autosuspend=-1" "cfg80211.ieee80211_regdom=DE" "vc4.force_hotplug=3"; do
        key="${param%%=*}="
        if ! grep -q "$key" "$CMDLINE_FILE"; then
            echo "Setze Kernel-Parameter $param in $CMDLINE_FILE..."
            sudo sed -i "1 s/[[:space:]]*$/ $param/" "$CMDLINE_FILE"
        fi
    done
fi

# 4. WLAN dauerhaft auf Dateisystem-Ebene entsperren (rfkill & NetworkManager State)
echo "Entsperre WLAN-Hardware dauerhaft für OverlayFS..."
sudo raspi-config nonint do_wifi_country DE 2>/dev/null
sudo rfkill unblock wifi 2>/dev/null
if [ -d "/var/lib/systemd/rfkill" ]; then
    for rf in /var/lib/systemd/rfkill/*; do
        [ -f "$rf" ] && echo 0 | sudo tee "$rf" > /dev/null
    done
fi

sudo mkdir -p /var/lib/NetworkManager
cat << 'EOF' | sudo tee /var/lib/NetworkManager/NetworkManager.state > /dev/null
[main]
NetworkingEnabled=true
WirelessEnabled=true
WWANEnabled=true
EOF

# 5. WPS-Dummy-Profil direkt als Datei anlegen, falls noch kein WLAN konfiguriert ist
sudo mkdir -p /etc/NetworkManager/system-connections
if [ -z "$(sudo ls -A /etc/NetworkManager/system-connections/*.nmconnection 2>/dev/null)" ]; then
    echo "[INFO] Kein WLAN-Profil gefunden. Schreibe permanentes Dummy-Profil für WPS..."
    cat << 'EOF' | sudo tee /etc/NetworkManager/system-connections/VisionPi-Setup.nmconnection > /dev/null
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
    sudo chmod 600 /etc/NetworkManager/system-connections/VisionPi-Setup.nmconnection
    sudo chown root:root /etc/NetworkManager/system-connections/VisionPi-Setup.nmconnection
fi

sudo systemctl restart NetworkManager 2>/dev/null
sudo nmcli radio wifi on 2>/dev/null

# 6. Grafische Minimal-Oberfläche, MQTT und Abhängigkeiten installieren
sudo apt install --no-install-recommends xserver-xorg x11-xserver-utils xinit openbox lightdm -y
sudo apt install git python3 python3-pygame python3-serial python3-paho-mqtt python3-qrcode pulseaudio alsa-utils unclutter curl avrdude -y

# 7. Unnötige Systemdienste für 1GB RAM Stabilität deaktivieren
echo "Deaktiviere nicht benötigte Hintergrunddienste (RAM-Optimierung)..."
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
for svc in "${UNUSED_SERVICES[@]}"; do
    sudo systemctl stop "$svc" 2>/dev/null
    sudo systemctl disable "$svc" 2>/dev/null
done

# 8. WLAN-Energiesparmodus deaktivieren (verhindert Verbindungsabbrüche im Online-Spiel)
sudo mkdir -p /etc/NetworkManager/conf.d
cat << 'EOF' | sudo tee /etc/NetworkManager/conf.d/default-wifi-powersave-off.conf > /dev/null
[connection]
wifi.powersave = 2
EOF

# Pi-3B/3B+-WLAN-Optimierung (Laufzeit-Prüfung beim Booten/Verbinden, nicht im Setup-Skript):
# Erzwingt Power-Save-Off per iw nur wenn die SD-Karte in einem Pi 3B / 3B+ läuft (lässt Pi 4B+ unberührt)
echo "Installiere NetworkManager-Dispatcher für hartes WLAN-Power-Save-Off (Laufzeit-Filter: Pi 3B/3B+)..."
sudo mkdir -p /etc/NetworkManager/dispatcher.d
cat << 'EOF' | sudo tee /etc/NetworkManager/dispatcher.d/99-pi3-wifi-powersave-off > /dev/null
#!/bin/sh
if [ "$1" = "wlan0" ] && [ "$2" = "up" ]; then
    if [ -r /proc/device-tree/model ] && tr -d '\0' < /proc/device-tree/model | grep -qiE "Raspberry Pi 3 Model B( Plus)?"; then
        /usr/sbin/iw dev wlan0 set power_save off 2>/dev/null || /sbin/iw dev wlan0 set power_save off 2>/dev/null || true
    fi
fi
EOF
sudo chmod 0755 /etc/NetworkManager/dispatcher.d/99-pi3-wifi-powersave-off
sudo chown root:root /etc/NetworkManager/dispatcher.d/99-pi3-wifi-powersave-off

# 9. Systemd-Journal im RAM auf max. 16 MB begrenzen (verhindert OverlayFS-RAM-Crash!)
sudo mkdir -p /etc/systemd/journald.conf.d
cat << 'EOF' | sudo tee /etc/systemd/journald.conf.d/size-limit.conf > /dev/null
[Journal]
Storage=volatile
RuntimeMaxUse=16M
RuntimeMaxFileSize=4M
EOF

# 10. Grafischen Startmodus und LightDM Dienst erzwingen
sudo systemctl set-default graphical.target
sudo systemctl enable lightdm

# 11. Öffentliches GitHub-Repository klonen (Zweig: main) und Dateien ablegen
echo "Lade Dateien von GitHub herunter (Zweig: main)..."
mkdir -p /home/visionpi2000/VisionPi2000
rm -rf /tmp/VisionPiRepo
rm -rf /tmp/paho_temp
rm -rf /tmp/qrcode_temp

git clone --branch main --depth 1 https://github.com/muessio/VisionPi2000.git /tmp/VisionPiRepo

if [ ! -d "/tmp/VisionPiRepo/VisionPi2000" ]; then
    echo "FEHLER: Download fehlgeschlagen! Überprüfe die Internetverbindung."
    exit 1
fi

# Kopiere lokale Firmware-Datei cyfmac43455-sdio-standard.bin (7.45.265) aus Repo-Ordner nach /lib/firmware/cypress/
FW_LOCAL_SRC=""
for cand in "/tmp/VisionPiRepo/Pi_Setup/cyfmac43455-sdio-standard.bin" "/tmp/VisionPiRepo/Pi-Setup/cyfmac43455-sdio-standard.bin" "/tmp/VisionPiRepo/VisionPi2000/Pi_Setup/cyfmac43455-sdio-standard.bin" "/tmp/VisionPiRepo/VisionPi2000/Pi-Setup/cyfmac43455-sdio-standard.bin"; do
    if [ -f "$cand" ] && [ -s "$cand" ]; then
        FW_LOCAL_SRC="$cand"
        break
    fi
done
if [ -n "$FW_LOCAL_SRC" ]; then
    echo "Installiere WLAN-Firmware aus $FW_LOCAL_SRC nach /lib/firmware/cypress/cyfmac43455-sdio-standard.bin..."
    sudo mkdir -p /lib/firmware/cypress
    sudo cp -f "$FW_LOCAL_SRC" /lib/firmware/cypress/cyfmac43455-sdio-standard.bin
    sudo chmod 0644 /lib/firmware/cypress/cyfmac43455-sdio-standard.bin
fi

# 12. paho-mqtt direkt in das Spielverzeichnis einbetten (100% Trixie- & OverlayFS-sicher)
if [ ! -d "/tmp/VisionPiRepo/VisionPi2000/paho" ]; then
    echo "Bette paho-mqtt Bibliothek direkt in das Spielverzeichnis ein..."
    mkdir -p /tmp/paho_temp
    git clone --depth 1 https://github.com/eclipse-paho/paho.mqtt.python.git /tmp/paho_temp
    if [ -d "/tmp/paho_temp/src/paho" ]; then
        cp -r /tmp/paho_temp/src/paho /tmp/VisionPiRepo/VisionPi2000/paho
        echo "paho-mqtt erfolgreich eingebettet!"
    fi
    rm -rf /tmp/paho_temp
fi

# 13. qrcode direkt in das Spielverzeichnis einbetten
if [ ! -d "/tmp/VisionPiRepo/VisionPi2000/qrcode" ]; then
    echo "Bette qrcode Bibliothek direkt in das Spielverzeichnis ein..."
    mkdir -p /tmp/qrcode_temp
    git clone --depth 1 https://github.com/lincolnloop/python-qrcode.git /tmp/qrcode_temp
    if [ -d "/tmp/qrcode_temp/qrcode" ]; then
        cp -r /tmp/qrcode_temp/qrcode /tmp/VisionPiRepo/VisionPi2000/qrcode
        echo "qrcode erfolgreich eingebettet!"
    fi
    rm -rf /tmp/qrcode_temp
fi

cp -r /tmp/VisionPiRepo/VisionPi2000/* /home/visionpi2000/VisionPi2000/
rm -rf /tmp/VisionPiRepo

# 14. WICHTIG: settings.json dauerhaft auf die ungeschützte Boot-Partition legen & verlinken!
BOOT_DIR="/boot/firmware"
if [ ! -d "$BOOT_DIR" ]; then BOOT_DIR="/boot"; fi

if [ ! -f "$BOOT_DIR/settings.json" ]; then
    echo "Erstelle settings.json auf der Boot-Partition..."
    echo '{"format": "4:3", "mapper": "display_mapper_Vision_Dart", "branch": "main", "mqtt_broker": "broker.emqx.io"}' | sudo tee "$BOOT_DIR/settings.json" > /dev/null
fi
sudo chmod 666 "$BOOT_DIR/settings.json"

# Symlink im Spielordner (ext4) auf die Boot-Partition (FAT32) erstellen
rm -f /home/visionpi2000/VisionPi2000/settings.json
ln -s "$BOOT_DIR/settings.json" /home/visionpi2000/VisionPi2000/settings.json

# 15. Berechtigungen für den Benutzer 'visionpi2000' setzen (Audio & Arduino/USB)
sudo usermod -a -G audio,dialout visionpi2000

# 16. LightDM Autologin konfigurieren
sudo mkdir -p /etc/lightdm/lightdm.conf.d
sudo bash -c 'cat << '\''EOF'\'' > /etc/lightdm/lightdm.conf.d/99-autologin.conf
[Seat:*]
autologin-user=visionpi2000
user-session=openbox
EOF'

# 17. Autostart-Skript für Openbox erstellen (inkl. WLAN-Auto-Restore aus settings.json)
mkdir -p /home/visionpi2000/.config/openbox
cat << 'EOF' > /home/visionpi2000/.config/openbox/autostart
# Mauszeiger nach 0,1 Sekunden Inaktivität komplett ausblenden
unclutter -idle 0.1 -root &

# Bildschirmschoner und Stromsparmodus von X11 deaktivieren
xset s off
xset -dpms
xset s noblank

# Gespeichertes WLAN aus settings.json beim Booten automatisch wiederherstellen
python3 -c '
import json, subprocess, os
for p in ["/boot/firmware/settings.json", "/boot/settings.json"]:
    if os.path.exists(p):
        try:
            d = json.load(open(p))
            ssid = d.get("wifi_ssid") or d.get("ssid") or d.get("wlan_ssid")
            psk = d.get("wifi_psk") or d.get("psk") or d.get("wifi_password") or d.get("password") or d.get("wlan_psk")
            if ssid and psk:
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

# 18. Sounds generieren
echo "Generiere Sounds..."
cd /home/visionpi2000/VisionPi2000
mkdir -p sounds
if [ -f "generate_sounds.py" ]; then
    python3 generate_sounds.py
fi

# 19. Dateiberechtigungen für den Benutzer sicherstellen
sudo chown -R visionpi2000:visionpi2000 /home/visionpi2000/VisionPi2000
sudo chown -R visionpi2000:visionpi2000 /home/visionpi2000/.config

# 20. Sound einmalig auf 100% einstellen
amixer sset Master 100% 2>/dev/null

# 20b. Zeitzone dauerhaft auf Europe/Berlin setzen (CET/CEST)
if [ -f "/usr/share/zoneinfo/Europe/Berlin" ]; then
    echo "Setze Zeitzone dauerhaft auf Europe/Berlin..."
    sudo ln -snf /usr/share/zoneinfo/Europe/Berlin /etc/localtime
    echo "Europe/Berlin" | sudo tee /etc/timezone > /dev/null
fi

# 21. OverlayFS (Schreibschutz für Systempartition) aktivieren, Boot-Partition offen lassen
echo "Aktiviere System-Schreibschutz (OverlayFS)..."
sudo raspi-config nonint enable_overlayfs
sudo raspi-config nonint disable_bootro 2>/dev/null

sync

echo "========================================================================="
echo "Öffentliche Erstinstallation & Schreibschutz erfolgreich abgeschlossen!"
echo "Das System wird in 5 Sekunden im geschützten Modus neu gestartet..."
echo "========================================================================="
sleep 5
sudo reboot
