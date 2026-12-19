#pragma once
#include <ArduinoJson.h>
#include "../../shared/display_status.h"

inline bool oledText(const String& text, bool required) {
  if ((required && text.isEmpty()) || text.length()>21) return false;
  for (unsigned i=0; i<text.length(); ++i) if (uint8_t(text[i])<32 || uint8_t(text[i])>126) return false;
  return true;
}
inline bool validStudio(JsonVariantConst value) {
  if(value.is<JsonObjectConst>())for(JsonPairConst p:value.as<JsonObjectConst>())if(strcmp(p.key().c_str(),"schema_version")&&strcmp(p.key().c_str(),"label")&&strcmp(p.key().c_str(),"telemetry_seconds")&&strcmp(p.key().c_str(),"display"))return false;
  if (!value.is<JsonObjectConst>() || value["schema_version"].as<int>()!=1 ||
      !value["label"].is<const char*>() || value["label"].as<String>().isEmpty() || value["label"].as<String>().length()>160 ||
      !value["telemetry_seconds"].is<int>() || value["telemetry_seconds"].as<int>()<10 || value["telemetry_seconds"].as<int>()>3600) return false;
  auto display=value["display"];
  if(display.is<JsonObjectConst>())for(JsonPairConst p:display.as<JsonObjectConst>())if(strcmp(p.key().c_str(),"title")&&strcmp(p.key().c_str(),"footer")&&strcmp(p.key().c_str(),"show_ip")&&strcmp(p.key().c_str(),"enabled")&&strcmp(p.key().c_str(),"brightness")&&strcmp(p.key().c_str(),"refresh_seconds"))return false;
  return display.is<JsonObjectConst>() && display["title"].is<const char*>() && display["footer"].is<const char*>() &&
    oledText(display["title"].as<String>(),true) && oledText(display["footer"].as<String>(),false) && display["show_ip"].is<bool>() && display["enabled"].is<bool>() &&
    display["brightness"].is<int>() && display["brightness"].as<int>()>=16 && display["brightness"].as<int>()<=255 &&
    display["refresh_seconds"].is<int>() && display["refresh_seconds"].as<int>()>=1 && display["refresh_seconds"].as<int>()<=5;
}
inline h2t::DisplayPreferences displayPreferences(JsonVariantConst value) {
  h2t::DisplayPreferences result;
  if (!validStudio(value)) return result;
  auto display=value["display"];
  snprintf(result.title,sizeof(result.title),"%.21s",display["title"].as<const char*>());
  snprintf(result.footer,sizeof(result.footer),"%.21s",display["footer"].as<const char*>());
  result.showIp=display["show_ip"].as<bool>();result.enabled=display["enabled"].as<bool>();result.brightness=display["brightness"].as<int>();result.refreshSeconds=display["refresh_seconds"].as<int>();
  return result;
}
