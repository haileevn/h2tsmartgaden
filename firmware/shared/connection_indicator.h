#pragma once
#include <cstdint>

namespace h2t {
enum class ConnectionIndicator { Configuring, Connecting, Connected, Unknown };

enum class SetupConnectionPhase { AwaitingInput, TryingNetwork, AcceptedNetwork };

inline ConnectionIndicator connectionIndicator(bool setup, bool wifi, bool fresh = true,
    SetupConnectionPhase phase = SetupConnectionPhase::AwaitingInput) {
  if (setup && phase == SetupConnectionPhase::AwaitingInput) return ConnectionIndicator::Configuring;
  if (!fresh) return ConnectionIndicator::Unknown;
  if (setup && phase == SetupConnectionPhase::TryingNetwork) return ConnectionIndicator::Connecting;
  return wifi ? ConnectionIndicator::Connected : ConnectionIndicator::Connecting;
}

// No delays or GPIO access; the safety-loop adapter owns the physical output.
class ConnectionBlink {
  ConnectionIndicator state_ = ConnectionIndicator::Unknown;
  uint32_t changedAt_ = 0;
public:
  bool level(ConnectionIndicator state, uint32_t now) {
    if (state != state_) { state_ = state; changedAt_ = now; }
    if (state == ConnectionIndicator::Connected) return true;
    if (state == ConnectionIndicator::Unknown) return false;
    const uint32_t halfPeriod = state == ConnectionIndicator::Configuring ? 125 : 500;
    return (uint32_t(now - changedAt_) / halfPeriod) % 2 == 0;
  }
};
inline const char* connectionLabel(ConnectionIndicator state) {
  switch (state) {
    case ConnectionIndicator::Configuring: return "WiFi:SETUP LED:NHANH";
    case ConnectionIndicator::Connecting: return "WiFi:CHO LED:CHAM";
    case ConnectionIndicator::Connected: return "WiFi:OK LED:SANG";
    default: return "WiFi:? LED:KHONG RO";
  }
}
}
