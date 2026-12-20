#pragma once
#include <ArduinoJson.h>
#include <cstring>
#include "irrigation_engine.h"

namespace h2t {
inline const char* wateringMode(Mode mode){
 return mode==Mode::Auto?"AUTO":mode==Mode::SemiAuto?"SEMI_AUTO":mode==Mode::Manual?"MANUAL":"DISABLED";
}
inline const char* wateringStop(StopMode mode){
 return mode==StopMode::AbsoluteTarget?"ABSOLUTE_TARGET":mode==StopMode::RelativeDelta?"RELATIVE_DELTA":mode==StopMode::FixedDuration?"FIXED_DURATION":"COMBINED";
}
inline bool readWateringConfig(JsonVariantConst source,Config& output){
 if(!source.is<JsonObjectConst>())return false;
 Config c;
 auto seconds=[&](const char* name,int maximum,uint32_t& value){
  if(!source[name].is<int>())return false;
  int n=source[name].as<int>();if(n<1||n>maximum)return false;
  value=uint32_t(n)*1000;return true;
 };
 auto number=[&](const char* name,float low,float high,float& value){
  if(!source[name].is<float>()&&!source[name].is<int>())return false;
  value=source[name].as<float>();return std::isfinite(value)&&value>=low&&value<=high;
 };
 const char* mode=source["irrigation_mode"].as<const char*>();
 const char* stop=source["stop_mode"].as<const char*>();
 if(!mode||!stop)return false;
 if(!std::strcmp(mode,"DISABLED"))c.mode=Mode::Disabled;
 else if(!std::strcmp(mode,"MANUAL"))c.mode=Mode::Manual;
 else if(!std::strcmp(mode,"SEMI_AUTO"))c.mode=Mode::SemiAuto;
 else if(!std::strcmp(mode,"AUTO"))c.mode=Mode::Auto;
 else return false; // Weekly schedules are not implemented by the device loop.
 if(!std::strcmp(stop,"ABSOLUTE_TARGET"))c.stopMode=StopMode::AbsoluteTarget;
 else if(!std::strcmp(stop,"RELATIVE_DELTA"))c.stopMode=StopMode::RelativeDelta;
 else if(!std::strcmp(stop,"FIXED_DURATION"))c.stopMode=StopMode::FixedDuration;
 else if(!std::strcmp(stop,"COMBINED"))c.stopMode=StopMode::Combined;
 else return false;
 if(!number("start_threshold",0,99,c.start)||!number("target_moisture",1,100,c.target)||!number("target_delta",0.001f,100,c.delta)||!number("minimum_moisture_improvement",0,100,c.minimumImprovement))return false;
 if(!seconds("pulse_seconds",30,c.pulseMs)||!seconds("soak_seconds",3600,c.soakMs)||!seconds("max_valve_on_seconds",300,c.maxOnMs)||!seconds("max_session_seconds",1800,c.maxSessionMs)||!seconds("max_daily_valve_on_seconds",900,c.dailyBudgetMs)||!seconds("cooldown_seconds",86400,c.cooldownMs)||!seconds("sensor_stale_timeout",120,c.staleMs))return false;
 if(!source["max_cycles"].is<int>()||!source["offline_auto_enabled"].is<bool>())return false;
 int cycles=source["max_cycles"].as<int>();if(cycles<1||cycles>10)return false;
 c.maxCycles=unsigned(cycles);c.offlineAuto=source["offline_auto_enabled"].as<bool>();
 if(c.offlineAuto&&c.mode!=Mode::Auto)return false;
 if(!c.valid()||c.maxOnMs>c.dailyBudgetMs)return false;
 output=c;return true;
}
inline void writeWateringConfig(JsonObject target,const Config& c){
 target["irrigation_mode"]=wateringMode(c.mode);target["stop_mode"]=wateringStop(c.stopMode);
 target["start_threshold"]=c.start;target["target_moisture"]=c.target;target["target_delta"]=c.delta;target["minimum_moisture_improvement"]=c.minimumImprovement;
 target["pulse_seconds"]=c.pulseMs/1000;target["soak_seconds"]=c.soakMs/1000;target["max_valve_on_seconds"]=c.maxOnMs/1000;target["max_session_seconds"]=c.maxSessionMs/1000;target["max_daily_valve_on_seconds"]=c.dailyBudgetMs/1000;target["cooldown_seconds"]=c.cooldownMs/1000;target["sensor_stale_timeout"]=c.staleMs/1000;target["max_cycles"]=c.maxCycles;target["offline_auto_enabled"]=c.offlineAuto;
}
}
