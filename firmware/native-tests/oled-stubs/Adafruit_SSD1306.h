#pragma once
#include <array>
#include <cassert>
#include <string>
#include "Wire.h"
constexpr int SSD1306_SWITCHCAPVCC=2, SSD1306_WHITE=1;
struct FakePanel {
  bool allocationWorks=true;
  uint8_t address=0;
  unsigned frames=0, row=0;
  std::array<std::string,8> lines;
};
inline FakePanel panel;
class Adafruit_SSD1306 {
public:
  Adafruit_SSD1306(int width,int height,FakeWire*,int reset,uint32_t during,uint32_t after) {
    assert(width==128 && height==64 && reset==-1 && during==100000 && after==100000);
  }
  bool begin(int,uint8_t address,bool reset,bool peripheralBegin) {
    assert(!reset && !peripheralBegin); panel.address=address; return panel.allocationWorks;
  }
  void setTextSize(int) {} void setTextColor(int) {} void setTextWrap(bool) {}
  void clearDisplay() { for(auto& line:panel.lines)line.clear(); }
  void setCursor(int,int y) { panel.row=y/8; }
  void print(const char* line) { panel.lines.at(panel.row)=line; }
  void display() { ++panel.frames; }
  void ssd1306_command(uint8_t) {}
};
