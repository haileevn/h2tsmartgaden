# Đấu dây tham khảo

```mermaid
flowchart LR
 P[Adapter DC 12V] --> F[Cầu chì + chống ngược cực]
 F --> V[Van NC 12V]
 V --> M[MOSFET drain]
 M --> G[Ground chung]
 F --> B[Buck 12V xuống 5V]
 B --> E[ESP32-C3 board input đã xác minh]
 E --> S[Sensor 3.3V đã xác minh]
 S --> A[Analog output đến ADC profile]
 E --> R[Valve GPIO qua driver phù hợp]
 R --> M
 PD[Gate pull-down] --> M
 D[Flyback bảo vệ qua coil] --- V
```

Đây là topology tham khảo, chưa là schematic đủ thông số. Van không lấy nguồn từ GPIO. MOSFET và ESP32 dùng ground chung theo thiết kế đã review. Flyback mắc đúng cực, rating phù hợp coil. Gate pull-down bảo đảm mặc định OFF cả trước khi firmware chạy.

Chưa xác định model nên không tự đặt trị số linh kiện. Đo voltage sensor output trước nối ADC, kiểm tra output lúc boot/reset bằng thiết bị đo khi chưa cấp nước.
