# Aufbau-, Sicherheits- & Inbetriebnahmeanleitung – VisionPi2000 Interface Board (Revision 4)

[← Zurück zur Projekt-Übersicht](../../README.md) · [Sicherheit, Kompatibilität & IP](../../SECURITY_AND_IP.md)

**Custom Dartsports Engine • Developed by Oliver Müssig**  
*Kompatibel mit allen Versionen der VisionPi2000 Arduino-Mega-Firmware & Arduino Mega 2560 · 2-Layer FR-4 (`285,0 × 118,0 × 1,6 mm`), bleifreies HASL*

> **Projekt- & Nutzungshinweis (rein privat / nicht-kommerziell):**  
> Diese Bauanleitung sowie die zugehörigen Schaltpläne, KiCad-Daten, Stücklisten und Gerber-Dateien werden kostenlos für den privaten, nicht-kommerziellen Hobby-Nachbau bereitgestellt. Es handelt sich um kein fertiges Endgerät und kein Original-Ersatzteil. Aufbau, Lötung, Prüfung und Einbau in einen Dartautomaten erfolgen ausschließlich auf eigene Verantwortung. Weitere Hinweise zu Sicherheit, Kompatibilität und Schutzrechten (IP) findest du in [`SECURITY_AND_IP.md`](../../SECURITY_AND_IP.md).

---

## ⚠️ Wichtige Sicherheits- & Warnhinweise (vor Beginn vollständig lesen!)

* **Lebensgefahr durch 230 V Netzspannung im Automaten:** Vor allen Montage-, Steck- oder Messarbeiten im Dartautomaten zwingend den Netzstecker ziehen und das Gerät allpolig spannungsfrei schalten. Die Platine selbst führt ausschließlich **Kleinspannung (`+5 V / ±12 V DC`)** und enthält keine Funkmodule.
* **Niemals `+5V_EXT` mit Arduino-`+5V` verbinden:** Der Arduino Mega 2560 wird ausschließlich über seine USB-Verbindung vom Raspberry Pi versorgt. Die interne `+5V_ARD`-Schiene ist im Platinenlayout bewusst von den `+5 V` des Automatennetzteils getrennt, um Rückspeisungen und Schäden am Raspberry Pi oder Arduino zu verhindern.
* **Schutzleiter (PE) korrekt anschließen:** Die 6 Befestigungsbohrungen (`H1–H6`) sind durchkontaktiert (PTH) und bilden zusammen mit der Flachsteckzunge `J_PE` den PE-Schutzring. Dieser ist zwingend mit dem metallischen Automatenchassis / PE zu verbinden.
* **MOSFET-Kühlfahnen stehen unter Drain-Potenzial:** Die Metallfahnen von `Q1–Q3` (`IRLZ34N`) sind elektrisch mit dem Drain-Anschluss verbunden. Sie dürfen weder das Gehäuse noch benachbarte Bauteile berühren.
* **Kein Spielzeug:** Enthält verschluckbare Kleinteile und spitze Bauteilbeinchen – nicht geeignet für Kinder unter 14 Jahren. Beim Löten Schutzbrille tragen, für gute Belüftung sorgen und bleifreies Lot verwenden.

---

## 1. Fertigungs- & Bestelldaten (Gerber, KiCad & BOM)

Alle Dateien zur eigenen Leiterplattenfertigung (z. B. JLCPCB, PCBWay, AISLER) und Bauteilbeschaffung liegen direkt in diesem Ordner:

* **Gerber-Fertigungsdaten:** [`VisionPi2000_Rev4_Gerber.rar`](VisionPi2000_Rev4_Gerber.rar) *(Empfohlene Fertigungsparameter: 2-Layer FR-4, 1,6 mm, 1 oz Kupfer, Lötstopplack grün, bleifreies HASL)*
* **KiCad-Projekt (komplett geroutet):** [`VisionPi2000_Rev4_KiCad_komplett_geroutet.rar`](VisionPi2000_Rev4_KiCad_komplett_geroutet.rar)
* **Vollständige Stückliste / BOM:** [`VisionPi2000_Rev4_BOM_v2.csv`](VisionPi2000_Rev4_BOM_v2.csv) *(inkl. Hersteller- & DigiKey-Nummern)*
* **Technische Funktionsgruppen-Übersicht:** [`VisionPi2000_Revision_4_Funktionsgruppen-Zusammenfassung.pdf`](VisionPi2000_Revision_4_Funktionsgruppen-Zusammenfassung.pdf) *(ausführliche EMV-, Filter- und Timing-Herleitung)*

---

## 2. Bestückungsliste & Bauteilprüfung (118 Einzelteile)

Prüfe vor dem Löten alle Bauteile anhand dieser Übersicht (113 Platinenbauteile + 3 Feinsicherungen + 2 Gegenstecker):

| Anz. | Referenzen auf PCB | Wert / Typ | Erkennungsmerkmal / Hinweis |
| :---: | :--- | :--- | :--- |
| 1 | `PCB` | VisionPi2000 Rev. 4 | `285,0 × 118,0 mm`, 2-Layer FR-4, bleifreies HASL |
| 11 | `R_MS1–4`, `R_D4–10` | `100 Ω` (0,25 W) | 4-Ring: Braun-Schwarz-Braun / 5-Ring: Braun-Schwarz-Schwarz-Schwarz |
| 25 | `R_MC1–16`, `R_B1–5`, `R_G1–3`, `R_IR` | `330 Ω` (0,25 W) | 4-Ring: Orange-Orange-Braun / 5-Ring: Orange-Orange-Schwarz-Schwarz |
| 1 | `R_P2` | `4,7 kΩ` (0,25 W) | 4-Ring: Gelb-Violett-Rot / 5-Ring: Gelb-Violett-Schwarz-Braun |
| 24 | `R_MPU1–16`, `R_BPU1–5`, `R_PD1–3` | `10 kΩ` (0,25 W) | 4-Ring: Braun-Schwarz-Orange / 5-Ring: Braun-Schwarz-Schwarz-Rot |
| 2 | `R_PE1`, `R_PE2` | `470 kΩ` (0,25 W) | 4-Ring: Gelb-Violett-Gelb (in Reihe = `940 kΩ` Bleeder) |
| 1 | `R_P1` | `1 MΩ` (0,25 W) | 4-Ring: Braun-Schwarz-Grün (Piezo-Dämpfung) |
| 1 | `D_P1` | Z-Diode `5,1 V` (0,5 W) | `BZX55C5V1` (DO-35, Glas) – **Polung beachten (Kathodenring!)** |
| 1 | `D_P2` | Schottky `1N5819` | DO-41 (schwarz) – **Polung beachten (Kathodenring!)** |
| 16 | `C_M1–C_M16` | `470 pF` Keramik | Aufdruck `471`, RM 5,0 mm (C0G/NP0, ungepolt) |
| 1 | `C_P1` | `2,2 nF` Keramik | Aufdruck `222`, RM 5,0 mm (C0G/NP0 oder Folie, ungepolt) |
| 5 | `C_B1–C_B5` | `10 nF` Keramik | Aufdruck `103`, RM 5,0 mm (X7R oder Folie, ungepolt) |
| 1 | `C_Y2` | `10 nF` Y2 (`300 V AC`) | Sicherheitskondensator Klasse Y2, RM 15 mm (ungepolt) |
| 3 | `Q1`, `Q2`, `Q3` | `IRLZ34N` (TO-220) | Logic-Level-MOSFET – **Pin 1 (Gate) ins eckige Pad links; Kühlfahne zeigt nach oben (Richtung Q1–Q3)** |
| 3 | `F1`, `F2`, `F3` | Sicherungshalter `5×20 mm` | Offene PCB-Halterung (RM 22,5 mm) |
| 3 | Zubehör für `F1–F3` | Feinsicherung `5×20 mm` (T) | 1× `0,5 A` (`F1`, −12 V), 1× `1,25 A` (`F2`, +12 V), 1× `4,0 A` (`F3`, +5 V) |
| 7 | `J_ARD_*` (7 Header) | Stiftleisten RM `2,54 mm` | 1× 2×18p, 1× 1×10p, 5× 1×8p – **lange Stifte (`≥ 15 mm`, ideal `18 mm`)** |
| 1 | `J_TARGET` | TE MTA-100, 20-polig | `2-640456-0` (RM 2,54 mm) – **Rastwand nach UNTEN** |
| 1 | `J_SL1` | TE MTA-100, 9-polig | `640456-9` (RM 2,54 mm) – Switches & Lamps |
| 1 | `J_SL2` | Molex 8619, 6-polig | `36642-0001` (RM 3,96 mm) – Automaten-Power |
| 1 | `J_SL3` | TE MTA-156, 5-polig | `640445-5` (RM 3,96 mm) – Upper Display Power |
| 1 | `J_DISP` | IDC-Wannenstecker 2×10p | RM 2,54 mm – **Codiernut nach UNTEN (Pin 1 unten links)** |
| 2 | `J_IR`, `J_PIEZO` | Phoenix MCV 1,5 (3p / 2p) | RM 3,81 mm, inkl. je 1 passender Schraub-Gegenstecker (`MC 1,5/3-ST` / `MC 1,5/2-ST`) |
| 1 | `J_DCDC` | Schraubklemme 2-polig | Phoenix MKDS 1,5 (RM 5,08 mm) – 12 V / GND Ausgang |
| 2 | `J_SOUND`, `J_PI_OPT` | Stiftleiste 1×2p | RM 2,54 mm (optional für Sound / 5 V) |
| 1 | `J_PE` | Flachsteckzunge `6,35 mm` | Keystone `1287` (1-polig, Ø 1,8 mm) – Schutzleiter-Anschluss |

### Bestückungs- & Stecker-Hinweise (Kodierung & Alternativen)

* **Kodierstege / unbelegte Pins (`J_SL2` & `J_SL3`):** Bei `J_SL2` (Power, Molex `36642-0001`) ist der Kodiersteg an Pin 4 ab Werk ausgespart – weitere Stege bei Bedarf am Originalstecker prüfen und abknipsen. Bei `J_SL3` (Upper Display Power, `640445-5`) ist Pin 4 unbelegt; falls der originale Kabelstecker dort einen Kodierstopfen besitzt, den 4. Stift vor dem Einlöten entfernen.
* **Flache MTA-Alternativen ohne Rückwand:** Falls die Rastwand (Friction Lock) mechanisch stört, passen die pin- und footprintgleichen flachen Varianten `MTA-100 Flat` **`640452-9`** (9-pol.), **`2-640452-0`** (20-pol.) sowie `MTA-156 Flat` **`640383-5`** (5-pol.).
* **Phoenix Contact `MC 1,5` (`J_PIEZO` & `J_IR`):** Kein Crimpen erforderlich – Leitungen `7 mm` abisolieren und direkt in der Zughülse verschrauben (`0,14–1,5 mm²`). Für liegenden Kabelabgang stehen die abgewinkelten Grundleisten `1803277` (2-pol.) und `1803280` (3-pol.) zur Verfügung.

---

## 3. Bestückungsplan & Platinenansicht

![Platinenansicht Revision 4](VisionPi2000_Interface-Board_Revision_4.png)

---

## 4. Schritt-für-Schritt-Aufbauanleitung (von flach nach hoch)

**Benötigtes Werkzeug:** Geregelter Lötkolben (ca. 350 °C für bleifreies Lot), bleifreies Elektroniklot (Ø 0,5–0,8 mm), Elektronik-Seitenschneider, Multimeter mit Durchgangsprüfer. Einbauzeit ca. 60–90 Minuten.

1. **Alle Widerstände (64 Stück):** Zuerst alle axialen Widerstände (`100 Ω`, `330 Ω`, `4,7 kΩ`, `10 kΩ`, `470 kΩ`, `1 MΩ`) nach Wert sortieren, Beinchen im Raster `10,16 mm` abwinkeln, bündig einsetzen, verlöten und Beinchen sauber kürzen.
2. **Dioden `D_P1` und `D_P2` (Polung beachten!):** Z-Diode `D_P1` (5,1 V, Glas) und Schottky-Diode `D_P2` (`1N5819`, schwarz) exakt so einsetzen, dass der aufgedruckte Kathodenring mit der Markierung im Bestückungsdruck (Kathodenstrich / quadratisches Pad) übereinstimmt.
3. **Keramikkondensatoren (22 Stück):** 16× `471` (`C_M1–C_M16`), 5× `103` (`C_B1–C_B5`) und 1× `222` (`C_P1`) einsetzen und verlöten (ungepolt).
4. **Arduino-Stiftleisten (7 Stück – Lötlehre-Trick!):** Stecke alle 7 langen Stiftleisten (`≥ 15 mm`, ideal `18 mm`) zuerst mit der langen Seite komplett in deinen Arduino Mega 2560 (über Kopf). Setze dann die gesamte Einheit in die 7 Header-Reihen der Platine ein, richte sie plan aus und löte zuerst je zwei Eckpins pro Leiste fest. Prüfe den geraden Sitz und löte dann die übrigen Pins. So sitzen alle 86 Stifte absolut spannungsfrei.
5. **MOSFETs `Q1`, `Q2`, `Q3` (`IRLZ34N`):** Stehend einsetzen, sodass Pin 1 (Gate) im eckigen Pad links sitzt – die beschriftete Vorderseite zeigt dabei nach unten (Richtung R_G1–R_G3), die metallene Kühlfahne nach oben (Richtung Aufdruck Q1–Q3). Leicht auf Abstand (~2 mm) zur Platine verlöten.
6. **Y2-Sicherheitskondensator & Sicherungshalter:** `C_Y2` (`10 nF / 300 V AC`) und die 3 Sicherungshalter `F1`, `F2`, `F3` einsetzen. Sicherungshalter flach aufdrücken und gerade verlöten.
7. **Steckerleisten & Klemmen (Ausrichtung prüfen!):**
   * **`J_TARGET` (20p MTA-100):** Rastwand zeigt nach **UNTEN** (Pin 1 links → Pin 20 rechts; gegenüber dem schematischen Original-Pinout im Stromlaufplan ist die Leiste auf der Platine um 180° gedreht, der Kabelbaum passt direkt).
   * **`J_DISP` (20p IDC):** Codiernut zeigt nach **UNTEN** (Pin 1 unten links, direkt am Aufdruck `NUT UNTEN | P1(u.l.)`).
   * **`J_SL1`, `J_SL2`, `J_SL3`:** Rastwand jeweils nach **INNEN/LINKS** gemäß Bestückungsdruck (Pin 1 jeweils unten).
   * **`J_IR`, `J_PIEZO`, `J_DCDC`, `J_SOUND`, `J_PI_OPT` & `J_PE`:** Rechtwinklig und bündig verlöten. Bei `J_PE` (große PE-Fläche) etwas länger vorwärmen, bis das Lot sauber durchfließt.
8. **Feinsicherungen einsetzen:** Erst nach der Sichtkontrolle einsetzen: `F1 = 0,5 A` (−12 V), `F2 = 1,25 A` (+12 V), `F3 = 4,0 A` (+5 V).

---

## 5. Verpflichtendes Prüfprotokoll vor dem ersten Einschalten

Führe diese 5 Messungen mit dem Multimeter (Durchgangs- / Widerstandsmessung) **ohne aufgesteckten Arduino Mega und ohne Stromversorgung** durch:

| # | Messpunkte | Sollwert (ohne Arduino) | Prüfzweck |
| :-: | :--- | :--- | :--- |
| 1 | `GND` (`J_SL2.1`) ↔ `+5V_EXT` (`J_SL2.5`) | Hochohmig (`> 10 kΩ`, kein Piepen) | Kein Kurzschluss auf Automaten +5 V |
| 2 | `GND` (`J_SL2.1`) ↔ `+12V` (`J_SL2.4`) / `−12V` (`J_SL2.3`) | Hochohmig (`> 10 kΩ`, kein Piepen) | Kein Kurzschluss auf ±12 V |
| 3 | `+5V_EXT` (`J_SL2.5`) ↔ `+5V_ARD` (`J_ARD_PWR` Pin 5V) | Unendlich (`∞ / OL`) | Sichere Trennung von Automaten +5 V und Arduino +5 V |
| 4 | `GND` (`J_SL2.1`) ↔ `PE` (`J_PE` / `H1–H6`) | ca. `940 kΩ` (2× `470 kΩ` Bleeder) | Kein harter Kurzschluss, RC-Glied aktiv |
| 5 | `J_PE` ↔ alle 6 Montagelöcher `H1–H6` | `< 0,5 Ω` (Durchgang) | Durchgehender PE-Schutzring intakt |

---

## 6. Einbau, Befestigungsmaße & Inbetriebnahme

Die Platine misst `285,0 × 118,0 mm` und passt direkt auf die oberen 6 Original-Befestigungspunkte im Automaten (darunter bleiben ca. `285 × 85 mm` freier Bauraum für Raspberry Pi und DC/DC-Wandler). Alle 6 Bohrungen `H1–H6` (`Ø 4,5 mm` für M4) sind als einheitliche durchkontaktierte PE-Pads (`Ø 8,2 mm`, `≥ 1,5 mm` Luftstrecke zu Signalnetzen) ausgeführt.

| Bohrung | X (von links) | Y (von oben) | Position & Funktion |
| :---: | :---: | :---: | :--- |
| `H1` | `7,5 mm` | `6,0 mm` | Ecke oben links (`7,5 mm` v. links, `6,0 mm` v. oben, PE-Pad `Ø 8,2 mm`) |
| `H2` | `128,5 mm` | `6,0 mm` | Oben Mitte (`121,0 mm` ab `H1`, PE-Pad `Ø 8,2 mm`) |
| `H3` | `277,5 mm` | `6,0 mm` | Ecke oben rechts (`7,5 mm` v. rechts, PE-Pad `Ø 8,2 mm`) |
| `H4` | `7,5 mm` | `112,0 mm` | Unten links (`106,0 mm` ab `H1`, `6,0 mm` v. unten, PE-Pad `Ø 8,2 mm`) |
| `H5` | `132,5 mm` | `99,0 mm` | Unten Mitte (`19,0 mm` v. unten, PE-Pad `Ø 8,2 mm`) |
| `H6` | `277,5 mm` | `101,0 mm` | Unten rechts unter `J_SL1` (`95,0 mm` ab `H3`, `17,0 mm` v. unten, PE-Pad `Ø 8,2 mm`) |

![Maß- und Einbauskizze Revision 4](VisionPi2000_Rev4_Massskizze.png)

### Anschluss des IR-Sensors (`E18-D80NK` an `J_IR`)

Die Infrarot-Lichtschranke **E18-D80NK** (`5 V DC`, typ. `10–25 mA`) arbeitet als **NPN-Open-Collector (Schließer / NO)** mit **`Aktiv = LOW`**:
* **Ruhezustand (kein Objekt):** Ausgang hochohmig → `HIGH` über den aktiven `INPUT_PULLUP` an Arduino-Pin `D2` (rote LED am Sensor aus).
* **Objekt erkannt (aktiv):** Ausgang schaltet gegen `GND` → `LOW` (rote LED am Sensor leuchtet).

Der Anschluss erfolgt über den 3-poligen Schraub-Gegenstecker (`MC 1,5/3-ST`, Adern `7 mm` abisolieren) an **`J_IR`** oben rechts auf der Platine (Reihenfolge von **links nach rechts**, **Pin 1 = quadratisches Pad links**). **Achtung:** Je nach Hersteller/Charge existieren beim E18-D80NK zwei unterschiedliche Kabelfarben-Codes – vor dem Anklemmen unbedingt den Aufdruck auf dem Sensorgehäuse prüfen, da eine Verpolung den Sensor zerstört:

| `J_IR` Pin (v. links nach rechts) | PCB-Netz | Variante A (Industriecode) | Variante B (Alternative Charge) | Funktion |
| :---: | :--- | :--- | :--- | :--- |
| **Pin 1** *(links, eckiges Pad)* | `+5V_ARD` | **Braun** | **Rot** | `5 V DC` Versorgung vom Arduino |
| **Pin 2** *(Mitte)* | `GND` | **Blau** | **Schwarz** *(oder **Grün**)* | Bezugsmasse |
| **Pin 3** *(rechts)* | `IR_OUT` (`D2`) | **Schwarz** | **Gelb** | Schaltausgang (NPN, `Aktiv = LOW`, über `R_IR` `330 Ω` an `D2`) |

* **Reichweite justieren:** Die Erfassungsdistanz (`ca. 3–80 cm`) über das kleine Trimmpoti an der Rückseite des Sensors so einstellen, dass die rote Status-LED bei einem Spieler vor dem Automaten sauber auslöst, im Ruhezustand aber sicher aus bleibt.

**Reihenfolge beim Einschalten:**
1. Platine spannungsfrei im Automaten verschrauben und PE an `J_PE` anschließen.
2. Alle Automatenstecker (`J_TARGET`, `J_DISP`, `J_SL1–SL3`, `J_IR`, `J_PIEZO`) aufstecken.
3. Arduino Mega 2560 über Kopf auf die 7 Stiftleisten setzen (USB-Buchse zeigt nach links unten Richtung Raspberry Pi) und USB-Kabel verbinden.
4. Netzstecker einstecken und Funktion von Matrix, Tastern, Display, IR, Piezo und Lampen im Service-Menü testen.

---

## 7. Funktionsgruppen-Übersicht (Revision 4)

Revision 4 kombiniert hohe Störfestigkeit mit Rückspeiseschutz bei voller Kompatibilität zu allen Versionen der VisionPi2000 Arduino-Mega-Firmware (inkl. aktive interne Pull-ups) und den originalen Ferritkernen:

| Funktionsgruppe | Arduino-Pins | Schutz- & Filterbeschaltung | Technischer Nutzen |
| :--- | :--- | :--- | :--- |
| **Target-Matrix (4×16)** | `D22–D28` (Zeilen), `D30–D45` (Spalten) | Zeilen: `100 Ω` Serie · Spalten: `330 Ω` Serie, `10 kΩ` an `+5V_ARD`, `470 pF` an GND | Effektiver Pull-up `~6,7–8,3 kΩ`; HF-Tiefpass (`τ ≈ 155 ns`) ohne Ghosting (HIGH-Pegel in `~3–3,6 µs` vs. `75 µs` Einschwingzeit)|
| **Bedientaster (5×)** | `D46–D50` | `330 Ω` Serie, `10 kΩ` an `+5V_ARD`, `10 nF` an GND | Störfeste Eingänge (`τ_fall ≈ 3,3 µs` / `τ_steig ≈ 67–83 µs`), sicherer LOW-Pegel (`< 0,24 V`), kontaktschonender Entladeimpuls (`~15 mA`) |
| **Piezo-Sensor (Fehlwurf)** | `A0` | `1 MΩ` parallel, `5,1 V` Z-Diode (`D_P1`), `4,7 kΩ` Serie, `1N5819` (`D_P2`), `2,2 nF` an GND | Zweistufiger Überspannungs- und Verpolschutz gegen hohe Piezo-Spannungsspitzen; RC-Tiefpass (`fg ≈ 15,4 kHz`) filtert HF-Störungen |
| **Upper Display (IDC)** | `D4–D10` | `100 Ω` Serie (bewusst ohne Kondensator) | Dämpft Reflexionen auf dem Flachbandkabel, begrenzt Kurzschlussstrom (`~40 mA`), erhält steile `4-µs`-SPI-Flanken |
| **IR-Sensor** | `D2` | Versorgung aus `+5V_ARD`, `330 Ω` Serie | Sensor bei ausgeschaltetem Pi/Arduino stromlos (keine Fremdspeisung); ESD-Schutz für `D2` |
| **Lampen / LEDs (3-Kanal)** | `D3`, `D11`, `D12` | `IRLZ34N` (Low-Side), `330 Ω` Gate-Serie, `10 kΩ` Pull-down | Sicherer Kaltstart von 1,2-W-Lampen, definierter Sperrzustand beim Booten/Reset |
| **Masse / PE-Kopplung** | `GND → PE` | `10 nF` Y2 (`300 V AC`) ∥ `2× 470 kΩ` (0,25 W) in Reihe | Niederohmige HF-/ESD-Ableitung, hochohmige 50-Hz-Trennung (`XC ≈ 318 kΩ`) gegen Brummschleifen, `940-kΩ`-Bleeder gegen Potenzialdrift |

---

## 8. Gesamt-Stromlaufplan (Referenz)

![Gesamt-Stromlaufplan Revision 4](VisionPi2000_Stromlaufplan_Rev.4.png)

*(Hinweis zu `J_TARGET`: Die physische Steckerleiste auf der Rev.-4-Platine ist gegenüber der schematischen Original-Darstellung unten rechts um 180° gedreht – Pin 1 links → Pin 20 rechts, Rastwand unten. Der Original-Kabelbaum passt direkt.)*

---

## 9. Eigenverantwortung & Haftungsausschluss (Community-Nachbau)

Dieses Projekt ist eine private, unentgeltliche Hobby-Dokumentation. Alle Unterlagen (Schaltpläne, KiCad-Projekt, Gerber-Dateien, Stücklisten und Software) werden **„wie besehen“ („AS IS“)** ohne Gewährleistung oder Garantie bereitgestellt. Fertigung, Bauteilbeschaffung, Lötarbeiten, Durchgangsprüfung sowie Einbau und Betrieb im eigenen Dartautomaten erfolgen ausschließlich auf eigenes Risiko. Für Schäden an Personen, Dartautomaten, Netzteilen, Raspberry Pi, Arduino oder sonstigen Drittgeräten wird keine Haftung übernommen.
