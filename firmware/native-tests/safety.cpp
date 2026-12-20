#include "../shared/irrigation_engine.h"
#include <cassert>
#include <iostream>
struct Store : h2t::Storage { bool lock=false,fail=false; uint32_t budget=0; bool saveLock(bool v) override {lock=v;return !fail;} bool reserveBudget(uint32_t v) override {budget=v;return !fail;} };
struct Output : h2t::Valve {bool open=false;void command(bool v) override {open=v;}};
struct Fixture {Store store;Output valve;h2t::Engine engine;h2t::Config config;Fixture():engine(store,valve){config.mode=h2t::Mode::Auto;config.calibrated=true;config.commissioned=true;config.offlineAuto=true;config.pulseMs=1000;config.soakMs=1000;config.cooldownMs=1000;config.maxOnMs=5000;config.staleMs=5000;engine.configure(config);engine.boot(false,0,true);engine.sample(20,true,0);}};
int main(){
 {Fixture f;assert(!f.valve.open);f.engine.tick(1,false);assert(f.valve.open);assert(f.store.budget==1000);f.engine.tick(1001,false);assert(!f.valve.open);assert(f.engine.state()==h2t::State::Soaking);}
 {Fixture f;f.config.mode=h2t::Mode::SemiAuto;f.engine.configure(f.config);f.engine.tick(1,false);assert(!f.valve.open);assert(f.engine.state()==h2t::State::WaitingApproval);assert(f.engine.start(2,true));}
 {Fixture f;f.engine.start(1);f.engine.sample(20,false,2);f.engine.tick(2);assert(!f.valve.open);assert(f.engine.state()==h2t::State::Fault);}
 {Fixture f;f.engine.start(1);f.engine.tick(6000);assert(!f.valve.open);}
 {Fixture f;f.engine.emergency(1);assert(f.store.lock);assert(!f.engine.start(2,true,true));f.engine.boot(f.store.lock,f.store.budget,true);assert(!f.engine.start(3,true,true));assert(!f.engine.clearLock(false,4));}
 {Fixture f;f.engine.boot(false,0,false);assert(!f.engine.start(1));assert(!f.valve.open);}
 {Fixture f;f.store.fail=true;assert(!f.engine.start(1));assert(!f.valve.open);}
 {Fixture f;f.config.mode=h2t::Mode::Scheduled;f.engine.configure(f.config);assert(!f.engine.start(1,false,false,true,false));assert(f.engine.start(2,false,false,true,true));}
 {Fixture f;f.engine.start(1);f.engine.sample(65,true,2);f.engine.tick(2);assert(!f.valve.open);assert(f.engine.state()==h2t::State::Completed);}
 {Fixture f;f.engine.start(1);f.engine.tick(1001);f.engine.sample(20,true,2001);f.engine.tick(2001);assert(!f.valve.open);assert(f.engine.state()==h2t::State::Fault);}
 {Fixture f;f.engine.start(1);f.engine.boot(false,f.store.budget,true);assert(!f.valve.open);assert(f.engine.state()==h2t::State::Idle);}
 {Fixture f;f.config.pulseMs=31000;assert(!f.engine.configure(f.config));}
 {Fixture f;f.config.mode=h2t::Mode::Manual;f.engine.configure(f.config);assert(!f.engine.start(1));assert(f.engine.start(2,false,true));f.engine.emergency(3);assert(!f.valve.open);}
 {Fixture f;f.engine.start(1);assert(!f.engine.newDay(false));assert(!f.engine.newDay(true));}
 // Entering setup interrupts the current pulse and rejects even explicit commands.
 {Fixture f;assert(f.engine.start(1));f.engine.stop(2);auto setup=f.config;setup.mode=h2t::Mode::Disabled;assert(f.engine.configure(setup));f.engine.sample(20,true,2000);f.engine.tick(2000);assert(!f.engine.start(2000,true,true,true,true));assert(!f.valve.open);assert(f.engine.configure(f.config));f.engine.tick(2001);assert(!f.valve.open);}
 // Setup cannot clear an emergency lock, including after restoring the old mode.
 {Fixture f;f.engine.emergency(1);f.engine.stop(2);auto setup=f.config;setup.mode=h2t::Mode::Disabled;assert(f.engine.configure(setup));assert(f.engine.configure(f.config));f.engine.sample(20,true,2000);assert(!f.engine.start(2000,true,true));assert(f.store.lock&&!f.valve.open);}
 // After the setup window closes, SEMI_AUTO can ask for a fresh approval after cooldown.
 {Fixture f;f.config.mode=h2t::Mode::SemiAuto;f.engine.configure(f.config);f.engine.tick(1);f.engine.stop(2);auto setup=f.config;setup.mode=h2t::Mode::Disabled;f.engine.configure(setup);f.engine.tick(100);assert(!f.valve.open);f.engine.configure(f.config);f.engine.tick(100);assert(f.engine.state()==h2t::State::Stopped);f.engine.sample(20,true,1002);f.engine.tick(1002);assert(f.engine.state()==h2t::State::WaitingApproval&&!f.valve.open);assert(f.engine.start(1003,true));}
 // A remote command may shorten, never extend the local on-time cap.
 {Fixture f;assert(f.engine.start(1,false,false,false,false,500));f.engine.tick(500);assert(f.valve.open);f.engine.tick(501);assert(!f.valve.open&&f.engine.state()==h2t::State::Completed);assert(f.store.budget==500);}
 {Fixture f;f.config.maxOnMs=500;f.config.pulseMs=500;assert(f.engine.configure(f.config));assert(f.engine.start(1,false,false,false,false,100000));f.engine.tick(501);assert(!f.valve.open&&f.engine.state()==h2t::State::Completed);}
 // Shortened caps accumulate across pulses and still require soak/fresh improvement.
 {Fixture f;assert(f.engine.start(1,false,false,false,false,1500));f.engine.tick(1001);assert(!f.valve.open&&f.engine.state()==h2t::State::Soaking);f.engine.sample(22,true,2001);f.engine.tick(2001);assert(f.valve.open);f.engine.tick(2501);assert(!f.valve.open&&f.engine.state()==h2t::State::Completed);assert(f.store.budget==1500);}
 std::cout<<"20 native safety scenarios passed\n";
}
