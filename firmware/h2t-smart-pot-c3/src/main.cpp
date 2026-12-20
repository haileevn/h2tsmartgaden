#include <Arduino.h>
#include <Preferences.h>
#include <LittleFS.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <esp_task_wdt.h>
#include <time.h>
#include "hardware_profile.h"
#include "offline_journal.h"
#include "onboarding.h"
#include "oled_display.h"
#include "../../shared/device_button.h"
#include "../../shared/soil_sensor.h"
#include <esp_partition.h>
#include "../../shared/irrigation_engine.h"

HardwareProfile hardware;
Preferences prefs;
class ValveOutput : public h2t::Valve {
public:
 void command(bool open) override {digitalWrite(hardware.valve,open==hardware.activeHigh?HIGH:LOW);}
} valve;
class PersistentSafety : public h2t::Storage {
public:
 bool saveLock(bool v) override {return prefs.putBool("lock",v)>0;}
 bool reserveBudget(uint32_t v) override {return prefs.putUInt("budget",v)>0;}
} safety;
h2t::Engine* engine=nullptr;
h2t::Config config;
QueueHandle_t incoming, outgoing;
struct Message {char payload[1536];};
String bootId; uint32_t sequence=0,lastSample=0,lastPublish=0;float moisture=0;int rawAdc=-1;bool sensorValid=false;
WiFiClientSecure tls;
PubSubClient mqtt(tls);
OfflineJournal journal;
Onboarding onboarding;
std::atomic<uint32_t> journalDrops{0};
uint32_t eventSequence=0;
QueueHandle_t displaySafetyQueue=nullptr,displayNetworkQueue=nullptr;
QueueHandle_t sensorSnapshotQueue=nullptr;
h2t::SoilCalibration soilCalibration;
uint32_t lastDisplay=0;
h2t::DeviceButton physicalButton;
h2t::ConnectionBlink statusBlink;

void loadCalibration(){
 config=h2t::Config{};JsonDocument doc;bool hasDocument=prefs.isKey("calibration");
 bool parsed=hasDocument&&!deserializeJson(doc,prefs.getString("calibration"));
 soilCalibration=hasDocument?h2t::SoilCalibration{parsed?doc["dry_adc"]|0:0,parsed?doc["wet_adc"]|0:0}:h2t::SoilCalibration{prefs.getInt("dry_adc",0),prefs.getInt("wet_adc",0)};
 config.calibrated=soilCalibration.valid(hardware.adcMaximum)&&(!hasDocument||(parsed&&doc["schema_version"]==1));
 config.commissioned=config.calibrated&&(hasDocument?(doc["commissioned"]|false):prefs.getBool("commissioned",false));
 config.offlineAuto=config.commissioned&&(hasDocument?(doc["offline_auto_enabled"]|false):prefs.getBool("offline_auto",false));
 if(hasDocument&&parsed&&!doc["watering_config"].isNull()){
  h2t::Config stored;
  if(!h2t::readWateringConfig(doc["watering_config"],stored)){config=h2t::Config{};return;}
  stored.calibrated=config.calibrated;stored.commissioned=config.commissioned;
  config=stored;
 }
 String mode=hasDocument?String(doc["mode"]|"DISABLED"):prefs.getString("mode","DISABLED");
 if(!config.commissioned)mode="DISABLED";
 config.mode=mode=="AUTO"?h2t::Mode::Auto:mode=="SEMI_AUTO"?h2t::Mode::SemiAuto:mode=="MANUAL"?h2t::Mode::Manual:mode=="SCHEDULED"?h2t::Mode::Scheduled:h2t::Mode::Disabled;
}
// Safety-loop owner only. Commit DISABLED before clearing a persisted lock.
bool recoverLocalLock(const char* id,double expires,uint32_t submittedAt,uint32_t now){
 if(!onboarding.setupActive()||digitalRead(hardware.button)!=LOW||uint32_t(now-submittedAt)>5000||time(nullptr)<1700000000||expires<=time(nullptr))return false;
 if(engine->open()||!config.calibrated||!sensorValid||uint32_t(now-lastSample)>3000||!soilCalibration.rawValid(rawAdc,hardware.adcMaximum))return false;
 if(prefs.getString("recovery_id")==id)return false;
 // If the previous ticket expired after the local safety loop already cleared
 // the lock, bind a fresh server ticket to the still-DISABLED state. This does
 // not unlock anything and still requires the physical Setup button, fresh ADC
 // and a valid owner-issued ticket.
 if(!engine->locked()){
  String previous=prefs.getString("recovery_id");
  if(config.mode!=h2t::Mode::Disabled||config.commissioned||previous.length()!=36||prefs.getString("recovery_ack")==previous)return false;
  if(prefs.putString("recovery_id",id)==0)return false;
  onboarding.publishNow.store(true);return true;
 }
 JsonDocument document;document["schema_version"]=1;document["dry_adc"]=soilCalibration.dry;document["wet_adc"]=soilCalibration.wet;
 document["mode"]="DISABLED";document["commissioned"]=false;document["offline_auto_enabled"]=false;
 h2t::Config disabled=config;disabled.mode=h2t::Mode::Disabled;disabled.commissioned=false;disabled.offlineAuto=false;
 h2t::writeWateringConfig(document["watering_config"].to<JsonObject>(),disabled);
 String raw;serializeJson(document,raw);
 if(prefs.putString("calibration",raw)==0)return false;
 loadCalibration();
 if(!engine->configure(config)||prefs.putString("recovery_id",id)==0)return false;
 // clearLock is fail-closed; calibration, budget, identity and Wi-Fi are preserved.
 if(!engine->clearLock(true,now))return false;
 lastSample=now-1000;onboarding.publishNow.store(true);return true;
}

// Safety loop only copies bounded POD data into a one-slot queue, with no wait.
void queueDisplay(uint32_t now){
 if(!displaySafetyQueue||uint32_t(now-lastDisplay)<250)return;
 lastDisplay=now;
 h2t::DisplaySafety safety;
 safety.capturedAt=now;safety.sampledAt=lastSample;safety.moisture=moisture;
 safety.rawAdc=rawAdc;
 safety.calibrated=config.calibrated;safety.commissioned=config.commissioned;
 safety.sensorValid=sensorValid;safety.setup=onboarding.setupActive();
 safety.valveCommand=engine->open();safety.mode=config.mode;safety.state=engine->state();
 safety.staleMs=config.staleMs;
 snprintf(safety.reason,sizeof(safety.reason),"%.31s",engine->reason());
 xQueueOverwrite(displaySafetyQueue,&safety);
}
void displayTask(void*){
 OledDisplay oled;
 h2t::DisplaySafety safety;h2t::DisplayNetwork net;
 bool receivedSafety=false;
 char suffix[7];snprintf(suffix,sizeof(suffix),"%06lX",static_cast<unsigned long>(ESP.getEfuseMac()&0xffffff));
 for(;;){
  if(xQueueReceive(displaySafetyQueue,&safety,0)==pdTRUE)receivedSafety=true;
  xQueueReceive(displayNetworkQueue,&net,0);
  if(receivedSafety){
   if(h2t::displayRequired(safety,net.preferences))oled.tick(H2T_OLED_SDA,H2T_OLED_SCL,h2t::displayFrame(safety,net,suffix,millis()),net.preferences.brightness);
   else oled.power(false);
   onboarding.oledAddress.store(oled.connectedAddress());
  }
  vTaskDelay(pdMS_TO_TICKS(uint32_t(net.preferences.refreshSeconds)*1000));
 }
}

void queueJson(JsonDocument& doc){
 if(!doc["event_id"].is<const char*>())doc["event_id"]=bootId+"-e"+String(++eventSequence);
 Message m={};if(measureJson(doc)>=sizeof(m.payload)){++journalDrops;return;}serializeJson(doc,m.payload,sizeof(m.payload));
 if(xQueueSend(outgoing,&m,0)!=pdTRUE)++journalDrops;
}
void acknowledge(const char* id,const char* status){JsonDocument doc;doc["command_id"]=id;doc["status"]=status;doc["moisture_after"]=moisture;doc["valve_commanded_state"]=engine->open();doc["offline_queue_drops"]=journalDrops.load();queueJson(doc);}
// Onboarding owns local USB/AP state. Broker work receives immutable copies;
// a slow DNS/TCP/TLS connection must never stop USB status or recovery RPC.
struct BrokerSettings {
 String deviceId,ca,host,credential;
 int port=8883;
};
QueueHandle_t brokerSettingsQueue=nullptr;
void queueBrokerSettings(){
 auto* settings=new BrokerSettings;
 JsonDocument cloud;auto error=deserializeJson(cloud,onboarding.cloud());
 if(!error){
  settings->deviceId=cloud["device_id"]|"";settings->ca=cloud["ca"]|"";
  settings->host=cloud["mqtt_host"]|"";settings->credential=cloud["mqtt_pass"]|"";settings->port=cloud["mqtt_port"]|8883;
 }else{
  Preferences legacy;legacy.begin("h2t",true);
  settings->deviceId=legacy.getString("device_id");settings->ca=legacy.getString("ca");
  settings->host=legacy.getString("mqtt_host");settings->credential=legacy.getString("mqtt_pass");settings->port=legacy.getUInt("mqtt_port",8883);legacy.end();
 }
 onboarding.mqttEndpoint(settings->host,settings->port);
 // A single producer owns pending snapshots; the consumer takes ownership.
 if(xQueueSend(brokerSettingsQueue,&settings,0)!=pdTRUE){
  BrokerSettings* previous=nullptr;
  if(xQueueReceive(brokerSettingsQueue,&previous,0)==pdTRUE)delete previous;
  if(xQueueSend(brokerSettingsQueue,&settings,0)!=pdTRUE)delete settings;
 }
}
void onboardingTask(void*){
 onboarding.sensorSource([](){
  h2t::SensorSnapshot latest;
  if(sensorSnapshotQueue)xQueuePeek(sensorSnapshotQueue,&latest,0);
  return latest;
 });
 onboarding.begin();queueBrokerSettings();
 uint32_t displayPublished=0;
 for(;;){
  onboarding.tick();
  if(onboarding.credentialsChanged){onboarding.credentialsChanged=false;queueBrokerSettings();}
  if(displayNetworkQueue&&uint32_t(millis()-displayPublished)>=500){
   displayPublished=millis();h2t::DisplayNetwork net;net.capturedAt=displayPublished;
   net.wifi=WiFi.status()==WL_CONNECTED;net.mqtt=onboarding.mqttConnected.load();
   net.paired=onboarding.paired();net.indicator=onboarding.indicatorSnapshot(net.wifi);net.preferences=onboarding.displayPreferencesSnapshot();
   onboarding.displaySetupSnapshot(net);
   String ip=net.wifi?WiFi.localIP().toString():"--";snprintf(net.ip,sizeof(net.ip),"%.15s",ip.c_str());
   xQueueOverwrite(displayNetworkQueue,&net);
  }
  vTaskDelay(pdMS_TO_TICKS(20));
 }
}
// Only this task owns TLS, PubSubClient and the journal. The safety loop and
// local service console communicate with it through queues and atomic flags.
void networkTask(void*){
 BrokerSettings settings;
 String prefix;
 tls.setHandshakeTimeout(5);tls.setTimeout(3);
 mqtt.setBufferSize(2048);mqtt.setSocketTimeout(2);
 onboarding.journalReady.store(journal.begin());
 mqtt.setCallback([](char* topic,byte* payload,unsigned length){
  if(length>=sizeof(Message::payload))return;
  if(String(topic).endsWith("/sync/ack")){JsonDocument doc;if(!deserializeJson(doc,payload,length))journal.acknowledge(doc["event_id"]|"");return;}
  Message m={};memcpy(m.payload,payload,length);xQueueSend(incoming,&m,0);
 });
 uint32_t retry=0,published=0;
 for(;;){
  BrokerSettings* update=nullptr;
  if(xQueueReceive(brokerSettingsQueue,&update,0)==pdTRUE){
   mqtt.disconnect();settings=*update;delete update;
   prefix="h2t/smartgarden/v1/devices/"+settings.deviceId;
   if(!settings.ca.isEmpty())tls.setCACert(settings.ca.c_str());
   mqtt.setServer(settings.host.c_str(),settings.port);retry=millis();
  }
  onboarding.mqttConnected.store(mqtt.connected());onboarding.mqttState.store(mqtt.state());
  Message queued;while(xQueueReceive(outgoing,&queued,0)==pdTRUE){
   if(!journal.append(queued.payload))++journalDrops;
   if(mqtt.connected()){JsonDocument doc;deserializeJson(doc,queued.payload);bool isAck=doc["command_id"].is<const char*>();mqtt.publish((prefix+(isAck?"/commands/ack":"/telemetry")).c_str(),queued.payload,false);}
  }
  if(WiFi.status()==WL_CONNECTED){
   if(!mqtt.connected()&&!settings.deviceId.isEmpty()&&!settings.ca.isEmpty()&&!settings.host.isEmpty()&&time(nullptr)>1700000000&&int32_t(millis()-retry)>=0){
    retry=millis()+5000+esp_random()%5000;
    if(mqtt.connect(settings.deviceId.c_str(),settings.deviceId.c_str(),settings.credential.c_str(),(prefix+"/availability").c_str(),1,true,"offline")){
     onboarding.publishNow.store(true);mqtt.subscribe((prefix+"/commands").c_str(),1);mqtt.subscribe((prefix+"/config/desired").c_str(),1);mqtt.subscribe((prefix+"/sync/ack").c_str(),1);mqtt.publish((prefix+"/availability").c_str(),"online",true);
    }
   }
   if(mqtt.connected()){
    mqtt.loop();
    if(uint32_t(millis()-published)>=1000){
     published=millis();String payload=journal.next();
     if(!payload.isEmpty()){JsonDocument doc;deserializeJson(doc,payload);bool isAck=doc["command_id"].is<const char*>();mqtt.publish((prefix+(isAck?"/commands/ack":"/telemetry")).c_str(),payload.c_str(),false);}
    }
   }
  }
  vTaskDelay(pdMS_TO_TICKS(20));
 }
}
// Format only a completely erased filesystem partition. Never format on corruption.
bool mountJournal(){
 if(LittleFS.begin(false))return true;
 const esp_partition_t* partition=esp_partition_find_first(ESP_PARTITION_TYPE_DATA,ESP_PARTITION_SUBTYPE_DATA_SPIFFS,nullptr);
 if(!partition)return false;
 uint8_t block[1024];
 for(size_t offset=0;offset<partition->size;offset+=sizeof(block)){
  size_t count=std::min(sizeof(block),size_t(partition->size-offset));
  if(esp_partition_read(partition,offset,block,count)!=ESP_OK)return false;
  for(size_t i=0;i<count;++i)if(block[i]!=0xff)return false;
 }
 return LittleFS.begin(true);
}
String activeCommand;h2t::State previousState;
struct LedgerEntry{String id,status;double expires=0;};
LedgerEntry ledger[32];
void loadLedger(){for(int i=0;i<32;++i){String key="cmd"+String(i);String raw=prefs.getString(key.c_str());JsonDocument d;if(!deserializeJson(d,raw)){ledger[i].id=d["id"]|"";ledger[i].status=d["status"]|"FAILED";ledger[i].expires=d["expires"]|0.0;}}}
bool saveLedger(int index){JsonDocument d;d["id"]=ledger[index].id;d["status"]=ledger[index].status;d["expires"]=ledger[index].expires;String raw;serializeJson(d,raw);String key="cmd"+String(index);return prefs.putString(key.c_str(),raw)>0;}
int reserveCommand(const String& id,double expires,time_t clock){
 for(int i=0;i<32;++i)if(ledger[i].id==id)return -2;
 for(int i=0;i<32;++i)if(ledger[i].id.isEmpty()||ledger[i].expires<double(clock)){
  ledger[i].id=id;ledger[i].status="EXECUTING";ledger[i].expires=expires;if(!saveLedger(i))return -1;return i;
 }
 return -1;
}
void setup(){
 // Drive safe before reading any settings or connecting to a network.
 digitalWrite(hardware.valve,hardware.activeHigh?LOW:HIGH);pinMode(hardware.valve,OUTPUT);pinMode(hardware.button,INPUT_PULLUP);
 if(hardware.statusLed>=0){digitalWrite(hardware.statusLed,LOW);pinMode(hardware.statusLed,OUTPUT);}
 Serial.begin(115200);analogReadResolution(hardware.adcBits);prefs.begin("h2t",false);mountJournal();
 engine=new h2t::Engine(safety,valve);engine->boot(prefs.getBool("lock",false),prefs.getUInt("budget",0),prefs.isKey("budget"));
 loadCalibration();
 engine->configure(config);
 loadLedger();bootId=String(esp_random(),HEX)+String(esp_random(),HEX);
 incoming=xQueueCreate(8,sizeof(Message));outgoing=xQueueCreate(32,sizeof(Message));
 brokerSettingsQueue=xQueueCreate(1,sizeof(BrokerSettings*));
 sensorSnapshotQueue=xQueueCreate(1,sizeof(h2t::SensorSnapshot));
 displaySafetyQueue=xQueueCreate(1,sizeof(h2t::DisplaySafety));displayNetworkQueue=xQueueCreate(1,sizeof(h2t::DisplayNetwork));
 if(displaySafetyQueue&&displayNetworkQueue)xTaskCreate(displayTask,"h2t-oled",4096,nullptr,0,nullptr);
 esp_task_wdt_init(5,true);esp_task_wdt_add(nullptr);
 xTaskCreate(onboardingTask,"h2t-setup",16384,nullptr,1,nullptr);
 xTaskCreate(networkTask,"h2t-network",16384,nullptr,1,nullptr);
 Serial.printf("H2T Smart Pot Firmware V5 hardware=%012llX; valve OFF; commissioning pending\n",ESP.getEfuseMac());
}
void loop(){
 uint32_t now=millis();esp_task_wdt_reset();
 static bool wasSetup=false;
 bool pressed=digitalRead(hardware.button)==LOW;
 // Preserve the existing immediate emergency stop while a pulse is active.
 if(pressed&&engine->open())engine->emergency(now);
 auto gesture=physicalButton.tick(pressed,now);
 if(gesture==h2t::ButtonGesture::Hold)onboarding.requestSetup();
 h2t::approvePhysicalButton(gesture,*engine,config.mode,onboarding.setupActive(),now);
 bool inSetup=onboarding.setupActive();
 if(onboarding.calibrationChanged.exchange(false)){engine->stop(now);loadCalibration();h2t::Config applied=config;if(inSetup)applied.mode=h2t::Mode::Disabled;engine->configure(applied);lastSample=now-1000;onboarding.publishNow.store(true);}
 if(inSetup&&!wasSetup){engine->stop(now);h2t::Config blocked=config;blocked.mode=h2t::Mode::Disabled;engine->configure(blocked);}
 if(!inSetup&&wasSetup)engine->configure(config);
 wasSetup=inSetup;
 char recoveryRequest[37];double recoveryExpiry;uint32_t recoverySubmitted;
 if(onboarding.takeClearLockRequest(recoveryRequest,recoveryExpiry,recoverySubmitted))onboarding.finishClearLock(recoverLocalLock(recoveryRequest,recoveryExpiry,recoverySubmitted,millis()));
 if(uint32_t(now-lastSample)>=1000){
  lastSample=now;rawAdc=analogRead(hardware.soilAdc);sensorValid=config.calibrated&&soilCalibration.rawValid(rawAdc,hardware.adcMaximum);moisture=sensorValid?soilCalibration.percent(rawAdc):0;engine->sample(moisture,sensorValid,now);
  h2t::SensorSnapshot sample;sample.sampledAt=now;sample.raw=rawAdc;sample.moisture=moisture;sample.valid=sensorValid;sample.calibrated=config.calibrated;sample.commissioned=config.commissioned;sample.dry=soilCalibration.dry;sample.wet=soilCalibration.wet;sample.locked=engine->locked();snprintf(sample.lockReason,sizeof(sample.lockReason),"%.31s",engine->reason());prefs.getString("recovery_id").toCharArray(sample.recoveryId,sizeof(sample.recoveryId));sample.recoveryConfirmed=sample.recoveryId[0]==0||prefs.getString("recovery_ack")==sample.recoveryId;sample.startThreshold=config.start;sample.targetMoisture=config.target;sample.targetDelta=config.delta;sample.minimumImprovement=config.minimumImprovement;sample.pulseMs=config.pulseMs;sample.soakMs=config.soakMs;sample.maxOnMs=config.maxOnMs;sample.maxSessionMs=config.maxSessionMs;sample.dailyBudgetMs=config.dailyBudgetMs;sample.cooldownMs=config.cooldownMs;sample.staleMs=config.staleMs;sample.maxCycles=config.maxCycles;sample.offlineAuto=config.offlineAuto;sample.stopMode=uint8_t(config.stopMode);snprintf(sample.mode,sizeof(sample.mode),"%s",h2t::displayMode(config.mode));xQueueOverwrite(sensorSnapshotQueue,&sample);
 }
 Message m;
 if(xQueueReceive(incoming,&m,0)==pdTRUE){
  JsonDocument doc;if(!deserializeJson(doc,m.payload)){
   String id=doc["command_id"]|"";String kind=doc["kind"]|"";
   if(doc["emergency_locked"].as<bool>()){engine->emergency(now);}
   String recovered=doc["lock_recovery_confirmed"]|"";
   if(recovered.length()==36&&recovered==prefs.getString("recovery_id")&&!engine->locked()&&config.mode==h2t::Mode::Disabled&&!config.commissioned){
    if(prefs.putString("recovery_ack",recovered)>0)onboarding.publishNow.store(true);
   }

   if(kind=="EMERGENCY_STOP"){engine->emergency(now);acknowledge(id.c_str(),"COMPLETED");}
   else if(kind=="STOP_WATERING"){engine->stop(now);acknowledge(id.c_str(),"COMPLETED");}
   else if(kind=="APPROVE_WATERING"||kind=="WATER_NOW"){
    time_t clock=time(nullptr);
    if(inSetup||id.isEmpty()||clock<1700000000||!doc["expires"].is<double>()||doc["expires"].as<double>()<clock||id.length()>36||!doc["max_seconds"].is<int>()||doc["max_seconds"].as<int>()<1||doc["max_seconds"].as<int>()>300){acknowledge(id.c_str(),"REJECTED");}
    else if(reserveCommand(id,doc["expires"].as<double>(),clock)<0){acknowledge(id.c_str(),"REJECTED");}
    else if(engine->start(now,kind=="APPROVE_WATERING",kind=="WATER_NOW",false,false,uint32_t(doc["max_seconds"].as<int>())*1000)){activeCommand=id;acknowledge(id.c_str(),"ACKNOWLEDGED");acknowledge(id.c_str(),"EXECUTING");}
    else acknowledge(id.c_str(),"REJECTED");
   }
  }
 }
 time_t wall=time(nullptr);
 if(wall>1700000000){uint32_t day=uint32_t(wall/86400),previous=prefs.getUInt("budget_day",0);
  if(previous==0)prefs.putUInt("budget_day",day);
  else if(day>previous&&engine->newDay(true))prefs.putUInt("budget_day",day);
 }
 engine->tick(now,onboarding.mqttConnected.load());
 if(hardware.statusLed>=0){auto indicator=onboarding.indicatorSnapshot(WiFi.status()==WL_CONNECTED);digitalWrite(hardware.statusLed,statusBlink.level(indicator,now)?HIGH:LOW);}
 queueDisplay(now);
 if(!activeCommand.isEmpty()&&(engine->state()==h2t::State::Completed||engine->state()==h2t::State::Fault||engine->state()==h2t::State::Locked||engine->state()==h2t::State::Stopped)){acknowledge(activeCommand.c_str(),engine->state()==h2t::State::Completed?"COMPLETED":"FAILED");for(int i=0;i<32;++i)if(ledger[i].id==activeCommand){ledger[i].status=engine->state()==h2t::State::Completed?"COMPLETED":"FAILED";saveLedger(i);}
 activeCommand="";}
 if(onboarding.publishNow.exchange(false)||uint32_t(now-lastPublish)>=onboarding.telemetrySeconds.load()*1000){lastPublish=now;JsonDocument doc;doc["schema_version"]=1;doc["event_id"]=bootId+"-"+String(++sequence);doc["boot_id"]=bootId;doc["sequence"]=sequence;time_t clock=time(nullptr);doc["timestamp"]=clock>1700000000?clock:0;doc["timestamp_quality"]=clock>1700000000?"SYNCED":"UNKNOWN";if(sensorValid)doc["moisture_percent"]=moisture;else doc["moisture_percent"]=nullptr;if(rawAdc>=0)doc["raw_adc"]=rawAdc;doc["sample_age_ms"]=uint32_t(now-lastSample);doc["calibrated"]=config.calibrated;doc["commissioned"]=config.commissioned;doc["mode"]=h2t::displayMode(config.mode);doc["emergency_locked"]=engine->locked();doc["lock_recovery_id"]=prefs.getString("recovery_id");doc["lock_recovery_ack"]=prefs.getString("recovery_ack");doc["sensor_quality"]=sensorValid?"VALID":"INVALID";doc["valve_commanded_state"]=engine->open();doc["offline_queue_drops"]=journalDrops.load();h2t::writeWateringConfig(doc["irrigation_config"].to<JsonObject>(),config);queueJson(doc);}
 delay(1);
}
