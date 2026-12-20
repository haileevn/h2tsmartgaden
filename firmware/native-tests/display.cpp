#include "../shared/display_status.h"
#include <cassert>
#include <cstring>
#include <iostream>

int main() {
  h2t::DisplaySafety safety;
  h2t::DisplayNetwork network;
  safety.capturedAt = safety.sampledAt = network.capturedAt = 100;
  safety.calibrated = safety.commissioned = safety.sensorValid = true;
  safety.mode = h2t::Mode::SemiAuto; safety.state = h2t::State::WaitingApproval;
  safety.moisture = 25;
  network.wifi = network.mqtt = network.paired = true;
  network.indicator=h2t::ConnectionIndicator::Connected;
  std::strcpy(network.ip, "192.168.1.50");
  auto frame = h2t::displayFrame(safety, network, "ABCDEF", 200);
  assert(std::strcmp(frame.lines[1], "Do am: 25% (index)") == 0);
  assert(std::strcmp(frame.lines[2], "WiFi:OK LED:SANG") == 0);
  assert(std::strcmp(frame.lines[3], "IP:192.168.1.50") == 0);
  assert(std::strcmp(frame.lines[4], "Mode:SEMI_AUTO") == 0);
  assert(std::strcmp(frame.lines[5], "Van lenh:OFF") == 0);
  assert(std::strcmp(frame.lines[6], "WAIT APPROVAL MQTT:OK") == 0);

  safety.calibrated = false;
  frame = h2t::displayFrame(safety, network, "ABCDEF", 200);
  assert(std::strstr(frame.lines[1], "CHUA H.CHUAN"));
  assert(std::strcmp(frame.lines[6], "CAN HIEU CHUAN") == 0);
  safety.rawAdc=2468;
  frame=h2t::displayFrame(safety,network,"ABCDEF",200);
  assert(std::strcmp(frame.lines[1],"ADC:2468 CHUA H.CHUAN")==0);
  safety.rawAdc=-1;
  safety.calibrated = true; safety.sensorValid = false;
  frame = h2t::displayFrame(safety, network, "ABCDEF", 200);
  assert(std::strcmp(frame.lines[1], "Do am: LOI / CU") == 0);
  safety.sensorValid = true; safety.moisture = NAN;
  frame = h2t::displayFrame(safety, network, "ABCDEF", 200);
  assert(std::strcmp(frame.lines[1], "Do am: LOI / CU") == 0);
  safety.moisture = 0; safety.capturedAt = 20000;
  frame = h2t::displayFrame(safety, network, "ABCDEF", 20001);
  assert(std::strcmp(frame.lines[1], "Do am: LOI / CU") == 0);
  assert(std::strcmp(frame.lines[2], "WiFi:? LED:KHONG RO") == 0);

  safety.capturedAt = safety.sampledAt = network.capturedAt = 100;
  safety.setup = true;
  network.indicator=h2t::connectionIndicator(true,true);
  frame = h2t::displayFrame(safety, network, "ABCDEF", 200);
  assert(std::strcmp(frame.lines[2], "WiFi:SETUP LED:NHANH") == 0);
  assert(std::strcmp(frame.lines[3], "IP:192.168.4.1") == 0);
  assert(std::strcmp(frame.lines[4], "Mode:DISABLED") == 0);
  assert(std::strcmp(frame.lines[7], "H2T-Setup-ABCDEF") == 0);
  std::strcpy(network.setupPassword, "a1b2c3d4e5f60718");
  network.setupExpiresAt = 1000;
  frame = h2t::displayFrame(safety, network, "ABCDEF", 200);
  assert(std::strcmp(frame.lines[0], "H2T-Setup-ABCDEF") == 0);
  assert(std::strcmp(frame.lines[4], "MK:a1b2c3d4e5f60718") == 0);
  assert(std::strcmp(frame.lines[6], "SETUP:DISABLED (10p)") == 0);
  assert(std::strcmp(frame.lines[7], "Mo web 192.168.4.1") == 0);
  auto passwordHidden = [](const h2t::DisplayFrame& value) {
    for (const auto& row : value.lines) assert(!std::strstr(row, "a1b2c3d4e5f60718"));
  };
  passwordHidden(h2t::displayFrame(safety, network, "ABCDEF", 1000)); // Exact expiry.
  safety.setup = false;
  passwordHidden(h2t::displayFrame(safety, network, "ABCDEF", 200));
  safety.setup = true;
  network.capturedAt = uint32_t(200 - 10001);
  passwordHidden(h2t::displayFrame(safety, network, "ABCDEF", 200));
  network.capturedAt = 100;
  passwordHidden(h2t::displayFrame(safety, network, "ABCDEF", 2700)); // Stale safety.
  safety.state = h2t::State::Locked;
  std::strcpy(safety.reason, "SENSOR_INVALID_OR_STALE");
  frame = h2t::displayFrame(safety, network, "ABCDEF", 200);
  assert(std::strcmp(frame.lines[4], "MK:a1b2c3d4e5f60718") == 0);
  assert(std::strcmp(frame.lines[6], "LOCKED: SENSOR_INVAL") == 0);
  assert(std::strcmp(frame.lines[7], "ID_OR_STALE") == 0);
  safety.state = h2t::State::WaitingApproval;
  safety.capturedAt = safety.sampledAt = network.capturedAt = UINT32_MAX - 500;
  network.setupExpiresAt = 500;
  frame = h2t::displayFrame(safety, network, "ABCDEF", 100);
  assert(std::strcmp(frame.lines[4], "MK:a1b2c3d4e5f60718") == 0);
  passwordHidden(h2t::displayFrame(safety, network, "ABCDEF", 500));
  safety.capturedAt = safety.sampledAt = network.capturedAt = 100;
  network.setupPassword[0] = '\0';
  network.indicator=h2t::connectionIndicator(true,true,true,h2t::SetupConnectionPhase::TryingNetwork);
  frame=h2t::displayFrame(safety,network,"ABCDEF",200);
  assert(std::strcmp(frame.lines[2], "WiFi:CHO LED:CHAM") == 0);
  assert(std::strcmp(frame.lines[1], "Do am: 0% (index)") == 0);
  network.indicator=h2t::connectionIndicator(true,true,true,h2t::SetupConnectionPhase::AcceptedNetwork);
  frame=h2t::displayFrame(safety,network,"ABCDEF",200);
  assert(std::strcmp(frame.lines[2], "WiFi:OK LED:SANG") == 0);
  assert(std::strcmp(frame.lines[7], "H2T-Setup-ABCDEF") == 0);
  safety.state = h2t::State::Locked;
  std::strcpy(safety.reason, "SENSOR_INVALID_OR_STALE");
  frame = h2t::displayFrame(safety, network, "ABCDEF", 200);
  // A lock keeps priority over setup; the full reason fits across both lines.
  assert(std::strcmp(frame.lines[6], "LOCKED: SENSOR_INVAL") == 0);
  assert(std::strcmp(frame.lines[7], "ID_OR_STALE") == 0);
  safety.valveCommand = true;
  frame = h2t::displayFrame(safety, network, "ABCDEF", 200);
  assert(std::strcmp(frame.lines[5], "Van lenh:ON") == 0);
  frame = h2t::displayFrame(safety, network, "ABCDEF", 2700);
  assert(std::strcmp(frame.lines[5], "Van lenh: KHONG RO") == 0);
  assert(frame.lines[2][0] == '\0');

  // Monotonic timestamps remain valid across millis() rollover.
  safety.capturedAt = safety.sampledAt = network.capturedAt = UINT32_MAX - 500;
  safety.setup = false; safety.state = h2t::State::Idle;
  frame = h2t::displayFrame(safety, network, "ABCDEF", 100);
  assert(std::strcmp(frame.lines[1], "Do am: 0% (index)") == 0);
  assert(std::strcmp(frame.lines[2], "WiFi:OK LED:SANG") == 0);
  for (const auto& row : frame.lines) assert(std::strlen(row) <= 21);
  std::strcpy(network.preferences.title,"MY H2T BOX");
  std::strcpy(network.preferences.footer,"LIVING ROOM");
  network.preferences.showIp=false;
  frame=h2t::displayFrame(safety,network,"ABCDEF",100);
  assert(std::strcmp(frame.lines[0],"MY H2T BOX")==0);
  assert(std::strcmp(frame.lines[7],"LIVING ROOM")==0);
  assert(frame.lines[3][0]=='\0');
  network.preferences.enabled=false;
  assert(!h2t::displayRequired(safety,network.preferences));
  safety.setup=true;
  assert(h2t::displayRequired(safety,network.preferences));
  frame=h2t::displayFrame(safety,network,"ABCDEF",100);
  assert(std::strcmp(frame.lines[3],"IP:192.168.4.1")==0);
  assert(std::strcmp(frame.lines[7],"H2T-Setup-ABCDEF")==0);
  safety.setup=false;safety.state=h2t::State::Locked;
  assert(h2t::displayRequired(safety,network.preferences));
  std::cout << "OLED status: invalid/stale, setup, lock priority, valve command and rollover passed\n";
}
