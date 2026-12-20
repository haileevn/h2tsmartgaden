#pragma once
#include <cmath>
#include <cstdint>
#include <algorithm>

namespace h2t {
enum class Mode { Auto, SemiAuto, Manual, Scheduled, Disabled, EmergencyLocked };
enum class State { BootSafe, Idle, WaitingApproval, Watering, Soaking, Completed, Stopped, Fault, Locked };
enum class StopMode { AbsoluteTarget, RelativeDelta, FixedDuration, Combined };
struct Config {
  Mode mode = Mode::Disabled;
  StopMode stopMode = StopMode::Combined;
  float start = 30, target = 60, delta = 20, minimumImprovement = 1;
  uint32_t pulseMs = 30000, soakMs = 120000, maxOnMs = 300000;
  uint32_t maxSessionMs = 1800000, dailyBudgetMs = 600000;
  uint32_t cooldownMs = 3600000, staleMs = 15000;
  unsigned maxCycles = 10;
  bool calibrated = false, commissioned = false, offlineAuto = false;
  bool valid() const {
    return start >= 0 && start < target && target <= 100 && delta > 0 && delta <= 100 &&
      pulseMs > 0 && pulseMs <= 30000 && soakMs >= 1000 && maxOnMs >= pulseMs && maxOnMs <= 300000 &&
      maxSessionMs >= pulseMs && maxSessionMs <= 1800000 && dailyBudgetMs >= pulseMs && dailyBudgetMs <= 900000 &&
      cooldownMs >= 1000 && staleMs > 0 && staleMs <= 120000 && maxCycles > 0 && maxCycles <= 10 && minimumImprovement >= 0;
  }
};
struct Storage {
  virtual bool saveLock(bool locked) = 0;
  // Reserve the whole pulse before opening. Power loss can overcount safely.
  virtual bool reserveBudget(uint32_t totalReservedMs) = 0;
  virtual ~Storage() = default;
};
struct Valve {
  virtual void command(bool open) = 0;
  virtual ~Valve() = default;
};
class Engine {
  Config cfg_;
  Storage& storage_;
  Valve& valve_;
  State state_ = State::BootSafe;
  bool open_ = false, locked_ = false, validSensor_ = false, everCompleted_ = false;
  float moisture_ = 0, before_ = 0;
  uint32_t sample_ = 0, started_ = 0, phase_ = 0, on_ = 0, reserved_ = 0, ended_ = 0, sessionMaxOn_ = 0;
  unsigned cycles_ = 0;
  const char* reason_ = "BOOT_SAFE";
  void close() { open_ = false; valve_.command(false); }
  bool fresh(uint32_t now) const { return validSensor_ && uint32_t(now - sample_) <= cfg_.staleMs; }
  bool reached() const {
    bool absolute = moisture_ >= cfg_.target;
    bool relative = moisture_ - before_ >= cfg_.delta;
    switch (cfg_.stopMode) {
      case StopMode::AbsoluteTarget: return absolute;
      case StopMode::RelativeDelta: return relative;
      case StopMode::FixedDuration: return on_ >= sessionMaxOn_;
      case StopMode::Combined: return absolute || relative || on_ >= sessionMaxOn_;
    }
    return false;
  }
  void finish(State state, const char* reason, uint32_t now) {
    close(); state_ = state; reason_ = reason; ended_ = now; everCompleted_ = true;
    if(state == State::Fault) { locked_ = true; storage_.saveLock(true); }
  }
  bool pulse(uint32_t now) {
    const uint32_t amount = std::min(cfg_.pulseMs, sessionMaxOn_ - on_);
    if (!amount || reserved_ > cfg_.dailyBudgetMs || amount > cfg_.dailyBudgetMs - reserved_) {
      finish(State::Fault, "DAILY_BUDGET", now); return false;
    }
    reserved_ += amount;
    if (!storage_.reserveBudget(reserved_)) { finish(State::Fault, "STORAGE_FAILURE", now); return false; }
    ++cycles_; phase_ = now; state_ = State::Watering; open_ = true; valve_.command(true); return true;
  }
public:
  Engine(Storage& storage, Valve& valve) : storage_(storage), valve_(valve) { close(); }
  bool configure(const Config& config) {
    if (open_ || state_ == State::Soaking || !config.valid()) return false;
    cfg_ = config; return true;
  }
  void boot(bool persistedLock, uint32_t persistedReserved, bool budgetKnown) {
    close(); locked_ = persistedLock; reserved_ = budgetKnown ? persistedReserved : 900000;
    state_ = locked_ ? State::Locked : State::Idle;
    reason_ = locked_ ? "PERSISTED_LOCK" : "BOOT_SAFE";
    everCompleted_ = persistedReserved > 0; ended_ = 0;
  }
  void sample(float moisture, bool qualityValid, uint32_t now) {
    moisture_ = moisture;
    validSensor_ = qualityValid && std::isfinite(moisture) && moisture >= 0 && moisture <= 100;
    sample_ = now;
  }
  void emergency(uint32_t now) {
    close(); locked_ = true; storage_.saveLock(true); finish(State::Locked, "EMERGENCY_LOCK", now);
  }
  bool clearLock(bool physicallyConfirmed, uint32_t now) {
    if (!physicallyConfirmed || !locked_ || open_ || cfg_.mode != Mode::Disabled ||
        cfg_.commissioned || !cfg_.calibrated || !fresh(now) || !storage_.saveLock(false)) return false;
    close(); locked_ = false; state_ = State::Stopped; reason_ = "RECOVERED_DISABLED"; return true;
  }
  void stop(uint32_t now) {
    if (locked_) { close(); state_ = State::Locked; return; }
    finish(State::Stopped, "STOP_REQUEST", now);
  }
  bool start(uint32_t now, bool approved = false, bool manual = false, bool scheduleDue = false, bool trustedTime = false, uint32_t commandLimitMs = 0) {
    if (locked_ || cfg_.mode == Mode::EmergencyLocked || cfg_.mode == Mode::Disabled || !cfg_.valid() ||
      !cfg_.calibrated || !cfg_.commissioned || !fresh(now) || moisture_ >= cfg_.start ||
      state_ == State::Watering || state_ == State::Soaking || state_ == State::Fault ||
      (everCompleted_ && uint32_t(now - ended_) < cfg_.cooldownMs)) return false;
    if (cfg_.mode == Mode::SemiAuto && !approved) { state_ = State::WaitingApproval; return false; }
    if (cfg_.mode == Mode::Manual && !manual) return false;
    if (cfg_.mode == Mode::Scheduled && (!scheduleDue || !trustedTime)) return false;
    sessionMaxOn_ = commandLimitMs ? std::min(cfg_.maxOnMs,commandLimitMs) : cfg_.maxOnMs;
    started_ = now; before_ = moisture_; on_ = 0; cycles_ = 0; reason_ = "RUNNING";
    return pulse(now);
  }
  void tick(uint32_t now, bool networkOnline = true) {
    if (locked_) { close(); state_ = State::Locked; return; }
    if (state_ == State::Watering || state_ == State::Soaking) {
      if (!fresh(now)) { finish(State::Fault, "SENSOR_INVALID_OR_STALE", now); return; }
      if (uint32_t(now - started_) >= cfg_.maxSessionMs) { finish(State::Fault, "SESSION_LIMIT", now); return; }
    }
    if (state_ == State::Watering) {
      if (reached()) { finish(State::Completed, "TARGET_REACHED", now); return; }
      uint32_t duration = uint32_t(now - phase_);
      uint32_t amount = std::min(cfg_.pulseMs, sessionMaxOn_ - on_);
      if (duration >= amount) {
        close(); on_ += amount; phase_ = now;
        if (on_ >= sessionMaxOn_) { finish(State::Completed, "ON_TIME_LIMIT", now); return; }
        state_ = State::Soaking;
      }
    } else if (state_ == State::Soaking && uint32_t(now - phase_) >= cfg_.soakMs) {
      if (reached()) { finish(State::Completed, "TARGET_REACHED", now); return; }
      if (cycles_ >= cfg_.maxCycles) { finish(State::Fault, "MAX_CYCLES", now); return; }
      if (moisture_ - before_ < cfg_.minimumImprovement) { finish(State::Fault, "NO_IMPROVEMENT", now); return; }
      pulse(now);
    } else if ((state_ == State::Idle || state_ == State::Completed) && cfg_.mode == Mode::Auto && (networkOnline || cfg_.offlineAuto)) {
      start(now);
    } else if ((state_ == State::Idle || state_ == State::Stopped) && cfg_.mode == Mode::SemiAuto &&
               fresh(now) && moisture_ < cfg_.start &&
               (!everCompleted_ || uint32_t(now - ended_) >= cfg_.cooldownMs)) {
      state_ = State::WaitingApproval;
    }
  }
  bool open() const { return open_; }
  bool locked() const { return locked_; }
  State state() const { return state_; }
  const char* reason() const { return reason_; }
  uint32_t reserved() const { return reserved_; }
  // Trusted day change must be supplied by a validated clock and persisted externally.
  bool newDay(bool trustedDayAdvanced) {
    if (!trustedDayAdvanced || open_ || state_ == State::Soaking) return false;
    if (!storage_.reserveBudget(0)) return false;
    reserved_ = 0; return true;
  }
};
}
