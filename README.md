# VisionPi2000 / OpenRetroDart

![Bullseye-Berries](VisionPi2000/Start_16_9.jpg)

**Custom Dartsports Engine • Developed by Oliver Müssig**  
**Ein alternatives, plattformunabhängiges Source-Available-Software- und Hardwaresystem als Retrofit-Lösung für klassische elektronische Dartautomaten der 90er- und 2000er-Jahre (z. B. Turnierdart-2000- oder Vision-Dart-Gehäuse).**

> **Wichtiger rechtlicher Hinweis (Disclaimer):**  
> *Dieses Projekt ist eine unabhängige, private Hobby-Entwicklung und steht in keinerlei Verbindung, Partnerschaft oder Sponsoring zu den Herstellern der Original-Hardware (wie Löwen-Entertainment o. Ä.). Alle genannten Marken-, Produkt- und Firmennamen sind Eigentum ihrer jeweiligen Inhaber und dienen hier ausschließlich der technischen Identifikation und Kompatibilitätsbeschreibung (Ersatzteil-, Reparatur- und Retrofit-Kontext). Das System greift nicht in geschützte Herstellungsverfahren ein, sondern stellt eine freie, alternative Firmware bereit, um defekte Original-Steuereinheiten privater Altgeräte durch moderne Eigenbau-Komponenten (z. B. Raspberry Pi und Arduino) zu ersetzen.*

**Die Nutzung, Modifikation und Weiterverbreitung dieses Projekts ist ausschließlich für private, nicht-kommerzielle Zwecke gestattet. Jegliche kommerzielle Nutzung oder Verwertung ist ausdrücklich untersagt, es sei denn, es liegt eine ausdrückliche schriftliche Genehmigung des Autors vor.**

---

## 🎯 Über das Projekt & Zielsetzung

Klassische Dartautomaten aus den späten 90er- und 2000er-Jahren (wie der **Turnierdart 2000** oder das **Vision Dart**) sind mechanisch oft unverwüstlich, leiden heute jedoch häufig unter defekten, veralteten oder nicht mehr beschaffbaren Original-Hauptplatinen (CPU-Boards).

**VisionPi2000** bietet eine nachhaltige Retrofit-Lösung, um solche Automaten vor dem Elektroschrott zu bewahren. Das Konzept erlaubt es, die **voll funktionsfähige Original-Peripherie** weiterzuverwenden – namentlich:

- das originale Gehäuse und die 4×16-Treffer-Matrix,
- die originalen, kaskadierten MAX7219-basierten LED-/Segmentanzeigen, Cricket-Markierungen, das Bullseye-Icon sowie die Spieler-Statuslampen,
- die originale **5-Tasten-Bedienung** (Rot, Blau, Grau, Start, Spielerwechsel) für die komplette Navigation und Steuerung im Gehäuse – inklusive **autonomer Leuchtmelder-Ansteuerung** (Aus, Dauerlicht, 2-Hz-Blinken) für die Tasten *Start* und *Spielerwechsel* (optional auch vollständig per Smartphone-Web-Fernbedienung steuerbar).

*(Hinweis zur Sensorik & Hardware-Platine: Die Fehlwurferkennung und der Spielerwechsel werden über moderne Piezo-Vibrationssensoren und Infrarot-Lichtschranken abgebildet. Neben dem klassischen Einzelmodul-Aufbau mit herausgetrennten Original-Platinenabschnitten und Optokoppler-Modul steht ab **Revision 4** eine komplette, bedrahtete **THT-Interface-Platine (`285 × 118 mm`)** inklusive Gerber-Dateien, BOM und Bauanleitung zum kostenlosen, privaten Eigenbau bereit – mit robusten `IRLZ34N`-MOSFET-Lampentreibern, EMV-Eingangsfiltern und integriertem Piezo- & PE-Schutzkonzept.)*

---

## ⚙️ Technische Besonderheiten & Key Features

- **Zwei vollwertige Hardware-Aufbauwege (Interface-Board Rev. 4 vs. Handverdrahtung):**
  - **Interface-Board Revision 4 (PCB, empfohlen):** Komplette, bedrahtete THT-Leiterplatte (`285 × 118 mm`, 2-Layer FR-4) inklusive kostenloser Gerber-, KiCad- und BOM-Daten. Der Arduino Mega 2560 wird über Kopf aufgesteckt, alle Originalstecker passen direkt, und integrierte EMV-/RC-Filter, `IRLZ34N`-MOSFET-Lampentreiber, drei getrennte Feinsicherungen sowie ein durchgehender PE-Schutzring sorgen für maximale Störfestigkeit und einen wartungsarmen Aufbau.
  - **Klassische Handverdrahtung (Einzelmodule, Stand vor Rev. 4):** Voll funktionsfähige, praxistaugliche Alternative mit Standard-Breakout-Modulen und herausgetrennten Original-Platinenabschnitten – ideal, wenn keine eigene Platine gefertigt werden soll. Konstruktionsbedingt fehlen hierbei durchgehende Masseflächen und integrierte EMV-Filter, weshalb dieser Aufbau in elektrisch störungsreichen Umgebungen sensibler auf externe Einstreuungen reagieren kann und einen höheren Verdrahtungsaufwand erfordert.
- **Umfangreicher Spielekatalog (9 Disziplinen, Bot- & Team-Modus):**
  - **X01 (301 / 501 / 701):** Mit Open In/Out, Double In, Double Out, Master Out sowie echtem **Team-Modus** (2er-Teams für 4, 6 oder 8 Spieler).
  - **Cricket:** Standard, Cut Throat, *You Pick It* (mit Vorab-Zahlenauswahl vor Runde 1) und *Crazy (Zufall)* – inklusive dynamisch skalierender Spielerbalken.
  - **Fruit Splasher:** Exklusives Action-Game mit den Modi *Juice Press* (Standard, Party, Battle-Modus mit Punkte-Klau über Bullseye) sowie *Berry Hunt* (10 oder 15 Runden mit direktem Hardware-Mapping auf die 6 Cricket-Anzeigen und das Bullseye-Symbol).
  - **Cyber Rallye:** Etappen-Rennen im Cyber-Circuit-Design (*Sprint 500 km*, *Grand Prix 900 km*, *Battle-Rallye 600 km*) mit Neon-Highway-Streckenkarte, Checkpoint-Schranken, Bullseye-Boxenstopp sowie Hardware-Mapping (Kilometer auf den Spieleranzeigen, Drittel-Fortschritt auf den Cricket-LEDs).
  - **Circuit Stack:** Taktisches Pyramiden-Spiel (*Standard 7 Runden*, *Blitz 5 Runden*, *Marathon 10 Runden*) mit 21 Power-Nodes (`1–20` + Bullseye) und **Kaskaden-Bonus** beim Wegbrechen unterer Stütz-Nodes.
  - **Klassiker & Training:** *Shanghai* (inkl. Sofortsieg), *Split Score* (9-Runden-Disziplin-Test), *Around the Clock* (Standard & Double Only) und *Elimination*.
  - **Solo- / Bot-Modus (*Bullseye-Berry*):** Animierter Computergegner in 3 Schwierigkeitsstufen (Original, Cyber, Ninja) für bis zu 7 menschliche Mitspieler.
  - **Komfort & UI-Details:** Durchgängige 8-Farben-Spielerpalette über alle 9 Spielmodule sowie **Wurf-Undo** (bis zu 3 Würfe je Runde direkt zurücknehmbar inkl. Wiederherstellung aller Hardware-Anzeigen).
- **MQTT Online-Multiplayer:** Vernetze zwei oder mehr VisionPi2000-Automaten über das Internet oder das lokale Netzwerk (Host/Gast-System) – inklusive Disziplin-Filter, automatischer Raumauswahl bei mehreren offenen Lobbys, deterministischer Zufallssynchronisation, QR-Code für einen parallelen Smartphone-Videochat und schlanken senkrechten Status-Randleisten.
- **Integrierter Web-Streamer, Smartphone-Fernsteuerung & Live-Diagnose:** Über Port `8080` (`http://<IP-des-Pi>:8080`) stellt der Automat einen ressourcenschonenden MJPEG-Livestream (**4-stufige adaptive Auflösung/Bildrate** je nach LAN-/WLAN-Qualität; *ohne Zuschauer 0 % CPU und 0 MB RAM*), eine reaktionsschnelle **Browser-Fernbedienung** für alle 5 Automaten-Tasten (inkl. TV-Modus) sowie eine **Live-Systemdiagnose** (CPU-Temperatur, RAM, Last, Uptime, Takt-/Netzteilstatus, 5-V-VCC-Monitor inkl. Tiefstwert-Log, Live-Piezo-Referenz, Arduino-Firmware & WLAN-Status) bereit.
- **Optimiert für Raspberry Pi 3B, 3B+ & 4B (bereits ab 1 GB RAM):** Durch 24-Bit-Surfaces, Zero-Lag-Asset-Preloading beim Booten, 16-MB-Journal-Deckelung im RAM und Deaktivierung unnötiger Systemdienste läuft das komplette System stabil ab **1 GB RAM** – inklusive automatischer Kernel-Fixes für USB-Stabilität (`dwc_otg`-FIQ-Fix), Analog-Audio (`[pi3]`) und HDMI-Hotplug (`vc4.force_hotplug=3`).
- **Präzises Hardware-Mapping & native 5-Tasten-Steuerung:** Die `display_mapper_Vision_Dart.py` steuert alle 5 MAX7219-Stränge klassischer THT-Displays zu 100 % synchron über den Arduino Mega an. Die komplette Bedienung erfolgt über die originalen 5 Gehäusetasten (inkl. 3er-Kombi **ROT + BLAU + GRAU** für System-Overlay / Spielabbruch) oder per Web-Remote.
- **Präzise Sensorik (Piezo-Autokalibrierung & IR-Spielerwechsel):** Fehlwurferkennung über die interne `1,1-V`-Referenz mit Software-Hüllkurvendetektor (`τ = 33 ms`), Dauer-/Energie-Gate, automatischer **7-Schlag-Tap-Test-Kalibrierung**, Live-Schwellwert (`10–750`, Standard `80`) und CSV-Referenzexport; automatischer Spielerwechsel per IR-Sensor (beide Sensoren separat im Service-Menü schaltbar).
- **Native 4:3- & 16:9-Unterstützung (3 Auflösungen):** Volle Unterstützung für klassische 4:3-Monitore (`1024×768`) sowie 16:9-Widescreen-Displays in **HD (`1280×720`, empfohlen für Pi 3B / 3B+ und Pi 4B 1 GB)** oder **Full-HD (`1920×1080`, ab Pi 4B)** – direkt im Service-Menü umschaltbar.

---

## 🛠️ System-Eigenschaften & Betriebssystem-Hinweise

- **Ausfallsicheres Betriebssystem (Read-Only OverlayFS):** Das System läuft im geschützten Read-Only-Modus (`OverlayFS`). Dadurch sind Dateisystem-Schäden an der SD-Karte ausgeschlossen, selbst wenn der Automat nach dem Spielen direkt über den Hauptschalter stromlos geschaltet wird.
- **Verbessertes Sicherheitskonzept (Fertig-Image / Appliance-Modus):** Im bereitgestellten SD-Karten-Image ist **SSH standardmäßig gesperrt** und es ist **kein Benutzerpasswort hinterlegt**. Es existieren weder Standard-Passwörter noch offene Fernzugriffsports im Heimnetzwerk – Bedienung, Konfiguration und System-Updates erfolgen ausschließlich direkt über den Automaten selbst.
- **Flexible WLAN-Einrichtung & Konfiguration auf der Boot-Partition:** Obwohl das Hauptsystem schreibgeschützt ist, liegt die zentrale Konfigurationsdatei `settings.json` (für Bildformat, Display-Mapper, MQTT-Broker und WLAN-Daten) per Symlink verknüpft direkt auf der FAT32-Boot-Partition (`/boot/firmware/settings.json`). Die Einrichtung – insbesondere die WLAN-Anbindung – lässt sich dadurch auf drei Wegen bequem vornehmen:

  **I. Über das Service-Menü (WPS):** Im Service-Menü unter „WLAN & Einrichtung“ auf Knopfdruck mit dem Router koppeln.

  **II. Über das Service-Menü (WLAN-Hotspot Setup):** Eigenständiger Setup-Hotspot (`VisionPi2000-Setup`) mit zwei QR-Codes (1. WLAN verbinden, 2. Setup-Webseite auf Port `8081` öffnen), Netzwerkliste und automatischem Zurücksetzen in den Station-Modus nach Abschluss.

  **III. Manuell am PC (Offline):** SD-Karte in einen beliebigen PC stecken und die Datei `settings.json` direkt auf dem Laufwerk `bootfs` mit einem Texteditor anpassen (`"wifi_ssid"`, `"wifi_password"`, `"format": "4:3"`, `"16:9_720"` oder `"16:9"`).

- **Integriertes Service-Menü, Spieleanleitung & Projekt-Info:** Direkt über das Hauptmenü aufrufbare Module im Cyber-Circuit-Design für Hardware-Diagnose (Matrix-, Sensor-, Lampen- und MAX7219-Tests), WLAN-Setup (WPS & Hotspot), ein detailliertes Regelwerk aller Spiele (mit Blätterfunktion) sowie System-Informationen.
- **Online-Update (OTA) über `stable` oder `main`:** Über das Service-Menü entsperrt das System kurzzeitig die Partition (`/media/root-ro`), lädt den aktuellen Stand aus dem gewählten Branch (`stable` oder `main`) von GitHub in den RAM, bettet benötigte Python-Module (`paho-mqtt`, `qrcode`) direkt Trixie-sicher ein, rüstet RAM- und System-Optimierungen nach und verriegelt die SD-Karte anschließend sofort wieder.
- **Arduino-Firmware-Update (OTA) im Service-Menü:** Vorkompilierte ATmega2560-Firmware (`.hex` + SHA256-Prüfsumme aus GitHub Actions) lässt sich direkt im Service-Menü unter *Einstellungen & Update* per `avrdude` auf den Arduino Mega 2560 flashen – ohne Ausbau und ohne PC.

---

## 🧰 Benötigte Hardware & Stückliste

Der Nachbau von **VisionPi2000** ist auf **zwei voneinander unabhängigen Wegen** möglich:

| Kriterium | **Variante A: Interface-Board Rev. 4 (PCB)** *(empfohlen)* | **Variante B: Handverdrahtung (Einzelmodule)** |
| :--- | :--- | :--- |
| **Prinzip** | Eine komplette THT-Leiterplatte (`285 × 118 mm`) per Gerber-Upload fertigen lassen und selbst bestücken | Klassischer Aufbau mit Einzelmodulen, Hutschiene und herausgetrennten Original-Platinenabschnitten |
| **Original-Platine** | Bleibt unversehrt (alle Originalstecker `MTA-100/156`, `Molex`, `IDC` sitzen neu auf dem Board) | Defekte Original-Platine wird zersägt, um die Steckerleisten weiterzuverwenden |
| **Zusatzmodule** | **Keine** Breakout-Boards, **kein** Optokoppler-Modul, **keine** Hutschienen nötig | Arduino-Breakout, IDC20P-Breakout, ATX-Adapter, Optokoppler-Modul & Hutschienen erforderlich |
| **Tastenbeleuchtung** | Originale 1,2-W-Glühlampen **oder** 12-V-LEDs direkt über `IRLZ34N`-MOSFETs | Stromsparende 12-V-Arcade-LED-Birnchen erforderlich (Direktansteuerung über Optokoppler) |
| **EMV-, Piezo- & PE-Schutz** | Vollständig integriert (Matrix-/Taster-RC-Filter, Piezo Rev. 3, 3 Sicherungen, PE-Ring + Y2-RC) | Muss bei Bedarf diskret ergänzt werden (Piezo-Schutz Rev. 3 frei verdrahtet) |
| **Störfestigkeit & Praxiseinsatz** | **Maximale Betriebssicherheit:** Durchgehende GND-Massefläche, definierte Eingangsfilter und steckbare Originalanschlüsse sorgen für hohe EMV-Immunität und geringsten Wartungsaufwand | **Voll funktionsfähig & praxistauglich**, jedoch konstruktionsbedingt ohne durchgehende Massefläche/RC-Filter etwas sensibler gegenüber externen Störeinflüssen (z. B. lange Leitungen, Schaltnetzteile) und aufwendiger in Aufbau & Fehlersuche |

---

### 1. Gemeinsame Basis-Hardware (für beide Aufbauvarianten erforderlich)

Unabhängig davon, ob du mit dem **Rev.-4-PCB** oder per **Handverdrahtung** baust, benötigst du folgende Kernkomponenten:

- **Host-System (3 unterstützte Varianten):**
  - **Raspberry Pi 3B+ (1 GB RAM) – Preis-Leistungs-Tipp bei Neukauf:** Regulär und günstig lieferbar (Produktion mind. bis 2030), bringt ab Werk einen Metall-Heatspreader für bessere Wärmeabfuhr, **5-GHz-WLAN** sowie eine normale Standard-HDMI-Buchse mit – inkl. Alu-Kühlergehäuse und 8-GB-Micro-SD-Karte ca. **55,00 € – 65,00 €**.
  - **Raspberry Pi 3B (1 GB RAM):** Vollständig unterstützt (ideal, wenn bereits ein Pi 3B vorhanden ist). *Da der 3B nur 2,4-GHz-WLAN besitzt, wird für die Nutzung des Web-Livestreams sowie für das Online-Spiel ein **LAN-Kabel** empfohlen (Updates laufen auch über WLAN problemlos).*
  - **Raspberry Pi 4B (1 GB / 2 GB RAM):** Bietet zusätzliche Leistungsreserve für Full-HD (`1920×1080`) und kürzere Startzeiten – inkl. Gehäuse und 8-GB-Micro-SD-Karte ca. **60,00 € – 75,00 €** *(die 1-GB-Variante ist im Einzelhandel allerdings oft schwer zu bekommen oder überteuert)*.
- **Interface-Brücke:** Arduino Mega 2560 Klon (z. B. Keyestudio Mega 2560 Plus) – ca. **15,00 € – 20,00 €** zur Ansteuerung der Matrix, der gemultiplexten LED-/Segmentanzeigen (MAX7219-Kaskaden), der Tasten-Leuchtmelder sowie der Sensoren.
- **Vorhandene Automaten-Peripherie:** Originale 4×16-Target-Matrix, 5 Bedientaster sowie originale LED-Kaskaden und Segmentdisplays des Automaten (in **bedrahteter THT-Ausführung**).

| Gemeinsame Peripherie (beide Varianten) | Beschreibung / Details | Ungefährer Preis |
| :--- | :--- | :--- |
| **Hailege E18-D80NK** | 2 Stk. Infrarot-Lichtschranken / Hindernisvermeidungssensoren (Spielerwechsel) | ca. 9,79 € |
| **Youmile Piezoelektrischer Keramik-Vibrationssensor** | 5 Stk. Analog-Modul mit Dupont-Kabeln (Fehlwurferkennung) | ca. 7,99 € |
| **Speedlink TWOXO Stereo-PC-Lautsprecher** | Klein, 3,5-mm-Klinke, 10 W, schwarz | ca. 8,00 € |
| **Entkoppelte 5-V-Versorgung für den Pi** | Entweder **12-V-auf-5-V-DC/DC-Step-Down-Wandler (mind. 3 A)** *(bei Rev. 4 direkt an Klemme `J_DCDC` anschließbar)* **oder** separates 5-V-USB-Netzteil (z. B. Nongxiang 40-W-Ladegerät, ca. 22,99 €) | ca. 8,00 € – 22,99 € |
| **Tbest Micro-HDMI-zu-VGA-Adapter** *(optional)* | Videokonverter-Adapter (1080p) – *nur für Pi 4B bei VGA-Monitor; Pi 3B/3B+ hat Standard-HDMI (alternativer Adapter für 3B/3B+: MT-VIKI HDMI zu VGA Adapter Stecker auf Buchse 1080P)* | ca. 9,87 € |

> **⚡ Allgemeine Empfehlung zur 5-V-Stromversorgung (für alle Raspberry-Pi-Modelle):**  
> Um Spannungseinbrüche (*Undervoltage*), Störungen auf der USB-Verbindung zum Arduino oder Audio-Nebengeräusche durch Lastspitzen der Automaten-Peripherie (LED-Anzeigen, Lampen, Sensoren) dauerhaft auszuschließen, wird dringend empfohlen, die **5-V-Versorgung des Raspberry Pi (unabhängig vom Modell – Pi 3B, 3B+ oder 4B) von der übrigen 5-V-Schiene zu entkoppeln**:
> - **Option 1 (DC/DC-Wandler):** Ein eigener, stabiler **12-V-auf-5-V-Step-Down-Wandler (mind. 3 A)** direkt an der 12-V-Schiene des Automaten-Netzteils (bei Rev. 4 an `J_DCDC`) exklusiv für den Raspberry Pi.
> - **Option 2 (Separates Netzteil):** Ein eigenes, hochwertiges **5-V-Netzteil** (z. B. offizielles Raspberry-Pi-Netzteil oder Marken-USB-Netzteil) mit kurzem, ausreichend dickem Anschlusskabel.
> - **Wichtig bei entkoppelter Versorgung:** Alle Massen (**GND**) zwischen Raspberry Pi, Arduino und Peripherie müssen weiterhin sauber und sternförmig miteinander verbunden sein (siehe Abschnitt *Verdrahtung*).

> **💡 Zusätzliche Hinweise für den Betrieb mit Raspberry Pi 3B / 3B+:**
> - **Netzwerk / Webstream & Online-Spiel:** Der **Raspberry Pi 3B** verfügt nur über **2,4-GHz-WLAN** – für Updates reicht das aus, bei aktiver Nutzung des **Web-Livestreams** sowie für das **Online-Spiel** wird jedoch ein **Netzwerkkabel (LAN)** empfohlen. Der **Raspberry Pi 3B+** (sowie **Pi 4B und höher**) beherrscht zusätzlich **5-GHz-WLAN** und liefert damit genug Reserve für Stream, Online-Partien und Spielbetrieb.
> - **Micro-USB-Kabel:** Unbedingt ein **kurzes, hochwertiges Micro-USB-Kabel** mit ausreichendem Leitungsquerschnitt verwenden. Lange oder dünne Kabel verursachen am Pi 3B/3B+ schnell Unterspannung beim Booten oder im Spielbetrieb.
> - **Kühlung:** Ein vollflächiges **passives Aluminium-Kühlergehäuse** (z. B. *Geekworm P252*, ca. 12–15 €) oder ein kleiner Lüfter wird dringend empfohlen – einfache aufgeklebte Mini-Kühlkörper reichen bei Dauerbetrieb im Bildschirmschoner nicht aus. *(Hinweis zum P252: Beim Pi 3B das dicke Wärmeleitpad verwenden, beim Pi 3B+ das dünne.)*
> - **Auflösung:** Auf dem Pi 3B / 3B+ maximal **`4:3` (`1024×768`)** oder **`16:9_720` (`1280×720` HD)** nutzen (kein `1920×1080` Full-HD).
> - **HDMI-Anschluss:** Pi 3B und 3B+ besitzen eine **Standard-HDMI-Buchse** – ein Micro-HDMI-Adapter ist nur beim Raspberry Pi 4B erforderlich.

---

### 2. Zusätzlich für Variante A: Aufbau mit Interface-Board Revision 4 (PCB, empfohlen)

Wenn du das **VisionPi2000 Interface Board (Rev. 4)** nutzt, benötigst du **keine** der unten aufgeführten Handverdrahtungs-Module. Stattdessen brauchst du nur:

- **1× Leerplatine VisionPi2000 Rev. 4 (`285 × 118 mm`, 2-Layer FR-4, 1,6 mm, bleifreies HASL):** Direkt über die kostenlosen Gerber-Daten ([`VisionPi2000_Rev4_Gerber.rar`](Dokumentation/Entwicklung_PCB/VisionPi2000_Rev4_Gerber.rar)) bei einem Leiterplattenhersteller deiner Wahl bestellbar.
- **THT-Bauteile & Steckverbinder gemäß Stückliste (118 Einzelteile):** Alle Widerstände, Kondensatoren, Dioden, 3× `IRLZ34N` MOSFETs, 3× Sicherungshalter inkl. Feinsicherungen (`0,5 A / 1,25 A / 4,0 A`), extralange Stiftleisten (`≥ 15 mm`, ideal `18 mm`) für den Arduino Mega sowie die passenden Original-Steckverbinder (`TE MTA-100/156`, `Molex 8619`, `IDC 2×10p`, `Phoenix MCV/MKDS`, `J_PE`). Die vollständige Bestellliste liegt als [`VisionPi2000_Rev4_BOM_v2.csv`](Dokumentation/Entwicklung_PCB/VisionPi2000_Rev4_BOM_v2.csv) im Ordner `Dokumentation/Entwicklung_PCB/`.
- **Entfällt komplett bei Variante A:** Kein Zersägen der Original-Platine, kein GeeekPi Terminal Block Breakout Board, kein Keenso IDC20P-Breakout, keine DollaTek ATX-Platine, kein DST-1R4P-N Optokoppler-Modul, keine Hutschienen und keine Hutschienen-Adapter.

---

### 3. Zusätzlich für Variante B: Aufbau per Handverdrahtung (nur erforderlich ohne PCB-Board)

Die folgenden Komponenten werden **ausschließlich** benötigt, wenn du das Projekt **ohne das Rev.-4-PCB** klassisch von Hand mit Einzelmodulen aufbaust:

- **Original-Platinenabschnitte (Reuse):** Herausgetrennte Segmente aus einer defekten Original-Platine (Matrixstecker, Spannungsversorgung, Display-Spannungsversorgung und Tasterstecker) zur passgenauen Weiternutzung der Originalkabelbäume.

| Zusatzkomponente (nur für Handverdrahtung ohne PCB!) | Beschreibung / Details | Ungefährer Preis |
| :--- | :--- | :--- |
| **GeeekPi Terminal Block Breakout Board** | HAT mit Reset-Button & LED-Anzeige für Arduino MEGA 2560 R3 | ca. 31,99 € |
| **Keenso Klemmenblock Breakout-Leiterplatte** | IDC20P-20-Pin-Schnittstellenhalterung mit DIN-Schienen-Montagefüßen | ca. 15,19 € |
| **DollaTek ATX-Netzteilplatine** | ATX-Netzteil-Breakout-Transferplatine / Spannungsverteiler | ca. 7,99 € |
| **DST-1R4P-N 4-Kanal-Optokoppler-Platine** | Isolationsmodul / Pegelwandlerplatine (5 V → 12 V) für Beleuchtung & Taster-LEDs | ca. 13,99 € |
| **2× Arcade-LED-Birnchen (Start & Spielerwechsel)** | Über [dartdoktor.de](https://www.dartdoktor.de) beziehbare LED-Leuchtmittel *(bei Optokoppler-Ansteuerung statt 1,2-W-Glühlampen erforderlich)* | ca. 4,00 € |
| **QWORK Hutschiene (3 Stk.)** | Montageschiene DIN, 35 mm breit, 7,5 mm hoch, 300 mm lang | *Variabel* |
| **Binmiza Hutschienen-Adapter-Set** | 20 Stk. (10 Sätze) PCB-DIN-C45-Halter mit Schrauben | ca. 7,99 € |
| **Piezo-Schutzbauteile (Rev. 3, diskret)** | `1 MΩ`, `5,1-V`-Z-Diode (`BZX55C5V1`), `4,7 kΩ`, `1N5819`-Schottky, `2,2 nF` (Aufbau siehe `Dokumentation/VisionPi2000 Piezo-Schutzschaltung (REV. 3).pdf`) | ca. 1,50 € |

---

### 💰 Gesamtkosten-Kalkulation (Ungefährer Richtwert beider Varianten)

- **Gemeinsame Basis (Pi 3B+/4B 1 GB inkl. Kühlergehäuse & SD + Arduino Mega 2560 + Sensoren, Lautsprecher & 5-V-Versorgung):** ca. **115,00 € – 135,00 €** *(je nach Pi-Modell, DC/DC vs. USB-Netzteil und ggf. VGA-Adapter)*
- **Variante A – mit Interface-Board Revision 4 (PCB):** Basis + anteilige PCB-Fertigung & THT-Bauteile gemäß BOM (ca. **45,00 € – 65,00 €** bei Einzel-/Sammelbestellung) → **gesamt ca. 160,00 € – 200,00 €** *(sauberster Aufbau, kein Kabelverhau)*
- **Variante B – klassische Handverdrahtung (Einzelmodule):** Basis + Handverdrahtungs-Module (~82,65 € exkl. Hutschienen) → **gesamt ca. 200,00 € – 218,00 €** *(exklusive variabel bepreister Hutschienen)*

---

## 🔌 Verdrahtung & Schnittstellenbeschreibung

> **⚠️ Wichtiger Sicherheitshinweis zur Verkabelung & Stromversorgung:**  
> Die **5-V-Versorgung des Raspberry Pi** sollte (unabhängig vom Pi-Modell) möglichst über einen eigenen **12-V/5-V-DC/DC-Wandler** oder ein **separates 5-V-Netzteil** von der übrigen Automaten-Peripherie entkoppelt werden. Werden mehrere separate Netzteile oder Stromquellen (z. B. USB-Netzteile / DC/DC-Wandler für Raspberry Pi und Verstärker/Peripherie) im System verwendet, **müssen unbedingt sämtliche Massen (GND) aller verwendeten Netzteile und Komponenten sternförmig miteinander verbunden werden**, um Potentialunterschiede, Signalfehler und Fehlfunktionen bei der seriellen Datenübertragung zu verhindern!

### 🧩 Variante A (empfohlen): VisionPi2000 Interface Board – Revision 4 (PCB)

Alle Unterlagen zum **VisionPi2000 Interface Board (Revision 4)** werden kostenlos und ohne kommerzielle Absicht für den privaten Nachbau bereitgestellt (kein Bausatz- oder Platinenverkauf – Fertigung z. B. direkt über einen beliebigen Leiterplattenhersteller per Gerber-Upload).

![VisionPi2000 Interface Board Revision 4](Dokumentation/Entwicklung_PCB/VisionPi2000_Interface-Board_Revision_4.png)

#### Wesentliche technische Verbesserungen in Revision 4
* **3-Kanal-MOSFET-Treiberstufe statt Optokoppler-Modul:** Drei N-Kanal-Logic-Level-MOSFETs (`IRLZ34N`, Low-Side, `330 Ω` Gate-Serie, `10 kΩ` Pull-down) für `D3` (Scheibenbeleuchtung), `D11` (LED Start) und `D12` (LED Spieler) – ausgelegt für hohe Kaltstartströme von 1,2-W-Lampen und definierten Sperrzustand beim Booten/Reset.
* **EMV-feste 4×16-Target-Matrix (`D22–D28` / `D30–D45`):** `100 Ω` Serienwiderstände an den Scan-Zeilen, `330 Ω` Serienwiderstände, `10 kΩ` externe Pull-ups an `+5V_ARD` (effektiv `~6,7–8,3 kΩ`) sowie `470 pF` HF-Filterkondensatoren gegen GND an allen 16 Spalten (`τ ≈ 155 ns`, kein Ghosting, keine Geister-Treffer).
* **Entstörte Bedientaster (`D46–D50`):** `330 Ω` Serie, `10 kΩ` Pull-up an `+5V_ARD` und `10 nF` Filterkondensatoren gegen GND für alternde Mikroschalter und lange Kabelbäume.
* **Integrierte Piezo-Schutzschaltung (Rev. 3 an `A0`):** Zweistufiger Schutz (`1 MΩ` + `5,1-V`-Z-Diode `BZX55C5V1` + `4,7 kΩ` + `1N5819`-Schottky + `2,2 nF` RC-Tiefpass bei `fg ≈ 15,4 kHz`).
* **Sauberer Upper-Display-Bus (`D4–D10`) & IR-Schutz (`D2`):** `100 Ω` Serienwiderstände auf allen SPI-Leitungen (bewusst ohne Kondensatoren für steile `4-µs`-Flanken); IR-Sensor aus `+5V_ARD` versorgt (keine Fremdspeisung bei ausgeschaltetem Pi/Arduino) + `330 Ω` ESD-Schutzwiderstand.
* **Galvanische 5-V-Trennung, Absicherung & PE-Schutzkonzept:** `+5V_EXT` (Automatennetzteil) und `+5V_ARD` (Arduino-USB) sind im Layout vollständig getrennt. Drei `5×20-mm`-Feinsicherungen (`F1: 0,5 A`, `F2: 1,25 A`, `F3: 4,0 A`), ein durchkontaktierter PE-Schutzring (`H1–H6` + `J_PE`) sowie ein zentrales RC-Glied (`10 nF` Klasse-Y2 `300 V AC` ∥ `2× 470 kΩ` = `940 kΩ` Bleeder) leiten HF/ESD ab und verhindern 50-Hz-Brummschleifen.
* **Mechanik & Bauraum:** `285,0 × 118,0 mm` (2-Layer FR-4, 1,6 mm, THT-bestückbar), passt auf die oberen 6 Original-Befestigungspunkte (`H1–H6`, `Ø 4,5 mm`); der Arduino Mega 2560 wird über Kopf (`≥ 15 mm` / ideal `18 mm` Stiftleisten) aufgesteckt, darunter bleiben ca. `285 × 85 mm` freier Bauraum für den Raspberry Pi und den 12-V/5-V-DC/DC-Wandler.

#### Direktlinks zu Gerber-Dateien, Stückliste & PCB-Bauanleitung (Rev. 4)
* 📖 **PCB-Aufbau-, Sicherheits- & Prüf-Anleitung (Schritt-für-Schritt):** [`Dokumentation/Entwicklung_PCB/README.md`](Dokumentation/Entwicklung_PCB/README.md)
* 🏭 **Gerber-Fertigungsdaten (2-Layer FR-4):** [`Dokumentation/Entwicklung_PCB/VisionPi2000_Rev4_Gerber.rar`](Dokumentation/Entwicklung_PCB/VisionPi2000_Rev4_Gerber.rar)
* 🛠️ **KiCad-Projekt (komplett geroutet):** [`Dokumentation/Entwicklung_PCB/VisionPi2000_Rev4_KiCad_komplett_geroutet.rar`](Dokumentation/Entwicklung_PCB/VisionPi2000_Rev4_KiCad_komplett_geroutet.rar)
* 📋 **Vollständige Stückliste / BOM (inkl. MPN & Footprints):** [`VisionPi2000_Rev4_BOM_v2.csv`](Dokumentation/Entwicklung_PCB/VisionPi2000_Rev4_BOM_v2.csv)
* 📐 **Stromlaufplan, Maßskizze & Funktionsgruppen:** [`VisionPi2000_Stromlaufplan_Rev.4.png`](Dokumentation/Entwicklung_PCB/VisionPi2000_Stromlaufplan_Rev.4.png) · [`VisionPi2000_Rev4_Massskizze.png`](Dokumentation/Entwicklung_PCB/VisionPi2000_Rev4_Massskizze.png) · [`VisionPi2000_Revision_4_Funktionsgruppen-Zusammenfassung.pdf`](Dokumentation/Entwicklung_PCB/VisionPi2000_Revision_4_Funktionsgruppen-Zusammenfassung.pdf)

---

### 🔧 Variante B (ohne eigenes PCB): Klassische Handverdrahtung mit Einzelmodulen

Die klassische Handverdrahtung (Revisionsstand vor Rev. 4) ist vollständig funktionsfähig und im Praxiseinsatz bewährt – sie eignet sich besonders, wenn bereits Breakout-Module vorhanden sind oder keine eigene Leiterplatte gefertigt werden soll. Da hierbei auf eine durchgehende Massefläche, fest integrierte Matrix-/Taster-RC-Filter sowie den umlaufenden PE-Schutzring verzichtet wird, sollte besonders auf kurze, saubere Leitungsführungen, sternförmige Masseverbindungen (`GND`) und die diskrete [Piezo-Schutzschaltung (REV. 3)](Dokumentation/VisionPi2000%20Piezo-Schutzschaltung%20%28REV.%203%29.pdf) geachtet werden, um externe Störeinflüsse (z. B. durch Schaltnetzteile oder benachbarte Verbraucher) zu minimieren.

Die komplette Schnittstellenbeschreibung inklusive Pin-Belegungen (Matrix, 7-Segment-Anzeigen, Leuchtmelder, Beleuchtungsrelais, IR-Sensor, Piezo) sowie Detailfotos zur Wiederverwendung herausgetrennter Original-Platinenabschnitte befinden sich im Ordner **`Dokumentation/`**.

---

## 🚀 Installation & Update

### 1. Vorbereitung der Hardware (immer erforderlich)

Flashe zunächst den bereitgestellten Arduino-Sketch (`Arduino-MEGA-2560_Schnittstellen_VisionPi2000.ino`) über die Arduino IDE auf den Arduino Mega 2560.

---

### 2. Option A: Fertiges SD-Karten-Image flashen (empfohlen)

Der einfachste und schnellste Weg ist das einsatzbereite **VisionPi2000-Image (`.img.xz`)** aus dem Bereich **Releases** dieses Repositories. Alle System-Optimierungen, Kiosk-Einstellungen und der Schreibschutz sind darin bereits vorkonfiguriert.

1. **Image herunterladen:** Lade die aktuelle `.img.xz`-Datei aus den **GitHub Releases** herunter (ein vorheriges Entpacken ist nicht notwendig).
2. **Auf SD-Karte schreiben (mind. 8 GB):**
  - **Mit balenaEtcher:** *Flash from file* → `.img.xz` auswählen → SD-Karte wählen → *Flash!*
  - **Mit Raspberry Pi Imager:** *Raspberry Pi 3* oder *Raspberry Pi 4* wählen → *Betriebssystem wählen → Eigenes Image verwenden* → `.img.xz` auswählen → SD-Karte wählen. **Wichtig:** Bei der Abfrage zu den *OS-Anpassungen* auf **„Nein“** klicken (keine eigenen Benutzer-, Passwort- oder WLAN-Daten injizieren), damit das Image im sicheren Werkszustand bleibt.
3. **Erster Start im Automaten:** Stecke die SD-Karte in den Raspberry Pi (3B, 3B+ oder 4B) und schalte den Automaten ein. Beim allerersten Start erweitert das System automatisch die Partition auf die volle Kapazität deiner SD-Karte, erzeugt eindeutige System-IDs, aktiviert den **OverlayFS-Schreibschutz** und führt **einmalig einen automatischen Neustart** durch. *(Den Automaten während dieser ersten ca. 1–2 Minuten bitte nicht ausschalten.)*
4. **WLAN verbinden:** Nach dem Neustart kannst du den Automaten direkt im **Service-Menü per WPS-Knopfdruck oder über das WLAN-Hotspot-Setup (QR-Code)** mit deinem Router koppeln – alternativ hinterlegst du SSID und Passwort offline am PC in der Datei `settings.json` auf der Partition `bootfs`.

> **🔒 Sicherheitskonzept des fertigen Images (Appliance-Modus):**  
> Aus Sicherheitsgründen ist **SSH im fertigen Image dauerhaft gesperrt** und für den Systembenutzer **`visionpi2000` ist kein Login-Passwort hinterlegt**. Es existieren somit keine bekannten Standard-Passwörter und keine offenen Fernzugriffsports im Heimnetzwerk. Der Zugriff auf Einstellungen, WLAN-Kopplung, Hardware-Tests und **System-Updates erfolgt ausschließlich direkt am Automaten über das integrierte Service-Menü**.

---

### 2. Option B: Manuelle Installation (Alternative für erfahrene Nutzer)

Wer das System lieber selbst auf einem frischen **Raspberry Pi OS Lite** (Bookworm / Trixie) aufsetzen oder bewusst einen eigenen SSH-Zugang behalten möchte, kann das automatische Setup-Skript nutzen.

> **⚠️ Wichtiger Hinweis zum Systembenutzer:**  
> Bei der manuellen Einrichtung muss der Hauptbenutzer zwingend den Namen **`visionpi2000`** tragen, da alle Systempfade (`/home/visionpi2000/VisionPi2000/`), Autostart-Skripte und Berechtigungen fest darauf ausgelegt sind!

Das Master-Skript `Software_u_Setup.sh` erledigt die komplette Einrichtung vollautomatisch: Es setzt das USB-Stromlimit hoch, verankert die Kernel-Parameter für USB-Stabilität (`dwc_otg`-FIQ-Fix & `usbcore.autosuspend=-1`), HDMI-Hotplug (`vc4.force_hotplug=3`), WLAN-Ländercode (`DE`) sowie den Pi-3B-Audio-Fix (`[pi3]`), deaktiviert den WLAN-Energiesparmodus, schaltet unnötige Hintergrunddienste für den 1-GB-RAM-Betrieb ab, installiert die minimale X11/Openbox-Kiosk-Umgebung, lädt den aktuellen **`stable`**-Branch von GitHub, installiert die geprüfte BCM43455-WLAN-Firmware (`7.45.265`) direkt aus `Pi_Setup/`, bettet `paho-mqtt` sowie `qrcode` direkt ein, generiert die Sounddateien, verlinkt die `settings.json` auf die Boot-Partition und aktiviert abschließend den schützenden **OverlayFS-Schreibschutz**.

Führe dazu (eingeloggt als Benutzer `visionpi2000`) folgenden Befehl aus:

```bash
curl -sSL https://raw.githubusercontent.com/muessio/VisionPi2000/stable/Pi_Setup/Software_u_Setup.sh | bash
```

---

### 3. System-Aktualisierung (Update)

Um einen Automaten auf den neuesten Stand des `stable`-Zweigs zu bringen, öffne direkt am Gerät das **Service-Menü** und starte dort die **Online-Update-Funktion**. Der Automat entsperrt den Schreibschutz für den Update-Vorgang selbstständig, installiert die aktuelle Version und verriegelt das System danach sofort wieder. Über den direkt darunter liegenden Punkt **Arduino-Firmware (Online via GitHub)** lässt sich anschließend bei Bedarf auch die Firmware des Arduino Mega 2560 direkt am Automaten per `avrdude` aktualisieren (inkl. SHA256-Prüfung und Protokoll unter `/boot/firmware/arduino_update_log.txt`).

*(Nur für manuell installierte Systeme mit aktiviertem SSH-Zugang alternativ per Terminal:)*

```bash
curl -sSL https://raw.githubusercontent.com/muessio/VisionPi2000/stable/Pi_Setup/Update.sh | bash
```

---

## 🛡️ Sicherheit, Kompatibilität & Geistiges Eigentum (IP)

Eine kompakte öffentliche Übersicht zu Sicherheitshinweisen (für Handverdrahtung & Rev.-4-PCB), Urheberrecht/Lizenz und Schutzrechts-Abgrenzung findest du in **[`SECURITY_AND_IP.md`](SECURITY_AND_IP.md)**.

* **Kurzfassung Sicherheit:** Vor Arbeiten im geöffneten Automaten allpolig vom Netz trennen. Die VisionPi2000-Elektronik arbeitet ausschließlich mit Kleinspannung (`+5 V / ±12 V DC`); die Automaten-5-V (`+5V_EXT`) und die Arduino-USB-5-V (`+5V_ARD`) bleiben getrennt. Vor dem ersten Einschalten stets Sicht- und Multimeter-Kurzschlussprüfung durchführen (für das Rev.-4-Board gemäß Prüfprotokoll in [`Dokumentation/Entwicklung_PCB/README.md`](Dokumentation/Entwicklung_PCB/README.md)).
* **Kurzfassung IP & Lizenz:** Eigenständige, unentgeltliche Source-Available-Entwicklung (`Custom Dartsports Engine • Developed by Oliver Müssig`) ohne kommerzielle Absicht und ohne Original-ROMs, EPROMs oder fremde Logos. Nennungen älterer Automatenmodelle dienen ausschließlich als beschreibender Kompatibilitätshinweis.
* **Hinweis:** Technische Eigenbetrachtung für die Community – keine formale Rechts- oder Sicherheitsberatung. Fertigung, Aufbau und Betrieb erfolgen auf eigene Verantwortung.

---

## ☕ Unterstützung & Spenden (Support the Project)

**VisionPi2000** ist ein freies, in der Freizeit entwickeltes Source-Available-Hobbyprojekt und wird nicht hinter einer Paywall versteckt. Die Nutzung ist für Privatpersonen im Rahmen der Lizenzbestimmungen frei.

Die Entwicklung, das Testen auf echter Hardware, die Programmierung des Bot-Gegners und das Bereitstellen der Live-Stream-Architektur kosten jedoch sehr viel Zeit und gelegentlich auch Geld (z. B. für Ersatzteile oder defekte Testplatinen).

Wenn dir dieses Projekt gefällt, es dir dabei geholfen hat, deinen alten Dartautomaten vor dem Schrottplatz zu retten, oder du einfach die Weiterentwicklung unterstützen möchtest, freue ich mich über einen kleinen „virtuellen Kaffee“ oder eine freiwillige Spende.

💖 **[Supporte das Projekt via GitHub Sponsors](https://github.com/sponsors/muessio)** 💖

*(Rechtlicher Hinweis: Da ich dieses Projekt als Privatperson und nicht gewerblich betreibe, handelt es sich bei allen Unterstützungen um rein freiwillige Zuwendungen/Schenkungen ohne Anspruch auf exklusive Gegenleistungen, kommerziellen Support oder Rechnungsstellung mit ausgewiesener Umsatzsteuer.)*

---

## 📝 Changelog

### 30.12.2026 – Arduino-Firmware `v1.9.6` (Open-Drain Matrix-Scan, Port-Register-SPI & `150-ms`-Matrix-Vorrang)

- **Arduino-Firmware (`v1.9.6`):**
  - **Open-Drain Matrix-Zeilensteuerung (`activateRowLow` / `releaseRowHighZ`):** Die 4 Scan-Zeilen (`D22`, `D24`, `D26`, `D28`) liegen im Ruhezustand nun hochohmig auf `INPUT` (High-Z ohne Pull-up) statt auf aktivem `OUTPUT HIGH` – analog zum `7406` Open-Collector-Treiber klassischer Originalplatinen. Gleichzeitige Rand-/Spinnenkontakte auf derselben Spalte (insbesondere Double Bull `db` und Single Bull `b` auf Spalte 10) bilden dadurch keinen `5-V`-vs.-`0-V`-Spannungsteiler mehr, sodass Matrix-Treffer nicht mehr elektrisch ausgelöscht werden und keine falschen `MISS:1`-Meldungen mehr entstehen.
  - **Port-Register-SPI für MAX7219 (`clockBit`, `sendCommandToAll`, `updateDigitForAllStrands`):** Direkte Registerzugriffe (`portOutputRegister` / `digitalPinToBitMask`, einmalig in `setup()` gecacht) ersetzen die bisherigen `digitalWrite()`-Aufrufe in der SPI-Schleife. Bei unverändertem `4 µs / 4 µs / 2 µs`-Timing sinkt die Dauer eines 32-Bit-Transfers von ca. `1,6 ms` auf ca. `0,45 ms` und schließt die bisherige Blindlücke für sehr kurze Randkontakte beim Dart-Einschlag.
  - **Entlasteter zyklischer Display-Refresh:** Der 13-stufige Register- und Digit-Refresh wurde auf `400 ms` pro Schritt (`5,2 s` je vollem Durchlauf) gestreckt und pausiert neben dem Piezo-Vorrangfenster und aktiven Bursts nun auch bei aktiver Piezo-Restschwingung (ab `25 %` von `piezoThreshold`, mind. `6` Counts).
  - **Erweitertes Matrix-Vorrangfenster & schnellere `loop()`-Schleife:** `piezoMatrixWaitTime` auf **`150 ms`** erhöht (fängt auch verzögert von der Spinne ins Segment rutschende Darts sicher ab), die 32-Bit-Division für das 2-Hz-Blinken durch eine Bitmaske (`currentMillis & 256UL`) samt Lampen-Zustandscache ersetzt und die Taster-/IR-/Combo-Abfrage auf ein `5-ms`-Intervall (ohne doppelte `digitalRead()`-Aufrufe) gedrosselt.

### 29.12.2026 – Interface-Board Revision 4.1 (Mechanischer Feinschliff an Rev. 4)

- **Geringfügige Layout-Korrekturen (`Dokumentation/Entwicklung_PCB/`, Dateinamen unverändert unter Rev. 4):**
  - **Arduino-Stiftleiste (`J_ARD_2X18`) exakt ausgerichtet:** Die 2×18-polige Stiftleiste (`D22–D53`) wurde um ein Rastermaß (`+2,54 mm`) korrigiert. Zuvor mussten die Stifte leicht gekröpft werden, damit sie sauber in die Buchsenleiste des über Kopf aufgesteckten Arduino Mega 2560 passten – jetzt sitzt der Arduino spannungsfrei und ohne Nacharbeit.
  - **Korrektur der Befestigungsbohrungen & Platinenhöhe (`285 × 118 mm`):** Die sechs durchkontaktierten PE-Befestigungslöcher (`H1–H6`) wurden auf die realen Gehäuse-Istmaße angepasst und auf `Ø 4,5 mm` vergrößert (Platinenhöhe dazu um `+10 mm` auf `118 mm` erweitert), sodass das Board ohne Nachbohren direkt auf die Original-Befestigungspunkte passt.
  - **Mehr Platz am IDC-Displaystecker (`J_DISP`, kosmetisch/ergonomisch):** Die sieben Serienwiderstände (`R_D4–R_D10`) unterhalb des 20-poligen IDC-Wannensteckers wurden um `3,0 mm` nach unten versetzt und der Bestückungsdruck auf die reale Gehäusetiefe (`9,0 mm`) angepasst – das ermöglicht ein deutlich einfacheres, spannungsfreies Bestücken des Steckergehäuses.

### 28.12.2026 – Interface-Board Revision 4 (Gerber, BOM, PCB-Bauanleitung) & Sicherheits-/IP-Dokumentation

- **Hardware-Release Revision 4 (`Dokumentation/Entwicklung_PCB/`):**
  - **Fertigungsdaten & Stücklisten veröffentlicht:** `VisionPi2000_Rev4_Gerber.rar`, `VisionPi2000_Rev4_BOM_v2.csv` sowie die aktuelle Maß- & Einbauskizze `VisionPi2000_Rev4_Massskizze.png` (inkl. durchkontaktiertem PE-Schutzring `H1–H6`).
  - **PCB-Bauanleitung (`Dokumentation/Entwicklung_PCB/README.md`):** Vollständige, bereinigte Community-Aufbau-, Sicherheits- und Inbetriebnahmeanleitung (118-Teile-Checkliste, Lötlehre-Trick für den Arduino Mega 2560, 5-Punkte-Multimeter-Prüfprotokoll und Funktionsgruppen-Referenz).
  - **Technische Kernverbesserungen Rev. 4:** 3× `IRLZ34N` Low-Side-MOSFETs statt Optokoppler-Modul, `10-kΩ`-Pull-ups & `470-pF`/`10-nF`-EMV-Filter an Matrix/Tastern, integrierte Piezo-Schutzschaltung (Rev. 3), `100-Ω`-Dämpfung am IDC-Displaybus, galvanische Trennung von `+5V_EXT` / `+5V_ARD`, 3 getrennte Feinsicherungen (`0,5 A / 1,25 A / 4,0 A`) und Y2-RC-Erdung (`10 nF` Y2 ∥ `940 kΩ`).
- **Dokumentation (`README.md`, `SECURITY_AND_IP.md`):**
  - Neue öffentliche Kurzfassung `SECURITY_AND_IP.md` für den nicht-kommerziellen Community-Nachbau und vollständige Aktualisierung der `README.md` auf Revision 4.

### 25.12.2026 – Webstream-Dauerbetriebsstabilisierung & 503-freier Reconnect im Web-Streamer (`v1.3.2`)

- **Web-Streamer (`web_streamer.py` v1.3.2):**
  - **Aktiver Stream-Watchdog & RAM-Healthcheck (`/api/stream_health`):** Prüft alle `6 s` (nur bei sichtbarem Tab, ohne zusätzliche CPU- oder SD-Belastung) den Zeitstempel des zuletzt gesendeten Frames im Arbeitsspeicher. Bricht die MJPEG-Verbindung ab oder hängt länger als `6,5 s`, startet der Browser den Stream automatisch neu – auch wenn `img.onerror` nicht auslöst.
  - **Präventiver 15-Minuten-Reconnect (Smart-TV-Fix):** Lädt den MJPEG-Stream alle 15 Minuten sauber neu, bevor interne Browserpuffer von Smart-TVs nach ca. 30–40 Minuten volllaufen und das Bild einfrieren.
  - **503-freier Slot-Handover bei 2 Clients:** Jeder Browsertab übermittelt eine feste Client-ID (`cid`) sowie die vorherige Stream-ID (`prev`). Beim Reconnect oder Neuladen (F5) löst der Server den eigenen alten Slot direkt vor der `MAX_CLIENTS`-Prüfung ab und schließt den alten Socket sauber – ohne kurzes `HTTP 503` bei zwei aktiven Geräten.
  - **Stabilere TCP-Verbindung:** `SO_KEEPALIVE` aktiviert und das Schreib-Timeout auf `8,0 s` angehoben, damit kurze Browserpausen die Verbindung nicht abbrechen.

### 23.12.2026 – Adaptive Netzwerkskalierung im Web-Streamer (`v1.3.0`) & Dual-Homed LAN/WLAN-Anzeige im Servicemenü (`v1.6.4`)

- **Web-Streamer (`web_streamer.py` v1.3.0):**
  - **4-stufige netzwerkabhängige Skalierung (statt starrer Modellweiche):** Passt Auflösung (jeweils `16:9` / `4:3`) und Bildrate automatisch anhand von LAN-Status, Frequenzband, TX-Bitrate und Signalpegel an:
    - **Stufe 1 – Maximal (`~11 FPS`):** `1280×720` (16:9) / `1024×768` (4:3) – bei **LAN** oder starkem **5-GHz-WLAN** (`≥ 150 MBit/s` & `≥ -68 dBm`).
    - **Stufe 2 – Standard (`~8 FPS`):** `960×540` (16:9) / `800×600` (4:3) – bei gutem **2,4-GHz-WLAN** (`≥ 54 MBit/s` & `≥ -65 dBm`) oder mittlerem **5-GHz-WLAN**.
    - **Stufe 3 – Sparsam (`~5 FPS`):** `800×450` (16:9) / `640×480` (4:3) – bei schwächerem WLAN (`24–53 MBit/s` oder `-66` bis `-75 dBm`).
    - **Stufe 4 – Notbetrieb (`~3 FPS`):** `640×360` (16:9) / `640×480` (4:3) – bei sehr schwachem WLAN (`< 24 MBit/s` oder `< -75 dBm`).
  - **10-Sekunden-Monitor, Hysterese & 2-Client-Drosselung:** Läuft nur bei aktiven Zuschauern im Hintergrund; Stufenwechsel erfolgen ohne Verbindungsabriss im laufenden MJPEG-Stream. Bei 2 gleichzeitigen WLAN-Clients wird automatisch eine Stufe tiefer geschaltet.
  - **Diagnoseanzeige:** *Streamprofil* zeigt Band, Link-Rate, Signal und aktives Zielprofil live an.
- **Servicemenü (`game_service.py` v1.6.4):**
  - **Dual-Homed LAN/WLAN-Erkennung (`eth*` / `en*`):** Prüft den LAN-Status jetzt immer parallel zu WLAN statt nur als Fallback. Bei aktivem LAN + WLAN zeigt die Kopfzeile ausschließlich die erreichbare LAN-IP und markiert das parallele WLAN als `Standby` (`Verbunden (LAN): <LAN-IP>  •  WLAN (<SSID>): Standby`), während die Detailzeile LAN-Link sowie WLAN-Protokoll und Funkwerte auflistet.
  - **Korrekter Live-Traffic & Watchdog-Schutz:** Bei aktivem LAN misst der Live-Traffic direkt das LAN-Interface statt des ruhenden WLANs; `_get_iface_ip()` fällt nicht mehr auf Fremdinterfaces (`hostname -I`) zurück, und der WLAN-Watchdog löst bei aktivem LAN keinen falschen Offlinehinweis aus.
- **Dokumentation (`README.md`):** LAN-Empfehlung für Webstream und Onlinespiel beim Raspberry Pi 3B (2,4-GHz-WLAN) ergänzt.

### 22.12.2026 – MAX7219-Digit-Refresh (`v1.9.5`), Piezo-Hüllkurve & Energie-Gate (`v1.9.4`), 7-Schlag-Autokalibrierung (`v1.6.3`) & Pi-3B/3B+-Streamprofil (`v1.2.9`)

- **Arduino-Firmware (`v1.9.5` – inkl. `v1.9.4`):**
  - **Zyklischer MAX7219-Digit-Refresh gegen SPI-Bitfehler (`v1.9.5`):** Der gestaffelte 200-ms-Refresh wurde von 5 auf **13 Schritte** erweitert (Schritte `0..4`: Steuerregister, Schritte `5..12`: Digits `0..7` aus `displayMem` über alle 5 Stränge, voller Durchlauf alle `2,6 s`). Gelegentliche einmalige SPI-/EMV-Bitfehler (z. B. vereinzelte Geister-LEDs) heilen sich damit automatisch selbst. Der Refresh pausiert im `130-ms`-Piezo-Vorrangfenster (`!piezoTriggered`) sowie während aktiver Piezo-Bursts (`piezoActiveCount == 0`), damit Matrix-Scan und Piezo-Auswertung ungestört bleiben.
  - **Software-Hüllkurvendetektor (`CR3 + R19 ∥ C30`, `v1.9.4`):** Einweggleichrichtung mit sofortiger Ladung und exponentieller RC-Entladung (`τ = 33 ms`, Fixed-Point `x16`) sowie Schmitt-Trigger-Hysterese (Wiedereinschalten nach mind. `15 ms` unter ~55 % der Schwelle).
  - **Dauer- & Energie-Gate gegen Einzelspikes (`v1.9.4`):** Ein Fehlwurf (`MISS:1`) wird erst ausgelöst, wenn der Schmitt-Trigger scharf ist, die Hüllkurve die Schwelle erreicht, mindestens **3 aktive Pulse** (`>= 50 %` Schwelle) über mind. **`1,2 ms`** anliegen und die auf `1×` Schwelle je Sample gedeckelte Burst-Energie mindestens **`2,5×` Schwelle** beträgt.
  - **Erweiterter Schwellwertbereich & Überlaufschutz (`v1.9.4`):** Bereich auf **`10–750`**, Standardwert auf **`80`** angehoben und `envLow` auf `uint32_t` abgesichert.
  - **Gefilterte `PDBG:`-Ausgabe (`v1.9.4`):** Sendet im Diagnosebetrieb die Hüllkurven-Werte für Rauschen/Taps sowie bestätigte Bursts (`piezoActiveCount >= 2`) und blendet isolierte 1-Sample-Störspitzen aus.
- **Hauptmenü (`visionpi.py` v1.3.8-main):**
  - **Proxysynchronisation:** Obergrenze in `ArduinoSerialProxy.set_piezo_threshold()` auf **`750`** angehoben sowie `DEFAULT_SETTINGS`, Initialwerte, Fallbacks und Re-Sync-Pfade einheitlich auf **`80`** gesetzt.
- **Servicemenü (`game_service.py` v1.6.3):**
  - **7-Schlag-Autokalibrierung (`v1.6.3`):** Erfasst 3 s Ruhegrundrauschen und **7 Referenzklopfer**. Nach dem Sortieren wird der kleinste Wert (**`MIN`**) verworfen, aus dem 2. und 3. kleinsten Wert (**`BASIS`**) der Mittelwert gebildet und mit Faktor **`0,55`** verrechnet (abgesichert durch `min_safe`, Low-SNR-Hinweis und harte Begrenzung auf `10–750`).
  - **Farbige Ergebnisansicht & Freshness-Schutz (`v1.6.3`):** Zeigt alle 7 Einzelwerte als farblich markierte Karten (`BASIS` grün, `MIN` verworfen) und wertet im Kalibrierassistenten nur noch frische `PDBG:`-Pakete aus (`0,8 s`-Timeout verhindert hängengebliebene Peaks bei Aussetzern).
  - **Bugfixes (`v1.6.3`):** CSV-Reihenfolge beim Speichern nach `/boot/firmware/piezo_ref_log.csv` korrigiert (`max_peak` wird nun **vor** `_reset_piezo_max()` ausgelesen) und Regex-Escape-Sequenzen in den `pkill`-Aufrufen von `do_wps_connect()` und `_stop_hotspot_ap()` als Raw-Strings bereinigt.
- **Web-Streamer (`web_streamer.py` v1.2.9):**
  - **Optimiertes Raspberry-Pi-3B/3B+-Streamprofil:** Streams auf Raspberry Pi 3B / 3B+ laufen nun mit **`~11 FPS`** (`0,09 s` normal, `0,16 s` im 5-Sekunden-Remote-Prioritätsfenster) in den abgestimmten Kompaktauflösungen **`800×600` (4:3)** und **`960×540` (16:9 qHD)**.

### 21.12.2026 – Arduino-Firmware `v1.9.2` (High-Speed-Matrix-Scan & Hit-Lockout), OTA-Updates, Piezo-Live-Referenz & Pi-3-Stream-Optimierung

- **Arduino-Firmware (`v1.9.2`) & automatischer GitHub-Actions-Build (`.github/workflows/build_arduino.yml`):**
  - **Hit-Sperrfenster gegen Nachhall-`MISS:1` (`v1.9.2`):** Im Piezo-Auswertungsblock greift nun zusätzlich `hitLockoutActive` (`lastHitTime > 0 && currentMillis - lastHitTime <= debounceDelay`). Direkt nach einem gültigen Matrixtreffer (`250 ms`) wird kein neuer Piezo-Trigger mehr scharfgeschaltet – verhindert falsche Fehlwürfe nach Treffern in engen/bereits belegten Segmenten.
  - **Bereinigter `MISS:1`-Pfad (`v1.9.2`):** Den redundanten `MISS:1`-Block nach `PDBG:` entfernt, sodass die Fehlwurfentscheidung sauber an einer einzigen Stelle im High-Speed-`piezoTriggered`-Pfad liegt.
  - **High-Speed-Matrix-Scan & Port-Register (`v1.9.1`):** Einschwingzeit auf `75 µs` (`matrixSettleUs = 75`) reduziert, direkte Port-Register-Abfragen (`colPortIn`/`colBitMask`) sowie Validitätscache (`segValid`) ergänzt und während des `130-ms`-Piezo-Fensters einen exklusiven High-Speed-Scan ohne Nebenaufgaben aktiviert.
  - **Piezo-Live-Referenz (`PDBG:ON` / `PDBG:OFF`):** Sendet im Diagnosebetrieb alle 200 ms `PDBG:<baseline>:<peakDelta>` zur hersteller- und boardübergreifenden Kalibrierung der Piezopegel – ohne den Matrix-Scan zu blockieren.
  - **Automatisierte `.hex`-Builds:** Bei jedem Push auf `Arduino_Mega/Arduino-MEGA-2560_Schnittstellen_VisionPi2000.ino` (in `main` oder `stable`) kompiliert GitHub Actions den Sketch per `arduino-cli` für den ATmega2560 und legt `Arduino_Mega/build/VisionPi2000.hex` sowie `arduino_version.json` (inkl. Version und SHA256-Hash) direkt im Branch ab (inkl. `concurrency`-Schutz und `git pull --rebase`).
- **Hauptmenü (`visionpi.py` v1.3.7):**
  - **Zentrale `PDBG:`-Verarbeitung im `ArduinoSerialProxy`:** Fängt `PDBG:`-Telemetrie zentral für Hauptmenü, laufende Spiele und Servicemenü ab, ohne die Spielmodule zu stören. Aktiviert `PDBG:ON` automatisch bei geöffnetem Web-Diagnosepanel und schaltet nach dem Schließen der Web-Diagnose nach ca. 12 Sekunden selbstständig wieder auf `PDBG:OFF`.
  - **Saubere Port-Freigabe (`close()`):** Neue `ArduinoSerialProxy.close()`-Methode schließt die serielle Verbindung thread-sicher vor einem `avrdude`-Flashvorgang.
- **Servicemenü (`game_service.py` v1.6.0):**
  - **Arduino-Firmware-Update (OTA):** Neuer Menüpunkt *„Arduino-Firmware (Online via GitHub)“* unter *Einstellungen & Update*. Lädt `arduino_version.json` und `VisionPi2000.hex` in den RAM, prüft SHA256-Hash sowie Intel-HEX-Integrität (inkl. EOF-Record), flasht den Mega 2560 per `avrdude`, schreibt ein Protokoll nach `/boot/firmware/arduino_update_log.txt` und startet VisionPi2000 anschließend sauber neu.
  - **Piezo-Live-Referenz & CSV-Snapshots:** Die Sensorendiagnose zeigt Baseline, Peak, Max-Peak und Arduino-VCC live an (ab Firmware `v1.9.0`; bei älterer Firmware erscheint ein klarer Versionshinweis). Mit `START` werden Referenzsnapshots nach `/boot/firmware/piezo_ref_log.csv` gespeichert; `BLAU` setzt Schwellwert und Max-Peak zurück.
- **Web-Streamer (`web_streamer.py` v1.2.7):**
  - **Latenzfreier Livestream (Bufferbloat-Fix & Triple-Buffering):** Begrenzt den TCP-Sendepuffer (`SO_SNDBUF = 65536`) auf `/stream.mjpg`, damit sich im Spielbetrieb keine veralteten Frames mehr anstauen. Sauberes Triple-Buffering mit `_ready_fresh`-Flag verhindert Tearing sowie das Zurückspringen im Leerlauf und encodiert ausschließlich echte neue Frames – bei unveränderter 1:1-Auflösung für `1280×720` und `1024×768`.
  - **Automatische Pi-Modell-Erkennung & Streamprofile:** Liest beim Start einmalig `/proc/device-tree/model` (Read-Only) aus und drosselt auf Raspberry Pi 3B / 3B+ automatisch auf **~5,5 FPS** (Remote-Fenster: ~4,5 FPS), während Pi 4B / 5 weiterhin mit **~11 FPS** (Remote-Fenster: ~6 FPS) streamen. Das erkannte Modell und aktive Profil werden in der neuen Diagnosekarte *Hardware & Streamprofil* angezeigt.
  - **Live-Piezo-Karte im Browser:** Neue Diagnosekarte *Piezo-Live-Referenz (Menü, Spiel & Service)* inkl. mV-Anzeige (1,1-V-Referenz), `Max zurücksetzen` (`/api/piezo_reset`) und automatischer `PDBG:ON`-Aktivierung bei geöffnetem Diagnosepanel.
  - **Vollständiger Takt-/Throttling-Klartext:** Ergänzt die Decodierung der `vcgencmd get_throttled`-Bits `1` (`0x2` → *ARM-Takt begrenzt AKTIV*) und `17` (`0x20000` → *ARM-Takt zeitweise begrenzt*), sodass im Diagnosepanel keine rohen Hex-Flags mehr angezeigt werden.
- **Setup- & Update-Skripte (`Software_u_Setup.sh` / `Update.sh`):**
  - **`avrdude`-Unterstützung:** Installiert `avrdude` bei der Ersteinrichtung direkt mit und rüstet es auf Bestandsautomaten in `Update.sh` dauerhaft (inkl. Bind-Mounts & `chroot /media/root-ro` im OverlayFS-Modus) nach.
  - **Zeitzonenfix (`Europe/Berlin`):** Verankert die deutsche Zeitzone (CET/CEST) dauerhaft über `/etc/localtime` und `/etc/timezone` (OverlayFS-sicher), sodass Zeitstempel in `voltage_log.json`, `piezo_ref_log.csv` und Diagnoselogs ohne UTC-Versatz stimmen.
  - Kleiner Tippfehler im Openbox-Autostart von `Software_u_Setup.sh` (`nmcli radio wifi on`) behoben.

### 20.12.2026 – Raspberry Pi 3B / 3B+ Support, Stromlaufplan REV. 2 (Piezo-Schutzbeschaltung) & HDMI-Hotplug-Fix

- **Stromlaufplan (`REV. 2`) & Piezo-Schutzbeschaltung (`A0`):**
  - **Piezo-Eingangsschutz (`R1` = 4,7 kΩ + `D1` = 1N5819):** Ergänzung eines seriellen **`4,7-kΩ`-Widerstands (`R1`)** in der Piezo-Signalleitung (`Pin [S]` → `Pin [A0]`) sowie einer antiparallelen **Schottky-Diode `1N5819` (`D1`)** direkt auf der Arduino-Seite zwischen `A0` (Kathode/Ring) und `GND` (Anode). Verhindert zuverlässig Fehlauslösungen („Fehlwurf“ trotz hartem Matrixtreffer) – insbesondere bei Arduino-Mega-Klonen mit ~4,7 V USB-Betriebsspannung durch Entkopplungsdiode (z. B. Keyestudio), indem positive Piezo-Spannungsspitzen strombegrenzt und negative Halbwellen bereits bei ca. −0,2 V vor den internen ESD-Schutzdioden des ATmega2560 gegen Masse abgeleitet werden. *(Hinweis: Durch das sauberere Signal kann der `piezo_threshold` im Servicemenü anschließend ggf. etwas höher eingestellt werden, z. B. im Bereich um ~105.)*
  - **5-V-Warnhinweis im Stromlaufplan:** Markierung (`*`) an `VCC Pi 4B` sowie Hinweistext *„Die Verwendung der 5V aus dem Automatennetzteil kann zu Störungen führen (Pi)“* ergänzt und Revisionsstand auf **`REV. 2`** aktualisiert.
- **Setup- & Update-Skripte (`Software_u_Setup.sh` / `Update.sh`):**
  - **Stabile Arduino-USB-Verbindung am Pi 3B/3B+:** `dwc_otg.fiq_enable=0` und `dwc_otg.fiq_fsm_enable=0` werden automatisch in der `cmdline.txt` gesetzt und beseitigen die bisherigen USB-Verbindungsabbrüche am Pi 3.
  - **HDMI-Hotplug-Schutz (`vc4.force_hotplug=3`):** Verhindert zuverlässig dunkelbleibende Bildschirme beim Übergang von den Boot-Texten zur Grafikoberfläche (modellübergreifend für Pi 3, Pi 4 und Pi 5, ohne feste Auflösungsvorgabe).
  - **Pi-3-Analog-Audio-Fix (`[pi3]`):** Setzt `audio_pwm_mode=1` und `disable_audio_dither=1` gezielt im `[pi3]`-Abschnitt der `config.txt`, um Klinkenfiepen auf dem Pi 3B/3B+ zu vermeiden, ohne Pi 4/5 zu beeinflussen.
- **Dokumentation (`README.md`):**
  - Raspberry Pi 3B+ (preisgünstige Alternative zum im Einzelhandel oft schlecht verfügbaren Pi 4B 1 GB) und Raspberry Pi 3B offiziell in Stückliste, Auflösungsempfehlung (`4:3` / `16:9_720`) und Installationsanleitung aufgenommen – inklusive Hinweisen zu Micro-USB-Kabeln und Passivkühlung.
  - Allgemeine Empfehlung zur **Entkopplung der 5-V-Versorgung des Raspberry Pi** (für alle Pi-Modelle via eigenem 12-V/5-V-DC/DC-Wandler oder separatem 5-V-Netzteil bei gemeinsamer sternförmiger GND-Verbindung) ergänzt.

### 14.12.2026 – Neues Spiel „Circuit Stack“, vereinheitlichte Spielerfarben, Onlinerandleisten & Raumauswahl (`v1.3.7`)

- **Neues Spielmodul – Circuit Stack (`game_circuit_stack.py` v1.0.2):**
  - Taktisches Cyber-Circuit-Spiel mit 21-Node-Pyramide (`1–20` + Bullseye) in drei Varianten: *Standard (7 Runden)*, *Blitz (5 Runden)* und *Marathon (10 Runden)*.
  - Nodes fallen nach 3 Treffern (Bullseye nach 2) und lösen beim Wegbrechen unterer Stütz-Nodes automatische **Kaskadenboni** aus; bei komplett abgeräumtem Feld (`GRID CLEARED`) entsteht sofort eine neue Pyramide.
  - Vollständig in Hauptmenü (`visionpi.py` v1.3.5), Spieleanleitung (`game_spieleanleitung.py` v1.3.0), Asset-Preloader und `online_manager.py` integriert.
- **Vereinheitlichte Spielerfarbpalette (alle 9 Spielmodule):**
  - Alle Spielmodule (`game_x01.py`, `game_cricket.py`, `game_elimination.py`, `game_splitscore.py`, `game_shanghai.py`, `game_aroundclock.py`, `game_cyber_rallye.py`, `game_fruit_splasher.py` und `game_circuit_stack.py`) nutzen nun dieselbe 8-Farben-Berry-Palette (Spieler 1–8) sowie einheitliches Gold (`BERRY_COLOR`) für *Bullseye-Berry*.
- **Online-Multiplayer (`online_manager.py` v1.3.7) & deterministische Synchronisation:**
  - **Überlagerungsfreie Onlinerandleisten:** Das bisherige obere Onlinebanner wurde durch zwei schmale, gecachte senkrechte Randleisten ersetzt – **links** (von unten nach oben) für Onlinemodus und Lobby-ID, **rechts** (von oben nach unten) für die Anzeige, wer gerade am Wurf ist (`DU BIST AM WURF` / `GEGNER AM WURF`). Das Spielbild bleibt in voller Auflösung erhalten, ohne Pi oder Web-Livestream zusätzlich zu belasten.
  - **Raumauswahlliste bei mehreren Lobbys:** Ist genau ein passender Raum für die gewählte Disziplin offen, tritt der Gast direkt bei. Sind mehrere Räume offen, öffnet sich automatisch eine gefilterte Raumliste mit Raumnummer (`Lobby-XXXX`), aktueller Spielerzahl (`X/8`) und Option (Navigation über `BLAU`/`GRAU`/`ROT`, Bestätigung mit `START`).
  - **Spielerlimit-Rückmeldung & abgestimmte Spielernamen:** Überschreitet die lokale Spieleranzahl die freien Slots der Lobby (max. 8 Spieler gesamt), zeigt der Gastautomat eine klare rote Warnbox (*„BEITRITT NICHT MÖGLICH – ZU VIELE SPIELER!“*) inklusive Anzahl der freien Slots. Zudem stimmt die Reihenfolge von `ONLINE_PLAYER_NAMES` nun exakt mit der neuen 8-Farben-Berry-Palette überein.
  - **Synchronisierte Zufallsfelder (`game_rng`):** `game_circuit_stack.py` (`v1.0.2`), `game_fruit_splasher.py` (`v1.4.2`), `game_cricket.py` (`v1.2.2`) und `game_cyber_rallye.py` (`v1.2.2`) nutzen nun jeweils eine isolierte, vom Match-Seed abgeleitete `game_rng`-Instanz, damit Pyramiden, Zielbeeren, *Crazy Cricket*-Zahlen und *Cyber Rallye*-Checkpoints/Boxenstopps auf Host und Gast zu 100 % synchron bleiben.

### 13.12.2026 – Neue 16:9-HD-Auflösung (`1280×720`), 1:1-Webstream & proportionales Menülayout (`v1.3.4`)

- **Hauptmenü (`visionpi.py` v1.3.4):**
  - **Dritte Bildschirmauflösung:** Neben `4:3` (`1024×768`) und `16:9` (`1920×1080`) steht nun `16:9` in HD (`1280×720`) zur Auswahl. Das senkt RAM-Verbrauch und Renderlast auf dem Raspberry Pi 4B deutlich und sorgt für flüssige Animationen (z. B. in *Fruit Splasher*) bei vollem 16:9-Seitenverhältnis.
  - **Proportionales Spaltenlayout:** Alle Abstände, Ecken und Zeilenabstände in `draw_column()` skalieren nun relativ zur Spaltengröße, sodass `4:3`, `1280×720` und `1920×1080` optisch einheitlich dargestellt werden.
  - **Neuer Piezostandardwert (`60`):** Der Standardschwellwert für `piezo_threshold` wurde von `30` auf `60` angehoben, um Fehlauslösungen bei Treffern nahe der Spinne zu vermeiden und eine ausgewogene Empfindlichkeit ab Werk zu gewährleisten.
- **Servicemenü (`game_service.py` v1.5.7):**
  - **3-stufige Formatauswahl:** Unter *Einstellungen & Update* kann nun direkt zwischen `4:3 (1024x768 Klassik)`, `16:9 (1280x720 HD)` und `16:9 (1920x1080 Full-HD)` umgeschaltet werden.
  - **Piezo-Reset & Initialwert (`60`):** Beim Anlegen der `settings.json` sowie beim Zurücksetzen per `BLAU` in der Sensorendiagnose wird nun der neue Standardwert `60` verwendet.
- **Web-Streamer (`web_streamer.py` v1.2.1):**
  - **1:1-Stream-Durchreichung:** `1024×768` (4:3) und `1280×720` (16:9 HD) werden ohne CPU-Skalierung 1:1 an den Browser durchgereicht. Die Auflösung `1920×1080` (Full-HD) wird auf `1280×720` herunterskaliert.

### 11.12.2026 – Piezosteuerung & Feinabstimmung, Wurf-Rückgängigmachen & 5-V-Überwachung (`v1.3.2`)

- **Hauptmenü (`visionpi.py` v1.3.2):**
  - **Piezoschwellwert & Abschaltung:** `ArduinoSerialProxy` synchronisiert `piezo_enabled` und `piezo_threshold` (`10..200`, Standard `30`) beim Start, nach der Rückkehr aus Untermenüs sowie automatisch bei `SYSTEM:READY` an den Arduino und filtert `MISS:1` bei deaktiviertem Sensor zentral für alle Spielmodule heraus.
  - **5-V-Spannung & Systemoverlay (`v1.3.1`):** Liest die aktuellen Spannungswerte aus, merkt sich den niedrigsten Wert in der `voltage_log.json` auf der Boot-Partition, zeigt die 5-V-Spannung im Overlay (`ROT` + `BLAU` + `GRAU`) farbcodiert an und stellt geladene Module einheitlich in Cyan dar.
- **Servicemenü (`game_service.py` v1.5.6):**
  - **Piezosensor-Schalter:** Neuer Menüpunkt *„Piezo-Sensor (Fehlwurferkennung)“* unter *Einstellungen & Update* (dauerhaft in `settings.json` gespeichert, sofort wirksam ohne Neustart).
  - **Piezoschwellwert in der Sensorendiagnose:** Der Schwellwert (`10..200`) lässt sich direkt mit `ROT` (`-1`), `GRAU` (`+1`) und `BLAU` (Reset auf `30`) anpassen und per `SPIELERWECHSEL` dauerhaft in der `settings.json` speichern; ein deaktivierter Piezosensor wird eindeutig in Rot angezeigt.
- **Alle Spielmodule:**
  - **Wurf rückgängig machen (Undo):** Pro Spieler lassen sich bis zu 3 Würfe je Runde zurücknehmen – inklusive vollständiger Wiederherstellung von Punktestand, Runden-/Wurfstatus und Hardware-Anzeigen.
- **Arduino-Firmware (`v1.8.4` / `v1.8.0`):**
  - **Piezo-Auswertung & Abschaltung (`v1.8.4`):** Auswertung über die interne 1,1-V-Referenz mit automatischem Ruhepegel-Abzug, angepasstem Schwellwertbereich (`10..200`, Standard `30`) sowie seriellen Befehlen `PIEZO:ON` und `PIEZO:OFF`.
  - **5-V-Überwachung & Versionsabfrage (`v1.8.0`):** Integrierte Messung der 5-V-Busspannung (`VCC:<aktuell_mV>:<min_mV>`, `VCC?`, `VCC:RESET`) sowie Firmware-Abfrage per `VER?`.
- **Web-Streamer (`web_streamer.py` v1.2.0):**
  - **5-V-Spannungsanzeige im Webstream:** Zeigt die aktuelle 5-V-Spannung, das Sitzungsminimum und den gespeicherten Tiefstwert inklusive Reset-Funktion direkt im Browser an – inklusive Hinweis, falls noch eine ältere Arduino-Firmware installiert ist.

### 10.12.2026 – Performance-Boost, IR-Sensor-Steuerung & aufgeräumtes Hauptmenü (`v1.2.5`)

- **Hauptmenü (`visionpi.py` v1.2.5):**
  - **Neues, ruhiges Hauptmenü („System & Hilfe“):** Das rollierende Menü wurde durch feste Listen ersetzt. *Servicemenü*, *Spieleanleitung* und *Über das Projekt* sind nun unter dem Punkt **System & Hilfe** gebündelt (Bereich per Blau, Unterpunkt per Grau) – alle Einträge passen ohne Scrollen ins 4:3- und 16:9-Layout.
  - **Zentraler Asset-Cache & Leerlaufoptimierung:** `preload_all_game_assets()` befüllt nun zentral `pygame._vp2000_cache` für alle 8 Spiele und 4 Untermenüs (inkl. vorgeskalierter Header). Ein `menu_dirty`-Flag verhindert unnötiges Neuzeichnen im Leerlauf und startet den Web-Livestream bei Client-Verbindung sofort ohne Tastendruck.
  - **Zentraler IR-Filter:** `StuckSerialProxy` unterstützt nun `set_ir_enabled()` und filtert `IR:DETECT` bei deaktiviertem Sensor zentral für alle Spielmodule heraus.
- **Servicemenü (`game_service.py` v1.5.4):**
  - **IR-Sensor-Schalter:** Neuer Menüpunkt *„IR-Sensor (Spielerwechselerkennung)“* unter *Einstellungen & Update* (dauerhaft in `settings.json` gespeichert, sofort wirksam ohne Neustart).
  - **Sensorendiagnose:** Zeigt bei deaktiviertem IR-Sensor eindeutig `DEAKTIVIERT (in Einstellungen)` in Rot an.
  - **Performance:** Nutzt den zentralen Asset-Cache; statische Hinweistexte im WLAN-Hotspot-Setup werden vorab gerendert statt in jedem Frame.
- **Arduino-Firmware (`v1.7.0`):**
  - Neue serielle Befehle `IR:ON` und `IR:OFF`, um die IR-Sensor-Ausgabe bei Bedarf direkt auf dem Arduino Mega abzuschalten.
- **Display-Mapper (`display_mapper_Vision_Dart.py` v1.1.7):**
  - Setzt `last_sent` nach `CLEAR` direkt auf `0` statt `-1` – spart bis zu 72 unnötige serielle Befehle pro Spiel-/Menüwechsel (~0,85 s schneller).
- **Untermenüs & Bild-Assets (`game_about.py` v1.3.5, `game_spieleanleitung.py` v1.2.8, `online_manager.py` v1.2.6):**
  - Vollständig an den zentralen Asset-Cache angebunden; Hintergründe als kompakte JPGs (`background.jpg`, `background_16_9.jpg`) und *Bullseye-Berry*-Avatare auf 512×512 optimiert.

### 12/2026 (vorheriger Stand) – Webfernsteuerung, Fruit-Splasher-Update, WLAN-Hotspot-Setup & Image-Workflow

- **Web-Streamer & Smartphone-Webfernsteuerung (`web_streamer.py` v1.1.14):**
  - Neue Browser-Fernbedienung über `http://<IP-des-Pi>:8080` für alle 5 Automaten-Tasten (inkl. TV-Modus, `onpointerdown`, `TCP_NODELAY` und dynamischer 5-Sekunden-Framerate-Priorisierung).
- **Fruit Splasher (`game_fruit_splasher.py` v1.3.4):**
  - Behebt desynchronisierte 7-Segment-Anzeigen nach dem Spielsieg (Entfernung blockierender Sleeps) und optimiert Animationen durch Icon-Caching sowie Delta-Time-Steuerung.
- **Servicemenü (`game_service.py` v1.3.5):**
  - Neuer Menüpunkt **„WLAN-Hotspot (Setup)“** (`VisionPi2000-Setup`, Port `8081`) mit zwei QR-Codes, sauberem Station-Mode-Reset (`wlan0`) und frischem Startzustand für WPS.
- **GitHub-Actions Image-Workflow (`.github/workflows/build-pi-image.yml`):**
  - Saubere Branch-Übergabe (`stable` / `main`) an `Software_u_Setup.sh`, Branch-Kennzeichnung in Image-Dateiname und Release-Tag sowie Start-Eingaben für Release-Notizen (`changelog`) und Pre-Release-Status (`prerelease`).

### 12/2026 (Anfang Dezember) – Stuck-Dart-Erkennung, WPS- & Firmware-Fix

- **Arduino-Firmware (`v1.6.5`):** Echte Matrix-Flankenerkennung, 1000-ms-Stuck-Dart-Erkennung (`STUCK:<Segment>` / `STUCK:CLEAR`, Piezopause während Stuck), Boot-Schutz sowie `STUCK:IGNORE` und `STUCK:CHECK`.
- **Display-Mapper (`display_mapper_Vision_Dart.py` v1.1.6):** Neue Methoden `show_stuck()` (`FA IL` + betroffenes Segment/Bullseye) und `clear_stuck()` mit automatischer Wiederherstellung des vorherigen Displayzustands.
- **Hauptmenü (`visionpi.py` v1.1.18 – v1.1.20):** Zentraler `StuckSerialProxy` für Hauptmenü und alle Spielmodule.
- **Servicemenü (`game_service.py` v1.2.16):** Ausfallsicheres Online-Update mit Branch-Whitelist, Timeouts und `update_log.txt` auf `bootfs`; stabile 2,4-GHz-WPS-Kopplung mit Dual-Band-Betrieb; erweitertes WLAN-Statusmenü (Band/Kanal, Link-Rate, Signal, LAN-Fallback, Live-Traffic & Netto-Speedtest).
- **Setup-, Update-Skripte & Image-Build:** Geprüfte BCM43455-WLAN-Firmware (`7.45.265`) direkt aus `Pi_Setup/`, Kaltstart-Netzwerkprüfung & `git clone`-Timeouts in `Update.sh` sowie optimierter WLAN-Restore in `openbox/autostart`.

### 11/2026 – Image-Build-Fix, „Cyber Rallye“, Cricket-Spieler-LEDs & Sensorik-/UI-Feinschliff

- **GitHub-Actions SD-Karten-Image-Workflow (`.github/workflows/build-pi-image.yml`):**
  - `overlayroot` und `initramfs-tools` werden direkt im `chroot` vorinstalliert und der First-Boot-OverlayFS-Dienst wurde verbessert (inkl. Protokoll unter `/boot/firmware/overlay-setup.log`), sodass der Read-Only-Schreibschutz ab Boot 2 zuverlässig greift und Online-Updates sauber durchlaufen.
- **Neues Spielmodul (`game_cyber_rallye.py` v1.0.5):** Etappenrennen im Cyber-Circuit-Design (*Sprint 500 km*, *Grand Prix 900 km*, *Battle-Rallye 600 km*) mit Neon-Highway-Streckenkarte, Checkpoint-Schranken, Bullseye-Boxenstopp, *Bullseye-Berry*-Bot sowie Hardware-Mapping (Kilometer auf den Spieleranzeigen, Drittel-Fortschritt auf den Cricket-LEDs); vollständig in Hauptmenü, Asset-Preloader und Spieleanleitung (`game_spieleanleitung.py` v1.2.7) integriert.
- **Display-Mapper (`display_mapper_Vision_Dart.py` v1.1.2 – v1.1.4):** Separates Mapping `CRICKET_PLAYER_LEDS` (`PIND1..8`) mit `set_cricket_active_player()` ergänzt (inkl. Anbindung in `game_cricket.py` v1.1.8) sowie vertauschte 2./3. Cricket-LED bei Spieler 4 auf Segment 19 korrigiert.
- **Arduino-Firmware (`v1.6.4`):** Separate 500-ms-Piezo-Sperrzeit nach Treffern/Fehlwürfen, 100 µs Matrix-Einschwingzeit, Piezoschwelle 18 und Spike-Filter (`piezoConfirmCount = 2`) optimiert.
- **Alle Spielmodule & Hauptmenü (`visionpi.py` v1.1.16):** Einheitliche 1,5-Sekunden-Piezosperre nach Spielerwechsel, eigene Goldfarbe (`BERRY_COLOR` / `GOLDEN_BERRY`) für *Bullseye-Berry*, optimierter Checkout-Rechner (Bullseye am Finish-Ende, rechtsbündige 7-Segment-Ausgabe) sowie dynamische **`+ Berry`**-Anzeige bei der Spieleranzahl im Hauptmenü.

---

![Besucher](https://hits.sh/muessio.github.io/VisionPi2000.svg)
