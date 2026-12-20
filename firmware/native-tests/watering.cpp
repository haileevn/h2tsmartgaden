#include "../shared/watering_config.h"
#include <cassert>
#include <limits>
#include <cstdio>

int main(){
 h2t::Config initial;initial.mode=h2t::Mode::SemiAuto;initial.pulseMs=5000;initial.maxOnMs=15000;
 JsonDocument doc;h2t::writeWateringConfig(doc.to<JsonObject>(),initial);
 h2t::Config parsed;assert(h2t::readWateringConfig(doc.as<JsonVariantConst>(),parsed));
 assert(parsed.mode==h2t::Mode::SemiAuto&&parsed.pulseMs==5000&&parsed.maxOnMs==15000);
 assert(!parsed.calibrated&&!parsed.commissioned); // Parsing does not authorize hardware.
 for(const char* key:{"pulse_seconds","max_daily_valve_on_seconds","sensor_stale_timeout","cooldown_seconds"}){
  JsonDocument invalid=doc;invalid[key]=-1;assert(!h2t::readWateringConfig(invalid.as<JsonVariantConst>(),parsed));
  invalid[key]=std::numeric_limits<unsigned>::max();assert(!h2t::readWateringConfig(invalid.as<JsonVariantConst>(),parsed));
  invalid[key]="5";assert(!h2t::readWateringConfig(invalid.as<JsonVariantConst>(),parsed));
  invalid.remove(key);assert(!h2t::readWateringConfig(invalid.as<JsonVariantConst>(),parsed));
 }
 JsonDocument invalid=doc;invalid["pulse_seconds"]=31;assert(!h2t::readWateringConfig(invalid.as<JsonVariantConst>(),parsed));
 invalid=doc;invalid["start_threshold"]=80;assert(!h2t::readWateringConfig(invalid.as<JsonVariantConst>(),parsed));
 invalid=doc;invalid["stop_mode"]="UNKNOWN";assert(!h2t::readWateringConfig(invalid.as<JsonVariantConst>(),parsed));
 invalid=doc;invalid["irrigation_mode"]="SCHEDULED";assert(!h2t::readWateringConfig(invalid.as<JsonVariantConst>(),parsed));
 invalid=doc;invalid["offline_auto_enabled"]=true;assert(!h2t::readWateringConfig(invalid.as<JsonVariantConst>(),parsed));
 invalid["irrigation_mode"]="AUTO";assert(h2t::readWateringConfig(invalid.as<JsonVariantConst>(),parsed));
 invalid=doc;invalid["minimum_moisture_improvement"]=NAN;assert(!h2t::readWateringConfig(invalid.as<JsonVariantConst>(),parsed));
 invalid=doc;invalid["pulse_seconds"]=1.5;assert(!h2t::readWateringConfig(invalid.as<JsonVariantConst>(),parsed));
 std::puts("Watering config serialization, type/range, mode and commissioning guards passed");
}
