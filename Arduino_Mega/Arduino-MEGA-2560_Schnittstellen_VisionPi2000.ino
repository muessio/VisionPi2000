// =================================================================================
// VisionPi2000 - ARDUINO MEGA KONTROLL-SOFTWARE (100% SYNCHRONES MAX7219 SPI - FIX)
// INKLUSIVE AUTONOMER LEUCHTMELDER-STEUERUNG (START & SPIELERWECHSEL)
// Version 1.9.6 (Open-Drain Matrix-Zeilen analog 7406 gegen Bull/DB-Auslöschung + Port-Register-SPI gegen 1,6ms-Blindzeit + 150ms Matrix-Vorrang)
// =================================================================================

const char* FIRMWARE_VERSION = "1.9.6";

const int rowPins[4]  = {22, 24, 26, 28}; 
const int colPins[16] = {30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45};
const int btnRed      = 46;
const int btnBlue     = 47;
const int btnGrey     = 48;
const int btnStart    = 49;
const int btnPlayer   = 50;
const int irSensorPin = 2;  
const int lightRelayPin = 3;  
const int piezoPin    = A0; 

// --- Pins für die Tasten-Leuchtmelder ---
const int lampStartPin  = 11; // Pin für die Lampe der Start-Taste
const int lampPlayerPin = 12; // Pin für die Lampe der Spielerwechsel-Taste
int modeLampStart  = 0;        // 0=Aus, 1=An, 2=Blinken
int modeLampPlayer = 0;        // 0=Aus, 1=An, 2=Blinken
int8_t lastLampStartOut  = -1; // Cache gegen unnötige digitalWrite()-Aufrufe pro loop()
int8_t lastLampPlayerOut = -1;
// ----------------------------------------

const int clkPin   = 4;    
const int loadPin  = 5;    
const int dPins[5] = {6, 7, 8, 9, 10}; // D0 bis D4

// displayMem[Strang 0..4][0 = Vorderer Chip (DIN), 1 = Hinterer Chip (DOUT)][Digit 0..7]
byte displayMem[5][2][8] = {0};

char cmdBuffer[64];
int cmdIndex = 0;

const String dartBoard[4][16] = {
  {"d12", "12", "d9", "9", "d14", "14", "d11", "11", "d8", "8", "-",  "t12", "t9", "t14", "t11", "t8"},
  {"d16", "16", "d7", "7", "d19", "19", "d3", "3", "d17", "17", "db", "t16", "t7", "t19", "t3", "t17"},
  {"d2",  "2",  "d15", "15", "d10", "10", "d6", "6", "d13", "13", "b",  "t2",  "t15", "t10", "t6", "t13"},
  {"d4",  "4",  "d18", "18", "d1",  "1",  "d20", "20", "d5", "5", "-",  "t4",  "t18", "t1",  "t20", "t5"}
};

// --- Matrix-Flankenerkennung & Stuck-Dart-Status ---
bool segPressed[4][16] = {false};
bool segStuck[4][16]   = {false};
bool segIgnored[4][16] = {false};
unsigned long segPressStart[4][16]   = {0};
unsigned long segReleaseStart[4][16] = {0};

const unsigned long stuckThresholdMs    = 1000; // Ab 1000 ms Dauer-Kontakt = STUCK
const unsigned long normalReleaseDelay  = 80;   // Entprellung beim Öffnen nach normalem Treffer (ms)
const unsigned long stuckClearDelay     = 300;  // Stabil offen für Entwarnung STUCK:CLEAR (ms)
const unsigned int  matrixSettleUs      = 75;   // Einschwingzeit für hochohmige Folienkontakte (µs)
bool anyStuckActive = false;

// Direkte Port-Register & Validitäts-Cache für maximal schnellen Open-Drain Matrix-Scan & SPI
volatile uint8_t* rowPortMode[4];
volatile uint8_t* rowPortOut[4];
uint8_t rowBitMask[4];
volatile uint8_t* colPortIn[16];
uint8_t colBitMask[16];
bool segValid[4][16] = {false};

volatile uint8_t* clkPortOut  = nullptr;
uint8_t clkBitMask            = 0;
volatile uint8_t* loadPortOut = nullptr;
uint8_t loadBitMask           = 0;
volatile uint8_t* dPortOut[5] = {nullptr, nullptr, nullptr, nullptr, nullptr};
uint8_t dBitMask[5]           = {0, 0, 0, 0, 0};

// Open-Drain Zeilensteuerung (analog 7406 Open-Collector auf Valley A95):
// Inaktive Zeilen bleiben High-Z (INPUT ohne Pull-up), damit benachbarte Doppelkontakte
// auf derselben Spalte (insb. db/b an Spalte 10) keinen 5V-vs-0V-Spannungsteiler bilden!
inline void activateRowLow(int r) {
  *rowPortOut[r]  &= ~rowBitMask[r];
  *rowPortMode[r] |=  rowBitMask[r];
}

inline void releaseRowHighZ(int r) {
  *rowPortMode[r] &= ~rowBitMask[r];
}
// ---------------------------------------------------

unsigned long lastHitTime = 0;          // Zeitstempel des letzten gültigen Matrix-Treffers
unsigned long lastPiezoBlockTime = 0;   // Zeitstempel für Piezo-Sperre nach Treffer oder Fehlwurf
const int debounceDelay = 250;          // Globale Matrix-Entprellung nach Treffer (ms)
const int piezoDebounceDelay = 500;     // Piezo-Sperrzeit nach Treffer/Fehlwurf (ms)
unsigned long piezoHitTime = 0;
bool piezoTriggered = false;
bool piezoSensorEnabled = true;
int piezoThreshold = 80;                // Dynamisch einstellbar über PIEZO:<Wert> (Standard: 80, Bereich: 10..750, 1.1V-Ref)
const int PIEZO_THRESHOLD_MIN = 10;
const int PIEZO_THRESHOLD_MAX = 750;
int32_t piezoBaselineX64 = 0;           // Langsamer Ruhepegel-Mittelwert (Fixed-Point x64, Alpha = 1/64)
const unsigned long piezoMatrixWaitTime = 150; // Großzügiges Matrix-Vorrang-Fenster auch bei Spinnen-Abprallern (ms)

// --- Software-Hüllkurvendetektor (analog zum Valley-Cougar/Löwen-Prinzip: CR3 + R19||C30 + U21:A) ---
uint32_t piezoEnvX16 = 0;               // Geglättete Hüllkurve (Fixed-Point x16 für sauberen Sub-LSB-Abfall)
bool piezoEnvArmed = true;              // Schmitt-Trigger-Zustand (U21:A): erst nach ruhiger Phase wieder scharf
bool piezoQuietActive = false;          // Merker für laufende Hysterese-Beruhigungszeit
unsigned long piezoQuietSinceMs = 0;    // Startzeitpunkt unterhalb der Hysterese-Schwelle (ms)
uint8_t piezoActiveCount = 0;           // Anzahl aktiver Samples (>= 50 % Schwelle) im aktuellen Burst
uint32_t piezoBurstEnergy = 0;          // Begrenzte Energiesumme im Burst (je Sample max. piezoThreshold)
unsigned long piezoFirstPulseUs = 0;    // Startzeitpunkt des aktuellen Bursts (µs)
unsigned long piezoLastPulseMs = 0;     // Zeitstempel des letzten aktiven Pulses im Burst (ms)
bool piezoSampleValid = false;          // Merker für gültigen Vor-Zeitstempel (überlaufsicher bei micros()==0)
unsigned long lastPiezoSampleUs = 0;    // Zeitstempel der letzten Piezo-Messung für exaktes dt (µs)

const unsigned long piezoEnvDecayTauUs    = 33000UL; // RC-Entladung: ~33 ms (analog R19=330 kOhm || C30=0,1 uF)
const uint8_t       piezoEnvHystPct       = 55;      // Schmitt-Trigger Wiedereinschalt-Schwelle (~55 % von threshold)
const unsigned long piezoHystQuietMs      = 15;      // Mind. 15 ms unter Hysterese-Schwelle vor Re-Arm
const uint8_t       piezoBurstMinPulses   = 3;       // Mind. 3 aktive Samples >= 50 % Schwelle (filtert Kurz-Spikes)
const unsigned long piezoBurstMinSpanUs   = 1200UL;  // Mind. 1,2 ms Impulsdauer (unabhängig vom loop()-Takt)
const unsigned long piezoBurstMaxGapMs    = 8;       // Max. Pause zwischen Pulsen im selben Burst (ms)
const unsigned long piezoBurstMaxWindowMs = 15;      // Max. Gesamtfenster zur Burst-Bestätigung (ms)
const unsigned long piezoMaxDtUs          = 5000UL;  // Begrenzung für dt nach längeren loop()-Pausen (µs)
// ---------------------------------------------------------------------------------------------------

bool piezoDebugEnabled = false;         // Live-Referenzausgabe (PDBG:<baseline>:<env_peak>) nur im Service-Menü
unsigned long lastPiezoDebugMs = 0;
const unsigned long piezoDebugIntervalMs = 200;
int piezoDebugPeakDelta = 0;

const int btnDebounceDelay = 250;     // Tasten-Entprellung
unsigned long lastPressRed = 0, lastPressBlue = 0, lastPressGrey = 0, lastPressStart = 0, lastPressPlayer = 0;
bool stateRed = true, stateBlue = true, stateGrey = true, stateStart = true, statePlayer = true;
bool lastRed = true, lastBlue = true, lastGrey = true, lastStart = true, lastPlayer = true;

bool irSensorEnabled = true;
unsigned long lastIrChangeTime = 0;
const unsigned long irDebounceTime = 300; // Sende-Intervall (300ms), solange IR aktiv ist

unsigned long lastDisplayRefresh = 0;
const unsigned long displayRefreshInterval = 400; // Gestaffelter Register- & Digit-Refresh: 1 Schritt pro 400 ms (13 Schritte = 5,2 s)
unsigned long lastAuxPollMs = 0;
const unsigned long auxPollIntervalMs = 5; // Taster/IR/Combo alle 5 ms abfragen (hält Matrix-Scan-Zyklus maximal kurz)
byte refreshStep = 0;

inline void clockBit(byte b0, byte b1, byte b2, byte b3, byte b4) {
  *clkPortOut &= ~clkBitMask;
  if (b0) *dPortOut[0] |= dBitMask[0]; else *dPortOut[0] &= ~dBitMask[0];
  if (b1) *dPortOut[1] |= dBitMask[1]; else *dPortOut[1] &= ~dBitMask[1];
  if (b2) *dPortOut[2] |= dBitMask[2]; else *dPortOut[2] &= ~dBitMask[2];
  if (b3) *dPortOut[3] |= dBitMask[3]; else *dPortOut[3] &= ~dBitMask[3];
  if (b4) *dPortOut[4] |= dBitMask[4]; else *dPortOut[4] &= ~dBitMask[4];
  delayMicroseconds(4);
  *clkPortOut |= clkBitMask;
  delayMicroseconds(4);
  *clkPortOut &= ~clkBitMask;
  delayMicroseconds(2);
}

void sendCommandToAll(byte addr, byte data) {
  *clkPortOut  &= ~clkBitMask;
  *loadPortOut &= ~loadBitMask;
  delayMicroseconds(5);

  for (int repeat = 0; repeat < 2; repeat++) {
    for (int i = 7; i >= 0; i--) {
      byte b = (addr >> i) & 1;
      clockBit(b, b, b, b, b);
    }
    for (int i = 7; i >= 0; i--) {
      byte b = (data >> i) & 1;
      clockBit(b, b, b, b, b);
    }
  }

  delayMicroseconds(5);
  *loadPortOut |= loadBitMask;
  delayMicroseconds(5);
}

void refreshDisplayRegisters() {
  sendCommandToAll(0x0F, 0x00); // Display-Test Aus
  sendCommandToAll(0x09, 0x00); // Kein BCD-Decode
  sendCommandToAll(0x0B, 0x07); // Scan-Limit: alle 8 Digits
  sendCommandToAll(0x0A, 0x0F); // Maximale Helligkeit
  sendCommandToAll(0x0C, 0x01); // Normalbetrieb (kein Shutdown)
}

void updateDigitForAllStrands(int digitIndex) {
  *clkPortOut  &= ~clkBitMask;
  *loadPortOut &= ~loadBitMask;
  delayMicroseconds(5);

  byte addr = digitIndex + 1;

  for (int i = 7; i >= 0; i--) {
    byte b = (addr >> i) & 1;
    clockBit(b, b, b, b, 0); 
  }
  for (int i = 7; i >= 0; i--) {
    clockBit(
      (displayMem[0][1][digitIndex] >> i) & 1,
      (displayMem[1][1][digitIndex] >> i) & 1,
      (displayMem[2][1][digitIndex] >> i) & 1,
      (displayMem[3][1][digitIndex] >> i) & 1,
      0
    );
  }

  for (int i = 7; i >= 0; i--) {
    byte b = (addr >> i) & 1;
    clockBit(b, b, b, b, b);
  }
  for (int i = 7; i >= 0; i--) {
    clockBit(
      (displayMem[0][0][digitIndex] >> i) & 1,
      (displayMem[1][0][digitIndex] >> i) & 1,
      (displayMem[2][0][digitIndex] >> i) & 1,
      (displayMem[3][0][digitIndex] >> i) & 1,
      (displayMem[4][0][digitIndex] >> i) & 1
    );
  }

  delayMicroseconds(5);
  *loadPortOut |= loadBitMask;
  delayMicroseconds(5);
}

// Flackerfreier Start: Erst im Shutdown komplett leeren, danach erst einschalten
void initDisplaysClean() {
  sendCommandToAll(0x0C, 0x00); // Shutdown AN (alle LEDs dunkel)
  sendCommandToAll(0x0F, 0x00); // Display-Test AUS
  sendCommandToAll(0x09, 0x00); // Kein BCD-Decode
  sendCommandToAll(0x0B, 0x07); // Scan-Limit: alle 8 Digits
  sendCommandToAll(0x0A, 0x0F); // Maximale Helligkeit

  for (int i = 0; i < 8; i++) {
    for (int c = 0; c < 5; c++) {
      displayMem[c][0][i] = 0;
      displayMem[c][1][i] = 0;
    }
    updateDigitForAllStrands(i);
  }

  sendCommandToAll(0x0C, 0x01); // Erst jetzt Normalbetrieb aktivieren
}

void clearAllDisplays() {
  for (int i = 0; i < 8; i++) {
    for (int c = 0; c < 5; c++) {
      displayMem[c][0][i] = 0;
      displayMem[c][1][i] = 0;
    }
    updateDigitForAllStrands(i);
  }
  refreshDisplayRegisters();
}

void fillAllDisplays() {
  refreshDisplayRegisters();
  for (int i = 0; i < 8; i++) {
    for (int c = 0; c < 5; c++) {
      displayMem[c][0][i] = 0xFF;
      displayMem[c][1][i] = 0xFF;
    }
    updateDigitForAllStrands(i);
  }
}

// Prüft, ob noch ein nicht-ignoriertes Segment klemmt, und meldet den aktuellen Status
void reportCurrentStuckState() {
  for (int r = 0; r < 4; r++) {
    for (int c = 0; c < 16; c++) {
      if (segStuck[r][c] && !segIgnored[r][c]) {
        anyStuckActive = true;
        Serial.print("STUCK:");
        Serial.println(dartBoard[r][c]);
        return;
      }
    }
  }
  anyStuckActive = false;
  Serial.println("STUCK:CLEAR");
}

// Initialer Matrix-Scan beim Einschalten (verhindert Geister-HIT bei bereits klemmendem Feld)
void scanInitialMatrixState() {
  unsigned long now = millis();
  for (int r = 0; r < 4; r++) {
    activateRowLow(r);
    delayMicroseconds(matrixSettleUs);
    for (int c = 0; c < 16; c++) {
      if (segValid[r][c] && ((*colPortIn[c] & colBitMask[c]) == 0)) {
        segPressed[r][c] = true;
        segPressStart[r][c] = now;
      }
    }
    releaseRowHighZ(r);
  }
}

// --- 5V Versorgungsspannungs-Überwachung (interne 1,1V-Bandgap-Referenz, ohne Zusatzbeschaltung) ---
uint16_t currentVccMv = 0;
uint16_t minVccMv = 0;
unsigned long lastVccStartMs = 0;
unsigned long lastVccReportMs = 0;
unsigned long vccMuxSetMicros = 0;
unsigned long vccSettleStartMs = 0;
byte vccMeasurePhase = 0; // 0 = Piezo aktiv (1,1V-Ref), 1 = VCC-Messung (AVCC), 2 = AREF-Rückschwingen auf 1,1V (180 ms)
const unsigned long vccLockoutCooldownMs = 1000;   // Max. 1 Messung pro Sekunde im Sperrzeit-Fenster
const unsigned long vccLockoutWindowStartMs = 20;  // 20 ms nach Wurf starten (erfasst Display-/Lampenlast)
const unsigned long vccLockoutWindowEndMs = 200;   // Spätestens bei 200 ms starten (200 + 183 ms < 500 ms Sperrzeit)
const unsigned long vccIdleIntervalMs = 30000;     // Fallback-Messung im Menü/Leerlauf (alle 30 s, nur bei modeLampStart != 0)
const unsigned long vccReportIntervalMs = 3000;
const unsigned long arefSettleMs = 180;            // Großzügige Einschwingzeit für AREF (auch bei 470 nF .. 1 uF sicher)
bool vccLoadTestPending = false;                   // Merker für Vollast-Messung bei FILL / TEST:ON
unsigned long vccLoadTestTriggerMs = 0;
const unsigned long vccLoadTestDelayMs = 35;       // 35 ms nach Einschalten aller LEDs messen (Vollast-Peak)

// Stellt ADC sauber auf interne 1,1V-Referenz + A0 zurück und entlädt Sample&Hold über internen GND-Kanal
void selectPiezoAdcMode() {
#if defined(__AVR_ATmega2560__)
  ADCSRB &= ~_BV(MUX5);
  // Kurz internen GND-Kanal (0x1F) mit 1,1V-Referenz (REFS1=1, REFS0=0) wählen -> entlädt S&H-Kondensator
  ADMUX = _BV(REFS1) | _BV(MUX4) | _BV(MUX3) | _BV(MUX2) | _BV(MUX1) | _BV(MUX0);
  ADCSRA |= _BV(ADSC);
  while (bit_is_set(ADCSRA, ADSC));
  // Auf A0 (MUX=0) mit 1,1V-Referenz umschalten + Dummy-Read
  ADMUX = _BV(REFS1);
  ADCSRA |= _BV(ADSC);
  while (bit_is_set(ADCSRA, ADSC));
#else
  analogReference(INTERNAL);
  analogRead(piezoPin);
#endif
}

void resetPiezoEnvelope(bool disarm) {
  piezoEnvX16 = 0;
  piezoActiveCount = 0;
  piezoBurstEnergy = 0;
  piezoFirstPulseUs = 0;
  piezoLastPulseMs = 0;
  piezoSampleValid = false;
  lastPiezoSampleUs = 0;
  piezoQuietActive = false;
  piezoQuietSinceMs = 0;
  if (disarm) {
    piezoEnvArmed = false;
  }
}

void initPiezoBaseline() {
  long sum = 0;
  for (int i = 0; i < 16; i++) {
    sum += analogRead(piezoPin);
    delayMicroseconds(200);
  }
  // 16 Messwerte -> (sum / 16) * 64 = sum * 4 (ohne Rundungsverlust)
  piezoBaselineX64 = (int32_t)(sum << 2);
}

uint16_t readVccMillivoltsBlocking() {
#if defined(__AVR_ATmega2560__)
  ADCSRB &= ~_BV(MUX5);
  ADMUX = _BV(REFS0) | _BV(MUX4) | _BV(MUX3) | _BV(MUX2) | _BV(MUX1);
  delayMicroseconds(2500);
  ADCSRA |= _BV(ADSC);
  while (bit_is_set(ADCSRA, ADSC));
  uint16_t adc = ADC;
  // Zurück auf 1,1V-Referenz + GND-Entladung, dann auf AREF-Kondensator warten (arefSettleMs)
  ADMUX = _BV(REFS1) | _BV(MUX4) | _BV(MUX3) | _BV(MUX2) | _BV(MUX1) | _BV(MUX0);
  delay(arefSettleMs);
  selectPiezoAdcMode();
  if (adc == 0) return 0;
  return (uint16_t)(1126400UL / (uint32_t)adc);
#else
  return 5000;
#endif
}

void sendVccReport() {
  Serial.print("VCC:");
  Serial.print(currentVccMv);
  Serial.print(":");
  Serial.println(minVccMv);
}
// ------------------------------------------------------------------------------------------------

void processSerialCommand(String command) {
  command.trim();
  if (command.length() == 0) return;

  if (command == "LIGHT:ON") {
    digitalWrite(lightRelayPin, HIGH);
  }
  else if (command == "LIGHT:OFF") {
    digitalWrite(lightRelayPin, LOW);
  }
  else if (command.startsWith("LAMP:START:")) {
    modeLampStart = command.substring(11).toInt();
  }
  else if (command.startsWith("LAMP:PLAYER:")) {
    modeLampPlayer = command.substring(12).toInt();
  }
  else if (command == "CLEAR") {
    vccLoadTestPending = false;
    clearAllDisplays();
  }
  else if (command == "FILL" || command == "TEST:ON") {
    fillAllDisplays();
    vccLoadTestPending = true;
    vccLoadTestTriggerMs = millis();
  }
  else if (command == "TEST:OFF") {
    vccLoadTestPending = false;
    clearAllDisplays();
  }
  else if (command == "STUCK:IGNORE") {
    // Not-Bypass: aktuell klemmende Segmente für diese Sitzung ignorieren
    for (int r = 0; r < 4; r++) {
      for (int c = 0; c < 16; c++) {
        if (segStuck[r][c]) {
          segIgnored[r][c] = true;
          segStuck[r][c] = false;
        }
      }
    }
    anyStuckActive = false;
    Serial.println("STUCK:CLEAR");
  }
  else if (command == "STUCK:CHECK") {
    reportCurrentStuckState();
  }
  else if (command == "IR:OFF") {
    irSensorEnabled = false;
  }
  else if (command == "IR:ON") {
    irSensorEnabled = true;
  }
  else if (command == "PIEZO:OFF") {
    piezoSensorEnabled = false;
    piezoTriggered = false;
    piezoHitTime = 0;
    resetPiezoEnvelope(true);
    lastVccStartMs = millis();
  }
  else if (command == "PIEZO:ON") {
    piezoSensorEnabled = true;
    piezoTriggered = false;
    piezoHitTime = 0;
    resetPiezoEnvelope(true);
    lastVccStartMs = millis();
  }
  else if (command == "PDBG:ON") {
    piezoDebugEnabled = true;
    piezoDebugPeakDelta = 0;
    lastPiezoDebugMs = millis();
  }
  else if (command == "PDBG:OFF") {
    piezoDebugEnabled = false;
    piezoDebugPeakDelta = 0;
  }
  else if (command == "PIEZO?") {
    lastVccStartMs = millis();
    Serial.print("PIEZO:");
    Serial.println(piezoThreshold);
  }
  else if (command.startsWith("PIEZO:")) {
    int val = command.substring(6).toInt();
    if (val >= PIEZO_THRESHOLD_MIN && val <= PIEZO_THRESHOLD_MAX) {
      piezoThreshold = val;
    } else if (val > 0) {
      piezoThreshold = constrain(val, PIEZO_THRESHOLD_MIN, PIEZO_THRESHOLD_MAX);
    }
    piezoTriggered = false;
    piezoHitTime = 0;
    resetPiezoEnvelope(true);
    lastVccStartMs = millis();
    Serial.print("PIEZO:");
    Serial.println(piezoThreshold);
  }
  else if (command == "VER?") {
    Serial.print("VER:");
    Serial.println(FIRMWARE_VERSION);
  }
  else if (command == "VCC?") {
    if (currentVccMv == 0) {
      currentVccMv = readVccMillivoltsBlocking();
      if (currentVccMv > 0 && (minVccMv == 0 || currentVccMv < minVccMv)) {
        minVccMv = currentVccMv;
      }
    }
    sendVccReport();
  }
  else if (command == "VCC:RESET") {
    uint16_t freshMv = readVccMillivoltsBlocking();
    if (freshMv > 0) {
      currentVccMv = freshMv;
      minVccMv = freshMv;
    } else {
      minVccMv = currentVccMv;
    }
    lastVccStartMs = millis();
    lastVccReportMs = lastVccStartMs;
    sendVccReport();
  }
  else if (command.startsWith("RAW:")) {
    int firstColon = command.indexOf(':');
    int secondColon = command.indexOf(':', firstColon + 1);
    int thirdColon = command.indexOf(':', secondColon + 1);
    
    if (secondColon > 0 && thirdColon > 0) {
      int chip  = command.substring(firstColon + 1, secondColon).toInt();
      int digit = command.substring(secondColon + 1, thirdColon).toInt();
      int value = command.substring(thirdColon + 1).toInt();
      
      if (chip >= 0 && chip < 10 && digit >= 0 && digit < 8) {
        int chain = chip / 2;      
        int chipIdx = chip % 2;   
        
        if (chain == 4) {
          displayMem[4][0][digit] = (byte)value; 
        } else {
          displayMem[chain][chipIdx][digit] = (byte)value; 
        }
        
        updateDigitForAllStrands(digit);
      }
    }
  }
}

void setup() {
  // 1. Display-Leitungen & direkte Port-Register sofort stabilisieren und alle MAX7219 dunkel schalten
  loadPortOut = portOutputRegister(digitalPinToPort(loadPin));
  loadBitMask = digitalPinToBitMask(loadPin);
  clkPortOut  = portOutputRegister(digitalPinToPort(clkPin));
  clkBitMask  = digitalPinToBitMask(clkPin);
  digitalWrite(loadPin, HIGH);
  pinMode(loadPin, OUTPUT);
  digitalWrite(clkPin, LOW);
  pinMode(clkPin, OUTPUT);
  for (int i = 0; i < 5; i++) {
    dPortOut[i] = portOutputRegister(digitalPinToPort(dPins[i]));
    dBitMask[i] = digitalPinToBitMask(dPins[i]);
    digitalWrite(dPins[i], LOW);
    pinMode(dPins[i], OUTPUT);
  }
  sendCommandToAll(0x0C, 0x00); // Sofort Shutdown AN
  sendCommandToAll(0x0F, 0x00); // Display-Test AUS

  Serial.begin(115200); 
  for (int r = 0; r < 4; r++) {
    rowPortMode[r] = portModeRegister(digitalPinToPort(rowPins[r]));
    rowPortOut[r]  = portOutputRegister(digitalPinToPort(rowPins[r]));
    rowBitMask[r]  = digitalPinToBitMask(rowPins[r]);
    // Open-Drain Ruhezustand: INPUT ohne Pull-up (High-Z)
    *rowPortMode[r] &= ~rowBitMask[r];
    *rowPortOut[r]  &= ~rowBitMask[r];
    for (int c = 0; c < 16; c++) {
      segValid[r][c] = (dartBoard[r][c] != "-");
    }
  }
  for (int c = 0; c < 16; c++) {
    pinMode(colPins[c], INPUT_PULLUP);
    colPortIn[c]  = portInputRegister(digitalPinToPort(colPins[c]));
    colBitMask[c] = digitalPinToBitMask(colPins[c]);
  }
  
  pinMode(btnRed, INPUT_PULLUP); pinMode(btnBlue, INPUT_PULLUP);
  pinMode(btnGrey, INPUT_PULLUP); pinMode(btnStart, INPUT_PULLUP);
  pinMode(btnPlayer, INPUT_PULLUP); pinMode(irSensorPin, INPUT_PULLUP);
  
  pinMode(lightRelayPin, OUTPUT); 
  digitalWrite(lightRelayPin, LOW); 

  pinMode(lampStartPin, OUTPUT);
  pinMode(lampPlayerPin, OUTPUT);
  digitalWrite(lampStartPin, LOW);
  digitalWrite(lampPlayerPin, LOW);

  // Kurz warten, bis Display-Spannungsversorgung beim Kaltstart stabil ist,
  // dann im Shutdown komplett leeren und erst danach aktivieren
  delay(300);
  initDisplaysClean();

  scanInitialMatrixState();
#if defined(__AVR_ATmega2560__)
  analogReference(INTERNAL1V1);
#endif
  currentVccMv = readVccMillivoltsBlocking();
  minVccMv = currentVccMv;
  initPiezoBaseline();
  lastVccStartMs = millis();
  lastVccReportMs = lastVccStartMs;
  Serial.print("VER:");
  Serial.println(FIRMWARE_VERSION);
  if (currentVccMv > 0) {
    sendVccReport();
  }
  Serial.println("SYSTEM:READY"); 
}

void loop() {
  unsigned long currentMillis = millis();

  // Gestaffeltes Auffrischen der MAX7219-Steuerregister (0..4) & Digit-Daten (5..12) alle 400 ms (13 Schritte = 5,2 s)
  // Pausiert im 150-ms-Piezo-Vorrangfenster sowie bei aktiver Piezo-Schwingung, damit kurze Randkontakte nicht verloren gehen.
  int refreshQuietLimit = piezoThreshold >> 2;
  if (refreshQuietLimit < 6) refreshQuietLimit = 6;
  if (!piezoTriggered && (piezoActiveCount == 0) && ((int)(piezoEnvX16 >> 4) < refreshQuietLimit) && (currentMillis - lastDisplayRefresh >= displayRefreshInterval)) {
    if (refreshStep < 5) {
      switch (refreshStep) {
        case 0: sendCommandToAll(0x0F, 0x00); break; // Display-Test Aus
        case 1: sendCommandToAll(0x09, 0x00); break; // Kein BCD-Decode
        case 2: sendCommandToAll(0x0B, 0x07); break; // Scan-Limit: alle 8 Digits
        case 3: sendCommandToAll(0x0A, 0x0F); break; // Maximale Helligkeit
        case 4: sendCommandToAll(0x0C, 0x01); break; // Normalbetrieb (kein Shutdown)
      }
    } else {
      updateDigitForAllStrands(refreshStep - 5);     // Digit 0..7 aus displayMem zyklisch auffrischen
    }
    refreshStep = (refreshStep + 1) % 13;
    lastDisplayRefresh = currentMillis;
  }

  // Bitmaske statt 32-Bit-Division (~40 µs -> 0,1 µs); digitalWrite nur bei echter Zustandsänderung
  bool blinkState2Hz = ((currentMillis & 256UL) != 0);
  int8_t nextLampStart  = (modeLampStart == 1)  ? HIGH : ((modeLampStart == 2)  ? (blinkState2Hz ? HIGH : LOW) : LOW);
  int8_t nextLampPlayer = (modeLampPlayer == 1) ? HIGH : ((modeLampPlayer == 2) ? (blinkState2Hz ? HIGH : LOW) : LOW);
  if (nextLampStart != lastLampStartOut) {
    digitalWrite(lampStartPin, nextLampStart);
    lastLampStartOut = nextLampStart;
  }
  if (nextLampPlayer != lastLampPlayerOut) {
    digitalWrite(lampPlayerPin, nextLampPlayer);
    lastLampPlayerOut = nextLampPlayer;
  }

  // Max. 1 seriellen Befehl pro loop() abarbeiten (pausiert im 150-ms-Piezo-Fenster für High-Speed-Matrix-Scan)
  if (!piezoTriggered) {
    while (Serial.available() > 0) {
      char c = Serial.read();
      if (c == '\n' || c == '\r') {
        if (cmdIndex > 0) {
          cmdBuffer[cmdIndex] = '\0';
          processSerialCommand(String(cmdBuffer));
          cmdIndex = 0;
          break;
        }
      } else if (cmdIndex < 62) {
        cmdBuffer[cmdIndex++] = c;
      }
    }
  }

  // 1. Matrix-Scan mit Flankenerkennung & 1000-ms-Stuck-Überwachung (direkte Port-Register, 75 µs Einschwingzeit)
  bool stuckStateChanged = false;
  for (int r = 0; r < 4; r++) {
    activateRowLow(r);
    delayMicroseconds(matrixSettleUs);
    for (int c = 0; c < 16; c++) {
      if (!segValid[r][c]) continue;

      bool isClosed = ((*colPortIn[c] & colBitMask[c]) == 0);

      if (isClosed) {
        segReleaseStart[r][c] = 0;

        if (!segPressed[r][c]) {
          // Steigende Flanke: Segment wurde gerade neu gedrückt
          segPressed[r][c] = true;
          segPressStart[r][c] = currentMillis;

          // Treffer nur melden, wenn kein Stuck aktiv, Feld nicht ignoriert & Entprellzeit abgelaufen
          if (!anyStuckActive && !segIgnored[r][c] && (currentMillis - lastHitTime > debounceDelay)) {
            Serial.print("HIT:");
            Serial.println(dartBoard[r][c]);
            lastHitTime = currentMillis;
            lastPiezoBlockTime = currentMillis;
            piezoTriggered = false;
            piezoHitTime = 0;
            resetPiezoEnvelope(true);
          }
        } else {
          // Kontakt wird gehalten -> Stuck-Prüfung (1000 ms)
          if (!segStuck[r][c] && !segIgnored[r][c] && (currentMillis - segPressStart[r][c] >= stuckThresholdMs)) {
            segStuck[r][c] = true;
            anyStuckActive = true;
            piezoTriggered = false;
            piezoHitTime = 0;
            resetPiezoEnvelope(true);
            lastPiezoBlockTime = currentMillis;
            Serial.print("STUCK:");
            Serial.println(dartBoard[r][c]);
          }
        }
      } else if (segPressed[r][c]) {
        // Kontakt ist wieder offen -> Release-Entprellung abwarten
        if (segReleaseStart[r][c] == 0) {
          segReleaseStart[r][c] = currentMillis;
        }
        unsigned long reqRelease = (segStuck[r][c] || segIgnored[r][c]) ? stuckClearDelay : normalReleaseDelay;
        if (currentMillis - segReleaseStart[r][c] >= reqRelease) {
          bool wasStuck = segStuck[r][c];
          segPressed[r][c] = false;
          segStuck[r][c] = false;
          segIgnored[r][c] = false; // Falls sich ein ignoriertes Feld selbst befreit, wieder aktivieren
          segReleaseStart[r][c] = 0;
          if (wasStuck) {
            stuckStateChanged = true;
            lastHitTime = currentMillis;
            lastPiezoBlockTime = currentMillis;
          }
        }
      }
    }
    releaseRowHighZ(r);
  }

  if (stuckStateChanged) {
    reportCurrentStuckState();
  }

  // Exklusiver High-Speed-Matrix-Scan während des 150-ms-Piezo-Vorrangfensters:
  // Alle Nebenaufgaben (Piezo-ADC, PDBG, Taster, IR, VCC) pausieren, damit auch kürzeste Randkontakte erfasst werden.
  if (piezoTriggered) {
    if (!piezoSensorEnabled || anyStuckActive) {
      piezoTriggered = false;
      piezoHitTime = 0;
      resetPiezoEnvelope(true);
    } else if (currentMillis - piezoHitTime >= piezoMatrixWaitTime) {
      Serial.println("MISS:1");
      piezoTriggered = false;
      piezoHitTime = 0;
      resetPiezoEnvelope(true);
      lastPiezoBlockTime = currentMillis;
    }
    return;
  }

  // 2. Piezo-Auswertung: Software-Hüllkurve (CR3 + R19||C30) + Dauer-/Energie-Gate + Schmitt-Trigger (U21:A)
  bool hitLockoutActive = (lastHitTime > 0) && ((currentMillis - lastHitTime) <= (unsigned long)debounceDelay);
  if (piezoSensorEnabled && !anyStuckActive && !hitLockoutActive && (vccMeasurePhase == 0) && (currentMillis - lastPiezoBlockTime > (unsigned long)piezoDebounceDelay)) {
    unsigned long currentMicros = micros();
    unsigned long dtUs = 0;
    if (piezoSampleValid) {
      dtUs = currentMicros - lastPiezoSampleUs;
      if (dtUs > piezoMaxDtUs) {
        dtUs = piezoMaxDtUs;
      }
    }
    piezoSampleValid = true;
    lastPiezoSampleUs = currentMicros;

    int piezoValue = analogRead(piezoPin);
    int baseline = (int)(piezoBaselineX64 >> 6);
    int delta = piezoValue - baseline;
    int rectDelta = (delta > 0) ? delta : 0;

    // 2a. Einweggleichrichtung + RC-Hüllkurve (sofortige Ladung, exponentielle Entladung tau = 33 ms)
    uint32_t valX16 = (uint32_t)rectDelta << 4;
    if (valX16 > piezoEnvX16) {
      piezoEnvX16 = valX16;
    } else if (piezoEnvX16 > 0 && dtUs > 0) {
      uint32_t dec = (piezoEnvX16 * dtUs) / piezoEnvDecayTauUs;
      if (dec == 0) {
        dec = 1;
      }
      piezoEnvX16 = (dec >= piezoEnvX16) ? 0UL : (piezoEnvX16 - dec);
    }

    int envVal = (int)(piezoEnvX16 >> 4);
    int envLow = (int)(((uint32_t)piezoThreshold * (uint32_t)piezoEnvHystPct) / 100UL);
    if (envLow < 4) envLow = 4;
    int pulseThr = piezoThreshold >> 1;
    if (pulseThr < 4) pulseThr = 4;

    // 2b. Unbestätigten Burst bei zu langer Pause oder Fensterablauf sauber zurücksetzen
    if (piezoActiveCount > 0) {
      if ((currentMillis - piezoLastPulseMs > piezoBurstMaxGapMs) ||
          ((currentMicros - piezoFirstPulseUs) > (piezoBurstMaxWindowMs * 1000UL))) {
        piezoActiveCount = 0;
        piezoBurstEnergy = 0;
        if (!piezoTriggered) {
          piezoEnvX16 = 0;
          envVal = 0;
        }
      }
    }

    // 2c. Dauer- & Energie-Gate (Energie pro Sample auf piezoThreshold gedeckelt gegen Einzel-Spikes)
    if (rectDelta >= pulseThr) {
      if (piezoActiveCount == 0) {
        piezoFirstPulseUs = currentMicros;
        piezoBurstEnergy = 0;
      }
      if (piezoActiveCount < 255) {
        piezoActiveCount++;
      }
      uint32_t contrib = (rectDelta > piezoThreshold) ? (uint32_t)piezoThreshold : (uint32_t)rectDelta;
      if (piezoBurstEnergy < 60000UL) {
        piezoBurstEnergy += contrib;
      }
      piezoLastPulseMs = currentMillis;
    } else if (envVal < envLow) {
      piezoActiveCount = 0;
      piezoBurstEnergy = 0;
    }

    // 2d. PDBG zeigt Rauschen/leichte Taps (< threshold) sowie bestätigte Bursts (>= 2 Pulse),
    //     blendet aber isolierte 1-Sample-Störspitzen aus
    if (piezoDebugEnabled && ((envVal < piezoThreshold) || (piezoActiveCount >= 2))) {
      if (envVal > piezoDebugPeakDelta) {
        piezoDebugPeakDelta = envVal;
      }
    }

    // 2e. Schmitt-Trigger-Hysterese: nach Sperrzeit/Trigger erst nach ruhiger Phase unter ~55 % neu scharfschalten
    if (!piezoEnvArmed) {
      if (envVal < envLow) {
        if (!piezoQuietActive) {
          piezoQuietActive = true;
          piezoQuietSinceMs = currentMillis;
        } else if (currentMillis - piezoQuietSinceMs >= piezoHystQuietMs) {
          piezoEnvArmed = true;
          piezoQuietActive = false;
        }
      } else {
        piezoQuietActive = false;
      }
    }

    // 2f. Trigger-Bedingung: scharf + Hüllkurve >= Schwelle + >= 3 Pulse + >= 1,2 ms Dauer + Energie >= 2,5 * Schwelle
    uint32_t reqEnergy = ((uint32_t)piezoThreshold * 5UL) >> 1;
    if (piezoEnvArmed &&
        (envVal >= piezoThreshold) &&
        (piezoActiveCount >= piezoBurstMinPulses) &&
        (piezoBurstEnergy >= reqEnergy) &&
        ((currentMicros - piezoFirstPulseUs) >= piezoBurstMinSpanUs)) {
      piezoTriggered = true;
      piezoHitTime = currentMillis;
      resetPiezoEnvelope(true);
    }

    // 2g. Ruhepegel langsam nachführen (Alpha = 1/64 -> tau ca. 38 ms; blockiert nicht bei dauerhaftem Sub-Threshold-DC-Drift)
    if (!piezoTriggered && (envVal < piezoThreshold) && (rectDelta < piezoThreshold)) {
      piezoBaselineX64 = piezoBaselineX64 - (piezoBaselineX64 >> 6) + piezoValue;
    }
  } else {
    piezoTriggered = false;
    piezoHitTime = 0;
    resetPiezoEnvelope(true);
  }

  // Live-Piezo-Telemetrie für Service-Menü "Sensoren" (nur aktiv nach PDBG:ON)
  if (piezoDebugEnabled && (vccMeasurePhase == 0) && (currentMillis - lastPiezoDebugMs >= piezoDebugIntervalMs)) {
    int curBaseline = (int)(piezoBaselineX64 >> 6);
    Serial.print("PDBG:");
    Serial.print(curBaseline);
    Serial.print(":");
    Serial.println(piezoDebugPeakDelta);
    piezoDebugPeakDelta = 0;
    lastPiezoDebugMs = currentMillis;
  }

  // 3. Taster, IR & Service-Kombo alle 5 ms pollen (entlastet Matrix-/Piezo-Schleife)
  if (currentMillis - lastAuxPollMs >= auxPollIntervalMs) {
    lastAuxPollMs = currentMillis;

    stateRed = digitalRead(btnRed);
    if (stateRed == LOW && lastRed == HIGH) {
      if (currentMillis - lastPressRed > btnDebounceDelay) { Serial.println("BTN:RED"); lastPressRed = currentMillis; }
    }
    lastRed = stateRed;

    stateBlue = digitalRead(btnBlue);
    if (stateBlue == LOW && lastBlue == HIGH) {
      if (currentMillis - lastPressBlue > btnDebounceDelay) { Serial.println("BTN:BLUE"); lastPressBlue = currentMillis; }
    }
    lastBlue = stateBlue;

    stateGrey = digitalRead(btnGrey);
    if (stateGrey == LOW && lastGrey == HIGH) {
      if (currentMillis - lastPressGrey > btnDebounceDelay) { Serial.println("BTN:GREY"); lastPressGrey = currentMillis; }
    }
    lastGrey = stateGrey;

    stateStart = digitalRead(btnStart);
    if (stateStart == LOW && lastStart == HIGH) {
      if (currentMillis - lastPressStart > btnDebounceDelay) { Serial.println("BTN:START"); lastPressStart = currentMillis; }
    }
    lastStart = stateStart;

    statePlayer = digitalRead(btnPlayer);
    if (statePlayer == LOW && lastPlayer == HIGH) {
      if (currentMillis - lastPressPlayer > btnDebounceDelay) { Serial.println("BTN:PLAYER"); lastPressPlayer = currentMillis; }
    }
    lastPlayer = statePlayer;

    bool currentIrState = digitalRead(irSensorPin);
    if (irSensorEnabled && currentIrState == LOW) {
      if (currentMillis - lastIrChangeTime >= irDebounceTime) {
        Serial.println("IR:DETECT");
        lastIrChangeTime = currentMillis;
      }
    }

    static unsigned long comboTimer = 0;
    static bool comboTriggered = false;
    if ((stateRed == LOW) && (stateBlue == LOW) && (stateGrey == LOW)) {
      if (comboTimer == 0) { comboTimer = currentMillis; }
      else if (currentMillis - comboTimer >= 2000 && !comboTriggered) {
        Serial.println("BTN:COMBO");
        comboTriggered = true;
      }
    } else {
      comboTimer = 0;
      comboTriggered = false;
    }
  }

  // 4. Nicht-blockierende 5V-Spannungsmessung (Piezo-Sperrzeit + 30-s-Menü-Fallback + FILL/TEST:ON-Vollasttrigger)
#if defined(__AVR_ATmega2560__)
  if (vccMeasurePhase == 0) {
    unsigned long sinceBlock = currentMillis - lastPiezoBlockTime;
    bool inPiezoLockoutWindow = (lastPiezoBlockTime > 0) &&
                                (sinceBlock >= vccLockoutWindowStartMs) &&
                                (sinceBlock < vccLockoutWindowEndMs);
    bool dueInLockout  = inPiezoLockoutWindow && (currentMillis - lastVccStartMs >= vccLockoutCooldownMs);
    bool dueInIdle     = (modeLampStart != 0) && (currentMillis - lastVccStartMs >= vccIdleIntervalMs);
    bool dueInLoadTest = vccLoadTestPending &&
                         (currentMillis - vccLoadTestTriggerMs >= vccLoadTestDelayMs) &&
                         (currentMillis - lastVccStartMs >= vccLockoutCooldownMs);

    if (!piezoTriggered && (dueInLockout || dueInIdle || dueInLoadTest)) {
      if (dueInLoadTest) {
        vccLoadTestPending = false;
      }
      ADCSRB &= ~_BV(MUX5);
      ADMUX = _BV(REFS0) | _BV(MUX4) | _BV(MUX3) | _BV(MUX2) | _BV(MUX1);
      vccMuxSetMicros = micros();
      vccMeasurePhase = 1;
    }
  } else if (vccMeasurePhase == 1) {
    if (micros() - vccMuxSetMicros >= 2500UL) {
      ADCSRA |= _BV(ADSC);
      while (bit_is_set(ADCSRA, ADSC));
      uint16_t adc = ADC;

      // Zurück auf interne 1,1V-Referenz + internen GND-Kanal schalten, AREF-Kondensator einschwingen lassen (arefSettleMs)
      ADMUX = _BV(REFS1) | _BV(MUX4) | _BV(MUX3) | _BV(MUX2) | _BV(MUX1) | _BV(MUX0);
      vccSettleStartMs = currentMillis;
      vccMeasurePhase = 2;

      if (adc > 0) {
        uint16_t mv = (uint16_t)(1126400UL / (uint32_t)adc);
        if (mv >= 3000 && mv <= 6000) {
          currentVccMv = mv;
          bool isNewMin = (minVccMv == 0 || mv < minVccMv);
          if (isNewMin) {
            minVccMv = mv;
          }
          if (isNewMin || (currentMillis - lastVccReportMs >= vccReportIntervalMs)) {
            lastVccReportMs = currentMillis;
            sendVccReport();
          }
        }
      }
    }
  } else if (vccMeasurePhase == 2) {
    if (currentMillis - vccSettleStartMs >= arefSettleMs) {
      selectPiezoAdcMode();
      vccMeasurePhase = 0;
      lastVccStartMs = currentMillis;
    }
  }
#endif
}
