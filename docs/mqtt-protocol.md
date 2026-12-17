# MQTT protocol V1

Namespace `h2t/smartgarden/v1/devices/{device_uuid}`. Worker nhận telemetry và commands/ack. Device chỉ được publish các suffix của chính mình, đọc commands/config/desired/sync/ack của chính mình. Worker có service ACL toàn namespace. Anonymous bị chặn.

```mermaid
sequenceDiagram
 participant Device as Thiết bị
 participant Broker as Mosquitto TLS
 participant Worker as MQTT worker
 participant DB as PostgreSQL
 Device->>Broker: telemetry(event_id, boot_id, sequence)
 Broker->>Worker: ACL-authenticated topic
 Worker->>DB: Registry ownership + deduplicate + save
 DB-->>Worker: Commit
 Worker->>Broker: sync/ack(event_id)
 Broker->>Device: application ACK
 Device->>Device: Xóa journal record
 Worker->>Broker: command(command_id, expiry), retain=false
 Broker->>Device: Command
 Device->>Broker: ACKNOWLEDGED / EXECUTING / COMPLETED
 Broker->>Worker: commands/ack
 Worker->>DB: Update command + irrigation result
```

JSON schemas tại packages/shared-contracts. Worker Pydantic validate và giới hạn payload 8 KiB. Topic được xác định tenant từ registry, payload tenant_id không được dùng.

Development có listener 1883 chỉ loopback để chẩn đoán và TLS 8883. Worker/simulator dùng TLS. Production config chỉ listener TLS. CA phát triển có SAN mosquitto/localhost, không phù hợp domain công khai. MQTT auth watcher cập nhật password và ACL atomic rồi SIGHUP broker.

Revocation của kết nối đang hoạt động, certificate rotation và broker HA cần nghiệm thu thêm trước production.
