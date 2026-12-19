#pragma once
#include <cstdint>
namespace h2t {
// A trial never replaces saved credentials before station association succeeds.
class WifiTrial {
  bool running_ = false;
  bool waitingDisconnect_ = true;
  uint32_t since_ = 0;
public:
  enum class Result { Waiting, Connected, Failed };
  void start(uint32_t now) { since_=now; running_=true; waitingDisconnect_=true; }
  bool shouldBegin(bool stationConnected) {
    if(running_ && waitingDisconnect_ && !stationConnected){waitingDisconnect_=false;return true;}
    return false;
  }
  bool running() const { return running_; }
  Result tick(uint32_t now, bool correctNetwork) {
    if (!running_) return Result::Waiting;
    if (uint32_t(now-since_) >= 30000) { running_=false; return Result::Failed; }
    if (!waitingDisconnect_ && correctNetwork) { running_=false; return Result::Connected; }
    return Result::Waiting;
  }
};
}
