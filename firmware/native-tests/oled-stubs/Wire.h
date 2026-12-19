#pragma once
#include <cstdint>
struct FakeWire {
  bool busWorks = true, at3c = false, at3d = false;
  int sda = -1, scl = -1, timeout = 0, probes = 0;
  uint8_t target = 0;
  uint32_t clock = 0;
  bool begin(int data, int clk, uint32_t frequency) { sda=data; scl=clk; clock=frequency; return busWorks; }
  void setTimeOut(int value) { timeout=value; }
  void beginTransmission(uint8_t address) { ++probes; target=address; }
  int endTransmission() { return (target==0x3c && at3c) || (target==0x3d && at3d) ? 0 : 2; }
};
inline FakeWire Wire;
