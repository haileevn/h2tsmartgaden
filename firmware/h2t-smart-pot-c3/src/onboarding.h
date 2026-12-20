#pragma once
#include <Arduino.h>
#include <ArduinoJson.h>
#include <Preferences.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <WebServer.h>
#include <DNSServer.h>
#include <atomic>
#include "cloud_ca.h"
#include "portal_page.h"
#include "hardware_profile.h"
#include "studio_profile.h"
#include "../../shared/wifi_change.h"
#include "../../shared/irrigation_engine.h"
#include "../../shared/connection_indicator.h"
#include "../../shared/soil_sensor.h"
#include "../../shared/watering_config.h"

// Owned by the network task. Only atomic flags are shared with the safety loop.
class Onboarding {
 Preferences store;
 WebServer web{80};
 DNSServer dns;
 String hardwareId,setupPassword,factorySecret,line,cloudState="Chờ Wi-Fi";
 uint32_t setupUntil=0,wifiRetry=0,bootstrapRetry=0;
 bool ap=false,reconnect=false,scanStarted=false,timeStarted=false,serialOverflow=false;
 std::atomic<h2t::SetupConnectionPhase> setupPhase{h2t::SetupConnectionPhase::AwaitingInput};
 std::atomic<bool> requested{false};
 std::atomic<bool> clearLockRequested{false},clearLockDone{true},clearLockSuccess{false};
 char recoveryId[37] = "";
 double recoveryExpires = 0;
 uint32_t recoverySubmittedAt = 0;
 h2t::DisplayPreferences displayPrefs;
 h2t::WifiTrial wifiTrial;
 String wifiPhase="IDLE",wifiMessage,pendingWifiRaw,candidateSsid;
 bool startWifiPending=false;
 h2t::SensorSnapshot (*readSensor)()=nullptr;
 String mqttHost;
 int mqttPort=8883;
 void loadStudio(){JsonDocument config;if(!deserializeJson(config,store.getString("studio"))&&validStudio(config)){displayPrefs=displayPreferences(config);telemetrySeconds.store(config["telemetry_seconds"].as<int>());}}

 bool local(){return web.client().localIP()==WiFi.softAPIP();}
 bool authorized(){
  if(!local()||!active.load())return false;
  if(web.hostHeader()!="192.168.4.1")return false;
  String origin=web.header("Origin");
  if(!origin.isEmpty()&&origin!="http://192.168.4.1")return false;
  return web.header("X-H2T-Key")==setupPassword;
 }
 void reply(JsonDocument& doc){String result;serializeJson(doc,result);web.sendHeader("Cache-Control","no-store");web.send(200,"application/json",result);}
 static String randomHex(size_t count){String result;for(size_t i=0;i<count;++i){char b[3];snprintf(b,sizeof(b),"%02x",uint8_t(esp_random()));result+=b;}return result;}
 bool save(const char* key,const String& value){return value.isEmpty()?(!store.isKey(key)||store.remove(key)):store.putString(key,value)>0;}
 void portal(){
  WiFi.mode(WIFI_AP_STA);
  WiFi.softAP(("H2T-Setup-"+hardwareId.substring(hardwareId.length()-6)).c_str(),setupPassword.c_str(),1,false,2);
  dns.start(53,"*",WiFi.softAPIP());web.begin();ap=true;
 }
 void open(){setupUntil=millis()+600000;setupPhase.store(wifiTrial.running()||startWifiPending?h2t::SetupConnectionPhase::TryingNetwork:h2t::SetupConnectionPhase::AwaitingInput);active.store(true);if(!ap)portal();}
 void handleHttp(const String& method){
  if(!authorized()){web.send(403,"application/json","{\"error\":\"Mã cài đặt hoặc cửa sổ cài đặt không hợp lệ\"}");return;}
  JsonDocument req,res;
  if(web.arg("plain").length()>2048||deserializeJson(req,web.arg("plain"))){web.send(400,"application/json","{\"error\":\"JSON không hợp lệ\"}");return;}
  dispatch(method,req,res,false);reply(res);
 }
 void dispatch(const String& method,JsonDocument& req,JsonDocument& res,bool usb){
  // Read the current mailbox at dispatch time, including after slow TLS/MQTT
  // work. Never answer USB from a cache updated only after onboarding.tick().
  h2t::SensorSnapshot sensor;
  if((method=="status"||method=="calibrate_sensor"||method=="configure_watering"||method=="commission"||method=="clear_emergency_lock")&&readSensor) sensor=readSensor();
  if(method=="status"){
   res["hardware_id"]=hardwareId;res["server_url"]="https://sg.h2t.dev";
   res["wifi"]=WiFi.status()==WL_CONNECTED?"Đã kết nối":"Chưa kết nối";
   JsonDocument profile;deserializeJson(profile,store.getString("profile"));res["ssid"]=profile["ssid"]|"";res["cloud"]=store.getString("device_id").isEmpty()?cloudState:(mqttConnected.load()?"Đã đăng ký và kết nối MQTT":"Đã đăng ký; chờ MQTT");
   res["code"]=store.getString("code");res["device_id"]=store.getString("device_id");
   res["factory_ready"]=true;res["paired"]=!store.getString("device_id").isEmpty();
   res["setup_active"]=active.load();res["telemetry_seconds"]=telemetrySeconds.load();
   res["mqtt"]=mqttConnected.load();res["label"]=profile["label"]|"H2T Smart Pot";
   res["journal_ready"]=journalReady.load();res["firmware"]="H2T V5 · " H2T_CHIP_FAMILY " · USB2 REC2";res["board_id"]=H2T_PROFILE_ID;res["setup_pin"]=H2T_SETUP_PIN;res["soil_pin"]=H2T_SOIL_ADC;res["valve_pin"]=H2T_VALVE_PIN;
   auto indicator=indicatorSnapshot(WiFi.status()==WL_CONNECTED);
   res["oled_connected"]=oledAddress.load()!=0;res["oled_address"]=oledAddress.load();res["oled_sda"]=H2T_OLED_SDA;res["oled_scl"]=H2T_OLED_SCL;res["led_pin"]=H2T_STATUS_LED_PIN;res["led_pattern"]=h2t::connectionLabel(indicator);
   res["wifi_change"]=wifiPhase;res["wifi_message"]=wifiMessage;res["studio_supported"]=true;
   const uint32_t now=millis();
   bool fresh=sensor.fresh(now);
   res["watering_supported"]=true;res["sensor_supported"]=true;res["raw_adc"]=fresh?sensor.raw:-1;res["sample_fresh"]=fresh;
   if(sensor.raw>=0)res["sample_age_ms"]=sensor.ageMs(now);
   res["calibrated"]=sensor.calibrated;res["commissioned"]=sensor.commissioned;
   res["mode"]=sensor.mode;res["emergency_locked"]=sensor.locked;
   res["lock_reason"]=sensor.lockReason;res["lock_recovery_supported"]=true;res["lock_recovery_resume_supported"]=true;res["lock_recovery_id"]=sensor.recoveryId;
   res["lock_recovery_pending"]=!sensor.recoveryConfirmed;
   res["lock_recovery_state"]=clearLockDone.load()?(clearLockSuccess.load()?"CLEARED":recoveryId[0]?"FAILED":"IDLE"):"PENDING";
   res["start_threshold"]=sensor.startThreshold;res["target_moisture"]=sensor.targetMoisture;res["target_delta"]=sensor.targetDelta;res["minimum_moisture_improvement"]=sensor.minimumImprovement;
   res["pulse_seconds"]=sensor.pulseMs/1000;res["soak_seconds"]=sensor.soakMs/1000;res["max_valve_on_seconds"]=sensor.maxOnMs/1000;res["max_session_seconds"]=sensor.maxSessionMs/1000;res["max_daily_valve_on_seconds"]=sensor.dailyBudgetMs/1000;res["cooldown_seconds"]=sensor.cooldownMs/1000;res["sensor_stale_timeout"]=sensor.staleMs/1000;res["max_cycles"]=sensor.maxCycles;res["offline_auto_enabled"]=sensor.offlineAuto;res["stop_mode"]=sensor.stopMode==0?"ABSOLUTE_TARGET":sensor.stopMode==1?"RELATIVE_DELTA":sensor.stopMode==2?"FIXED_DURATION":"COMBINED";
   if(sensor.calibrated){res["dry_adc"]=sensor.dry;res["wet_adc"]=sensor.wet;}
   if(fresh&&sensor.valid)res["moisture_percent"]=sensor.moisture;else res["moisture_percent"]=nullptr;
   res["clock_synced"]=time(nullptr)>1700000000;res["mqtt_state"]=mqttState.load();
   res["mqtt_host"]=mqttHost;res["mqtt_port"]=mqttPort;
   res["mqtt_diagnostic"]=mqttConnected.load()?"MQTT đã kết nối":WiFi.status()!=WL_CONNECTED?"Chưa có Wi-Fi":time(nullptr)<=1700000000?"Chờ đồng bộ giờ NTP trước TLS":mqttState.load()==4||mqttState.load()==5?"Broker từ chối tài khoản; kiểm tra mqtt-auth-sync":"Chưa kết nối MQTT; kiểm tra TCP 8883, DNS, TLS và broker";
   JsonDocument studio;if(!deserializeJson(studio,store.getString("studio"))&&validStudio(studio)){res["label"]=studio["label"];if(usb)res["studio_config"]=studio;}
   if(usb&&active.load()){res["setup_ssid"]="H2T-Setup-"+hardwareId.substring(hardwareId.length()-6);res["setup_password"]=setupPassword;}
   return;
  }
  if(!active.load()){res["error"]="Giữ nút cài đặt GPIO"+String(H2T_SETUP_PIN)+" trong 3 giây để mở cửa sổ cài đặt";return;}
  if(method=="factory_identity"&&usb){res["hardware_id"]=hardwareId;res["factory_secret"]=factorySecret;return;}
  if(method=="calibrate_sensor"){
   if(!usb||digitalRead(H2T_SETUP_PIN)!=LOW){res["error"]="Kết nối USB và giữ nút Setup khi lưu hiệu chuẩn";return;}
   h2t::SoilCalibration values{req["dry_adc"]|-1,req["wet_adc"]|-1};
   if(!values.valid()||!req["dry_adc"].is<int>()||!req["wet_adc"].is<int>()) {res["error"]="Hai mốc ADC phải nằm trong 1–4094 và cách nhau ít nhất 100";return;}
   if(!sensor.captureValid(millis())){res["error"]="Chưa có mẫu ADC hợp lệ mới; kiểm tra nguồn, GND và AOUT";return;}
   JsonDocument document;document["schema_version"]=1;document["dry_adc"]=values.dry;document["wet_adc"]=values.wet;document["mode"]="DISABLED";document["commissioned"]=false;document["offline_auto_enabled"]=false;
   String raw;serializeJson(document,raw);Preferences calibration;calibration.begin("h2t",false);
   bool ok=calibration.putString("calibration",raw)>0;calibration.end();
   if(!ok){res["error"]="Không lưu được hiệu chuẩn";return;}
   calibrationChanged.store(true);publishNow.store(true);res["saved"]=true;res["reboot_required"]=false;res["mode"]="DISABLED";res["commissioned"]=false;return;
  }
  if(method=="clear_emergency_lock"){
   if(!usb||digitalRead(H2T_SETUP_PIN)!=LOW){res["error"]="Kết nối USB và giữ nút Setup khi gỡ khóa";return;}
   if(!clearLockDone.load()){res["error"]="Đang xử lý phục hồi; đọc lại trạng thái USB, không gửi lặp";return;}
   if(!req["confirm_valve_power_off"].is<bool>()||!req["confirm_valve_power_off"].as<bool>()||!req["confirm_fault_reviewed"].is<bool>()||!req["confirm_fault_reviewed"].as<bool>()){res["error"]="Xác nhận ngắt nguồn van và đã kiểm tra nguyên nhân khóa";return;}
   if(!sensor.calibrated||!sensor.captureValid(millis())){res["error"]="Cần hiệu chuẩn và mẫu ADC hợp lệ mới trước khi gỡ khóa";return;}
   String id=req["recovery_id"]|"";double expires=req["expires"]|0.0;
   if(id.length()!=36||!std::isfinite(expires)||time(nullptr)<1700000000||expires<=time(nullptr)||expires>time(nullptr)+300){res["error"]="Phiếu phục hồi không hợp lệ/hết hạn hoặc ESP32 chưa đồng bộ giờ";return;}
   for(unsigned i=0;i<id.length();++i)if(!isxdigit(id[i])&&id[i]!='-'){res["error"]="Mã phục hồi không hợp lệ";return;}
   id.toCharArray(recoveryId,sizeof(recoveryId));recoveryExpires=expires;recoverySubmittedAt=millis();
   clearLockSuccess.store(false);clearLockDone.store(false);clearLockRequested.store(true);
   // Only the safety loop may mutate Engine/NVS. USB receives a pending receipt.
   res["pending"]=true;res["recovery_id"]=id;return;
  }
  if(method=="configure_watering"||method=="commission"){
   if(!usb||digitalRead(H2T_SETUP_PIN)!=LOW){res["error"]="Kết nối USB và giữ nút Setup khi lưu cấu hình tưới";return;}
   if(calibrationChanged.load()){res["error"]="Đang áp dụng hiệu chuẩn; chờ cập nhật trạng thái rồi thử lại";return;}
   h2t::Config candidate;
   if(!h2t::readWateringConfig(req["config"],candidate)){res["error"]="Cấu hình tưới không hợp lệ; kiểm tra ngưỡng và giới hạn thời gian";return;}
   if(!sensor.calibrated||!sensor.captureValid(millis())||!h2t::SoilCalibration{sensor.dry,sensor.wet}.valid()){res["error"]="Cần lưu hiệu chuẩn và có mẫu ADC hợp lệ mới trước khi cấu hình tưới";return;}
   if(!sensor.recoveryConfirmed&&candidate.mode!=h2t::Mode::Disabled){res["error"]="Chờ server xác nhận phục hồi qua MQTT trước khi bật tưới";return;}
   if(sensor.locked&&candidate.mode!=h2t::Mode::Disabled){res["error"]="Thiết bị đang khóa an toàn; cấu hình không được xóa khóa";return;}
   Preferences calibration;calibration.begin("h2t",false);
   // One document commits calibration and operation together. Setup and RAM
   // remain DISABLED until the user explicitly restarts the device.
   JsonDocument document;document["schema_version"]=1;document["dry_adc"]=sensor.dry;document["wet_adc"]=sensor.wet;document["mode"]=h2t::wateringMode(candidate.mode);document["commissioned"]=true;document["offline_auto_enabled"]=candidate.offlineAuto;
   h2t::writeWateringConfig(document["watering_config"].to<JsonObject>(),candidate);
   bool ok=true;
   if(!calibration.isKey("budget")){
    time_t clock=time(nullptr);ok=calibration.putUInt("budget",clock>1700000000?0:candidate.dailyBudgetMs)>0;
    if(clock>1700000000)ok=ok&&calibration.putUInt("budget_day",uint32_t(clock/86400))>0;
   }
   String raw;serializeJson(document,raw);ok=ok&&calibration.putString("calibration",raw)>0;calibration.end();
   if(ok){res["saved"]=true;res["reboot_required"]=true;res["mode"]=h2t::wateringMode(candidate.mode);res["commissioned"]=true;}else res["error"]="Không lưu được cấu hình tưới";
   return;
  }
  if(method=="scan"){
   int n=WiFi.scanComplete();
   if(!scanStarted||n==WIFI_SCAN_FAILED){WiFi.scanNetworks(true);scanStarted=true;res["pending"]=true;return;}
   if(n==WIFI_SCAN_RUNNING){res["pending"]=true;return;}
   auto networks=res["networks"].to<JsonArray>();
   for(int i=0;i<n&&i<25;++i){auto row=networks.add<JsonObject>();row["ssid"]=WiFi.SSID(i);row["rssi"]=WiFi.RSSI(i);}
   WiFi.scanDelete();scanStarted=false;return;
  }
  if(method=="studio_configure"){
   // USB is a physical service console; the web Studio separately requires platform-admin authentication.
   if(!usb||digitalRead(H2T_SETUP_PIN)!=LOW){res["error"]="Giữ nút Setup và kết nối USB để lưu profile quản trị";return;}
   if(!validStudio(req["config"])) {res["error"]="Profile không hợp lệ: kiểm tra phiên bản, giới hạn và chữ OLED không dấu";return;}
   String raw;serializeJson(req["config"],raw);
   if(!save("studio",raw)){res["error"]="Không lưu được profile";return;}
   loadStudio();publishNow.store(true);res["saved"]=true;return;
  }
  if(method!="configure"&&method!="wifi_configure"){res["error"]="Lệnh không hỗ trợ";return;}
  if(wifiTrial.running()||startWifiPending){res["error"]="Đang thử Wi-Fi, chờ kết quả trước khi đổi lại";return;}

  String ssid=req["ssid"]|"",password=req["wifi_pass"]|"",ticket=req["pairing_token"]|"";
  JsonDocument profile;deserializeJson(profile,store.getString("profile"));
  if(req["keep_password"]|false){if(ssid!=String(profile["ssid"]|"")){res["error"]="Chỉ giữ mật khẩu khi tên Wi-Fi không đổi";return;}password=profile["wifi_pass"]|"";}
  if(ssid.isEmpty()||ssid.length()>32||password.length()>63||(!password.isEmpty()&&password.length()<8)||(!ticket.isEmpty()&&(ticket.length()<40||ticket.length()>64))){res["error"]="Kiểm tra SSID, mật khẩu 8–63 ký tự và mã ghép";return;}
  if(method=="wifi_configure"&&password.isEmpty()&&!(req["open_network"]|false)&&!(req["keep_password"]|false)){res["error"]="Nhập mật khẩu hoặc xác nhận mạng không có mật khẩu";return;}
  if(!ticket.isEmpty()&&!store.getString("device_id").isEmpty()){res["error"]="Thiết bị đã ghép. Không cần mã khi đổi Wi-Fi";return;}
  if(method=="configure"&&store.getString("studio").isEmpty()){
   String label=req["label"]|"H2T Smart Pot";int interval=req["telemetry_seconds"]|60;
   if(label.length()>160||interval<10||interval>3600){res["error"]="Tên hoặc chu kỳ gửi không hợp lệ";return;}
   profile["label"]=label;profile["telemetry_seconds"]=interval;
  }
  profile["ssid"]=ssid;profile["wifi_pass"]=password;
  String raw;serializeJson(profile,raw);
  if((!ticket.isEmpty()&&!save("ticket",ticket))||!save("wifi_pending",raw)){res["error"]="Không lưu được cấu hình thử";return;}
  pendingWifiRaw=raw;startWifiPending=true;wifiPhase="CONNECTING";setupPhase.store(h2t::SetupConnectionPhase::TryingNetwork);wifiMessage="Đang thử mạng mới trong 30 giây; mạng cũ vẫn được giữ";
  res["saved"]=true;res["wifi_change"]=wifiPhase;
 }
 void startWifiTrial(){
  JsonDocument candidate;if(deserializeJson(candidate,pendingWifiRaw)){store.remove("wifi_pending");return;}
  candidateSsid=candidate["ssid"]|"";
  WiFi.disconnect();wifiTrial.start(millis());wifiPhase="CONNECTING";setupPhase.store(h2t::SetupConnectionPhase::TryingNetwork);
 }
 void tickWifiTrial(){
  if(!wifiTrial.running())return;
  if(wifiTrial.shouldBegin(WiFi.status()==WL_CONNECTED)){
   JsonDocument candidate;deserializeJson(candidate,pendingWifiRaw);String password=candidate["wifi_pass"]|"";
   WiFi.begin(candidateSsid.c_str(),password.c_str());
  }
  auto result=wifiTrial.tick(millis(),WiFi.status()==WL_CONNECTED&&WiFi.SSID()==candidateSsid);
  if(result==h2t::WifiTrial::Result::Waiting)return;
  bool connected=result==h2t::WifiTrial::Result::Connected;
  bool committed=connected&&save("profile",pendingWifiRaw);
  if(committed){
   JsonDocument profile;deserializeJson(profile,pendingWifiRaw);telemetrySeconds.store(profile["telemetry_seconds"]|60);loadStudio();
   wifiPhase="CONNECTED";setupPhase.store(h2t::SetupConnectionPhase::AcceptedNetwork);wifiMessage="Đã kết nối và lưu Wi-Fi mới. Thiết bị vẫn thuộc tài khoản cũ.";publishNow.store(true);
  }else{
   wifiPhase="FAILED";setupPhase.store(h2t::SetupConnectionPhase::AwaitingInput);wifiMessage=connected?"Không lưu được Wi-Fi; đã giữ cấu hình cũ":"Chưa kết nối được. Kiểm tra mật khẩu/mạng 2.4 GHz; cấu hình cũ vẫn còn.";
   connectWifi();
  }
  store.remove("wifi_pending");pendingWifiRaw="";candidateSsid="";
 }

 void serial(){
  // Bound work per iteration and discard oversized lines in their entirety.
  for(int i=0;i<512&&Serial.available();++i){char c=Serial.read();
   if(c!='\n'){if(line.length()<2048&&!serialOverflow)line+=c;else serialOverflow=true;continue;}
   JsonDocument req,res;auto err=deserializeJson(req,line);line="";
   if(serialOverflow){serialOverflow=false;continue;}
   if(err||!req["id"].is<int>()||!req["method"].is<const char*>())continue;
   int id=req["id"];dispatch(req["method"].as<String>(),req,res,true);
   res["id"]=id;res["protocol"]="h2t-setup-v1";serializeJson(res,Serial);Serial.println();
  }
 }
 void connectWifi(){
  JsonDocument profile;deserializeJson(profile,store.getString("profile"));
  String ssid=profile["ssid"]|"",password=profile["wifi_pass"]|"";
  if(ssid.isEmpty())return;
  WiFi.disconnect();WiFi.begin(ssid.c_str(),password.c_str());wifiRetry=millis()+30000;
 }
 void bootstrap(){
  String ticket=store.getString("ticket");
  if(ticket.isEmpty()||!store.getString("device_id").isEmpty())return;
  bootstrapRetry=millis()+15000;
  if(time(nullptr)<1700000000){cloudState="Chờ đồng bộ giờ để xác minh TLS";return;}
  WiFiClientSecure client;client.setCACert(H2T_CLOUD_CA);client.setTimeout(5);client.setHandshakeTimeout(5);
  HTTPClient http;http.useHTTP10(true);http.setConnectTimeout(5000);http.setTimeout(5000);
  if(!http.begin(client,"https://sg.h2t.dev/api/v1/provisioning/bootstrap")){cloudState="Không khởi tạo được HTTPS";return;}
  http.addHeader("Content-Type","application/json");
  JsonDocument body;body["hardware_id"]=hardwareId;body["factory_secret"]=factorySecret;body["pairing_token"]=ticket;String raw;serializeJson(body,raw);
  int code=http.POST(raw);
  if(code==200){
   if(http.getSize()>12288){cloudState="Phản hồi server quá lớn";http.end();return;}
   JsonDocument result;auto error=deserializeJson(result,http.getStream());
   String id=result["device_id"]|"",credential=result["mqtt_pass"]|"",host=result["mqtt_host"]|"",ca=result["ca"]|"";
   if(error||id.length()!=36||credential.length()<32||host.isEmpty()||ca.indexOf("-----BEGIN CERTIFICATE-----")<0){cloudState="Phản hồi server không hợp lệ";}
   else {
    // Commit credentials together; a lost HTTPS response can retry the same ticket.
    String receipt;serializeJson(result,receipt);
    if(save("cloud",receipt)){save("device_id",id);save("code",result["code"]|"");store.remove("ticket");cloudState="Đã đăng ký; chờ MQTT";credentialsChanged=true;}
    else cloudState="Không lưu được định danh";
   }
  }else {cloudState=code==409?"Mã hết hạn hoặc thiết bị đã có chủ; cấp mã mới trên web":code==403?"Định danh chưa được đăng ký hoặc quyền đã bị thu hồi":"Chưa kết nối server (HTTPS "+String(code)+")";}
  http.end();
 }
public:
 std::atomic<bool> active{false},mqttConnected{false},journalReady{false},publishNow{false};
 std::atomic<uint32_t> telemetrySeconds{60};
 std::atomic<uint8_t> oledAddress{0};
 std::atomic<bool> calibrationChanged{false};
 std::atomic<int> mqttState{-1};
 void sensorSource(h2t::SensorSnapshot (*source)()){readSensor=source;}
 bool takeClearLockRequest(char (&id)[37], double& expires, uint32_t& submittedAt){
  if(!clearLockRequested.exchange(false))return false;
  memcpy(id,recoveryId,sizeof(id));expires=recoveryExpires;submittedAt=recoverySubmittedAt;return true;
 }
 void finishClearLock(bool success){clearLockSuccess.store(success);clearLockDone.store(true);}
 void mqttEndpoint(const String& host,int port){mqttHost=host;mqttPort=port;}
 bool credentialsChanged=false;
 void requestSetup(){requested.store(true);}
 bool setupActive() const {return active.load()||requested.load();}
 h2t::ConnectionIndicator indicatorSnapshot(bool wifi) const {
  return h2t::connectionIndicator(setupActive(),wifi,true,requested.load()?h2t::SetupConnectionPhase::AwaitingInput:setupPhase.load());
 }
 String cloud(){return store.getString("cloud");}
 bool paired(){return !store.getString("device_id").isEmpty();}
 h2t::DisplayPreferences displayPreferencesSnapshot() const{return displayPrefs;}
 void displaySetupSnapshot(h2t::DisplayNetwork& snapshot) const {
  // Called only by the network owner. Do not expose home Wi-Fi/MQTT secrets.
  if(active.load()&&ap&&int32_t(setupUntil-millis())>0&&setupPassword.length()==16){
   snapshot.setupExpiresAt=setupUntil;
   setupPassword.toCharArray(snapshot.setupPassword,sizeof(snapshot.setupPassword));
  }
 }
 void begin(){
  // Start the RF entropy source before generating per-device secrets.
  WiFi.mode(WIFI_STA);WiFi.persistent(false);
  store.begin("h2t-net",false);hardwareId=String(H2T_HARDWARE_PREFIX)+"-";char mac[13];snprintf(mac,sizeof(mac),"%012llX",ESP.getEfuseMac());hardwareId+=mac;
  setupPassword=store.getString("setup_pass");if(setupPassword.length()<16){setupPassword=randomHex(8);save("setup_pass",setupPassword);}
  factorySecret=store.getString("factory_secret");if(factorySecret.length()!=64){factorySecret=randomHex(32);save("factory_secret",factorySecret);}
  // Migrate existing USB-provisioned installations without losing Wi-Fi or MQTT settings.
  Preferences legacy;legacy.begin("h2t",true);
  if(store.getString("profile").isEmpty()&&!legacy.getString("ssid").isEmpty()){
   JsonDocument profile;profile["ssid"]=legacy.getString("ssid");profile["wifi_pass"]=legacy.getString("wifi_pass");profile["label"]="H2T Smart Pot";profile["telemetry_seconds"]=60;
   String raw;serializeJson(profile,raw);save("profile",raw);
  }
  if(store.getString("cloud").isEmpty()&&!legacy.getString("device_id").isEmpty()){
   JsonDocument cloud;for(const char* key:{"device_id","mqtt_host","mqtt_pass","ca"})cloud[key]=legacy.getString(key);cloud["mqtt_port"]=legacy.getUInt("mqtt_port",8883);
   String raw;serializeJson(cloud,raw);save("cloud",raw);
  }
  legacy.end();
  // Resume an atomic credential commit interrupted before auxiliary fields were written.
  JsonDocument receipt;if(!deserializeJson(receipt,cloud())&&receipt["device_id"].is<const char*>()){save("device_id",receipt["device_id"].as<String>());save("code",receipt["code"]|"");store.remove("ticket");}
  JsonDocument profile;if(!deserializeJson(profile,store.getString("profile")))telemetrySeconds.store(profile["telemetry_seconds"]|60);
  WiFi.mode(WIFI_STA);
  loadStudio();
  const char* headers[]={"X-H2T-Key","Origin"};web.collectHeaders(headers,2);
  web.on("/",HTTP_GET,[this](){if(!local()||!active.load()){web.send(403);return;}web.sendHeader("Cache-Control","no-store");web.sendHeader("Content-Security-Policy","default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'");web.send_P(200,"text/html; charset=utf-8",H2T_PORTAL);});
  for(const char* method:{"status","scan","configure","wifi_configure"}){String name=method;web.on(("/api/"+name).c_str(),HTTP_POST,[this,name](){handleHttp(name);});}
  web.onNotFound([this](){if(!local()){web.send(403);return;}web.sendHeader("Location","http://192.168.4.1/");web.send(302,"text/plain","");});
  if(store.getString("profile").isEmpty()||store.getString("device_id").isEmpty())open();
  pendingWifiRaw=store.getString("wifi_pending");if(!pendingWifiRaw.isEmpty()){startWifiPending=true;open();}else connectWifi();
 }
 void tick(){
  // Publish active before clearing requested so the safety loop never sees a gap.
  if(requested.load()){open();requested.store(false);}
  serial();
  if(active.load()&&int32_t(millis()-setupUntil)>=0){active.store(false);dns.stop();web.stop();WiFi.softAPdisconnect(true);WiFi.mode(WIFI_STA);ap=false;}
  if(ap){dns.processNextRequest();web.handleClient();}
  if(startWifiPending){startWifiPending=false;startWifiTrial();}
  tickWifiTrial();
  if(reconnect){reconnect=false;connectWifi();}
  if(!wifiTrial.running()&&WiFi.status()!=WL_CONNECTED&&int32_t(millis()-wifiRetry)>=0)connectWifi();
  if(WiFi.status()==WL_CONNECTED){
   if(!timeStarted){configTime(0,0,"pool.ntp.org","time.cloudflare.com");timeStarted=true;}
   if(!wifiTrial.running()&&int32_t(millis()-bootstrapRetry)>=0)bootstrap();
  }
 }
};
