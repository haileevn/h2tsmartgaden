#pragma once
#include <cstdio>
#include <cstring>
#include <cmath>
#include "irrigation_engine.h"
#include "connection_indicator.h"

namespace h2t {
// Value-only snapshots; display code never reads or mutates the live Engine.
struct DisplayPreferences {
  char title[22] = "H2T SMART GARDEN";
  char footer[22] = "sg.h2t.dev";
  bool showIp = true;
  bool enabled = true;
  uint8_t brightness = 127, refreshSeconds = 1;
};
struct DisplaySafety {
  uint32_t capturedAt = 0, sampledAt = 0, staleMs = 15000;
  float moisture = 0;
  int rawAdc = -1;
  bool calibrated = false, commissioned = false, sensorValid = false;
  bool setup = false, valveCommand = false;
  Mode mode = Mode::Disabled;
  State state = State::BootSafe;
  char reason[32] = "BOOT_SAFE";

};
struct DisplayNetwork {
  uint32_t capturedAt = 0;
  uint32_t setupExpiresAt = 0;
  bool wifi = false, mqtt = false, paired = false;
  ConnectionIndicator indicator = ConnectionIndicator::Unknown;
  char ip[16] = "";
  // Local OLED only; never part of telemetry or a Studio template.
  char setupPassword[17] = "";
  DisplayPreferences preferences;
};
struct DisplayFrame { char lines[8][22] = {}; };
inline bool displayRequired(const DisplaySafety& safety, const DisplayPreferences& preferences) {
  return preferences.enabled || safety.setup || safety.state==State::Locked || safety.state==State::Fault;
}
inline const char* displayMode(Mode mode) {
  switch (mode) {
    case Mode::Auto: return "AUTO";
    case Mode::SemiAuto: return "SEMI_AUTO";
    case Mode::Manual: return "MANUAL";
    case Mode::Scheduled: return "SCHEDULED";
    case Mode::EmergencyLocked: return "LOCKED";
    default: return "DISABLED";
  }
}
inline const char* displayState(State state) {
  switch (state) {
    case State::Idle: return "IDLE";
    case State::WaitingApproval: return "WAIT APPROVAL";
    case State::Watering: return "WATERING";
    case State::Soaking: return "SOAKING";
    case State::Completed: return "COMPLETED";
    case State::Stopped: return "STOPPED";
    case State::Fault: return "FAULT";
    case State::Locked: return "LOCKED";
    default: return "BOOT SAFE";
  }
}
inline DisplayFrame displayFrame(const DisplaySafety& safety, const DisplayNetwork& net,
                                  const char* suffix, uint32_t now) {
  DisplayFrame frame;
  auto line = [&](unsigned row, const char* value) {
    std::snprintf(frame.lines[row], sizeof(frame.lines[row]), "%.21s", value);
  };
  line(0, net.preferences.title[0] ? net.preferences.title : "H2T SMART GARDEN");
  if (uint32_t(now - safety.capturedAt) > 2500) {
    line(1, "DU LIEU CU / CHO ESP");
    line(5, "Van lenh: KHONG RO");
    line(6, "Kiem tra thiet bi");
    return frame;
  }
  if (!safety.calibrated) {
    if (safety.rawAdc >= 0 && uint32_t(now-safety.sampledAt) <= safety.staleMs)
      std::snprintf(frame.lines[1], sizeof(frame.lines[1]), "ADC:%d CHUA H.CHUAN", safety.rawAdc);
    else line(1, "Do am: CHUA H.CHUAN");
  }
  else if (!safety.sensorValid || !std::isfinite(safety.moisture) ||
           safety.moisture < 0 || safety.moisture > 100 ||
           uint32_t(now - safety.sampledAt) > safety.staleMs) line(1, "Do am: LOI / CU");
  else std::snprintf(frame.lines[1], sizeof(frame.lines[1]), "Do am: %.0f%% (index)", double(safety.moisture));
  bool netFresh = uint32_t(now - net.capturedAt) <= 10000;
  line(2, connectionLabel(netFresh ? net.indicator : ConnectionIndicator::Unknown));
  std::snprintf(frame.lines[3], sizeof(frame.lines[3]), "IP:%.15s",
    safety.setup ? "192.168.4.1" : (netFresh && net.wifi ? net.ip : "--"));
  if (!net.preferences.showIp && !safety.setup) frame.lines[3][0] = '\0';
  std::snprintf(frame.lines[4], sizeof(frame.lines[4]), "Mode:%s", displayMode(safety.setup ? Mode::Disabled : safety.mode));
  line(5, safety.valveCommand ? "Van lenh:ON" : "Van lenh:OFF");
  const bool setupCredentials = safety.setup && netFresh &&
    int32_t(net.setupExpiresAt - now) > 0 && std::strlen(net.setupPassword) == 16;
  if (setupCredentials) {
    std::snprintf(frame.lines[0], sizeof(frame.lines[0]), "H2T-Setup-%.6s", suffix);
    std::snprintf(frame.lines[4], sizeof(frame.lines[4]), "MK:%.16s", net.setupPassword);
  }
  if (safety.state == State::Fault || safety.state == State::Locked) {
    std::snprintf(frame.lines[6], sizeof(frame.lines[6]), "%s: %.12s", displayState(safety.state), safety.reason);
    // Keep the complete (up to 32-byte) reason visible across both lines.
    if (std::strlen(safety.reason) > 12) line(7, safety.reason + 12);
  } else if (safety.setup) {
    line(6, "SETUP:DISABLED (10p)");
    if (setupCredentials) line(7, "Mo web 192.168.4.1");
    else std::snprintf(frame.lines[7], sizeof(frame.lines[7]), "H2T-Setup-%.6s", suffix);
  } else {
    line(6, !safety.calibrated ? "CAN HIEU CHUAN" : !safety.commissioned ? "CAN COMMISSIONING" : displayState(safety.state));
    if (safety.calibrated && safety.commissioned)
      std::snprintf(frame.lines[6], sizeof(frame.lines[6]), "%.13s MQTT:%s", displayState(safety.state), netFresh ? (net.mqtt ? "OK" : "--") : "?");
    line(7, !netFresh ? "CHO TRANG THAI MANG" : net.paired ? net.preferences.footer : "CHUA GHEP TAI KHOAN");
  }
  return frame;
}
} // namespace h2t
