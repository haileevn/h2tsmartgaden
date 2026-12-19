#include "../shared/device_button.h"
#include "../shared/connection_indicator.h"
#include <cassert>
#include <cstring>
#include <iostream>
using h2t::ButtonGesture;
struct Store : h2t::Storage {
 bool lock=false;
 bool saveLock(bool value) override {lock=value;return true;}
 bool reserveBudget(uint32_t) override {return true;}
};
struct Valve : h2t::Valve {bool open=false;void command(bool value) override {open=value;}};
struct Fixture {
 Store store;Valve valve;h2t::Engine engine{store,valve};h2t::Config config;
 Fixture(){config.mode=h2t::Mode::SemiAuto;config.calibrated=config.commissioned=true;engine.boot(false,0,true);engine.configure(config);engine.sample(20,true,0);engine.tick(1);assert(engine.state()==h2t::State::WaitingApproval);}
 bool approve(ButtonGesture gesture=ButtonGesture::ShortRelease,bool setup=false,uint32_t now=2){return h2t::approvePhysicalButton(gesture,engine,config.mode,setup,now);}
};
int main(){
 h2t::DeviceButton button;
 assert(button.tick(false,0)==ButtonGesture::None);
 assert(button.tick(false,40)==ButtonGesture::None);
 assert(button.tick(true,100)==ButtonGesture::None);
 assert(button.tick(true,140)==ButtonGesture::None);
 assert(button.tick(false,200)==ButtonGesture::None);
 assert(button.tick(false,240)==ButtonGesture::ShortRelease);
 assert(button.tick(false,280)==ButtonGesture::None);
 assert(button.tick(true,1000)==ButtonGesture::None);
 assert(button.tick(true,1040)==ButtonGesture::None);
 assert(button.tick(true,4039)==ButtonGesture::None);
 assert(button.tick(true,4040)==ButtonGesture::Hold);
 assert(button.tick(true,4050)==ButtonGesture::None);
 assert(button.tick(false,4100)==ButtonGesture::None);
 assert(button.tick(false,4140)==ButtonGesture::None);
 h2t::DeviceButton held;
 assert(held.tick(true,0)==ButtonGesture::None);
 assert(held.tick(true,4000)==ButtonGesture::None);
 assert(held.tick(false,4100)==ButtonGesture::None);
 assert(held.tick(false,4140)==ButtonGesture::None);
 assert(held.tick(true,5000)==ButtonGesture::None);
 assert(held.tick(true,5040)==ButtonGesture::None);
 assert(held.tick(true,8040)==ButtonGesture::Hold);
 h2t::DeviceButton bounce;
 bounce.tick(false,0);bounce.tick(false,40);
 bounce.tick(true,100);bounce.tick(false,110);bounce.tick(true,120);
 assert(bounce.tick(true,160)==ButtonGesture::None);
 bounce.tick(false,200);bounce.tick(true,210);bounce.tick(false,220);
 assert(bounce.tick(false,260)==ButtonGesture::ShortRelease);
 assert(bounce.tick(false,300)==ButtonGesture::None);
 h2t::DeviceButton rollover;
 rollover.tick(false,UINT32_MAX-200);rollover.tick(false,UINT32_MAX-160);
 rollover.tick(true,UINT32_MAX-100);rollover.tick(true,UINT32_MAX-60);
 assert(rollover.tick(true,uint32_t(UINT32_MAX-60)+uint32_t(3000))==ButtonGesture::Hold);
 h2t::DeviceButton boundary;
 boundary.tick(false,0);boundary.tick(false,40);boundary.tick(true,100);boundary.tick(true,140);
 boundary.tick(false,3139);
 assert(boundary.tick(false,3179)==ButtonGesture::ShortRelease);
 h2t::ConnectionBlink led;
 using State=h2t::ConnectionIndicator;
 assert(led.level(State::Connecting,0));assert(led.level(State::Connecting,499));
 assert(!led.level(State::Connecting,500));assert(led.level(State::Connecting,1000));
 assert(led.level(State::Configuring,1100));assert(led.level(State::Configuring,1224));
 assert(!led.level(State::Configuring,1225));assert(led.level(State::Configuring,1350));
 assert(led.level(State::Connected,1400));assert(led.level(State::Connected,2000));
 assert(!led.level(State::Unknown,2100));
 assert(h2t::connectionIndicator(true,true,false)==State::Configuring);
 assert(h2t::connectionIndicator(false,true,false)==State::Unknown);
 assert(h2t::connectionIndicator(false,true)==State::Connected);
 assert(h2t::connectionIndicator(false,false)==State::Connecting);
 using Phase=h2t::SetupConnectionPhase;
 assert(h2t::connectionIndicator(true,true,true,Phase::AwaitingInput)==State::Configuring);
 assert(h2t::connectionIndicator(true,true,true,Phase::TryingNetwork)==State::Connecting);
 assert(h2t::connectionIndicator(true,false,true,Phase::TryingNetwork)==State::Connecting);
 assert(h2t::connectionIndicator(true,true,true,Phase::AcceptedNetwork)==State::Connected);
 assert(h2t::connectionIndicator(true,false,true,Phase::AcceptedNetwork)==State::Connecting);
 {Fixture f;assert(f.approve());assert(f.valve.open);}
 {Fixture f;assert(!f.approve(ButtonGesture::Hold));assert(!f.valve.open);}
 {Fixture f;assert(!f.approve(ButtonGesture::ShortRelease,true));assert(!f.valve.open);}
 {Fixture f;f.config.calibrated=false;f.engine.configure(f.config);assert(!f.approve());assert(!f.valve.open);}
 {Fixture f;f.config.commissioned=false;f.engine.configure(f.config);assert(!f.approve());assert(!f.valve.open);}
 {Fixture f;f.engine.sample(20,false,1);assert(!f.approve());assert(!f.valve.open);}
 {Fixture f;assert(!f.approve(ButtonGesture::ShortRelease,false,20000));assert(!f.valve.open);}
 {Fixture f;f.engine.emergency(1);assert(!f.approve(ButtonGesture::Hold));assert(!f.approve());assert(f.store.lock&&!f.valve.open);f.engine.boot(f.store.lock,0,true);assert(!f.approve());}
 h2t::ConnectionBlink wrapLed;
 uint32_t begin=UINT32_MAX-100;
 assert(wrapLed.level(State::Configuring,begin));
 assert(!wrapLed.level(State::Configuring,uint32_t(begin+125)));
 assert(wrapLed.level(State::Configuring,uint32_t(begin+250)));
 std::cout<<"Button/LED: debounce, boot-held, tap/hold exclusion, blink timing and rollover passed\n";
}
