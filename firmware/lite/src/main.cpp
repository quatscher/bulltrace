// BullTrace Lite – Firmware, erste Fassung (ungetestet: es gibt noch keine Hardware).
//
// Aufgabe: ADS131M04 dauernd auslesen (Ringpuffer), bei einem Dehnungsimpuls auf Kanal 0 ausloesen,
// Vor- und Nachlauf sichern und als Text ueber USB ausgeben. Dazu Selbsttest und Kalibriersprung.
//
// Befehle ueber die serielle USB-Schnittstelle (eine Zeile, Enter):
//   status            Zustand, Abtastrate, Akku
//   selftest          Rauschen, Ruhepegel, Brueckenspannungen, Taktung
//   cal 1 | cal 2     Kalibriersprung auf Kanal 1 / 2 messen
//   rate 15|31|62     Abtastrate in kSPS (15,6 / 31,25 / 62,5)
//   thr <uV>          Ausloeseschwelle in Mikrovolt an der Bruecke (Standard 100)
//   arm               scharf schalten; nach dem Schuss wird die Aufnahme ausgegeben
//   dump              letzte Aufnahme noch einmal ausgeben
//
// Registerwerte und Befehlscodes: Datenblatt ADS131M04 (TI SBAS890D), Tabellen 8-11, 8-17, 8-18.

#include <Arduino.h>
#include "driver/gpio.h"
#include "driver/spi_master.h"

// ---- Anschluesse (siehe gen/design_lite.py) ----
static const int PIN_CS = 10, PIN_MOSI = 11, PIN_SCK = 12, PIN_MISO = 13, PIN_DRDY = 14;
static const int PIN_CLK = 9, PIN_RST = 8, PIN_CAL1 = 4, PIN_CAL2 = 5;
static const int PIN_LED_A = 6, PIN_LED_B = 7, PIN_BUTTON = 15, PIN_VBAT = 1;
static const int PIN_EMU = 17;                    // nur im Zeittest: erzeugt die "Daten bereit"-Impulse
static const int PIN_ANA_EN = 16;                 // schaltet den 3,0-V-Analogregler (Bruecken + Wandler) ein

// ---- Wandler ----
static const uint32_t ADC_CLK_HZ = 8000000;       // vom ESP32 erzeugt (Nennwert des Chips: 8,192 MHz)
static const int GAIN_BRIDGE = 32;                // Kanal 0/1
static const double VREF = 1.2;                   // interne Referenz
// 3k0 / 1k0 vor Kanal 2/3; der Wandlereingang (ca. 338 kOhm bei 8 MHz, Datenblatt 6.5) belastet den Teiler (750 Ohm) um 0,22 %
static const double EXC_DIVIDER = 4.0 * (1.0 + 750.0 / 338000.0);
static const uint16_t REG_ID = 0x00, REG_CLOCK = 0x03, REG_GAIN = 0x04;
static const int WORDS = 6, FRAME_BYTES = WORDS * 3;   // Status + 4 Kanaele + CRC, je 24 Bit

static spi_device_handle_t adc;
static volatile int osr = 128;                    // 64, 128 oder 256
static volatile int pendingOsr = 0;               // Umschaltwunsch; der Aufnahme-Task fuehrt ihn aus (ihm gehoert der SPI-Bus)

// ---- Ringpuffer und Aufnahme ----
struct Sample { int32_t ch[4]; };
static const uint32_t RING = 1u << 16;            // 65536 Abtastungen (ueber 2 s bei 31 kSPS)
static Sample *ring;
static volatile uint32_t wr = 0;                  // naechster Schreibindex (laeuft frei)
static const uint32_t CAP_MAX = 8192;
static Sample *cap;
static volatile uint32_t capLen = 0, capPre = 0;
static volatile bool armed = false, capReady = false;
static volatile double threshold_uV = 100.0;
static volatile double baseline = 0;              // gleitender Ruhepegel Kanal 0 (Zaehlwerte)
static volatile uint32_t statSamples = 0, statLate = 0, statMaxGap = 0;

static double sampleRate() { return (double)ADC_CLK_HZ / 2.0 / osr; }
static double lsb_uV(int gain) { return VREF * 1e6 / gain / 8388608.0; }

// ---- SPI-Rahmen ----
static void frame(const uint8_t *tx, uint8_t *rx) {
  spi_transaction_t t = {};
  t.length = FRAME_BYTES * 8;
  t.tx_buffer = tx;
  t.rx_buffer = rx;
  spi_device_polling_transmit(adc, &t);
}

static void writeReg(uint16_t addr, uint16_t value) {
  uint8_t tx[FRAME_BYTES] = {0}, rx[FRAME_BYTES];
  uint16_t cmd = 0x6000 | (addr << 7);            // WREG: 011a aaaa annn nnnn, n = 0 -> ein Register
  tx[0] = cmd >> 8; tx[1] = cmd & 0xFF;
  tx[3] = value >> 8; tx[4] = value & 0xFF;
  frame(tx, rx);
}

static uint16_t readReg(uint16_t addr) {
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

#ifdef DRDY_EMULATION
static void emuRate() {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(PIN_EMU, (uint32_t)sampleRate(), 8);
  ledcWrite(PIN_EMU, 128);
#else
  ledcSetup(1, (uint32_t)sampleRate(), 8);
  ledcAttachPin(PIN_EMU, 1);
  ledcWrite(1, 128);
#endif
}
#endif

static void applyRate() {
#ifdef DRDY_EMULATION
  emuRate();
#endif
  // CLOCK: alle vier Kanaele an, hochaufloesender Modus (PWR = 10b); OSR 128 = 000b, 256 = 001b, 64 = TBM-Bit
  uint16_t v = 0x0F02;
  if (osr == 256) v |= 1 << 2;
  if (osr == 64) v |= 1 << 5;
  writeReg(REG_CLOCK, v);
}

static bool adcInit() {
  digitalWrite(PIN_RST, LOW);
  delay(2);
  digitalWrite(PIN_RST, HIGH);
  delay(5);
  uint16_t id = readReg(REG_ID);
  applyRate();
  writeReg(REG_GAIN, 0x0055);                     // Kanal 0/1: Verstaerkung 32 (101b), Kanal 2/3: 1
  Serial.printf("# ADC-Kennung 0x%04X (erwartet 0x24xx fuer ADS131M04)\n", id);
  return (id >> 8) == 0x24;
}

// ---- Aufnahme-Task: laeuft allein auf Kern 0 und holt jede Abtastung ab ----
static void acqTask(void *) {
  uint8_t tx[FRAME_BYTES] = {0}, rx[FRAME_BYTES];
  spi_device_acquire_bus(adc, portMAX_DELAY);
  int64_t last = esp_timer_get_time();
  uint32_t over = 0, trigAt = 0;
  bool triggered = false;
  for (;;) {
    if (pendingOsr) { osr = pendingOsr; pendingOsr = 0; applyRate(); last = esp_timer_get_time(); }
#ifdef DRDY_EMULATION
    // Zeittest ohne Wandler: Rechtecksignal von PIN_EMU, eine Abtastung je fallender Flanke
    while (!gpio_get_level((gpio_num_t)PIN_DRDY)) { }
#endif
    while (gpio_get_level((gpio_num_t)PIN_DRDY)) { }      // auf "Daten bereit" warten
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

    double dev = fabs((double)s.ch[0] - baseline);
    if (!triggered) {
      if (armed && dev > threshold_uV / lsb_uV(GAIN_BRIDGE)) {
        if (++over >= 3) { triggered = true; trigAt = w; }
      } else {
        over = 0;
        baseline += ((double)s.ch[0] - baseline) / 2048.0;   // Ruhepegel nur nachfuehren, solange nichts passiert
      }
    } else {
      uint32_t post = (uint32_t)(0.060 * sampleRate());      // 60 ms Nachlauf
      uint32_t pre = (uint32_t)(0.020 * sampleRate());       // 20 ms Vorlauf
      if (pre + post > CAP_MAX) { pre = CAP_MAX / 4; post = CAP_MAX - pre; }
      if (w - trigAt >= post) {
        uint32_t start = trigAt - pre;
        for (uint32_t i = 0; i < pre + post; i++) cap[i] = ring[(start + i) & (RING - 1)];
        capPre = pre;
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

static Stats measure(uint32_t n) {
  Stats st = {};
  uint32_t start = wr;
  while (wr - start < n) delay(1);
  double sum[4] = {0}, sq[4] = {0};
  for (uint32_t i = 0; i < n; i++) {
    const Sample &s = ring[(start + i) & (RING - 1)];
    for (int c = 0; c < 4; c++) { sum[c] += s.ch[c]; sq[c] += (double)s.ch[c] * s.ch[c]; }
  }
  for (int c = 0; c < 4; c++) {
    st.mean[c] = sum[c] / n;
    st.rms[c] = sqrt(fmax(0.0, sq[c] / n - st.mean[c] * st.mean[c]));
  }
  return st;
}

static double excVolts(double counts) { return counts * lsb_uV(1) * 1e-6 * EXC_DIVIDER; }
static double vbat() { return analogReadMilliVolts(PIN_VBAT) * 2e-3; }

static void cmdStatus() {
  Serial.printf("rate_sps=%.1f osr=%d armed=%d threshold_uV=%.0f vbat_V=%.2f samples=%u late=%u max_gap_us=%u\n",
                sampleRate(), (int)osr, (int)armed, (double)threshold_uV, vbat(), (unsigned)statSamples, (unsigned)statLate, (unsigned)statMaxGap);
}

static void cmdSelftest() {
  statLate = 0; statMaxGap = 0;
  uint32_t n0 = statSamples;
  int64_t t0 = esp_timer_get_time();
  Stats st = measure((uint32_t)sampleRate() / 2);
  double measured = (statSamples - n0) * 1e6 / (double)(esp_timer_get_time() - t0);
  Serial.printf("selftest rate_soll=%.1f rate_ist=%.1f late=%u max_gap_us=%u vbat_V=%.2f\n",
                sampleRate(), measured, (unsigned)statLate, (unsigned)statMaxGap, vbat());
  for (int c = 0; c < 2; c++) {
    double exc = excVolts(st.mean[2 + c]);
    Serial.printf("  kanal%d ruhe_uV=%.1f rauschen_uV=%.2f bruecke_V=%.4f abgleich_ppm=%.0f\n", c + 1,
                  st.mean[c] * lsb_uV(GAIN_BRIDGE), st.rms[c] * lsb_uV(GAIN_BRIDGE), exc,
                  exc > 0.1 ? st.mean[c] * lsb_uV(GAIN_BRIDGE) / exc : 0.0);
  }
  Serial.println("  erwartet: rauschen ca. 3,4 uV (31 kSPS) / 5,6 uV (62 kSPS), bruecke ca. 1,9 V, late = 0");
}

static void cmdCal(int n) {
  if (n < 1 || n > 2) { Serial.println("cal 1 oder cal 2"); return; }
  int pin = n == 1 ? PIN_CAL1 : PIN_CAL2;
  Stats a = measure(2048);
  digitalWrite(pin, HIGH);
  delay(20);
  Stats b = measure(2048);
  digitalWrite(pin, LOW);
  double step_uV = (b.mean[n - 1] - a.mean[n - 1]) * lsb_uV(GAIN_BRIDGE);
  double exc = excVolts(a.mean[1 + n]);
  double ratio = exc > 0.1 ? step_uV * 1e-6 / exc : 0;
  // 100k parallel zu 350R: 348,779 / 698,779 - 0,5 = -8,73e-4 der Brueckenspannung
  Serial.printf("cal kanal=%d sprung_uV=%.1f bruecke_V=%.4f verhaeltnis=%.6f soll=-0.000873 abweichung_prozent=%.2f\n",
                n, step_uV, exc, ratio, ratio != 0 ? (ratio / -0.000873 - 1.0) * 100.0 : 0.0);
}

static void cmdDump() {
  if (!capLen) { Serial.println("keine Aufnahme"); return; }
  double dt_us = 1e6 / sampleRate();
  Serial.printf("# bulltrace_lite v0 rate_sps=%.1f osr=%d gain=%d samples=%u pre=%u vbat_V=%.2f\n",
                sampleRate(), (int)osr, GAIN_BRIDGE, (unsigned)capLen, (unsigned)capPre, vbat());
  Serial.println("# t_us,kanal1_uV,kanal2_uV,bruecke1_V,bruecke2_V   (Rohwerte, Ruhepegel nicht abgezogen)");
  for (uint32_t i = 0; i < capLen; i++) {
    const Sample &s = cap[i];
    Serial.printf("%.1f,%.2f,%.2f,%.4f,%.4f\n", ((double)i - capPre) * dt_us, s.ch[0] * lsb_uV(GAIN_BRIDGE),
                  s.ch[1] * lsb_uV(GAIN_BRIDGE), excVolts(s.ch[2]), excVolts(s.ch[3]));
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
    statLate = 0; statMaxGap = 0;
    cmdStatus();
  } else if (line.startsWith("thr")) { threshold_uV = line.substring(3).toFloat(); cmdStatus(); }
  else if (line == "arm") { capReady = false; armed = true; Serial.println("scharf"); }
  else if (line == "dump") cmdDump();
  else if (line.length()) Serial.println("Befehle: status, selftest, cal 1|2, rate 15|31|62, thr <uV>, arm, dump");
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_ANA_EN, OUTPUT); digitalWrite(PIN_ANA_EN, HIGH);   // Analogversorgung ein
  pinMode(PIN_RST, OUTPUT); digitalWrite(PIN_RST, HIGH);
  pinMode(PIN_CAL1, OUTPUT); digitalWrite(PIN_CAL1, LOW);
  pinMode(PIN_CAL2, OUTPUT); digitalWrite(PIN_CAL2, LOW);
  pinMode(PIN_LED_A, OUTPUT); pinMode(PIN_LED_B, OUTPUT);
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  pinMode(PIN_DRDY, INPUT);
  delay(1500);                                    // Zeit, die serielle Verbindung zu oeffnen

  // Takt fuer den Wandler: 8 MHz Rechteck (80 MHz / 10, ganzzahlig geteilt), muss dauernd laufen - kein Light-Sleep
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(PIN_CLK, ADC_CLK_HZ, 2);
  ledcWrite(PIN_CLK, 2);
#else
  ledcSetup(0, ADC_CLK_HZ, 2);
  ledcAttachPin(PIN_CLK, 0);
  ledcWrite(0, 2);
#endif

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

  bool ok = adcInit();
#ifdef DRDY_EMULATION
  Serial.println("# ZEITTEST ohne Wandler: Drahtbruecke GPIO17 -> GPIO14 stecken, dann 'selftest', 'rate 62', 'selftest'.");
  Serial.println("# Bewertet werden nur rate_ist, late und max_gap_us; die Messwerte sind bedeutungslos.");
  Serial.println("# Ohne Drahtbruecke bleibt das Geraet hier stehen und wartet auf Impulse.");
  ok = true;
#endif
  digitalWrite(PIN_LED_B, ok ? LOW : HIGH);       // rot = Wandler antwortet nicht
  disableCore0WDT();                              // der Aufnahme-Task belegt Kern 0 vollstaendig
  xTaskCreatePinnedToCore(acqTask, "acq", 8192, nullptr, configMAX_PRIORITIES - 1, nullptr, 0);
  delay(200);
  baseline = measure(2048).mean[0];
  Serial.println("# BullTrace Lite bereit. Befehle: status, selftest, cal 1|2, rate 15|31|62, thr <uV>, arm, dump");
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
