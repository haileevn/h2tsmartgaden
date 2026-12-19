#include "../shared/wifi_change.h"
#include <cassert>
#include <iostream>
int main(){
 h2t::WifiTrial trial;
 assert(!trial.running());
 trial.start(100);
 assert(trial.tick(1000,false)==h2t::WifiTrial::Result::Waiting);
 assert(trial.running());
 assert(trial.tick(30099,false)==h2t::WifiTrial::Result::Waiting);
 assert(trial.tick(30100,false)==h2t::WifiTrial::Result::Failed);
 assert(!trial.running());
 assert(trial.tick(30101,true)==h2t::WifiTrial::Result::Waiting);
 trial.start(40000);
 assert(!trial.shouldBegin(true));
 assert(trial.tick(40001,true)==h2t::WifiTrial::Result::Waiting);
 assert(trial.shouldBegin(false));
 assert(trial.tick(41000,true)==h2t::WifiTrial::Result::Connected);
 assert(!trial.running());
 trial.start(UINT32_MAX-1000);
 assert(trial.tick(1000,false)==h2t::WifiTrial::Result::Waiting);
 assert(trial.tick(29000,false)==h2t::WifiTrial::Result::Failed);
 std::cout<<"Wi-Fi trial: success, 30-second failure, retry, and monotonic rollover passed\n";
}
