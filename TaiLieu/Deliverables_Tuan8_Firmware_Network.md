# BÁO CÁO NGHIỆM THU TUẦN 8: FIRMWARE + NETWORK / MQTT

**Đề tài:** Hệ thống Nhà thông minh tự động hóa cục bộ (Local Server)  
**Nhóm:** Nhóm 4  
**Thành viên:** Vũ Minh Quân, Trần Minh Quân, Phan Thái Tuấn  
**Tỷ trọng:** 15%  
**Trạng thái:** HOÀN THÀNH (Đạt tiêu chuẩn nghiệm thu)

---

## 1. BẢNG DANH MỤC TOPIC MQTT (MQTT TOPIC MAP)

Hệ thống tuân thủ mô hình Publish/Subscribe hai chiều (Uplink Telemetry & Downlink Commands) với cơ chế xác nhận trạng thái (State Feedback) và giám sát sống còn (LWT - Last Will & Testament):

| STT | Hướng truyền | Topic | Kiểu dữ liệu / Payload | QoS / Retain | Ý nghĩa nghiệp vụ |
| :---: | :--- | :--- | :--- | :---: | :--- |
| **1** | Uplink (Sensor) | `huit/smarthome/temp` | Float (ví dụ: `"28.5"`) | QoS 0 / False | Nhiệt độ môi trường (°C) từ DHT22 |
| **2** | Uplink (Sensor) | `huit/smarthome/humid` | Float (ví dụ: `"65.0"`) | QoS 0 / False | Độ ẩm không khí (%) từ DHT22 |
| **3** | Uplink (Sensor) | `huit/smarthome/motion` | Integer (`"0"` hoặc `"1"`) | QoS 0 / False | Tín hiệu phát hiện người từ PIR |
| **4** | Uplink (Sensor) | `huit/smarthome/light` | Integer (0 – 4095) | QoS 0 / False | Cường độ ánh sáng đã qua lọc trung bình trượt |
| **5** | Uplink (State) | `huit/smarthome/light/state`| String (`"ON"` / `"OFF"`) | QoS 1 / True | Phản hồi trạng thái thực tế của Đèn |
| **6** | Uplink (State) | `huit/smarthome/fan/state`  | String (`"ON"` / `"OFF"`) | QoS 1 / True | Phản hồi trạng thái thực tế của Quạt |
| **7** | Uplink (LWT) | `huit/smarthome/status`     | String (`"online"` / `"offline"`)| QoS 1 / True | Trạng thái kết nối của ESP32 |
| **8** | Downlink (Cmd) | `huit/smarthome/light/set`  | String (`"ON"` / `"OFF"`) | QoS 1 / False | Lệnh điều khiển Đèn từ Middleware/User |
| **9** | Downlink (Cmd) | `huit/smarthome/fan/set`    | String (`"ON"` / `"OFF"`) | QoS 1 / False | Lệnh điều khiển Quạt từ Middleware/User |

---

## 2. NÂNG CẤP XỬ LÝ DỮ LIỆU & STATE (CALIBRATION / FILTER / STATE)

1. **Bộ lọc trung bình trượt (Moving Average Filter) cho Cảm biến ánh sáng LDR:**
   - Cảm biến Analog thường xuyên chịu nhiễu biên độ cao do dao động nguồn và ánh sáng môi trường.
   - Firmware áp dụng bộ đệm 5 mẫu liên tiếp (`LDR_SAMPLES = 5`), tính giá trị trung bình trượt trước khi gửi lên MQTT Broker, giúp triệt tiêu hiện tượng giá trị nhảy đột ngột.
2. **Quản lý Trạng thái & Feedback Loop (State Management):**
   - Không chỉ nhận lệnh điều khiển mù quáng, mỗi khi kích hoạt GPIO (chân 18 cho Quạt, chân 19 cho Đèn), ESP32 lập tức phát bản tin xác nhận lên topic `.../state` với cờ `retain = true`.
   - Giúp Middleware (Node-RED) và Dashboard (Home Assistant) luôn đồng bộ trạng thái chính xác của phần cứng.
3. **Cơ chế Reconnect Non-blocking & Last Will and Testament (LWT):**
   - Loại bỏ hoàn toàn hàm `delay(5000)` trong vòng lặp kết nối lại, chuyển sang dùng Timer `millis()` kiểm tra chu kỳ 5 giây/lần.
   - Khi ESP32 mất mạng đột ngột hoặc ngắt nguồn, Broker tự động kích hoạt thông điệp LWT `"offline"` trên topic `huit/smarthome/status`.

---

## 3. MA TRẬN KIỂM THỬ HỆ THỐNG (TEST MATRIX)

| Mã test | Kịch bản kiểm thử | Dữ liệu đầu vào (Input) | Kết quả kỳ vọng (Expected Output) | Kết quả thực tế | Trạng thái |
| :---: | :--- | :--- | :--- | :--- | :---: |
| **TC-01** | Kết nối mạng WiFi | Khởi động ESP32 với SSID Wokwi-GUEST | ESP32 nhận IP, in thông báo kết nối thành công | Nhận IP thành công sau ~1.5s | **PASS** |
| **TC-02** | Kết nối MQTT Broker & LWT | Đăng ký Client ID ngẫu nhiên tới broker.hivemq.com | Nhận kết nối, publish `"online"` tới topic status | Topic status nhận `"online"` | **PASS** |
| **TC-03** | Đọc & Gửi Telemetry định kỳ | Thay đổi slider nhiệt độ DHT22 (25°C - 32°C) trên Wokwi | Dữ liệu được gửi mỗi 2s lên topic `huit/smarthome/temp` | Log Serial & Broker nhận đúng giá trị | **PASS** |
| **TC-04** | Kiểm thử bộ lọc LDR | Thay đổi mức sáng LDR liên tục | Giá trị gửi lên không bị gián đoạn, mượt mà | Giá trị ổn định, không bị răng cưa | **PASS** |
| **TC-05** | Nhận lệnh Downlink bật Đèn | Publish `"ON"` tới `huit/smarthome/light/set` | LED Vàng sáng, topic `huit/smarthome/light/state` nhận `"ON"` | Đèn sáng ngay lập tức (<100ms) | **PASS** |
| **TC-06** | Nhận lệnh Downlink tắt Đèn | Publish `"OFF"` tới `huit/smarthome/light/set` | LED Vàng tắt, topic `huit/smarthome/light/state` nhận `"OFF"` | Đèn tắt, state chuyển `"OFF"` | **PASS** |
| **TC-07** | Nhận lệnh Downlink Quạt | Publish `"ON"` tới `huit/smarthome/fan/set` | LED Xanh sáng, topic `huit/smarthome/fan/state` nhận `"ON"` | Đèn sáng, state chuyển `"ON"` | **PASS** |
| **TC-08** | Lệnh Downlink không phân biệt hoa thường | Publish `"on"` hoặc `"off"` (chữ thường) | Code nhận diện `equalsIgnoreCase`, vẫn kích hoạt đúng | Xử lý chính xác | **PASS** |
| **TC-09** | Xử lý ngắt kết nối mạng | Giả lập ngắt mạng hoặc Broker | ESP32 không bị treo vi điều khiển (loop vẫn chạy), tự reconnect sau 5s | Tự kết nối lại ổn định | **PASS** |

---

## 4. MINH CHỨNG LOG PUBLISH / SUBSCRIBE (EVIDENCE)

```text
Đang kết nối WiFi: Wokwi-GUEST
......
WiFi đã kết nối! IP: 10.0.1.15
Đang kết nối MQTT Broker... [THÀNH CÔNG]!
[State Sync] Fan: OFF | Light: OFF
[Uplink] Temp: 28.5 C | Humid: 60.0 % | Light(Filtered): 1240 | Motion: 0
[Uplink] Temp: 28.5 C | Humid: 60.0 % | Light(Filtered): 1238 | Motion: 1
[MQTT Downlink] Topic: [huit/smarthome/light/set] | Payload: ON
[State Sync] Fan: OFF | Light: ON
[MQTT Downlink] Topic: [huit/smarthome/fan/set] | Payload: ON
[State Sync] Fan: ON | Light: ON
```
