# Sicherheit, Kompatibilität & Geistiges Eigentum (IP) – VisionPi2000

> **Hinweis:** Diese Übersicht dient als transparente, öffentliche Kurzfassung für den privaten, nicht-kommerziellen Community-Nachbau (Software, Hardware- & PCB-Bauanleitungen, KiCad- & Gerber-Dateien). Sie stellt **keine** formale Rechts- oder Sicherheitsberatung dar. Nachbau, Fertigung, Bestückung und Inbetriebnahme erfolgen auf eigene Verantwortung.

---

## 1. Sicherheits- & Einbauhinweise (Kurzfassung)

### Allgemein (für alle Aufbauvarianten – Handverdrahtung & Interface-Board Rev. 4)

* **Netzspannung (230 V AC) im Automaten:** Die VisionPi2000-Elektronik selbst führt ausschließlich **Kleinspannung (`+5 V / ±12 V DC`)** und enthält keine eigenen Funkmodule (WLAN/Bluetooth liegen ausschließlich auf dem Raspberry Pi). Bei Arbeiten im geöffneten Dartautomaten ist das Gerät jedoch stets **allpolig vom Netz zu trennen** (Netzstecker ziehen).
* **Spannungstrennung & Masseführung (`+5 V` Automatennetzteil vs. Arduino-USB):** Die `+5-V`-Schiene des Automatennetzteils (`+5V_EXT`) und die USB-`+5-V`-Versorgung des Arduino Mega 2560 (`+5V_ARD`) dürfen **nicht direkt miteinander verbunden** werden, um Rückspeisung und Geräteschäden am Raspberry Pi oder Arduino zu vermeiden. Bei Verwendung eines separaten Netzteils oder DC/DC-Wandlers für den Raspberry Pi müssen sämtliche Massen (`GND`) sauber und sternförmig miteinander verbunden sein.
* **Absicherung, Gehäuseerdung & Erstinbetriebnahme:** Alle genutzten DC-Versorgungsschienen (`+5 V / ±12 V`) sind passend abzusichern; die originale Schutzleiterverbindung (PE) des Automatenchassis darf nicht unterbrochen oder beeinträchtigt werden. Vor dem ersten Einschalten ist stets eine gründliche Sichtprüfung sowie eine Durchgangs- und Kurzschlussmessung mit dem Multimeter durchzuführen.
* **Kein Spielzeug:** Aufgrund von Kleinteilen, Löt- und Verdrahtungsarbeiten nicht für Kinder unter 14 Jahren geeignet.

### Zusätzliche Hinweise speziell für das Interface-Board Revision 4 (PCB)

* **Integrierte Absicherung & PE-Kopplung:** Drei getrennte `5×20-mm`-Feinsicherungen (`F1: 0,5 A`, `F2: 1,25 A`, `F3: 4,0 A`), ein durchkontaktierter PE-Schutzring (`H1–H6` + Flachsteckzunge `J_PE`) sowie ein zentrales RC-Glied (`10 nF` Klasse-Y2 `300 V AC` ∥ `2× 470 kΩ` in Reihe = `940 kΩ` Bleeder).
* **Bestückung, Drain-Potenzial & Prüfprotokoll:** Die Metall-Kühlfahnen der MOSFETs (`Q1–Q3`, `IRLZ34N`) stehen unter Drain-Potenzial und dürfen weder Gehäuse noch Nachbarbauteile berühren. Vor der Erstinbetriebnahme zwingend die Polung/Ausrichtung (Kathoden `D_P1`/`D_P2`, MOSFETs `Q1–Q3`, Steckverbinder `J_TARGET`/`J_DISP`) visuell prüfen und das 5-Punkte-Multimeter-Prüfprotokoll in [`Dokumentation/Entwicklung_PCB/README.md`](Dokumentation/Entwicklung_PCB/README.md) abarbeiten.
* **Fertigungsempfehlung:** Leiterplattenfertigung mit bleifreiem HASL und Bestückung mit RoHS-konformen Bauteilen.

---

## 2. Urheberrecht, Lizenz & Dritt-Software

* **Source Available (rein privat / nicht-kommerziell):** Das Projekt **VisionPi2000** (Arduino-Firmware, Python-Engine, Display-Mapping, Setup-Skripte sowie Hardware-Dokumentation inkl. PCB-Layout Rev. 4, KiCad- und Gerber-Dateien) ist eine eigenständige, unentgeltliche Hobby-Entwicklung ohne kommerzielle Absicht:
  > *Custom Dartsports Engine • Developed by Oliver Müssig •*
  Es gelten die Bedingungen der im Repository hinterlegten [`LICENSE`](LICENSE)-Datei.
* **Keine Original-Software / keine fremden Assets:** Im Repository werden **weder** Original-EPROMs/ROM-Images **noch** proprietäre Programmteile, Logos oder Sounddateien von Automatenherstellern eingebettet oder ausgeliefert.
* **Dritt-Software & Systemabhängigkeiten:** Beim Betrieb kommen reguläre Open-Source- und Systemkomponenten (u. a. Raspberry Pi OS, Python-Bibliotheken, Arduino-Umfeld) zum Einsatz; deren jeweilige Lizenzbedingungen bleiben unberührt.

---

## 3. Marken-, Design- & Patent-Abgrenzung

* **Beschreibende Kompatibilität:** Bezeichnungen wie *Löwen*, *Vision Dart*, *Turnier Dart 2000* oder *HB8* werden ausschließlich beschreibend zur Angabe der technischen Kompatibilität genannt. Es besteht keine Verbindung zum jeweiligen Markeninhaber, und es handelt sich **nicht** um Original-Ersatzteile.
* **Schutzrechts-Einordnung (IP – Intellectual Property / Geistiges Eigentum):**
  * **Automaten-Basis & Schnittstellen:** Die adressierten Automaten-Generationen stammen überwiegend aus den Jahren 1996–2000; die zugehörige Grundtechnik ist langjährig bekannt und patentrechtlich regulär abgelaufen.
  * **Standard-Schaltungstechnik:** Filter-, Pull-up-, Piezo-Schutz- und MOSFET-Treiberstufen (`IRLZ34N`, `10 kΩ`, `470 pF`, `10 nF`, `BZX55C5V1`, `1N5819`, Y2-RC-Glied) sowie der klassische Aufbau mit Optokoppler-Modulen nutzen allgemein bekannten Stand der Technik (diskrete Standard-Bauteile).
  * **Eigenverantwortung bei Modifikationen & Fremdnutzung:** Eine eigene Schutzrechtsprüfung bei weitergehenden Modifikationen, dem Betrieb eigener/fremder Infrastruktur oder jeder über den privaten Rahmen hinausgehenden Nutzung liegt beim jeweiligen Nutzer.

---

*Stand: 28.12.2026 · Projektseite: https://muessio.github.io/VisionPi2000/*
