#pragma once
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_SSD1306.h>
#include "../../shared/display_status.h"

// Optional output only. A missing or disconnected OLED never affects the safety engine.
class OledDisplay {
  Adafruit_SSD1306 screen{128, 64, &Wire, -1, 100000, 100000};
  uint8_t address = 0;
  bool busReady = false;
  uint32_t retryAt = 0;
  bool probe(uint8_t candidate) {
    Wire.beginTransmission(candidate);
    return Wire.endTransmission() == 0;
  }
public:
  uint8_t connectedAddress() const { return address; }
  void tick(int sda, int scl, const h2t::DisplayFrame& frame) {
    if (!address) {
      if (int32_t(millis() - retryAt) < 0) return;
      retryAt = millis() + 30000;
      if (!busReady) {
        busReady = Wire.begin(sda, scl, 100000);
        if (!busReady) return;
        // A 128-byte SSD1306 chunk takes about 12 ms at 100 kHz; allow margin.
        Wire.setTimeOut(50);
      }
      for (uint8_t candidate : {uint8_t(0x3c), uint8_t(0x3d)}) {
        if (probe(candidate) && screen.begin(SSD1306_SWITCHCAPVCC, candidate, false, false)) {
          address = candidate;
          screen.setTextSize(1); screen.setTextColor(SSD1306_WHITE); screen.setTextWrap(false);
          break;
        }
      }
      if (!address) return;
    }
    if (!probe(address)) { address = 0; retryAt = millis() + 30000; return; }
    screen.clearDisplay();
    for (unsigned row = 0; row < 8; ++row) {
      screen.setCursor(0, row * 8); screen.print(frame.lines[row]);
    }
    screen.display();
  }
};
