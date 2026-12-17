# Local irrigation engine

Engine chỉ mở khi config hợp lệ, commissioned, calibrated, sensor fresh/valid, không lock, còn daily budget và qua cooldown. Mode AUTO có thể hoạt động offline nếu offlineAuto bật. SEMI_AUTO cần approved=true. MANUAL cần thao tác manual. SCHEDULED cần scheduleDue và trustedTime. DISABLED và EmergencyLocked không mở.

```mermaid
stateDiagram-v2
 [*] --> BootSafe
 BootSafe --> Idle: restore lock và budget
 BootSafe --> Locked: persisted lock
 Idle --> WaitingApproval: SEMI_AUTO + đất khô
 Idle --> Watering: AUTO + precheck
 WaitingApproval --> Watering: approved + precheck
 Watering --> Soaking: pulse complete
 Soaking --> Watering: target chưa đạt và safety hợp lệ
 Watering --> Completed: target / on-time limit
 Soaking --> Completed: target reached
 Watering --> Fault: sensor / timeout
 Soaking --> Fault: no improvement / cycles limit
 Fault --> Locked: persistent fault lock
 Watering --> Locked: emergency stop
```

Stop modes AbsoluteTarget, RelativeDelta, FixedDuration và Combined. Mọi pulse được reserve vào budget bền trước khi mở. Mất điện có thể làm budget bị tính dư bảo thủ. Reboot không tiếp tục phiên cũ và áp cooldown khi đã có budget sử dụng. Không biết budget sau reboot thì không mở.

Daily reset chỉ khi có trusted day advance. Hardware actuator feedback, water volume và sensor flow không được suy luận từ commanded state. Native tests kiểm tra logic nhưng chưa mô phỏng điện hoặc thủy lực.
