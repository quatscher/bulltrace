// BullTrace Lite – Firmware, erste Fassung. Seit 27.11.2026 auf der Platine r2 in Betrieb (siehe lite/README.md,
// "Erste Inbetriebnahme"): 15,6, 31,25 und 62,5 kSPS laufen ohne verspaetete oder fehlerhafte Rahmen.
//
// Aufgabe: ADS131M04 dauernd auslesen (Ringpuffer), bei einem Dehnungsimpuls auf Kanal 0 ausloesen (nur in Richtung
// Dehnung, Schwelle 0,3 ms lang in Folge ueberschritten; t = 0 ist die erste Abtastung ueber der Schwelle),
// Vor- und Nachlauf sichern und als Text ueber USB ausgeben. Dazu Selbsttest und Kalibriersprung.
// Wandlerkanaele: 0/1 = Messstreifen 1/2, 2 = Brueckenspeisung 1, 3 = Piezofolie (Ladungsverstaerker, 100 nF).
// Abgeholt wird mit 11,43 MHz; bei 62,5 kSPS sendet der Wandler dazu 16-Bit-Worte (siehe SPI_DIVIDER, wordBytes).
//
// Befehle ueber die serielle USB-Schnittstelle (eine Zeile, Enter):
//   status            Zustand, Abtastrate, Akku
//   selftest          Rauschen, Ruhepegel, Brueckenspannung, Taktung, Uebertragungsfehler
//   cal 1 | cal 2     Kalibriersprung auf Kanal 1 / 2 messen
//   rate 15|31|62     Abtastrate in kSPS (15,6 / 31,25 / 62,5)
//   thr <uV>          Ausloeseschwelle in Mikrovolt an der Bruecke (Standard 100)
//   versatz 1|2       1 = alle Kanaele tasten gleichzeitig ab (Standard); 2 = Kanal 2 eine halbe Abtastperiode vor
//                     Kanal 1. Haengen beide am selben Messstreifen (Umbau: lite/VERSETZTE-KANAELE.md),
//                     ergeben sie zusammen die doppelte Abtastrate.
//   versatztest       misst den Versatz zwischen den Kanaelen im Wandler mit dessen internem Pruefsignal
//                     (geht ohne Messstreifen; auch fuer vier versetzte Kanaele)
//   versatztest cal   dasselbe ueber die ganze Messkette mit dem Kalibriersprung auf Kanal 1 und 2
//   pzgain <n>        Verstaerkung des Piezokanals: 1, 2, 4, 8, 16, 32, 64 oder 128 (Standard 1: ca. -0,94 ... +1,2 V)
//   pzthr <mV>        zusaetzlich auf den Piezokanal ausloesen, Schwelle in Millivolt (0 = aus, Standard)
//   arm               scharf schalten; nach dem Schuss wird die Aufnahme ausgegeben
//   disarm            wieder entschaerfen
//   dump              letzte Aufnahme noch einmal ausgeben
//   raw               Fehlersuche: 8 Rahmen des Wandlers als Hex-Bytes (Status, 4 Kanaele, Pruefsumme)
//   reg               Fehlersuche: Register ID, STATUS, MODE, CLOCK, GAIN, CH1_CFG lesen
//   init              Fehlersuche: Wandler zuruecksetzen und neu einstellen
//   perf              Fehlersuche: Zeitbedarf je Abtastung (Rahmen abholen, auswerten) und Verteilung der Abstaende
//
// Zwei Bauarten (platformio.ini):
//   lite      normale Firmware fuer die Testplatine
//   zeittest  (-DDRDY_EMULATION) fuer ein nacktes ESP32-S3-DevKitC-1 ohne Wandler: GPIO17 erzeugt die
//             "Daten bereit"-Impulse, per Drahtbruecke an GPIO14. Der Selbsttest zeigt dann, ob der ESP32
//             jede Abtastung rechtzeitig abholt. Der Wandler wird in dieser Bauart nicht angesprochen.
//
// rate, versatz, versatztest, cal, pzgain, dump, raw, reg und init sind gesperrt, solange das Geraet scharf ist (sie wuerden die
// Aufnahme stoeren).
//
// Registerwerte und Befehlscodes: Datenblatt ADS131M04 (TI SBAS890D), Tabellen 8-11, 8-15 bis 8-18; CRC: 8.3.12.

#include <Arduino.h>
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_cpu.h"
#include "soc/gpio_struct.h"
#include "soc/spi_struct.h"
// frameFast() greift direkt auf die SPI-Register zu und verlaesst sich darauf, was der Treiber eingestellt hat.
// Geprueft mit Arduino-ESP32 3.3 (ESP-IDF 5.5); platformio.ini legt die Plattform deshalb fest.
#if ESP_ARDUINO_VERSION_MAJOR < 3
#error "Diese Firmware braucht Arduino-ESP32 ab Version 3."
#endif
#ifdef DRDY_EMULATION
#include "driver/pulse_cnt.h"
#endif

// ---- Anschluesse der Testplatine (siehe gen/design_lite.py) ----
static const int PIN_CS = 10, PIN_MOSI = 11, PIN_SCK = 12, PIN_MISO = 13, PIN_DRDY = 14;
static const int PIN_CLK = 9, PIN_RST = 8, PIN_CAL1 = 4, PIN_CAL2 = 5;
static const int PIN_LED_A = 6, PIN_LED_B = 7, PIN_BUTTON = 15, PIN_VBAT = 1;
static const int PIN_ANA_EN = 16;                 // schaltet den 3,0-V-Analogregler (Bruecken + Wandler) ein
#ifdef DRDY_EMULATION
static const int PIN_EMU = 17;                    // nur Zeittest; auf der Testplatine ist IO17 unbeschaltet
#endif

// PWM-Kanaele: 0 und 2 haengen an verschiedenen Zeitgebern (Kanal 0/1 teilen sich einen)
static const int PWM_CH_CLK = 0, PWM_CH_EMU = 2;

// ---- Wandler ----
static const uint32_t ADC_CLK_HZ = 8000000;       // vom ESP32 erzeugt (Nennwert des Chips: 8,192 MHz)
static const uint32_t APB_HZ = 80000000;          // daraus teilt der ESP32 den Takt des Wandlers und den SPI-Takt
static const int GAIN_BRIDGE = 32;                // Kanal 0/1
static const double VREF = 1.2;                   // interne Referenz
static const double PIEZO_CF_NF = 100.0;          // C80; Ladung in pC = -Spannung in mV x 100
// 3k0 / 1k0 vor Kanal 2; der Wandlereingang (ca. 338 kOhm bei 8 MHz, Datenblatt 6.5) belastet den Teiler (750 Ohm) um 0,22 %
static const double EXC_DIVIDER = 4.0 * (1.0 + 750.0 / 338000.0);
static const uint16_t REG_ID = 0x00, REG_MODE = 0x02, REG_CLOCK = 0x03, REG_GAIN = 0x04;
static const uint16_t REG_CH0_CFG = 0x09;         // je Kanal 5 Register: CFG, OCAL_MSB, OCAL_LSB, GCAL_MSB, GCAL_LSB
static const int WORDS = 6, FRAME_BYTES = WORDS * 3;   // Status + 4 Kanaele + CRC; FRAME_BYTES: laengster Rahmen (24-Bit-Worte)

static spi_device_handle_t adc;
static volatile int osr = 128;                    // 64, 128 oder 256
static volatile int pendingOsr = 0;               // Umschaltwunsch; der Aufnahme-Task fuehrt ihn aus (ihm gehoert der SPI-Bus)
static volatile int gainPiezo = 1;                // Kanal 3
static volatile int pendingGain = 0;              // Umschaltwunsch wie pendingOsr
// Versetzte Kanaele: 1 = alle gleichzeitig, 2 = Wandlerkanal 1 eine halbe Periode vor Kanal 0, 4 = alle vier im
// Viertelabstand (nur fuer "versatztest": auf der Platine r2 haengen Kanal 2 und 3 nicht an der Bruecke)
static volatile int versatz = 1;
static volatile int pendingVersatz = 0;           // Umschaltwunsch wie pendingOsr
// Pruefsignal des Wandlers auf allen Kanaelen (Bits MUXn[1:0]): -1 = kein Wunsch, 0 = Eingaenge, 2 = positiv, 3 = negativ
// Umgeschaltet wird ein Kanal je Abtastung, Kanal 0 zuerst.
static volatile int muxReq = -1;
static volatile uint32_t muxDone[4];              // Ende des Rahmens, der den Kanal umgeschaltet hat, in Prozessortakten
// Nach dem Start und nach jeder Umstellung laesst der Aufnahme-Task so viele Abtastungen einschwingen
static const uint32_t SETTLE = 32;

// ---- Ringpuffer und Aufnahme ----
struct Sample { int32_t ch[4]; };
static const uint32_t RING = 1u << 16;            // 65536 Abtastungen (ueber 2 s bei 31 kSPS)
static Sample *ring;
static volatile uint32_t wr = 0;                  // naechster Schreibindex (laeuft frei)
static const uint32_t CAP_MAX = 8192;
static Sample *cap;
static volatile uint32_t capLen = 0, capPre = 0;
static volatile int capOsr = 128, capGainPiezo = 1, capVersatz = 1;   // Einstellungen zum Zeitpunkt der Aufnahme
// Guete der Aufnahme. capLate / capLate2: Abtastungen im Aufnahmefenster, die mehr als 1,5 / 2 Perioden nach der
// vorigen abgeholt wurden. Der Wandler tastet im eigenen Takt ab und puffert zwei Werte: bis 2 Perioden ist das
// harmlos (bei 62,5 kSPS liegt schon der uebliche Abstand bis 23 us knapp unter 1,5 Perioden = 24 us), darueber wird
// es knapp. capBad: fehlerhafte Rahmen im Aufnahmefenster, im Vorlauf hoechstens als 1.
// capOffStart / capOffEnd: kleinste Abweichung der Abholzeit vom Raster der Abtastperioden unter den ersten / letzten
// EDGE_N Abtastungen des Nachlaufs. Abholen kann sich nur verspaeten, nie verfruehen; das Minimum trifft das Raster
// deshalb auf etwa 1 us. Fehlt eine Abtastung, liegt das Ende eine ganze Periode spaeter.
static const uint32_t EDGE_N = 32;
static volatile uint32_t capPost = 0, capLate = 0, capLate2 = 0, capBad = 0;
static volatile int32_t capOffStart = 0, capOffEnd = 0;
static volatile bool armed = false, capReady = false;
static volatile bool capBusy = false;             // eine Aufnahme laeuft: von der Ausloesung bis zum Ende des Nachlaufs
static volatile double threshold_uV = 100.0;
static volatile double pzThreshold_mV = 0.0;      // 0 = Piezokanal loest nicht aus
// Alles, was der Aufnahme-Task je Abtastung braucht, steht vorab als Ganzzahl bereit (der ESP32-S3 rechnet
// double in Software): Schwellen in Zaehlwerten (Piezo: 0 = aus), Grenze fuer "verspaetet", Vor- und Nachlauf
static volatile int32_t thrCounts = 1, pzThrCounts = 0;
static volatile uint32_t lateLimit_us = 48, period_us = 32, winPre = 625, winPost = 1875;
// Ausloesung Messstreifen: so viele Abtastungen in Folge muessen die Schwelle in Richtung Dehnung ueberschreiten
// (0,3 ms: 5 / 10 / 19 Abtastungen bei 15,6 / 31,25 / 62,5 kSPS). Grund: Schiessstand 4.12.2026, 33 Aufnahmen.
// Elektrische Stoerimpulse (beide Richtungen) lagen dort 3 bis 8 Abtastungen bei 31,25 kSPS ueber 100 uV, jeder
// Schuss 18 bis 20. Der Piezokanal loest wie bisher nach 3 Abtastungen in beide Richtungen aus.
static volatile uint32_t winHold = 10;
static const uint32_t PZ_HOLD = 3;
// Taktung: late = Abstand > 1,5 Abtastperioden; backlog/lost nur im Zeittest (dort exakt gezaehlt)
static volatile uint32_t statSamples = 0, statLate = 0, statMaxGap = 0, statBacklogMax = 0, statLost = 0;
// Uebertragung: crc = Pruefsumme des Rahmens falsch; status = Statuswort unerwartet (z. B. Wandler neu gestartet)
static volatile uint32_t statCrc = 0, statStatus = 0;
static volatile bool regFault = false;            // ein Register liess sich nicht zurueckgelesen bestaetigen
// Fehlersuche (Befehle raw, reg, init): der Aufnahme-Task fuehrt den Wunsch aus, weil ihm der SPI-Bus gehoert
static volatile int dbgReq = 0;                   // 1 = Rahmen mitschreiben, 2 = Register lesen, 3 = neu einstellen
static const int DBG_FRAMES = 8;
static uint8_t dbgBuf[DBG_FRAMES][FRAME_BYTES];
static volatile int dbgN = 0;
static uint16_t dbgReg[6];
static bool clkOk = true;                         // der 8-MHz-Takt liess sich einstellen
static int spiInDelay = 0;                        // tatsaechlich verwendeter Laufzeitausgleich in ns
// SPI-Einstellungen, zur Fehlersuche per -D uebersteuerbar
#ifndef SPI_MODE
#define SPI_MODE 1
#endif
#ifndef SPI_DIVIDER
#define SPI_DIVIDER 7                             // SPI-Takt = 80 MHz / SPI_DIVIDER = 11,43 MHz; nicht jeder Teiler ist erlaubt
#endif
#ifndef SPI_INDELAY
#define SPI_INDELAY 20
#endif
#ifndef SPI_CSPRE
#define SPI_CSPRE 1
#endif
#ifndef RESET_WAIT_MS
#define RESET_WAIT_MS 10                          // Datenblatt: Register nach 5 ms gueltig
#endif

static double sampleRate() { return (double)ADC_CLK_HZ / 2.0 / osr; }

// SPI-Takt = 80 MHz (APB) / SPI_DIVIDER = 11,43 MHz. Weder er noch eine seiner unteren Oberwellen darf auf einem
// ganzen Vielfachen der Modulatorfrequenz des Wandlers liegen (fMOD = Takt / 2 = 4 MHz): das faltet ins Nutzband
// (Datenblatt 8.3.7). Mit 20 MHz (5 x fMOD) rauschte Kanal 1 mit Messstreifen bei 31,25 kSPS mit 9 bis 11 uV, mit
// 11,43 MHz mit 3,8 uV, bei 15,6 kSPS mit 6,0 statt 2,6 uV (gemessen 18./19.12.2026, lite/README.md).
// Sauber sind die Teiler 7, 8, 9, 11 und 13; 4, 5, 10 stoeren mit der Grundwelle, 6 und 12 mit der dritten Oberwelle.
#define SPI_HARMONIC_OFF_FMOD(k) ((uint64_t)(k) * APB_HZ % ((uint64_t)SPI_DIVIDER * (ADC_CLK_HZ / 2)) != 0)
static_assert(SPI_HARMONIC_OFF_FMOD(1) && SPI_HARMONIC_OFF_FMOD(3) && SPI_HARMONIC_OFF_FMOD(5),
              "SPI-Takt oder seine 3. oder 5. Oberwelle liegt auf einem Vielfachen der Modulatorfrequenz des Wandlers");
// Wortbreite der Rahmen in Byte: 3 (24 Bit), bei 62,5 kSPS 2 (16 Bit). Dort bleiben je Abtastung 16 us; der Rahmen
// von 144 Bit braucht bei 11,43 MHz mit Auswertung 17,5 us (rund jede zehnte Abtastung ging verloren), der von 96 Bit
// passt. Der Wandler schneidet dabei die unteren 8 Bit ab: 1,1 uV je Stufe bei Verstaerkung 32, gegen 5,6 uV Rauschen.
static volatile int wordBytes = 3;
static int wordBytesFor(int o) { return o == 64 ? 2 : 3; }
// Wortbreite merken und die Bitzahl fuer frameFast() ins SPI-Register schreiben. Der Treiber setzt bei seinen eigenen
// Rahmen dieselbe Bitzahl; wo keiner folgt (Zeittest), stuende sonst noch die alte.
static void setWordBytes(int bytes) {
  wordBytes = bytes;
  GPSPI2.ms_dlen.ms_data_bitlen = WORDS * bytes * 8 - 1;
}
// MODE wie nach dem Einschalten (0510h), aber RESET-Bit geloescht (erscheint es spaeter wieder im Statuswort, hat der
// Wandler neu gestartet und seine Einstellungen verloren); Bits 9:8 = Wortbreite, 00b = 16 Bit, 01b = 24 Bit
// (Datenblatt Tabelle 8-16).
[[maybe_unused]] static uint16_t modeValue(int bytes) { return bytes == 2 ? 0x0010 : 0x0110; }
// Phase eines Wandlerkanals in Modulatortakten (0,25 us), erlaubt sind -OSR/2 bis OSR/2 - 1 (Datenblatt 8.3.10).
// Negativ = der Kanal tastet frueher ab. Kanal 0 bleibt der Bezug. Bei versatz 2 eilt Kanal 1 voraus und nicht nach:
// DRDY meldet den spaetesten Kanal (DRDY_SEL = 00b), so bleibt der Zeitpunkt der Abholung an Kanal 0 gebunden und
// jeder Rahmen enthaelt ein Paar mit festem Abstand.
static int phaseTicks(int ch, int v, int o) {
  static const int QUARTER[4] = {0, -1, -2, 1};
  if (v == 2) return ch == 1 ? -o / 2 : 0;
  return v == 4 ? QUARTER[ch] * (o / 4) : 0;
}
static double phaseUs(int ch, int v, int o) { return phaseTicks(ch, v, o) * 2e6 / ADC_CLK_HZ; }
static double lsb_uV(int gain) { return VREF * 1e6 / gain / 8388608.0; }

static void thresholdsUpdate() {
  int32_t t = (int32_t)(threshold_uV / lsb_uV(GAIN_BRIDGE));
  thrCounts = t < 1 ? 1 : t;
  pzThrCounts = (int32_t)(pzThreshold_mV * 1000.0 / lsb_uV(gainPiezo));
}

// nach jeder Aenderung von osr aufrufen
static void rateUpdate() {
  double r = sampleRate();
  uint32_t pre = (uint32_t)(0.020 * r), post = (uint32_t)(0.060 * r);   // 20 ms Vorlauf, 60 ms Nachlauf
  if (pre + post > CAP_MAX) { pre = CAP_MAX / 4; post = CAP_MAX - pre; }
  winPre = pre;
  winPost = post;
  winHold = (uint32_t)ceil(0.0003 * r);
  lateLimit_us = (uint32_t)(1.5e6 / r);
  period_us = (uint32_t)lround(1e6 / r);          // 16, 32 oder 64 us, jeweils genau
}

// Zeitbedarf in Prozessortakten (Befehl perf): Rahmen abholen / Rest des Durchlaufs; Abstaende ueber 2 und 3 Perioden.
// Der Wandler puffert zwei Abtastungen (Datenblatt 8.5.1.9.1): ueber 3 Perioden Abstand ist sicher eine verloren,
// zwischen 2 und 3 Perioden dann, wenn schon die vorige verspaetet abgeholt wurde.
static volatile uint32_t perfN = 0, perfFrameSum = 0, perfFrameMax = 0, perfProcSum = 0, perfProcMax = 0;
static volatile uint32_t statGap2 = 0, statGap3 = 0;
// Die Zaehler schreibt nur der Aufnahme-Task. Er setzt sie auf Wunsch auch zurueck: ein Zuruecksetzen vom anderen
// Kern koennte mitten in ein Hochzaehlen fallen und ginge dann verloren.
static volatile bool statResetReq = false;
static inline void statsZero() {
  statLate = 0; statMaxGap = 0; statBacklogMax = 0; statLost = 0; statCrc = 0; statStatus = 0;
  statGap2 = 0; statGap3 = 0;
  perfN = 0; perfFrameSum = 0; perfFrameMax = 0; perfProcSum = 0; perfProcMax = 0;
}
static void statsReset() {
  statResetReq = true;
  for (int i = 0; i < 300 && statResetReq; i++) delay(1);   // der Task schaut spaetestens alle 50 ms nach
}

// Pruefsumme des Wandlers: CRC-16 CCITT, Polynom 1021h, Startwert FFFFh, ueber Status- und Datenworte (Datenblatt 8.3.12)
static uint16_t crcTab[256];
static void crcInit() {
  for (int i = 0; i < 256; i++) {
    uint16_t c = i << 8;
    for (int b = 0; b < 8; b++) c = (c & 0x8000) ? (c << 1) ^ 0x1021 : c << 1;
    crcTab[i] = c;
  }
}
static inline uint16_t crc16(const uint8_t *p, int n) {
  uint16_t c = 0xFFFF;
  while (n--) c = (uint16_t)(c << 8) ^ crcTab[(c >> 8) ^ *p++];
  return c;
}

// ---- Rechtecksignal auf einem Pin; darf wiederholt mit neuer Frequenz aufgerufen werden ----
static bool pwmStart(int pin, int channel, uint32_t hz, int bits, uint32_t duty) {
  ledcDetach(pin);                                // ein bereits belegter Pin liesse sich sonst nicht neu einstellen
  if (!ledcAttachChannel(pin, hz, bits, channel)) return false;
  return ledcWrite(pin, duty);
}

// ---- SPI-Rahmen ----
static void frame(const uint8_t *tx, uint8_t *rx) {
  spi_transaction_t t = {};
  t.length = WORDS * wordBytes * 8;
  t.tx_buffer = tx;
  t.rx_buffer = rx;
  spi_device_polling_transmit(adc, &t);
}

// Rahmen senden und die Antwort lesen - direkt an der SPI-Hardware, ohne den Treiber. Gesendet werden lauter Nullen
// (NULL-Befehl) oder die ersten 8 Byte eines Registerbefehls (word0, word1). Der Treiber braucht je Rahmen etwa 15 us
// zusaetzlich zur Uebertragung; damit waren 62,5 kSPS (16 us je Abtastung) nicht zu halten. Voraussetzung: der
// Treiber hat vorher mindestens einen Rahmen uebertragen (stellt Takt, Modus und CS ein; die Bitzahl haelt
// setWordBytes() nach) und der Bus gehoert diesem Task. BYTES ist die Rahmenlaenge als Konstante: so bleiben die
// Schleifen ueber die Register fest und eingebettet. rx ist auf Worte ausgerichtet und fasst (BYTES + 3) / 4 Worte:
// die Register landen ohne Umweg darin, in der Reihenfolge der Bytes auf der Leitung.
// Ablauf wie im Treiber (hal/spi_ll.h): Merker loeschen, Sendedaten schreiben, Einstellungen uebernehmen, starten.
#ifndef SPI_FAST
#define SPI_FAST 1
#endif
// Was der Aufnahme-Task je Abtastung aufruft, wird in ihn eingebettet und liegt so mit ihm im internen Speicher
#define HOT static inline __attribute__((always_inline))
template <int BYTES> HOT void frameFast(uint32_t *rx, uint32_t word0, uint32_t word1) {
  spi_dev_t *hw = &GPSPI2;
  hw->dma_int_clr.trans_done = 1;
  hw->data_buf[0] = word0;                        // immer alles schreiben: die Empfangsdaten ueberschreiben den Puffer
  hw->data_buf[1] = word1;
  for (int i = 2; i < (BYTES + 3) / 4; i++) hw->data_buf[i] = 0;
  hw->cmd.update = 1;
  while (hw->cmd.update) { }
  hw->cmd.usr = 1;
  while (!hw->dma_int_raw.trans_done) { }
  for (int i = 0; i < (BYTES + 3) / 4; i++) rx[i] = hw->data_buf[i];
}

// Schreibbefehl fuer ein Register an den Anfang eines Rahmens setzen: Befehl im ersten Wort, Wert im zweiten
static inline void putWreg(uint8_t *tx, uint16_t addr, uint16_t value) {
  uint16_t cmd = 0x6000 | (addr << 7);            // WREG: 011a aaaa annn nnnn, n = 0 -> ein Register
  int wb = wordBytes;
  tx[0] = cmd >> 8; tx[1] = cmd & 0xFF;
  tx[wb] = value >> 8; tx[wb + 1] = value & 0xFF;
}

[[maybe_unused]] static uint16_t readReg(uint16_t addr) {
  uint8_t tx[FRAME_BYTES] = {0}, rx[FRAME_BYTES];
  uint16_t cmd = 0xA000 | (addr << 7);            // RREG: 101a aaaa annn nnnn
  tx[0] = cmd >> 8; tx[1] = cmd & 0xFF;
  frame(tx, rx);
  memset(tx, 0, sizeof tx);
  frame(tx, rx);                                  // Antwort steht im ersten Wort des naechsten Rahmens
  return (rx[0] << 8) | rx[1];
}

// Register schreiben und zuruecklesen; stimmt es nicht, gilt der Wandler als gestoert (register_fehler)
[[maybe_unused]] static void setReg(uint16_t addr, uint16_t value) {
  uint8_t tx[FRAME_BYTES] = {0}, rx[FRAME_BYTES];
  putWreg(tx, addr, value);
  frame(tx, rx);
  if (readReg(addr) != value) regFault = true;
}

// Wortbreite des Wandlers umstellen. Der Schreibbefehl geht noch in der alten Breite hinaus. Ab welchem Rahmen der
// Wandler in der neuen antwortet, sagt das Datenblatt nicht: zwei Rahmen verwerfen, dann das Register in der neuen
// Breite zuruecklesen.
[[maybe_unused]] static void setWordLength(int bytes) {
  if (bytes == wordBytes) return;
  uint16_t mode = modeValue(bytes);
  uint8_t tx[FRAME_BYTES] = {0}, rx[FRAME_BYTES];
  putWreg(tx, REG_MODE, mode);
  frame(tx, rx);
  setWordBytes(bytes);
  memset(tx, 0, sizeof tx);
  frame(tx, rx);
  frame(tx, rx);
  if (readReg(REG_MODE) != mode) regFault = true;
}

// Empfangspuffer eines Rahmens: auf Worte ausgerichtet (siehe frameFast), gelesen wird er byteweise
struct FrameBuf {
  uint32_t w[(FRAME_BYTES + 3) / 4];
  uint8_t *bytes() { return (uint8_t *)w; }
};

// Den Rahmen einer Abtastung abholen; cmd: die ersten 8 Byte der Sendedaten, sonst Nullen; wide: 24-Bit-Worte
HOT void fetchFrame(FrameBuf &rx, const uint32_t cmd[2], bool wide) {
  if (SPI_FAST) {
    if (wide) frameFast<FRAME_BYTES>(rx.w, cmd[0], cmd[1]);
    else frameFast<WORDS * 2>(rx.w, cmd[0], cmd[1]);
    return;
  }
  uint8_t tx[FRAME_BYTES] = {0};
  memcpy(tx, cmd, 8);
  frame(tx, rx.bytes());
}
static const uint32_t NO_CMD[2] = {0, 0};

static inline int32_t word24(const uint8_t *p) {
  return ((int32_t)((uint32_t)p[0] << 24 | (uint32_t)p[1] << 16 | (uint32_t)p[2] << 8)) >> 8;
}
// 16-Bit-Wort auf den Massstab der 24-Bit-Werte gebracht (x 256): Schwellen, lsb_uV() und Ausgabe gelten unveraendert
static inline int32_t word16(const uint8_t *p) {
  return ((int32_t)((uint32_t)p[0] << 24 | (uint32_t)p[1] << 16)) >> 8;
}

// Aufbau eines Rahmens bei WB Byte je Wort: Statuswort, vier Werte, Pruefwort. Liest die vier Werte und prueft den
// Rahmen: Pruefsumme ueber alles vor dem Pruefwort; Statuswort 01xxh (24-Bit-Worte) oder 00xxh (16-Bit-Worte), also
// kein Neustart und kein Fehlerbit. allNew verlangt dazu die Bits 3:0 des Statusworts (der Kanal hat einen neuen
// Wert): Bei versetzten Kanaelen fehlt eines davon, wenn der ESP32 eine Abtastung zu spaet abgeholt hat (gemessen
// 16.12.2026 bei 62,5 kSPS: ab etwa 16 us); der Wert dieses Kanals gehoert dann nicht an seine Stelle. Danach laufen
// die Kanaele von selbst wieder richtig. Ohne Versatz standen dabei immer alle vier Bits, dort sagt die Pruefung nichts.
enum FrameCheck : uint8_t { FRAME_OK, FRAME_CRC, FRAME_STATUS };
template <int WB> HOT FrameCheck decodeFrame(const uint8_t *rx, int32_t ch[4], bool allNew) {
  for (int i = 0; i < 4; i++) ch[i] = WB == 3 ? word24(rx + WB * (i + 1)) : word16(rx + WB * (i + 1));
  const int n = (WORDS - 1) * WB;
  if (crc16(rx, n) != (uint16_t)(rx[n] << 8 | rx[n + 1])) return FRAME_CRC;
  if (rx[0] != (WB == 3 ? 0x01 : 0x00) || (allNew && (rx[1] & 0x0F) != 0x0F)) return FRAME_STATUS;
  return FRAME_OK;
}

// ---- Quelle der Abtastungen: der Wandler oder (Zeittest) selbst erzeugte Impulse ----
// sourceBegin()  einmal beim Start, liefert false, wenn die Quelle nicht antwortet
// sourceRate()   Abtastrate gemaess osr einstellen (nur aus dem Aufnahme-Task nach dem Start)
// sourceFrame()  holt den Rahmen der Abtastung ab, auf die sourceWait() gewartet hat
// sourceWait()   wartet, bis eine Abtastung abzuholen ist, und liefert den Rueckstand weiterer wartender
//                Abtastungen; false, wenn 50 ms lang keine kommt (dann bedient der Task nur die Wuensche)
// 50 ms in Prozessortakten bei 240 MHz; die laengste Abtastperiode ist 64 us
static const uint32_t WAIT_LIMIT_CYCLES = 12000000;

#ifdef DRDY_EMULATION

static pcnt_unit_handle_t edgeUnit;
static uint32_t edgesHandled = 0;
static const int EDGE_LIMIT = 32767;

// Der Impulszaehler der Hardware zaehlt jede fallende Flanke mit, auch waehrend der Task beschaeftigt ist.
// So verhaelt sich die Nachbildung wie die echte Leitung: eine Abtastung bleibt "wartend", bis sie abgeholt ist.
static uint32_t edgesTotal() {
  static int prev = 0;
  static uint32_t total = 0;
  int c = 0;
  pcnt_unit_get_count(edgeUnit, &c);
  int d = c - prev;
  if (d < 0) d += EDGE_LIMIT;                     // der Zaehler springt bei EDGE_LIMIT auf 0
  total += d;
  prev = c;
  return total;
}

static void sourceGain() { }

HOT void sourceFrame(FrameBuf &rx, bool wide) { fetchFrame(rx, NO_CMD, wide); }

static void sourceRate() {
  setWordBytes(wordBytesFor(osr));
  rateUpdate();
  pwmStart(PIN_EMU, PWM_CH_EMU, (uint32_t)sampleRate(), 8, 128);
  edgesHandled = edgesTotal();
}

static bool sourceBegin() {
  pinMode(PIN_DRDY, INPUT_PULLDOWN);              // ohne Drahtbruecke definiert auf 0: es kommen keine Flanken
  pcnt_unit_config_t uc = {};
  uc.high_limit = EDGE_LIMIT;
  uc.low_limit = -1;
  pcnt_new_unit(&uc, &edgeUnit);
  pcnt_chan_config_t cc = {};
  cc.edge_gpio_num = PIN_DRDY;
  cc.level_gpio_num = -1;
  pcnt_channel_handle_t ch;
  pcnt_new_channel(edgeUnit, &cc, &ch);
  pcnt_channel_set_edge_action(ch, PCNT_CHANNEL_EDGE_ACTION_HOLD, PCNT_CHANNEL_EDGE_ACTION_INCREASE);
  gpio_pulldown_en((gpio_num_t)PIN_DRDY);
  pcnt_unit_enable(edgeUnit);
  pcnt_unit_clear_count(edgeUnit);
  pcnt_unit_start(edgeUnit);
  sourceRate();
  Serial.println("# ZEITTEST ohne Wandler: Drahtbruecke GPIO17 -> GPIO14, dann 'selftest', 'rate 62', 'selftest'.");
  Serial.println("# Bewertet werden rate_ist, late, max_gap_us, rueckstand_max und verloren; Messwerte, crc_fehler und status_fehler sind bedeutungslos.");
  return true;
}

static inline bool sourceWait(uint32_t &backlog) {
  uint32_t total, c = esp_cpu_get_cycle_count();
  while ((total = edgesTotal()) == edgesHandled) {
    if (esp_cpu_get_cycle_count() - c > WAIT_LIMIT_CYCLES) return false;
  }
  edgesHandled++;
  backlog = total - edgesHandled;
  return true;
}

#else

// CHn_CFG: Phase in den Bits 15:6, Eingangswahl in den Bits 1:0 (Datenblatt, Tabelle 8-23)
static uint16_t chCfg(int ch, int mux) { return (uint16_t)((phaseTicks(ch, versatz, osr) & 0x3FF) << 6 | mux); }

// Liegt ein Wunsch in muxReq vor, schaltet der Rahmen nebenbei einen Kanal auf das Pruefsignal oder zurueck auf seinen
// Eingang, je Abtastung den naechsten. Der Rahmen ist so lang wie jeder andere: ein laengerer, der alle vier Kanaele
// auf einmal umschaltet, dauert 24 us und bringt bei 62,5 kSPS selbst die Reihenfolge durcheinander, die gemessen
// werden soll. Die Antwort darauf steht im naechsten Rahmen an Stelle des Statusworts.
HOT void sourceFrame(FrameBuf &rx, bool wide) {
  static int ch = 0;
  int mux = muxReq;
  if (mux < 0) { fetchFrame(rx, NO_CMD, wide); return; }
  uint32_t cmd[2] = {0, 0};
  putWreg((uint8_t *)cmd, REG_CH0_CFG + 5 * ch, chCfg(ch, mux));
  portDISABLE_INTERRUPTS();                       // sonst verschiebt eine Unterbrechung den Zeitpunkt in muxDone um bis zu einige us
  fetchFrame(rx, cmd, wide);
  muxDone[ch] = esp_cpu_get_cycle_count();
  portENABLE_INTERRUPTS();
  if (++ch == 4) { ch = 0; muxReq = -1; }
}

// Stellt mit der Rate auch die Phasen ein und legt alle Kanaele auf ihre Eingaenge
static void sourceRate() {
  setWordLength(wordBytesFor(osr));
  // CLOCK: alle vier Kanaele an, hochaufloesender Modus (PWR = 10b); OSR 128 = 000b, 256 = 001b, 64 = TBM-Bit
  uint16_t v = 0x0F02;
  if (osr == 256) v |= 1 << 2;
  if (osr == 64) v |= 1 << 5;
  setReg(REG_CLOCK, v);
  for (int ch = 0; ch < 4; ch++) setReg(REG_CH0_CFG + 5 * ch, chCfg(ch, 0));   // die Phase haengt an der Ueberabtastung
  rateUpdate();
}

// GAIN: Kanal 0/1 Verstaerkung 32 (101b), Kanal 2 Verstaerkung 1, Kanal 3 (Bits 14:12) = log2(gainPiezo)
static void sourceGain() {
  int code = 0;
  while ((1 << code) < gainPiezo) code++;
  setReg(REG_GAIN, 0x0055 | (code << 12));
}

static bool sourceBegin() {
  pinMode(PIN_DRDY, INPUT);
  digitalWrite(PIN_RST, LOW);
  delay(2);
  digitalWrite(PIN_RST, HIGH);
  delay(RESET_WAIT_MS);
  setWordBytes(3);                                // nach dem Zuruecksetzen spricht der Wandler in 24-Bit-Worten
  uint16_t id = readReg(REG_ID);
  setReg(REG_MODE, modeValue(3));
  sourceRate();
  sourceGain();
  Serial.printf("# ADC-Kennung 0x%04X (erwartet 0x24xx fuer ADS131M04)%s\n", id,
                regFault ? " - FEHLER: Register lassen sich nicht einstellen" : "");
  return (id >> 8) == 0x24 && !regFault;
}

static inline bool sourceWait(uint32_t &backlog) {
  uint32_t c = esp_cpu_get_cycle_count();
  while (gpio_get_level((gpio_num_t)PIN_DRDY)) {        // die Leitung bleibt 0, bis der Rahmen abgeholt ist
    if (esp_cpu_get_cycle_count() - c > WAIT_LIMIT_CYCLES) return false;
  }
  backlog = 0;
  return true;
}

#endif

// ---- Aufnahme-Task: laeuft allein auf Kern 0 und holt jede Abtastung ab ----
// IRAM_ATTR: aus dem Flash ausgefuehrt, wartet die Schleife ab und zu auf nachgeladenen Code. Bei 62,5 kSPS kam dadurch,
// je nach Lage des Codes im Flash, in bis zu 8 von 200 Aufnahmen eine Abtastung zu spaet; aus dem internen Speicher in
// keiner von 500 (gemessen 16.12.2026).
static void IRAM_ATTR acqTask(void *) {
  uint8_t tx[FRAME_BYTES] = {0};
  FrameBuf buf;
  uint8_t *const rx = buf.bytes();
  spi_device_acquire_bus(adc, portMAX_DELAY);
  frame(tx, rx);                                  // der Treiber stellt die SPI-Hardware fuer frameFast() ein
  int64_t last = esp_timer_get_time();
  int64_t trigTime = 0;
  uint32_t overB = 0, overP = 0, trigAt = 0, armLate = 0, armLate2 = 0, armBad = 0;
  uint32_t lastLateAt = 0, lastLate2At = 0, lastBadAt = 0;   // Nummer der letzten spaet abgeholten oder fehlerhaften Abtastung
  bool anyLate = false, anyLate2 = false, anyBad = false;
  int32_t offStart = 0, offEnd = 0;
  bool triggered = false;
  // Ruhepegel von Kanal 0 und 3 als Festkomma (Zaehlwerte x 2048), Tiefpass ueber 2048 Abtastungen
  int64_t blAcc0 = 0, blAcc3 = 0;
  uint32_t settle = SETTLE;                       // solange nicht bewerten, danach gilt der Ruhepegel neu
  for (;;) {
    if (pendingVersatz) { versatz = pendingVersatz; pendingVersatz = 0; sourceRate(); settle = SETTLE; }
    if (pendingOsr) { osr = pendingOsr; pendingOsr = 0; sourceRate(); settle = SETTLE; }
    if (pendingGain) { gainPiezo = pendingGain; pendingGain = 0; sourceGain(); thresholdsUpdate(); settle = SETTLE; }
#ifndef DRDY_EMULATION
    if (dbgReq == 2) {
      static const uint16_t REGS[6] = {REG_ID, 0x01, REG_MODE, REG_CLOCK, REG_GAIN, REG_CH0_CFG + 5};
      for (int i = 0; i < 6; i++) dbgReg[i] = readReg(REGS[i]);
      dbgReq = 0; settle = SETTLE;
    }
    if (dbgReq == 3) {
      regFault = false;
      bool ok = sourceBegin() && clkOk;
      digitalWrite(PIN_LED_B, ok ? LOW : HIGH);   // rot = Wandler antwortet nicht
      dbgReq = 0; settle = SETTLE;
    }
#endif
    if (statResetReq) { statsZero(); statResetReq = false; }
    uint32_t backlog = 0;
    if (!sourceWait(backlog)) { settle = SETTLE; continue; }   // keine Abtastung: oben weiter die Wuensche bedienen
    const bool wide = wordBytes == 3;             // einmal je Durchlauf: Laenge und Aufbau des Rahmens
    uint32_t c0 = esp_cpu_get_cycle_count();
    sourceFrame(buf, wide);
    uint32_t c1 = esp_cpu_get_cycle_count();
    if (dbgReq == 1) { memcpy(dbgBuf[dbgN], rx, FRAME_BYTES); dbgN = dbgN + 1; if (dbgN >= DBG_FRAMES) dbgReq = 0; }
    int64_t now = esp_timer_get_time();
    uint32_t gap = (uint32_t)(now - last);
    last = now;
    Sample s;
    bool allNew = versatz != 1;
    FrameCheck check = wide ? decodeFrame<3>(rx, s.ch, allNew) : decodeFrame<2>(rx, s.ch, allNew);
    uint32_t w = wr;
    ring[w & (RING - 1)] = s;
    wr = w + 1;

    statSamples = statSamples + 1;
    bool isArmed = armed;
    if (!isArmed) { triggered = false; capBusy = false; overB = overP = 0; }   // auch nach "disarm" mitten in einer Aufnahme
    if (settle) {
      settle--;
      // Beim Umstellen von Rate oder Versatz kann in einem Kanal ein Wert mehr aufgelaufen sein als in den anderen.
      // Er bliebe im Zwischenspeicher des Wandlers liegen (zwei Werte je Kanal, Datenblatt 8.5.1.9.1) und der Kanal
      // waere von da an um eine ganze Periode verschoben. Zwei zusaetzliche Rahmen leeren den Speicher.
      if (settle == SETTLE / 2) { fetchFrame(buf, NO_CMD, wide); fetchFrame(buf, NO_CMD, wide); }
      blAcc0 = (int64_t)s.ch[0] << 11;
      blAcc3 = (int64_t)s.ch[3] << 11;
      overB = overP = 0;
      continue;
    }

    if (gap > statMaxGap) statMaxGap = gap;
    if (gap > lateLimit_us) {
      statLate = statLate + 1; armLate++;
      lastLateAt = w; anyLate = true;
      uint32_t period3 = lateLimit_us * 2;        // 3 Abtastperioden
      if (gap > period3) statGap3 = statGap3 + 1;
      else if (gap * 3 > period3 * 2) statGap2 = statGap2 + 1;
      if (gap * 3 > period3 * 2) { armLate2++; lastLate2At = w; anyLate2 = true; }   // mehr als 2 Perioden
    }
    if (backlog > statBacklogMax) statBacklogMax = backlog;
    if (backlog >= 2) statLost = statLost + 1;    // der Wandler puffert nur zwei Abtastungen (Datenblatt 8.5)
    if (check == FRAME_CRC) statCrc = statCrc + 1;
    else if (check == FRAME_STATUS) statStatus = statStatus + 1;
    if (check != FRAME_OK) { armBad++; lastBadAt = w; anyBad = true; }

    // Dehnung des Streifens hebt seinen Widerstand, SIG+ sinkt: Kanal 0 laeuft bei Druck immer ins Negative
    // (Schaltung, nicht Anschluss: der Streifen hat keine Polung). Nur diese Richtung loest aus.
    int32_t strain = (int32_t)(blAcc0 >> 11) - s.ch[0];
    int32_t pzDev = abs(s.ch[3] - (int32_t)(blAcc3 >> 11));
    int32_t pzThr = pzThrCounts;
    if (!triggered) {
      bool hitB = strain > thrCounts, hitP = pzThr > 0 && pzDev > pzThr;
      overB = isArmed && hitB ? overB + 1 : 0;      // nur scharf zaehlen: die Folge beginnt fruehestens mit "arm"
      overP = isArmed && hitP ? overP + 1 : 0;
      if (isArmed && (hitB || hitP)) {
        uint32_t hold = winHold;
        if (overB >= hold || overP >= PZ_HOLD) {
          // t = 0 ist die erste Abtastung der Folge ueber der Schwelle, nicht die, bei der die Folge lang genug war
          uint32_t back = (overB >= hold ? overB : overP) - 1;
          triggered = true; capBusy = true; trigAt = w - back; trigTime = now - (int64_t)back * period_us;
          offStart = 0; offEnd = INT32_MAX;
          // gezaehlt wird nur im Aufnahmefenster: was im Vorlauf spaet oder fehlerhaft kam (hoechstens als 1), dann der Nachlauf.
          // Wie lange das Geraet davor scharf gewartet hat, spielt keine Rolle.
          armLate = anyLate && w - lastLateAt <= winPre ? 1 : 0;
          armLate2 = anyLate2 && w - lastLate2At <= winPre ? 1 : 0;
          armBad = anyBad && w - lastBadAt <= winPre ? 1 : 0;
        }
      } else {
        blAcc0 += s.ch[0] - (blAcc0 >> 11);       // Ruhepegel nur nachfuehren, solange nichts passiert
        blAcc3 += s.ch[3] - (blAcc3 >> 11);
      }
    } else {
      uint32_t pre = winPre, post = winPost, idx = w - trigAt;   // idx: Abtastungen seit der Ausloesung, 1 bis post
      int32_t off = (int32_t)(now - trigTime) - (int32_t)(idx * period_us);
      if (idx <= EDGE_N) { if (off < offStart) offStart = off; }
      else if (idx + EDGE_N > post) { if (off < offEnd) offEnd = off; }
      if (idx >= post) {
        capOffStart = offStart;
        capOffEnd = offEnd;
        capPost = post;
        capLate = armLate;
        capLate2 = armLate2;
        capBad = armBad;
        uint32_t start = trigAt - pre;
        for (uint32_t i = 0; i < pre + post; i++) cap[i] = ring[(start + i) & (RING - 1)];
        capPre = pre;
        capOsr = osr;
        capGainPiezo = gainPiezo;
        capVersatz = versatz;
        capLen = pre + post;
        capReady = true;
        capBusy = false;
        armed = false;
        triggered = false;
        overB = overP = 0;
        // Das Kopieren dauert einige ms, der Zwischenspeicher des Wandlers laeuft dabei ueber: neu einschwingen lassen und
        // ihn leeren. Das zaehlt so auch nicht als Verspaetung und nicht in die Zeitmessung.
        settle = SETTLE;
        continue;
      }
    }
    uint32_t c2 = esp_cpu_get_cycle_count();
    uint32_t cf = c1 - c0, cp = c2 - c1;
    perfN = perfN + 1;
    perfFrameSum = perfFrameSum + cf;
    perfProcSum = perfProcSum + cp;
    if (cf > perfFrameMax) perfFrameMax = cf;
    if (cp > perfProcMax) perfProcMax = cp;
  }
}

// ---- Hilfen fuer die Befehle ----
struct Stats { double mean[4], rms[4]; };

// Wartet, bis der Schreibindex target erreicht. Liefert false, wenn 2 s lang keine Abtastungen kommen.
static bool waitSamples(uint32_t target) {
  uint32_t seen = wr, idleSince = millis();
  while ((int32_t)(wr - target) < 0) {
    delay(1);
    if (wr != seen) { seen = wr; idleSince = millis(); }
    else if (millis() - idleSince > 2000) return false;
  }
  return true;
}

// Mittelwert und Streuung der n Abtastungen ab Nummer from
static void ringStats(uint32_t from, uint32_t n, Stats &st) {
  double sum[4] = {0}, sq[4] = {0};
  for (uint32_t i = 0; i < n; i++) {
    const Sample &s = ring[(from + i) & (RING - 1)];
    for (int c = 0; c < 4; c++) { sum[c] += s.ch[c]; sq[c] += (double)s.ch[c] * s.ch[c]; }
  }
  for (int c = 0; c < 4; c++) {
    st.mean[c] = sum[c] / n;
    st.rms[c] = sqrt(fmax(0.0, sq[c] / n - st.mean[c] * st.mean[c]));
  }
}

// Mittelwert und Streuung ueber n neue Abtastungen. Liefert false, wenn keine Abtastungen kommen.
static bool measure(uint32_t n, Stats &st) {
  uint32_t start = wr;
  if (!waitSamples(start + n)) {
    Serial.println("FEHLER: es kommen keine Abtastungen (Wandler antwortet nicht bzw. im Zeittest fehlt die Drahtbruecke GPIO17 -> GPIO14)");
    return false;
  }
  ringStats(start, n, st);
  return true;
}

static double excVolts(double counts) { return counts * lsb_uV(1) * 1e-6 * EXC_DIVIDER; }
static double vbat() { return analogReadMilliVolts(PIN_VBAT) * 2e-3; }
static double piezo_mV(double counts) { return counts * lsb_uV(gainPiezo) * 1e-3; }

// Stand der Firmware und Kennung der Platine (P + die letzten drei Bytes der MAC-Adresse des ESP32). Beides steht in
// der Statuszeile und in der Kopfzeile jeder Aufnahme, damit sich spaeter nachvollziehen laesst, womit gemessen wurde.
// Das P haelt die Kennung fuer lesende Programme ein Text, auch wenn sie nur aus Ziffern besteht.
#define FW_VERSION "2026-12-19.3-versatz"
static const char *boardId() {
  static char id[8];
  if (!id[0]) {
    uint64_t mac = ESP.getEfuseMac();             // Byte 0 der Adresse steht im niedrigsten Byte
    snprintf(id, sizeof id, "P%02X%02X%02X", (unsigned)((mac >> 24) & 0xFF), (unsigned)((mac >> 32) & 0xFF), (unsigned)((mac >> 40) & 0xFF));
  }
  return id;
}

// Waehrend eine Aufnahme laeuft, schweigt das Geraet. Datenverkehr ueber USB in diesem Fenster hat bei 62,5 kSPS
// Abholungen verzoegert und in einem von 30 Versuchen eine Abtastung gekostet (gemessen 28.11.2026). Der Nachlauf
// dauert 60 ms; die Zeitgrenze verhindert, dass ein haengender Zustand die Bedienung sperrt.
static void waitCapture() {
  uint32_t t0 = millis();
  while (capBusy && millis() - t0 < 200) delay(1);
}

static void cmdStatus() {
  waitCapture();                                  // "thr" und "pzthr" koennen selbst die Aufnahme ausloesen
  Serial.printf("rate_sps=%.1f osr=%d versatz=%d armed=%d threshold_uV=%.0f pzgain=%d pzthr_mV=%.3f vbat_V=%.2f samples=%u late=%u max_gap_us=%u"
                " crc_fehler=%u status_fehler=%u register_fehler=%d fw=%s id=%s\n",
                sampleRate(), (int)osr, (int)versatz, (int)armed, (double)threshold_uV, (int)gainPiezo, (double)pzThreshold_mV, vbat(),
                (unsigned)statSamples, (unsigned)statLate, (unsigned)statMaxGap, (unsigned)statCrc, (unsigned)statStatus,
                (int)regFault, FW_VERSION, boardId());
}

static void cmdSelftest() {
  statsReset();
  uint32_t n0 = statSamples;
  int64_t t0 = esp_timer_get_time();
  Stats st;
  if (!measure((uint32_t)sampleRate() / 2, st)) return;
  double measured = (statSamples - n0) * 1e6 / (double)(esp_timer_get_time() - t0);
  Serial.printf("selftest rate_soll=%.1f rate_ist=%.1f late=%u max_gap_us=%u vbat_V=%.2f\n",
                sampleRate(), measured, (unsigned)statLate, (unsigned)statMaxGap, vbat());
#ifdef DRDY_EMULATION
  Serial.printf("  zeittest rueckstand_max=%u verloren=%u   (bestanden: rate_ist = rate_soll, rueckstand_max <= 1, verloren = 0)\n",
                (unsigned)statBacklogMax, (unsigned)statLost);
#else
  Serial.printf("  uebertragung crc_fehler=%u status_fehler=%u register_fehler=%d   (alle 0 erwartet)\n",
                (unsigned)statCrc, (unsigned)statStatus, (int)regFault);
  // Die Speisung von Bruecke 2 wird nicht gemessen; sie traegt dieselbe Last (R38/R39) und weicht nur durch
  // Bauteiltoleranzen ab (ca. 0,2 %)
  double exc = excVolts(st.mean[2]);
  for (int c = 0; c < 2; c++) {
    Serial.printf("  kanal%d ruhe_uV=%.1f rauschen_uV=%.2f bruecke_V=%.4f abgleich_ppm=%.0f\n", c + 1,
                  st.mean[c] * lsb_uV(GAIN_BRIDGE), st.rms[c] * lsb_uV(GAIN_BRIDGE), exc,
                  exc > 0.1 ? st.mean[c] * lsb_uV(GAIN_BRIDGE) / exc : 0.0);
  }
  Serial.printf("  piezo ruhe_mV=%.3f rauschen_uV=%.1f verstaerkung=%d\n", piezo_mV(st.mean[3]), st.rms[3] * lsb_uV(gainPiezo), (int)gainPiezo);
  Serial.println("  erwartet: rauschen ca. 3,4 uV (31 kSPS) / 5,6 uV (62 kSPS), bruecke ca. 1,85 V, late = 0");
  Serial.println("  piezo: ruhe wenige mV, rauschen ca. 21 uV (Verstaerkung 1, 31 kSPS) / 75 uV (62 kSPS)");
#endif
}

static void cmdCal(int n) {
  if (n < 1 || n > 2) { Serial.println("cal 1 oder cal 2"); return; }
  int pin = n == 1 ? PIN_CAL1 : PIN_CAL2;
  Stats a, b;
  if (!measure(2048, a)) return;
  digitalWrite(pin, HIGH);
  delay(20);
  bool ok = measure(2048, b);
  digitalWrite(pin, LOW);
  if (!ok) return;
  double step_uV = (b.mean[n - 1] - a.mean[n - 1]) * lsb_uV(GAIN_BRIDGE);
  double exc = excVolts(a.mean[2]);             // Speisung 1, gilt naeherungsweise auch fuer Bruecke 2
  double ratio = exc > 0.1 ? step_uV * 1e-6 / exc : 0;
  // Streifen 350R oben, 348R unten: 348/698 = 0,498567; mit 100k parallel: 346,793/696,793 = 0,497699
  // -> Sprung -8,68e-4 der Brueckenspannung
  Serial.printf("cal kanal=%d sprung_uV=%.1f bruecke_V=%.4f verhaeltnis=%.6f soll=-0.000868 abweichung_prozent=%.2f\n",
                n, step_uV, exc, ratio, ratio != 0 ? (ratio / -0.000868 - 1.0) * 100.0 : 0.0);
}

// ---- Versatz zwischen den Kanaelen messen ----
// Alle Kanaele sehen denselben Sprung. Fuer jeden Kanal ergibt die Summe von (Endwert - Wert) / Sprunghoehe ueber die
// Abtastungen um den Sprung, wie viele Abtastperioden er nach dem Beginn des Fensters liegt. Das gilt genau und fuer
// jede Lage des Sprungs zwischen zwei Abtastungen, weil das sinc3-Filter bei allen Vielfachen der Abtastrate
// Nullstellen hat. Der Unterschied zwischen zwei Kanaelen ist ihr zeitlicher Abstand, unabhaengig von der Form des
// Sprungs. Das Pruefsignal erreicht die Kanaele nacheinander, etwa im Abstand einer Abtastperiode. Nur etwa: wann der
// Rahmen mit dem Schreibbefehl endet, schwankt. Gerechnet wird deshalb mit den wirklichen Zeitpunkten (muxDone). Was
// dann ohne eingestellten Versatz noch uebrig ist (beim Kalibriersprung: ungleiche Eingangsfilter), misst der Durchgang
// mit versatz 1 und wird abgezogen.
static const int VT_EDGES = 32;
static const uint32_t VT_BEFORE = 8, VT_WIN = 40, VT_MEAN = 256;
struct Offsets { double us[4], sd[4], step[4]; };

static void calBoth(bool on) {                    // beide Transistoren mit einem Zugriff, also im selben Augenblick
  const uint32_t mask = 1u << PIN_CAL1 | 1u << PIN_CAL2;
  if (on) GPIO.out_w1ts = mask; else GPIO.out_w1tc = mask;
}
static bool muxSet(int mux) {
  muxReq = mux;
  for (int i = 0; i < 100 && muxReq >= 0; i++) delay(1);
  return muxReq < 0;
}
static bool setVersatz(int v) {
  pendingVersatz = v;
  for (int i = 0; i < 100 && pendingVersatz; i++) delay(1);
  return waitSamples(wr + SETTLE + 1) && versatz == v;
}

static bool measureOffsets(bool cal, int channels, Offsets &o) {
  o = {};
  double sum[4] = {0}, sq[4] = {0};
  double T = 1e6 / sampleRate();
  auto step = [cal](bool up) { if (cal) { calBoth(up); return true; } return muxSet(up ? 3 : 2); };
  if (!step(false) || !waitSamples(wr + VT_WIN + VT_MEAN + VT_BEFORE)) return false;
  for (int e = 0; e < VT_EDGES; e++) {
    uint32_t w0 = wr - VT_BEFORE;                 // der Sprung folgt sofort und liegt mitten im Fenster
    if (!step(!(e & 1)) || !waitSamples(w0 + VT_WIN + VT_MEAN + VT_BEFORE)) return false;
    Stats before, after;
    ringStats(w0 - VT_MEAN, VT_MEAN, before);
    ringStats(w0 + VT_WIN, VT_MEAN, after);
    double c0 = 0;
    for (int c = 0; c < channels; c++) {
      double a = before.mean[c], b = after.mean[c], s = 0;
      if (fabs(b - a) < 2000) return false;       // kein Sprung (2000 Zaehlwerte = 9 uV an der Bruecke)
      for (uint32_t i = 0; i < VT_WIN; i++) s += b - ring[(w0 + i) & (RING - 1)].ch[c];
      s /= b - a;
      if (c == 0) c0 = s;
      double off = (c0 - s) * T;
      if (!cal) off += (int32_t)(muxDone[c] - muxDone[0]) / (double)getCpuFrequencyMhz();
      sum[c] += off; sq[c] += off * off;
      o.step[c] += fabs(b - a) / VT_EDGES;
    }
  }
  for (int c = 0; c < channels; c++) {
    o.us[c] = sum[c] / VT_EDGES;
    o.sd[c] = sqrt(fmax(0.0, sq[c] / VT_EDGES - o.us[c] * o.us[c]));
  }
  return true;
}

static void cmdVersatzTest(bool cal) {
  int before = versatz;
  Offsets zero, shifted;
  int channels = cal ? 2 : 4;
  bool ok = setVersatz(1) && measureOffsets(cal, channels, zero);
  Serial.printf("versatztest quelle=%s rate_sps=%.1f kanten=%d\n", cal ? "kalibriersprung" : "pruefsignal", sampleRate(), VT_EDGES);
  for (int v = 2; ok && v <= channels; v += 2) {
    ok = setVersatz(v) && measureOffsets(cal, channels, shifted);
    for (int c = 1; ok && c < v; c++) {
      Serial.printf("  versatz=%d wandlerkanal=%d soll_us=%.3f ist_us=%.3f (ohne Versatz %.3f, Streuung %.3f) sprung_zu_kanal0=%.5f\n",
                    v, c, phaseUs(c, v, osr), shifted.us[c] - zero.us[c], zero.us[c], shifted.sd[c], shifted.step[c] / shifted.step[0]);
    }
  }
  calBoth(false);
  if (!cal) muxSet(0);
  setVersatz(before);
  statsReset();                                   // Registerzugriffe nicht als Verspaetung oder Statusfehler stehen lassen
  if (!ok) Serial.println(cal ? "  FEHLER: kein Sprung auf Kanal 1 und 2 (an J3 und J4 muss je ein Streifen oder 350 Ohm liegen)"
                              : "  FEHLER: das Pruefsignal kommt nicht an");
}

static void cmdDump() {
  if (!capLen) { Serial.println("keine Aufnahme"); return; }
  double rate = (double)ADC_CLK_HZ / 2.0 / capOsr;      // Einstellungen der Aufnahme, nicht die aktuellen
  double dt_us = 1e6 / rate;
  double pzLsb_mV = lsb_uV(capGainPiezo) * 1e-3;
  // Gemessene Dauer des Nachlaufs gegen seine Abtastungen. Takt des Wandlers und Uhr des ESP32 haengen am selben
  // Quarz: ist der Nachlauf um ganze Perioden laenger als seine Abtastungen, fehlen so viele, und die Zeitachse
  // stimmt nicht.
  double slip_us = (double)capOffEnd - (double)capOffStart;
  double rateIst = capPost ? capPost * 1e6 / (capPost * dt_us + slip_us) : 0.0;
  long lost = lround(slip_us / dt_us);                     // fehlende Abtastungen im Nachlauf
  // late (ueber 1,5 Perioden) ist nur ein Hinweis; nicht einwandfrei ist die Aufnahme erst ab 2 Perioden (late2)
  bool good = capLate2 == 0 && capBad == 0 && !regFault && lost == 0;
  Serial.printf("# bulltrace_lite v2 rate_sps=%.1f osr=%d gain=%d pzgain=%d piezo_cf_nF=%.0f samples=%u pre=%u vbat_V=%.2f"
                " versatz=%d versatz_us=%.3f wortbreite=%d rate_ist=%.1f verloren=%ld late=%u late2=%u rahmenfehler=%u register_fehler=%d fw=%s id=%s\n",
                rate, (int)capOsr, GAIN_BRIDGE, (int)capGainPiezo, PIEZO_CF_NF, (unsigned)capLen, (unsigned)capPre, vbat(),
                (int)capVersatz, phaseUs(1, capVersatz, capOsr), 8 * wordBytesFor(capOsr), rateIst, lost, (unsigned)capLate, (unsigned)capLate2, (unsigned)capBad, (int)regFault, FW_VERSION, boardId());
  if (!good) Serial.println("# WARNUNG: Aufnahme nicht einwandfrei (Abtastungen verloren, sehr spaet abgeholt oder fehlerhaft) - nicht auswerten");
  Serial.println("# t_us,kanal1_uV,kanal2_uV,bruecke_V,piezo_mV   (Rohwerte, Ruhepegel nicht abgezogen; Ladung in pC = -piezo_mV x piezo_cf_nF)");
  if (capVersatz == 2) Serial.println("# versetzte Kanaele: kanal2 gehoert zu t_us + versatz_us, alle anderen Spalten zu t_us");
  for (uint32_t i = 0; i < capLen; i++) {
    const Sample &s = cap[i];
    Serial.printf("%.1f,%.2f,%.2f,%.4f,%.4f\n", ((double)i - capPre) * dt_us, s.ch[0] * lsb_uV(GAIN_BRIDGE),
                  s.ch[1] * lsb_uV(GAIN_BRIDGE), excVolts(s.ch[2]), s.ch[3] * pzLsb_mV);
  }
  Serial.println("# ende");
}

static const char HELP[] = "Befehle: status, selftest, cal 1|2, rate 15|31|62, versatz 1|2, versatztest [cal], thr <uV>, pzgain <n>, pzthr <mV>, arm, disarm, dump;"
                           " Fehlersuche: raw, reg, init, perf";

// Zahl aus dem Argument lesen; false, wenn dort keine vollstaendige Zahl steht
static bool parseNumber(const String &arg, double &value) {
  if (!arg.length()) return false;
  char *end;
  value = strtod(arg.c_str(), &end);
  return *end == 0 && isfinite(value);
}

static void handle(String line) {
  waitCapture();
  line.trim();
  if (!line.length()) return;
  // Befehlswort und Argument trennen: nur das genaue Wort gilt ("threshold" ist nicht "thr")
  int sp = line.indexOf(' ');
  String cmd = sp < 0 ? line : line.substring(0, sp);
  String arg = sp < 0 ? String() : line.substring(sp + 1);
  arg.trim();
  double v = 0;
  bool hasValue = parseNumber(arg, v);
  bool busy = armed;
  [[maybe_unused]] const char *NO_ADC = "im Zeittest nicht vorhanden (kein Wandler)";
  const char *BUSY = "nicht moeglich, solange scharf (erst 'disarm')";

  if (cmd == "status" && !arg.length()) cmdStatus();
  else if (cmd == "selftest" && !arg.length()) cmdSelftest();
  else if (cmd == "cal") {
    if (!hasValue || (v != 1 && v != 2)) Serial.println("cal 1 oder cal 2");
    else if (busy) Serial.println(BUSY);
    else cmdCal((int)v);
  } else if (cmd == "rate") {
    if (!hasValue || (v != 15 && v != 31 && v != 62)) Serial.println("rate 15, 31 oder 62");
    else if (busy) Serial.println(BUSY);
    else {
      pendingOsr = v == 62 ? 64 : v == 15 ? 256 : 128;
      delay(50);
      statsReset();
      cmdStatus();
    }
  } else if (cmd == "versatz") {
    if (!hasValue || (v != 1 && v != 2)) Serial.println("versatz 1 oder 2");
    else if (busy) Serial.println(BUSY);
    else { setVersatz((int)v); statsReset(); cmdStatus(); }
  } else if (cmd == "versatztest") {
#ifdef DRDY_EMULATION
    Serial.println(NO_ADC); return;
#endif
    if (arg.length() && arg != "cal") Serial.println("versatztest oder versatztest cal");
    else if (busy) Serial.println(BUSY);
    else cmdVersatzTest(arg == "cal");
  } else if (cmd == "thr") {
    // Messbereich bei Verstaerkung 32: +/-37500 uV
    if (!hasValue || v < 5 || v > 30000) Serial.println("thr <uV>: 5 bis 30000");
    else { threshold_uV = v; thresholdsUpdate(); cmdStatus(); }
  } else if (cmd == "pzthr") {
    double maxPz = 1000.0 / gainPiezo;            // Messbereich +/-1200 mV / Verstaerkung
    if (!hasValue || v < 0 || v > maxPz) Serial.printf("pzthr <mV>: 0 (aus) bis %.0f bei dieser Verstaerkung\n", maxPz);
    else { pzThreshold_mV = v; thresholdsUpdate(); cmdStatus(); }
  } else if (cmd == "pzgain") {
    int g = hasValue ? (int)v : 0;
    if (g != v || g < 1 || g > 128 || (g & (g - 1))) Serial.println("pzgain 1, 2, 4, 8, 16, 32, 64 oder 128");
    else if (busy) Serial.println(BUSY);
    else {
      if (pzThreshold_mV > 1000.0 / g) { pzThreshold_mV = 0; Serial.println("pzthr passt nicht mehr in den Messbereich und ist jetzt aus"); }
      pendingGain = g;
      delay(50);
      statsReset();
      cmdStatus();
    }
  }
  else if (cmd == "arm" && !arg.length()) { capReady = false; armed = true; Serial.println("scharf"); }
  else if (cmd == "disarm" && !arg.length()) { armed = false; Serial.println("entschaerft"); }
  else if (cmd == "dump" && !arg.length()) { if (busy) Serial.println(BUSY); else cmdDump(); }
  else if (cmd == "perf" && !arg.length()) {
    statsReset();
    uint32_t n0 = statSamples;
    int64_t t0 = esp_timer_get_time();
    delay(1000);
    uint32_t n1 = statSamples;
    int64_t t1 = esp_timer_get_time();
    uint32_t n = perfN, fs = perfFrameSum, fm = perfFrameMax, ps = perfProcSum, pm = perfProcMax;
    double mhz = getCpuFrequencyMhz();
    if (!n) { Serial.println("keine Abtastungen"); return; }
    Serial.printf("perf rate_soll=%.1f rate_ist=%.1f rahmen_us=%.2f (max %.2f) rest_us=%.2f (max %.2f) spi_fast=%d\n",
                  sampleRate(), (n1 - n0) * 1e6 / (double)(t1 - t0), fs / mhz / n, fm / mhz, ps / mhz / n, pm / mhz, SPI_FAST);
    Serial.printf("  abstaende: ueber_1,5_perioden=%u davon ueber_2=%u ueber_3=%u max_us=%u crc_fehler=%u status_fehler=%u\n",
                  (unsigned)statLate, (unsigned)(statGap2 + statGap3), (unsigned)statGap3, (unsigned)statMaxGap,
                  (unsigned)statCrc, (unsigned)statStatus);
  }
  else if ((cmd == "raw" || cmd == "reg" || cmd == "init") && !arg.length()) {
    if (busy) { Serial.println(BUSY); return; }
#ifdef DRDY_EMULATION
    if (cmd != "raw") { Serial.println(NO_ADC); return; }
#endif
    dbgN = 0;
    dbgReq = cmd == "raw" ? 1 : cmd == "reg" ? 2 : 3;
    for (int i = 0; i < 200 && dbgReq; i++) delay(5);
    if (dbgReq) {
      dbgReq = 0;
      Serial.println(cmd == "raw" ? "es kommen keine Abtastungen ('reg' zeigt, ob der Wandler antwortet)"
                                  : "keine Antwort vom Aufnahme-Task");
      return;
    }
    if (cmd == "raw") {
      for (int f = 0; f < DBG_FRAMES; f++) {
        int wb = wordBytes;
        for (int b = 0; b < WORDS * wb; b++) Serial.printf("%02X%s", dbgBuf[f][b], b % wb == wb - 1 ? " " : "");
        Serial.printf(" crc_soll=%04X\n", crc16(dbgBuf[f], (WORDS - 1) * wb));
      }
    } else if (cmd == "reg") {
      Serial.printf("reg id=%04X status=%04X mode=%04X clock=%04X gain=%04X ch1_cfg=%04X   (spi mode=%d hz=%d taktregister=%08X bits=%u indelay=%d cspre=%d resetwait=%d)\n",
                    dbgReg[0], dbgReg[1], dbgReg[2], dbgReg[3], dbgReg[4], dbgReg[5], SPI_MODE, (int)(APB_HZ / SPI_DIVIDER),
                    (unsigned)GPSPI2.clock.val, (unsigned)GPSPI2.ms_dlen.ms_data_bitlen + 1, spiInDelay, SPI_CSPRE, RESET_WAIT_MS);
    } else {
      statsReset();
      cmdStatus();
    }
  }
  else Serial.println(HELP);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_ANA_EN, OUTPUT); digitalWrite(PIN_ANA_EN, HIGH);   // Analogversorgung ein
  pinMode(PIN_RST, OUTPUT); digitalWrite(PIN_RST, HIGH);
  pinMode(PIN_CAL1, OUTPUT); digitalWrite(PIN_CAL1, LOW);
  pinMode(PIN_CAL2, OUTPUT); digitalWrite(PIN_CAL2, LOW);
  pinMode(PIN_LED_A, OUTPUT); pinMode(PIN_LED_B, OUTPUT);
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  delay(1500);                                    // Zeit, die serielle Verbindung zu oeffnen

  // Takt fuer den Wandler: 8 MHz Rechteck, muss dauernd laufen - kein Light-Sleep.
  // Quelle 80 MHz (APB), 1 Bit Aufloesung: Teiler 5, dann halbiert -> genau 62,5 ns hoch / 62,5 ns tief.
  // Die Voreinstellung des Arduino-Kerns (40-MHz-Quarz) ergaebe 50/75 ns, das ist die Grenze des Datenblatts
  // (mind. 49 ns, Tastgrad 40-60 %, Abschnitt 6.3/6.6).
  clkOk = ledcSetClockSource(LEDC_USE_APB_CLK);
  clkOk = pwmStart(PIN_CLK, PWM_CH_CLK, ADC_CLK_HZ, 1, 1) && clkOk;
  if (!clkOk) Serial.println("# FEHLER: der 8-MHz-Takt fuer den Wandler liess sich nicht einstellen");

  spi_bus_config_t bus = {};
  bus.mosi_io_num = PIN_MOSI; bus.miso_io_num = PIN_MISO; bus.sclk_io_num = PIN_SCK;
  bus.quadwp_io_num = -1; bus.quadhd_io_num = -1;
  spi_bus_initialize(SPI2_HOST, &bus, SPI_DMA_DISABLED);
  spi_device_interface_config_t dev = {};
  dev.mode = SPI_MODE;                            // 1: CPOL = 0, CPHA = 1
  dev.clock_speed_hz = APB_HZ / SPI_DIVIDER;      // der Treiber stellt den Takt ein, frameFast() benutzt ihn weiter
  dev.spics_io_num = PIN_CS;
  // CS eine Bitdauer vor dem ersten Takt. Ohne das zieht der ESP32 in Modus 1 CS gleichzeitig mit der ersten
  // Taktflanke; der Wandler braucht mind. 16 ns davor (Datenblatt 6.6) und verpasst sonst den ersten Takt:
  // alle gelesenen Worte um ein Bit versetzt, kein Befehl kommt an (am Aufbau gefunden, 27.11.2026).
  dev.cs_ena_pretrans = SPI_CSPRE;
  dev.queue_size = 1;
  // Der Wandler gibt seine Daten bis zu 20 ns nach der Taktflanke aus (Datenblatt 6.7); bis zur Abtastflanke bleiben
  // bei 11,43 MHz mindestens 37,5 ns. Die Angabe dient dem Treiber nur zur Pruefung, auf dem ESP32-S3 verschiebt sie
  // nichts. Zeigt der Selbsttest crc_fehler, einen groesseren der sauberen Teiler waehlen (SPI_DIVIDER).
  dev.input_delay_ns = SPI_INDELAY;
  if (spi_bus_add_device(SPI2_HOST, &dev, &adc) != ESP_OK) {
    dev.input_delay_ns = 0;
    if (spi_bus_add_device(SPI2_HOST, &dev, &adc) != ESP_OK) { Serial.println("# FEHLER: SPI"); while (true) delay(1000); }
    Serial.println("# Hinweis: der Treiber lehnt den Laufzeitausgleich ab, SPI laeuft ohne (input_delay_ns = 0)");
  }
  spiInDelay = dev.input_delay_ns;

  ring = (Sample *)ps_malloc(sizeof(Sample) * RING);
  cap = (Sample *)ps_malloc(sizeof(Sample) * CAP_MAX);
  if (!ring || !cap) { Serial.println("# FEHLER: kein Speicher (PSRAM)"); while (true) delay(1000); }

  crcInit();
  thresholdsUpdate();
  rateUpdate();
  bool ok = sourceBegin() && clkOk;
  digitalWrite(PIN_LED_B, ok ? LOW : HIGH);       // rot = Wandler antwortet nicht
  disableCore0WDT();                              // der Aufnahme-Task belegt Kern 0 vollstaendig
  xTaskCreatePinnedToCore(acqTask, "acq", 8192, nullptr, configMAX_PRIORITIES - 1, nullptr, 0);
  delay(200);                                     // der Task setzt die Ruhepegel selbst
  statsReset();
  Serial.print("# BullTrace Lite bereit. ");
  Serial.println(HELP);
}

void loop() {
  static String line;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') { handle(line); line = ""; }
    else line += c;
  }
  if (digitalRead(PIN_BUTTON) == LOW && !armed) { capReady = false; armed = true; Serial.println("scharf (Taster)"); delay(300); }
  digitalWrite(PIN_LED_A, armed ? HIGH : LOW);    // gruen = scharf
  if (capReady) { capReady = false; cmdDump(); }
  delay(5);
}
