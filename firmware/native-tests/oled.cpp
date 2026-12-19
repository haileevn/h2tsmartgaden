// Driver contract tests with a fake I2C bus/panel, not hardware verification.
#include "../h2t-smart-pot-c3/src/oled_display.h"
#include <cassert>
#include <iostream>

int main() {
  h2t::DisplayFrame frame;
  std::strcpy(frame.lines[0],"H2T SMART GARDEN");
  OledDisplay display;
  display.tick(5,6,frame);
  assert(display.connectedAddress()==0 && panel.frames==0);
  assert(Wire.sda==5 && Wire.scl==6 && Wire.clock==100000 && Wire.timeout==50);
  int probes=Wire.probes;
  fakeNow=29999; Wire.at3d=true;
  display.tick(5,6,frame);
  assert(Wire.probes==probes); // No busy retry loop when optional screen is absent.
  fakeNow=30000;
  display.tick(5,6,frame);
  assert(display.connectedAddress()==0x3d && panel.frames==1);
  assert(panel.lines[0]=="H2T SMART GARDEN");
  Wire.at3d=false; fakeNow=31000;
  display.tick(5,6,frame);
  assert(display.connectedAddress()==0 && panel.frames==1);
  Wire.at3c=true; fakeNow=61000;
  display.tick(5,6,frame);
  assert(display.connectedAddress()==0x3c && panel.frames==2);
  // An allocation failure is recoverable and never emits a partial frame.
  Wire=FakeWire{}; Wire.at3c=true; panel=FakePanel{}; panel.allocationWorks=false;
  fakeNow=0; OledDisplay allocationFailure;
  allocationFailure.tick(21,22,frame);
  assert(allocationFailure.connectedAddress()==0 && panel.frames==0);
  panel.allocationWorks=true; fakeNow=30000;
  allocationFailure.tick(21,22,frame);
  assert(allocationFailure.connectedAddress()==0x3c && panel.frames==1);
  Wire=FakeWire{}; Wire.busWorks=false; panel=FakePanel{};
  fakeNow=0; OledDisplay failedBus;
  failedBus.tick(8,9,frame);
  assert(failedBus.connectedAddress()==0 && Wire.probes==0 && panel.frames==0);
  std::cout<<"OLED driver: absent/disconnect/retry, both addresses, allocation and bus failure passed (fake bus)\n";
}
