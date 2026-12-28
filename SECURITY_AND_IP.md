# Sicherheit, Kompatibilität & Geistiges Eigentum (IP) – VisionPi2000 Rev. 4

> **Hinweis:** Diese Übersicht dient als transparente, öffentliche Kurzfassung für den privaten, nicht-kommerziellen Community-Nachbau (Software, PCB-Bauanleitung, KiCad- & Gerber-Dateien). Sie stellt **keine** formale Rechts-, Sicherheits- oder Patentanwaltsberatung dar. Nachbau, Fertigung, Bestückung und Inbetriebnahme erfolgen auf eigene Verantwortung.

---

## 1. Sicherheits- & Einbauhinweise (Kurzfassung)

* **Netzspannung (230 V AC) im Automaten:** Das VisionPi2000 Interface Board (Rev. 4) selbst führt ausschließlich **Kleinspannung (`+5 V / ±12 V DC`)** und enthält keine Funkmodule. Bei Arbeiten im geöffneten Dartautomaten ist das Gerät jedoch stets **allpolig vom Netz zu trennen** (Netzstecker ziehen).
* **Spannungstrennung (`+5V_EXT` vs. `+5V_ARD`):** Die 5-V-Schiene des Automatennetzteils und die USB-5-V-Versorgung des Arduino Mega 2560 sind im Layout **galvanisch getrennt** und dürfen nicht gebrückt werden, um Rückspeisung und Geräteschäden zu vermeiden.
* **Absicherung & Schutzbeschaltung:**
  * Drei getrennte `5×20-mm`-Feinsicherungen (`F1: 0,5 A`, `F2: 1,25 A`, `F3: 4,0 A`).
  * Durchgehender PE-Schutzring (`H1–H6` + `J_PE`) und zentrales RC-Glied (`10 nF` Klasse-Y2 `300 V AC` ∥ `2× 470 kΩ` in Reihe = `940 kΩ` Bleeder).
  * Vor Erstinbetriebnahme zwingend die Bestückung (Kathoden `D_P1`/`D_P2`, MOSFET-Kühlfahnen `Q1–Q3`, Steckrichtung `J_TARGET`/`J_DISP`) visuell prüfen und das 5-Punkte-Multimeter-Prüfprotokoll aus [`Dokumentation/Entwicklung_PCB/VisionPi2000_Rev4_Aufbau_und_Sicherheitsanleitung.md`](Dokumentation/Entwicklung_PCB/VisionPi2000_Rev4_Aufbau_und_Sicherheitsanleitung.md) abarbeiten.
* **Kein Spielzeug:** Aufgrund von Kleinteilen und Lötarbeiten nicht für Kinder unter 14 Jahren geeignet. Fertigung empfohlen mit bleifreiem HASL und RoHS-konformen Bauteilen.

---

## 2. Urheberrecht, Lizenz & Dritt-Software

* **Source Available (rein privat / nicht-kommerziell):** Das Projekt **VisionPi2000** (Arduino-Firmware, Python-Engine, Display-Mapping, Setup-Skripte, PCB-Layout Rev. 4 inkl. KiCad- und Gerber-Dateien) ist eine eigenständige, unentgeltliche Hobby-Entwicklung ohne kommerzielle Absicht:
  > *Custom Dartsports Engine • Developed by Oliver Müssig*
  Es gelten die Bedingungen der im Repository hinterlegten [`LICENSE`](LICENSE)-Datei.
* **Keine Original-Software / keine fremden Assets:** Im Repository werden **weder** Original-EPROMs/ROM-Images **noch** proprietäre Programmteile, Logos oder Sounddateien von Automatenherstellern eingebettet oder ausgeliefert.
* **Dritt-Software & Systemabhängigkeiten:** Beim Betrieb kommen reguläre Open-Source- und Systemkomponenten (u. a. Raspberry Pi OS, Python-Bibliotheken, Arduino-Umfeld) zum Einsatz; deren jeweilige Lizenzbedingungen bleiben unberührt.

---

## 3. Marken-, Design- & Patent-Abgrenzung

* **Beschreibende Kompatibilität:** Bezeichnungen wie *Löwen*, *Vision Dart*, *Turnier Dart 2000* oder *HB8* werden ausschließlich beschreibend zur Angabe der technischen Kompatibilität genannt. Es besteht keine Verbindung zum jeweiligen Markeninhaber, und es handelt sich **nicht** um Original-Ersatzteile.
* **Schutzrechts-Einordnung (IP – Intellectual Property / Geistiges Eigentum):**
  * **Automaten-Basis & Schnittstellen:** Die adressierten Automaten-Generationen stammen überwiegend aus den Jahren 1996–2000; die zugehörige Grundtechnik ist langjährig bekannt und patentrechtlich regulär abgelaufen.
  * **Standard-Schaltungstechnik:** Filter-, Pull-up-, Piezo-Schutz- und MOSFET-Treiberstufen (`IRLZ34N`, `10 kΩ`, `470 pF`, `10 nF`, `BZX55C5V1`, `1N5819`, Y2-RC-Glied) nutzen allgemein bekannten Stand der Technik (diskrete Standard-THT-Bauteile).
  * **Eigenverantwortung bei Nutzung & Erweiterungen:** Eine eigenständige Schutzrechtsprüfung (Freedom-to-Operate) bei etwaigen eigenen Erweiterungen (z. B. Online-/Netzwerk-Funktionen) oder jeder über die private Nutzung hinausgehenden Verwendung liegt in der Verantwortung des jeweiligen Nutzers.

---

*Stand: 28.12.2026 · Projektseite: https://muessio.github.io/VisionPi2000/*
