#pragma once
#include <Arduino.h>
#include <LittleFS.h>
#include <ArduinoJson.h>

// Network task owns this journal. Records are removed only by application ACK.
class OfflineJournal {
  static constexpr size_t maxRecords=256;
  static constexpr size_t maxBytes=512*1024;
public:
  bool begin(){if(!LittleFS.exists("/events"))return LittleFS.mkdir("/events");return true;}
  size_t size(){size_t count=0;File dir=LittleFS.open("/events");for(File f=dir.openNextFile();f;f=dir.openNextFile()){++count;f.close();}return count;}
  String path(const String& id){String safe=id;safe.replace("/","_");safe.replace("..","_");return "/events/"+safe+".json";}
  bool append(const char* payload){
    JsonDocument doc;if(deserializeJson(doc,payload))return false;
    String id=doc["event_id"]|"";if(id.isEmpty())return false;
    String name=path(id);if(LittleFS.exists(name))return true;
    bool critical=doc["command_id"].is<const char*>();
    if(size()>=maxRecords||LittleFS.usedBytes()+strlen(payload)>maxBytes){
      if(!critical)return false;
      File dir=LittleFS.open("/events");bool removed=false;
      for(File f=dir.openNextFile();f;f=dir.openNextFile()){
        JsonDocument existing;deserializeJson(existing,f);String candidate=f.path();f.close();
        if(!existing["command_id"].is<const char*>()){removed=LittleFS.remove(candidate);break;}
      }
      if(!removed)return false;
    }
    File f=LittleFS.open(name+".tmp","w");if(!f)return false;
    size_t n=f.print(payload);f.flush();f.close();
    if(n!=strlen(payload))return false;
    return LittleFS.rename(name+".tmp",name);
  }
  String next(){
    File dir=LittleFS.open("/events");String fallback;
    for(File f=dir.openNextFile();f;f=dir.openNextFile()){
      String name=f.name();if(name.endsWith(".tmp")){f.close();continue;}
      String payload=f.readString();f.close();JsonDocument doc;
      if(deserializeJson(doc,payload))continue;
      if(doc["command_id"].is<const char*>())return payload;
      if(fallback.isEmpty())fallback=payload;
    }
    return fallback;
  }
  void acknowledge(const String& id){if(id.length()>0&&id.length()<80)LittleFS.remove(path(id));}
};
