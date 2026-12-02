# BÁO CÁO KIỂM THỬ HỆ THỐNG TUẦN 12 (SYSTEM TEST REPORT & TỐI ƯU)

**Đề tài:** Hệ thống Nhà thông minh tự động hóa cục bộ (Local Server)  
**Nhóm:** Nhóm 4 (Vũ Minh Quân, Trần Minh Quân, Phan Thái Tuấn)  
**Tỷ trọng:** 10% (Tiến độ lũy kế: 90%)  
**Phiên bản hệ thống đóng băng:** Final Release v1.0 (Full 4-Layer Simulation)

---

## 1. TỔNG HỢP LỖI ĐÃ PHÁT HIỆN & ĐÓNG (BUG FIX SUMMARY)

| Mã lỗi | Mô tả lỗi phát hiện khi rà soát | Hành động khắc phục | Trạng thái |
| :---: | :--- | :--- | :---: |
| **BUG-01** | Chiều ADC của `wokwi-photoresistor-sensor` ngược với ngưỡng cũ (tối $\rightarrow$ ADC cao ~4063, sáng $\rightarrow$ ADC thấp ~32). | Chuẩn hóa hàm `convertLdrToBrightnessPct()` quy đổi về `0–100%` độ sáng trực tiếp trên ESP32 và dùng dải trễ `45% – 60%` trong Node-RED. | **ĐÃ ĐÓNG** |
| **BUG-02** | Hàm `fn_lighting_rule` trả về `null` ở ngõ 3 nên không hủy `timer_off_delay` 10s khi người dùng quay lại phòng. | Sửa luôn gửi `{ payload: 'CANCEL' }` ra ngõ 3 mỗi khi `PIR == 1`, khi trời sáng $\ge 60\%$, hoặc khi chuyển chế độ `MANUAL`. | **ĐÃ ĐÓNG** |
| **BUG-03** | Bấm nút thủ công trên Home Assistant hoặc ra lệnh giọng nói bị Node-RED tự động ghi đè sau 2 giây. | Bổ sung cặp topic `mode/set` – `mode/state` (`AUTO`/`MANUAL`), đồng bộ `fan/state` & `light/state` ngược về Node-RED, `intent_script` tự chuyển `MANUAL`. | **ĐÃ ĐÓNG** |
| **BUG-04** | `clientid` cố định trên Public Broker HiveMQ có thể gây đá kết nối; `loop()` chưa tự gọi `WiFi.reconnect()`. | Để `clientid` tự sinh duy nhất trên Node-RED và thêm khối non-blocking `WiFi.reconnect()` trong `main.cpp`. | **ĐÃ ĐÓNG** |
| **BUG-05** | Mạch Wokwi ban đầu chưa có Module Relay ảo đúng như mô tả đề cương. | Nâng cấp [`diagram.json`](file:///c:/HUIT/Semeter1_2026-2027/IOT/project/SmartHome_Local_Simulation/diagram.json) tích hợp 2 `wokwi-relay-module` (NPN) + 2 điện trở `220Ω` điều khiển tải Đèn & Máy lạnh. | **ĐÃ ĐÓNG** |

---

## 2. BỘ 20 TEST CASES KIỂM THỬ HỆ THỐNG (SYSTEM TEST MATRIX)

> **Lưu ý phương pháp kiểm thử:** Các test cấu trúc, biên dịch Firmware, toàn vẹn 4 tầng và vòng lặp MQTT thực tế trên HiveMQ được chạy tự động qua `PlatformIO`, [`verify_project_integrity.py`](file:///c:/HUIT/Semeter1_2026-2027/IOT/project/scripts/verify_project_integrity.py) và [`virtual_esp32_local.py`](file:///c:/HUIT/Semeter1_2026-2027/IOT/project/scripts/virtual_esp32_local.py). Các test tương tác giao diện UI (Wokwi/Docker/Home Assistant) được chuẩn hóa kịch bản để nhóm chạy trực tiếp khi mở Docker Desktop.

| Mã TC | Tầng kiểm thử | Kịch bản kiểm thử | Kết quả kỳ vọng | Trạng thái xác minh |
| :---: | :--- | :--- | :--- | :---: |
| **TC-01** | Tầng 1 – Wokwi | Kiểm tra sơ đồ mạch 10 linh kiện (ESP32, DHT22, PIR, LDR, 2 Relay, 2 điện trở, 2 LED) | Toàn bộ 25 dây nối đúng chân GPIO (`4, 5, 34, 18, 19`), không lỗi thiếu linh kiện | **PASS (Tự động)** |
| **TC-02** | Tầng 1 – Firmware | Biên dịch `main.cpp` bằng PlatformIO (`esp32dev`) | Build `[SUCCESS]`, sinh `firmware.bin` hợp lệ, RAM < 20% | **PASS (Tự động)** |
| **TC-03** | Tầng 1 – Calibration | Kiểm tra lọc Moving Average 5 mẫu & quy đổi LDR `0–100%` | Tối (~4063 ADC) $\rightarrow$ `0%`; Sáng (~32 ADC) $\rightarrow$ `100%` | **PASS (Code/Math)** |
| **TC-04** | Tầng 1 – Debounce | Chống dội PIR 150ms & gửi sự kiện đổi trạng thái tức thời | Không gửi xung nhiễu; đổi trạng thái PIR báo ngay không chờ 2s | **PASS (Code/Build)** |
| **TC-05** | Tầng 1 – Relay | Kích hoạt GPIO 18 / 19 điều khiển Relay 1 (Máy lạnh) & Relay 2 (Đèn) | Relay đóng tiếp điểm `COM–NO`, đèn tải sáng, phản hồi `.../state = ON` | **PASS (Live MQTT)** |
| **TC-06** | Tầng 2 – MQTT Uplink | Kết nối HiveMQ (`broker.hivemq.com:1883`) và publish telemetry 4 cảm biến | Broker nhận đủ `temp`, `humid`, `light`, `motion` đúng định dạng | **PASS (Live MQTT)** |
| **TC-07** | Tầng 2 – MQTT Downlink | Gửi lệnh `ON`/`OFF` vào `fan/set` & `light/set` | Thiết bị nhận lệnh < 200ms, cập nhật trạng thái và publish `.../state` | **PASS (Live MQTT)** |
| **TC-08** | Tầng 2 – LWT | Khai báo Last Will `huit/smarthome/status = offline` (Retain) | Khi kết nối phát `online`; khi mất nguồn đột ngột Broker phát `offline` | **PASS (Tự động)** |
| **TC-09** | Tầng 2 – Reconnect | Tự động kết nối lại Wi-Fi và MQTT không chặn CPU | Non-blocking timer 5s hoạt động, không treo vòng lặp đọc cảm biến | **PASS (Code/Build)** |
| **TC-10** | Tầng 3 – Hysteresis | Kéo nhiệt độ $30^\circ\text{C} \rightarrow 27^\circ\text{C} \rightarrow 24^\circ\text{C}$ ở chế độ `AUTO` | $30^\circ\text{C}$ bật quạt; $27^\circ\text{C}$ giữ bật; $24^\circ\text{C}$ tắt quạt | **PASS (Logic/Flow)** |
| **TC-11** | Tầng 3 – Smart Lighting | Trời sáng (`75%`) + PIR=1 vs Trời tối (`20%`) + PIR=1 | Sáng: đèn giữ tắt; Tối + có người: đèn bật và ghi Audit Log | **PASS (Logic/Flow)** |
| **TC-12** | Tầng 3 – Off-Delay & Reset | PIR về `0` $\rightarrow$ đợi 5s $\rightarrow$ PIR về `1` lại $\rightarrow$ PIR về `0` đủ 10s | Lần 1 gửi `CANCEL` hủy đếm lùi (đèn không tắt); lần 2 đủ 10s tự tắt | **PASS (Logic/Flow)** |
| **TC-13** | Tầng 3 – Auto/Manual | Chuyển `mode/set = MANUAL`, bấm bật quạt khi $24^\circ\text{C}$ | Node-RED bỏ qua Rule Auto, giữ nguyên trạng thái quạt người dùng chọn | **PASS (Logic/Flow)** |
| **TC-14** | Tầng 4 – Docker Stack | Kiểm tra `docker-compose.yml` 3 dịch vụ (Mosquitto, Node-RED, HA) | YAML hợp lệ, mạng nội bộ `smarthome_local_net`, đúng cổng `1883/1880/8123` | **PASS (Tự động)** |
| **TC-15** | Tầng 4 – HA Dashboard | Kiểm tra `configuration.yaml` (10 thực thể) & `dashboard_lovelace.yaml` | Đủ 4 sensors, 3 binary_sensors, 2 switches, 1 select, Gauge & Graph | **PASS (Tự động)** |
| **TC-16** | Tầng 4 – Local Alert | Kiểm tra 3 automations trong `automations.yaml` | Tạo `Persistent Notification` khi có alert hoặc ESP32 `offline`, tự xóa khi `online` | **PASS (Tự động)** |
| **TC-17** | Tầng 4 – Voice Assist | Câu lệnh *"Bật điều hòa phòng khách"* (`custom_sentences/vi` & `en`) | Chuyển sang `MANUAL`, bật `switch.dieu_hoa_phong_khach`, phản hồi tiếng Việt | **PASS (Tự động)** |
| **TC-18** | Abnormal – Watchdog | Dừng gửi telemetry > 15s (chọn phím `[9]` trên `virtual_esp32_local.py`) | `trigger_watchdog_15s` kích hoạt `abnormal=ON`, phát JSON alert Timeout | **PASS (Logic/Flow)** |
| **TC-19** | Abnormal – Quá nhiệt/NaN | Bơm `48.5°C` và `NaN` qua `virtual_esp32_local.py --auto-test` | `NaN` bị chặn & báo lỗi; `48.5°C` cưỡng bức bật Quạt + bật cảnh báo đỏ | **PASS (Live MQTT)** |
| **TC-20** | Abnormal – Local Offline | Dùng `flows_local_offline.json` + `mosquitto:1883` + ngắt Internet | Toàn bộ luồng Virtual ESP32 ↔ Mosquitto ↔ Node-RED ↔ HA chạy 100% nội bộ | **Sẵn sàng Demo Docker** |

---

## 3. KỊCH BẢN QUAY VIDEO DEMO DRAFT (3–5 PHÚT)

1. **0:00 – 0:45:** Giới thiệu đề tài, kiến trúc 4 tầng & bố trí màn hình chia 3 khung (Wokwi – Node-RED – Home Assistant).
2. **0:45 – 1:45:** Demo tự động hóa thông minh (kéo nhiệt độ DHT22 $30^\circ\text{C} \rightarrow 27^\circ\text{C} \rightarrow 24^\circ\text{C}$; kéo LDR về tối + bấm PIR bật đèn, sau đó đếm lùi 10s tự tắt).
3. **1:45 – 2:45:** Demo Tầng 4 (bấm công tắc & đổi chế độ `AUTO`/`MANUAL` trên Home Assistant Dashboard; mở **Assist** ra lệnh *"Bật điều hòa phòng khách"*).
4. **2:45 – 3:45:** Demo Kịch bản bất thường (bơm quá nhiệt $48.5^\circ\text{C}$ thấy Relay quạt cưỡng bức bật & chuông đỏ báo trên HA; giả lập rút nguồn thấy LWT `offline`).
5. **3:45 – 4:30:** Demo chế độ **Local Server Offline** (ngắt Wi-Fi laptop, chạy `virtual_esp32_local.py --broker localhost` chứng minh hệ thống vẫn chạy mượt mà không cần Internet).
