// BullTrace Lite – Firmware, erste Fassung. Uebersetzt, aber auf Hardware noch nicht gelaufen.
//
// Aufgabe: ADS131M04 dauernd auslesen (Ringpuffer), bei einem Dehnungsimpuls auf Kanal 0 ausloesen,
// Vor- und Nachlauf sichern und als Text ueber USB ausgeben. Dazu Selbsttest und Kalibriersprung.
// Wandlerkanaele: 0/1 = Messstreifen 1/2, 2 = Brueckenspeisung 1, 3 = Piezofolie (Ladungsverstaerker, 100 nF).
//
// Befehle ueber die serielle USB-Schnittstelle (eine Zeile, Enter):
//   status            Zustand, Abtastrate, Akku
//   selftest          Rauschen, Ruhepegel, Brueckenspannungen, Taktung
//   cal 1 | cal 2     Kalibriersprung auf Kanal 1 / 2 messen
//   rate 15|31|62     Abtastrate in kSPS (15,6 / 31,25 / 62,5)
//   thr <uV>          Ausloeseschwelle in Mikrovolt an der Bruecke (Standard 100)
//   pzgain <n>        Verstaerkung des Piezokanals: 1, 2, 4, 8, 16, 32, 64 oder 128 (Standard 1: ca. -1,0 ... +1,2 V)
//   pzthr <mV>        zusaetzlich auf den Piezokanal ausloesen, Schwelle in Millivolt (0 = aus, Standard)
//   arm               scharf schalten; nach dem Schuss wird die Aufnahme ausgegeben
//   dump              letzte Aufnahme noch einmal ausgeben
//
// Zwei Bauarten (platformio.ini):
//   lite      normale Firmware fuer die Testplatine
//   zeittest  (-DDRDY_EMULATION) fuer ein nacktes ESP32-S3-DevKitC-1 ohne Wandler: GPIO17 erzeugt die
//             "Daten bereit"-Impulse, per Drahtbruecke an GPIO14. Der Selbsttest zeigt dann, ob der ESP32
//             jede Abtastung rechtzeitig abholt. Der Wandler wird in dieser Bauart nicht angesprochen.
//
// Registerwerte und Befehlscodes: Datenblatt ADS131M04 (TI SBAS890D), Tabellen 8-11, 8-17, 8-18.

#include <Arduino.h>
#include "driver/gpio.h"
#include "driver/spi_master.h"
#ifdef DRDY_EMULATION
#if ESP_ARDUINO_VERSION_MAJOR < 3
#error "Der Zeittest braucht Arduino-ESP32 ab Version 3 (Impulszaehler-Treiber)."
#endif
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
static const int GAIN_BRIDGE = 32;                // Kanal 0/1
static const double VREF = 1.2;                   // interne Referenz
static const double PIEZO_CF_NF = 100.0;          // C80; Ladung in pC = -Spannung in mV x 100
// 3k0 / 1k0 vor Kanal 2; der Wandlereingang (ca. 338 kOhm bei 8 MHz, Datenblatt 6.5) belastet den Teiler (750 Ohm) um 0,22 %
static const double EXC_DIVIDER = 4.0 * (1.0 + 750.0 / 338000.0);
static const uint16_t REG_ID = 0x00, REG_CLOCK = 0x03, REG_GAIN = 0x04;
static const int WORDS = 6, FRAME_BYTES = WORDS * 3;   // Status + 4 Kanaele + CRC, je 24 Bit

static spi_device_handle_t adc;
static volatile int osr = 128;                    // 64, 128 oder 256
static volatile int pendingOsr = 0;               // Umschaltwunsch; der Aufnahme-Task fuehrt ihn aus (ihm gehoert der SPI-Bus)
static volatile int gainPiezo = 1;                // Kanal 3
static volatile int pendingGain = 0;              // Umschaltwunsch wie pendingOsr

// ---- Ringpuffer und Aufnahme ----
struct Sample { int32_t ch[4]; };
static const uint32_t RING = 1u << 16;            // 65536 Abtastungen (ueber 2 s bei 31 kSPS)
static Sample *ring;
static volatile uint32_t wr = 0;                  // naechster Schreibindex (laeuft frei)
static const uint32_t CAP_MAX = 8192;
static Sample *cap;
static volatile uint32_t capLen = 0, capPre = 0;
static volatile int capOsr = 128, capGainPiezo = 1;   // Einstellungen zum Zeitpunkt der Aufnahme
static volatile bool armed = false, capReady = false;
static volatile double threshold_uV = 100.0;
static volatile double baseline = 0;              // gleitender Ruhepegel Kanal 0 (Zaehlwerte)
static volatile double pzThreshold_mV = 0.0;      // 0 = Piezokanal loest nicht aus
// Schwellen in Zaehlwerten, vorab berechnet (keine Gleitkomma-Divisionen je Abtastung); 0 = aus
static volatile int32_t thrCounts = 0, pzThrCounts = 0;
static volatile double pzBaseline = 0;            // gleitender Ruhepegel Kanal 3 (Zaehlwerte)
// Taktung: late = Abstand > 1,5 Abtastperioden; backlog/lost nur im Zeittest (dort exakt gezaehlt)
static volatile uint32_t statSamples = 0, statLate = 0, statMaxGap = 0, statBacklogMax = 0, statLost = 0;

static double sampleRate() { return (double)ADC_CLK_HZ / 2.0 / osr; }
static double lsb_uV(int gain) { return VREF * 1e6 / gain / 8388608.0; }

static void thresholdsUpdate() {
  thrCounts = (int32_t)(threshold_uV / lsb_uV(GAIN_BRIDGE));
  pzThrCounts = (int32_t)(pzThreshold_mV * 1000.0 / lsb_uV(gainPiezo));
}

static void statsReset() { statLate = 0; statMaxGap = 0; statBacklogMax = 0; statLost = 0; }

// ---- Rechtecksignal auf einem Pin; darf wiederholt mit neuer Frequenz aufgerufen werden ----
static void pwmStart(int pin, int channel, uint32_t hz, int bits, uint32_t duty) {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcDetach(pin);                                // ein bereits belegter Pin liesse sich sonst nicht neu einstellen
  ledcAttachChannel(pin, hz, bits, channel);
  ledcWrite(pin, duty);
#else
  ledcSetup(channel, hz, bits);
  ledcAttachPin(pin, channel);
  ledcWrite(channel, duty);
#endif
}

// ---- SPI-Rahmen ----
static void frame(const uint8_t *tx, uint8_t *rx) {
  spi_transaction_t t = {};
  t.length = FRAME_BYTES * 8;
  t.tx_buffer = tx;
  t.rx_buffer = rx;
  spi_device_polling_transmit(adc, &t);
}

[[maybe_unused]] static void writeReg(uint16_t addr, uint16_t value) {
  uint8_t tx[FRAME_BYTES] = {0}, rx[FRAME_BYTES];
  uint16_t cmd = 0x6000 | (addr << 7);            // WREG: 011a aaaa annn nnnn, n = 0 -> ein Register
  tx[0] = cmd >> 8; tx[1] = cmd & 0xFF;
  tx[3] = value >> 8; tx[4] = value & 0xFF;
  frame(tx, rx);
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

static inline int32_t word24(const uint8_t *p) {
  return ((int32_t)((uint32_t)p[0] << 24 | (uint32_t)p[1] << 16 | (uint32_t)p[2] << 8)) >> 8;
}

// ---- Quelle der Abtastungen: der Wandler oder (Zeittest) selbst erzeugte Impulse ----
// sourceBegin()  einmal beim Start, liefert false, wenn die Quelle nicht antwortet
// sourceRate()   Abtastrate gemaess osr einstellen (nur aus dem Aufnahme-Task nach dem Start)
// sourceWait()   blockiert, bis eine Abtastung abzuholen ist; liefert den Rueckstand weiterer wartender Abtastungen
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

static void sourceRate() {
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
  Serial.println("# Bewertet werden rate_ist, late, max_gap_us, rueckstand_max und verloren; die Messwerte sind bedeutungslos.");
  return true;
}

static inline uint32_t sourceWait() {
  uint32_t total;
  while ((total = edgesTotal()) == edgesHandled) { }
  edgesHandled++;
  return total - edgesHandled;
}

#else

static void sourceRate() {
  // CLOCK: alle vier Kanaele an, hochaufloesender Modus (PWR = 10b); OSR 128 = 000b, 256 = 001b, 64 = TBM-Bit
  uint16_t v = 0x0F02;
  if (osr == 256) v |= 1 << 2;
  if (osr == 64) v |= 1 << 5;
  writeReg(REG_CLOCK, v);
}

// GAIN: Kanal 0/1 Verstaerkung 32 (101b), Kanal 2 Verstaerkung 1, Kanal 3 (Bits 14:12) = log2(gainPiezo)
static void sourceGain() {
  int code = 0;
  while ((1 << code) < gainPiezo) code++;
  writeReg(REG_GAIN, 0x0055 | (code << 12));
}

static bool sourceBegin() {
  pinMode(PIN_DRDY, INPUT);
  digitalWrite(PIN_RST, LOW);
  delay(2);
  digitalWrite(PIN_RST, HIGH);
  delay(5);
  uint16_t id = readReg(REG_ID);
  sourceRate();
  sourceGain();
  Serial.printf("# ADC-Kennung 0x%04X (erwartet 0x24xx fuer ADS131M04)\n", id);
  return (id >> 8) == 0x24;
}

static inline uint32_t sourceWait() {
  while (gpio_get_level((gpio_num_t)PIN_DRDY)) { }      // die Leitung bleibt 0, bis der Rahmen abgeholt ist
  return 0;
}

#endif

// ---- Aufnahme-Task: laeuft allein auf Kern 0 und holt jede Abtastung ab ----
static void acqTask(void *) {
  uint8_t tx[FRAME_BYTES] = {0}, rx[FRAME_BYTES];
  spi_device_acquire_bus(adc, portMAX_DELAY);
  int64_t last = esp_timer_get_time();
  uint32_t over = 0, trigAt = 0;
  bool triggered = false;
  for (;;) {
    if (pendingOsr) { osr = pendingOsr; pendingOsr = 0; sourceRate(); last = esp_timer_get_time(); }
    if (pendingGain) {
      pzBaseline = pzBaseline * pendingGain / gainPiezo;
      gainPiezo = pendingGain; pendingGain = 0; sourceGain(); thresholdsUpdate(); last = esp_timer_get_time();
    }
    uint32_t backlog = sourceWait();
    frame(tx, rx);
    int64_t now = esp_timer_get_time();
    uint32_t gap = (uint32_t)(now - last);
    last = now;
    Sample s;
    for (int i = 0; i < 4; i++) s.ch[i] = word24(rx + 3 * (i + 1));
    uint32_t w = wr;
    ring[w & (RING - 1)] = s;
    wr = w + 1;

    statSamples = statSamples + 1;
    if (gap > statMaxGap) statMaxGap = gap;
    if (gap > (uint32_t)(1.5e6 / sampleRate())) statLate = statLate + 1;
    if (backlog > statBacklogMax) statBacklogMax = backlog;
    if (backlog >= 2) statLost = statLost + 1;    // der Wandler puffert nur zwei Abtastungen (Datenblatt 8.5)

    int32_t dev = abs(s.ch[0] - (int32_t)baseline);
    int32_t pzDev = abs(s.ch[3] - (int32_t)pzBaseline);
    int32_t pzThr = pzThrCounts;
    if (!triggered) {
      bool hit = dev > thrCounts || (pzThr > 0 && pzDev > pzThr);
      if (armed && hit) {
        if (++over >= 3) { triggered = true; trigAt = w; }
      } else {
        over = 0;
        baseline = baseline + ((double)s.ch[0] - baseline) * (1.0 / 2048.0);   // Ruhepegel nur nachfuehren, solange nichts passiert
        pzBaseline = pzBaseline + ((double)s.ch[3] - pzBaseline) * (1.0 / 2048.0);
      }
    } else {
      uint32_t post = (uint32_t)(0.060 * sampleRate());      // 60 ms Nachlauf
      uint32_t pre = (uint32_t)(0.020 * sampleRate());       // 20 ms Vorlauf
      if (pre + post > CAP_MAX) { pre = CAP_MAX / 4; post = CAP_MAX - pre; }
      if (w - trigAt >= post) {
        uint32_t start = trigAt - pre;
        for (uint32_t i = 0; i < pre + post; i++) cap[i] = ring[(start + i) & (RING - 1)];
        capPre = pre;
        capOsr = osr;
        capGainPiezo = gainPiezo;
        capLen = pre + post;
        capReady = true;
        armed = false;
        triggered = false;
        over = 0;
      }
    }
  }
}

// ---- Hilfen fuer die Befehle ----
struct Stats { double mean[4], rms[4]; };

// Mittelwert und Streuung ueber n neue Abtastungen. Liefert false, wenn keine Abtastungen kommen.
static bool measure(uint32_t n, Stats &st) {
  st = {};
  uint32_t start = wr, seen = wr;
  uint32_t idleSince = millis();
  while (wr - start < n) {
    delay(1);
    if (wr != seen) { seen = wr; idleSince = millis(); }
    else if (millis() - idleSince > 2000) {
      Serial.println("FEHLER: es kommen keine Abtastungen (Wandler antwortet nicht bzw. im Zeittest fehlt die Drahtbruecke GPIO17 -> GPIO14)");
      return false;
    }
  }
  double sum[4] = {0}, sq[4] = {0};
  for (uint32_t i = 0; i < n; i++) {
    const Sample &s = ring[(start + i) & (RING - 1)];
    for (int c = 0; c < 4; c++) { sum[c] += s.ch[c]; sq[c] += (double)s.ch[c] * s.ch[c]; }
  }
  for (int c = 0; c < 4; c++) {
    st.mean[c] = sum[c] / n;
    st.rms[c] = sqrt(fmax(0.0, sq[c] / n - st.mean[c] * st.mean[c]));
  }
  return true;
}

static double excVolts(double counts) { return counts * lsb_uV(1) * 1e-6 * EXC_DIVIDER; }
static double vbat() { return analogReadMilliVolts(PIN_VBAT) * 2e-3; }
static double piezo_mV(double counts) { return counts * lsb_uV(gainPiezo) * 1e-3; }

static void cmdStatus() {
  Serial.printf("rate_sps=%.1f osr=%d armed=%d threshold_uV=%.0f pzgain=%d pzthr_mV=%.1f vbat_V=%.2f samples=%u late=%u max_gap_us=%u\n",
                sampleRate(), (int)osr, (int)armed, (double)threshold_uV, (int)gainPiezo, (double)pzThreshold_mV, vbat(),
                (unsigned)statSamples, (unsigned)statLate, (unsigned)statMaxGap);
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
  // Die Speisung von Bruecke 2 wird nicht gemessen; sie traegt dieselbe Last (R38/R39) und weicht nur durch
  // Bauteiltoleranzen ab (ca. 0,2 %)
  double exc = excVolts(st.mean[2]);
  for (int c = 0; c < 2; c++) {
    Serial.printf("  kanal%d ruhe_uV=%.1f rauschen_uV=%.2f bruecke_V=%.4f abgleich_ppm=%.0f\n", c + 1,
                  st.mean[c] * lsb_uV(GAIN_BRIDGE), st.rms[c] * lsb_uV(GAIN_BRIDGE), exc,
                  exc > 0.1 ? st.mean[c] * lsb_uV(GAIN_BRIDGE) / exc : 0.0);
  }
  Serial.printf("  piezo ruhe_mV=%.3f rauschen_uV=%.1f verstaerkung=%d\n", piezo_mV(st.mean[3]), st.rms[3] * lsb_uV(gainPiezo), (int)gainPiezo);
  Serial.println("  erwartet: rauschen ca. 3,4 uV (31 kSPS) / 5,6 uV (62 kSPS), bruecke ca. 1,9 V, late = 0");
  Serial.println("  piezo: ruhe wenige mV, rauschen ca. 21 uV (Verstaerkung 1, 31 kSPS)");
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

static void cmdDump() {
  if (!capLen) { Serial.println("keine Aufnahme"); return; }
  double rate = (double)ADC_CLK_HZ / 2.0 / capOsr;      // Einstellungen der Aufnahme, nicht die aktuellen
  double dt_us = 1e6 / rate;
  double pzLsb_mV = lsb_uV(capGainPiezo) * 1e-3;
  Serial.printf("# bulltrace_lite v1 rate_sps=%.1f osr=%d gain=%d pzgain=%d piezo_cf_nF=%.0f samples=%u pre=%u vbat_V=%.2f\n",
                rate, (int)capOsr, GAIN_BRIDGE, (int)capGainPiezo, PIEZO_CF_NF, (unsigned)capLen, (unsigned)capPre, vbat());
  Serial.println("# t_us,kanal1_uV,kanal2_uV,bruecke_V,piezo_mV   (Rohwerte, Ruhepegel nicht abgezogen; Ladung in pC = -piezo_mV x piezo_cf_nF)");
  for (uint32_t i = 0; i < capLen; i++) {
    const Sample &s = cap[i];
    Serial.printf("%.1f,%.2f,%.2f,%.4f,%.4f\n", ((double)i - capPre) * dt_us, s.ch[0] * lsb_uV(GAIN_BRIDGE),
                  s.ch[1] * lsb_uV(GAIN_BRIDGE), excVolts(s.ch[2]), s.ch[3] * pzLsb_mV);
  }
  Serial.println("# ende");
}

static void handle(String line) {
  line.trim();
  if (line == "status") cmdStatus();
  else if (line == "selftest") cmdSelftest();
  else if (line.startsWith("cal")) cmdCal(line.substring(3).toInt());
  else if (line.startsWith("rate")) {
    int r = line.substring(4).toInt();
    pendingOsr = r == 62 ? 64 : r == 15 ? 256 : 128;
    delay(50);
    statsReset();
    cmdStatus();
  } else if (line.startsWith("thr")) { threshold_uV = line.substring(3).toFloat(); thresholdsUpdate(); cmdStatus(); }
  else if (line.startsWith("pzthr")) { pzThreshold_mV = line.substring(5).toFloat(); thresholdsUpdate(); cmdStatus(); }
  else if (line.startsWith("pzgain")) {
    int g = line.substring(6).toInt();
    if (g < 1 || g > 128 || (g & (g - 1))) { Serial.println("pzgain 1, 2, 4, 8, 16, 32, 64 oder 128"); return; }
    if (armed) { Serial.println("nicht waehrend scharf"); return; }
    pendingGain = g;
    delay(50);
    cmdStatus();
  }
  else if (line == "arm") { capReady = false; armed = true; Serial.println("scharf"); }
  else if (line == "dump") cmdDump();
  else if (line.length()) Serial.println("Befehle: status, selftest, cal 1|2, rate 15|31|62, thr <uV>, pzgain <n>, pzthr <mV>, arm, dump");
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

  // Takt fuer den Wandler: 8 MHz Rechteck (80 MHz / 10, ganzzahlig geteilt), muss dauernd laufen - kein Light-Sleep
  pwmStart(PIN_CLK, PWM_CH_CLK, ADC_CLK_HZ, 2, 2);

  spi_bus_config_t bus = {};
  bus.mosi_io_num = PIN_MOSI; bus.miso_io_num = PIN_MISO; bus.sclk_io_num = PIN_SCK;
  bus.quadwp_io_num = -1; bus.quadhd_io_num = -1;
  spi_bus_initialize(SPI2_HOST, &bus, SPI_DMA_DISABLED);
  spi_device_interface_config_t dev = {};
  dev.mode = 1;                                   // CPOL = 0, CPHA = 1
  dev.clock_speed_hz = 20000000;                  // Rahmen von 144 Bit in 7 us
  dev.spics_io_num = PIN_CS;
  dev.queue_size = 1;
  spi_bus_add_device(SPI2_HOST, &dev, &adc);

  ring = (Sample *)ps_malloc(sizeof(Sample) * RING);
  cap = (Sample *)ps_malloc(sizeof(Sample) * CAP_MAX);
  if (!ring || !cap) { Serial.println("# FEHLER: kein Speicher (PSRAM)"); while (true) delay(1000); }

  thresholdsUpdate();
  bool ok = sourceBegin();
  digitalWrite(PIN_LED_B, ok ? LOW : HIGH);       // rot = Wandler antwortet nicht
  disableCore0WDT();                              // der Aufnahme-Task belegt Kern 0 vollstaendig
  xTaskCreatePinnedToCore(acqTask, "acq", 8192, nullptr, configMAX_PRIORITIES - 1, nullptr, 0);
  delay(200);
  Stats st;
  if (measure(2048, st)) { baseline = st.mean[0]; pzBaseline = st.mean[3]; }
  Serial.println("# BullTrace Lite bereit. Befehle: status, selftest, cal 1|2, rate 15|31|62, thr <uV>, pzgain <n>, pzthr <mV>, arm, dump");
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
