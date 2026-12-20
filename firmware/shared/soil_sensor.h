#pragma once
#include <cstdint>
#include <cmath>

namespace h2t {
struct SoilCalibration {
  int dry = 0, wet = 0;
  SoilCalibration() = default;
  SoilCalibration(int dryValue, int wetValue) : dry(dryValue), wet(wetValue) {}
  bool valid(int maximum = 4095) const {
    return dry > 0 && wet > 0 && dry < maximum && wet < maximum && std::abs(dry-wet) >= 100;
  }
  bool rawValid(int raw, int maximum = 4095) const { return raw > 0 && raw < maximum; }
  float percent(int raw) const {
    if(!valid()||!rawValid(raw))return NAN;
    float value=100.0f*float(raw-dry)/float(wet-dry);
    return value < 0 ? 0 : value > 100 ? 100 : value;
  }
};
// Main loop owns ADC and Engine. Network receives only value snapshots.
struct SensorSnapshot {
  uint32_t sampledAt = 0;
  int raw = -1, dry = 0, wet = 0;
  float moisture = 0;
  float startThreshold = 30, targetMoisture = 60, targetDelta = 20, minimumImprovement = 1;
  uint32_t pulseMs = 30000, soakMs = 120000, maxOnMs = 300000, maxSessionMs = 1800000, dailyBudgetMs = 600000, cooldownMs = 3600000, staleMs = 15000;
  unsigned maxCycles = 10;
  uint8_t stopMode = 3;
  bool offlineAuto = false, recoveryConfirmed = true;
  bool calibrated = false, commissioned = false, valid = false, locked = false;
  char mode[16] = "DISABLED";
  char lockReason[32] = "BOOT_SAFE", recoveryId[37] = "";
  uint32_t ageMs(uint32_t now) const { return uint32_t(now - sampledAt); }
  bool fresh(uint32_t now) const { return raw >= 0 && ageMs(now) <= 3000; }
  bool captureValid(uint32_t now) const { return fresh(now) && raw > 0 && raw < 4095; }
};
}
