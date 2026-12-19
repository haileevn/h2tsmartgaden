#pragma once
#include <cstdint>
#include "irrigation_engine.h"

namespace h2t {
enum class ButtonGesture { None, ShortRelease, Hold };

// Emit a short gesture only on release; a long hold can never start a short action first.
// A button held at boot is disarmed until a stable release.
class DeviceButton {
  bool raw_ = false, stable_ = false, initialized_ = false, armed_ = false, held_ = false;
  uint32_t rawAt_ = 0, pressedAt_ = 0;
public:
  ButtonGesture tick(bool pressed, uint32_t now) {
    if (!initialized_) { initialized_ = true; raw_ = stable_ = pressed; rawAt_ = now; return ButtonGesture::None; }
    if (pressed != raw_) { raw_ = pressed; rawAt_ = now; }
    if (uint32_t(now - rawAt_) >= 40) {
      if (!raw_ && !stable_) armed_ = true;
      if (stable_ != raw_) {
        stable_ = raw_;
        if (stable_) { pressedAt_ = now; held_ = false; }
        else {
          bool action = armed_ && !held_;
          armed_ = true;
          if (action) return uint32_t(rawAt_ - pressedAt_) >= 3000 ? ButtonGesture::Hold : ButtonGesture::ShortRelease;
        }
      }
    }
    if (armed_ && stable_ && raw_ && !held_ && uint32_t(now - pressedAt_) >= 3000) {
      held_ = true;
      return ButtonGesture::Hold;
    }
    return ButtonGesture::None;
  }
};

// Approval still goes through every engine safety gate; a hold never approves.
inline bool approvePhysicalButton(ButtonGesture gesture, Engine& engine, Mode mode,
                                  bool setup, uint32_t now) {
  return gesture == ButtonGesture::ShortRelease && !setup && mode == Mode::SemiAuto &&
    engine.state() == State::WaitingApproval && engine.start(now, true);
}
}
