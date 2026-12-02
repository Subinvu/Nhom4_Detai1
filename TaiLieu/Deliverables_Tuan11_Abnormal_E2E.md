# BÁO CÁO NGHIỆM THU TUẦN 11: KỊCH BẢN BẤT THƯỜNG (ABNORMAL) & KIỂM THỬ E2E

**Đề tài:** Hệ thống Nhà thông minh tự động hóa cục bộ (Local Server)  
**Nhóm:** Nhóm 4 (Vũ Minh Quân, Trần Minh Quân, Phan Thái Tuấn)  
**Tỷ trọng:** 15% (Tiến độ lũy kế: 80%)  
**Trạng thái:** HOÀN THÀNH (Đạt tiêu chí $\ge 1$ Abnormal Scenario, luồng E2E 2 chiều ổn định)

---

## 1. TỔNG QUAN 3 KỊCH BẢN BẤT THƯỜNG ĐÃ TRIỂN KHAI

Toàn bộ logic giám sát bất thường được tách riêng thành tab **`Abnormal Scenarios & Watchdog (Tuần 11)`** trong [`flows.json`](file:///c:/HUIT/Semeter1_2026-2027/IOT/project/SmartHome_Local_Simulation/flows.json) (và bản Local Offline [`flows_local_offline.json`](file:///c:/HUIT/Semeter1_2026-2027/IOT/project/SmartHome_Local_Simulation/flows_local_offline.json)):

### Kịch bản Bất thường 1: Mất kết nối đột ngột (LWT) & Watchdog Timeout 15 giây
* **Cơ chế LWT (`fn_lwt_monitor`):** Lắng nghe `huit/smarthome/status`. Khi ESP32 rớt nguồn hoặc đứt mạng đột ngột, Broker tự phát `"offline"`. Node-RED bật cờ `huit/smarthome/abnormal = ON`, đẩy bản tin JSON `CRITICAL` lên `huit/smarthome/alerts` để Home Assistant bật thông báo đỏ `Persistent Notification`.
* **Cơ chế Watchdog (`trigger_watchdog_15s`):** Bắt tình huống ESP32 còn giữ kết nối TCP nhưng vòng lặp cảm biến bị treo. Nếu quá **15 giây** không có gói tin `huit/smarthome/temp` mới, Watchdog tự kích hoạt cảnh báo Timeout và tự động phục hồi (`OFF` / `NORMAL`) khi dữ liệu quay trở lại.

### Kịch bản Bất thường 2: Quá nhiệt nguy hiểm ($\ge 45^\circ\text{C}$) & Lỗi cảm biến (`NaN`)
* **Kiểm tra hợp lệ (`fn_overheat_validator`):** Nếu nhận chuỗi `NaN` hoặc nhiệt độ ngoài dải vật lý (`< -10°C` hoặc `> 80°C`), Middleware từ chối chạy Rule bình thường và phát cảnh báo `SENSOR_VALIDATOR` lên Home Assistant.
* **Bảo vệ quá nhiệt khẩn cấp:** Khi $T \ge 45.0^\circ\text{C}$, Node-RED bỏ qua mọi khóa chế độ (kể cả khi đang ở `MANUAL`), **cưỡng bức gửi lệnh bật Quạt/Điều hòa (`huit/smarthome/fan/set = ON`)** đồng thời phát cảnh báo `CRITICAL`. Khi nhiệt độ giảm về mức an toàn ($< 40^\circ\text{C}$), hệ thống tự động xóa cờ bất thường.

### Kịch bản Bất thường 3: Mất Internet hoàn toàn (Chứng minh Local Server Offline – Slide 8)
* **Mục đích:** Chứng minh giá trị cốt lõi của đề tài — hệ thống không bị tê liệt khi đứt mạng Internet ngoài.
* **Cách thực hiện với 100% phần mềm:**
  1. Nạp [`flows_local_offline.json`](file:///c:/HUIT/Semeter1_2026-2027/IOT/project/SmartHome_Local_Simulation/flows_local_offline.json) (trỏ về Broker nội bộ `mosquitto:1883`) vào Node-RED.
  2. Cấu hình Home Assistant MQTT Integration trỏ về `mosquitto:1883`.
  3. **Ngắt kết nối Wi-Fi / Internet trên máy tính.**
  4. Chạy trình giả lập cục bộ:
     ```powershell
     python scripts/virtual_esp32_local.py --broker localhost
     ```
  5. Bấm chọn các phím `[2]` (Nóng 30°C), `[5]` (Tối + Có người), `[7]` (Quá nhiệt 48.5°C) hoặc bấm công tắc trên `http://localhost:8123` $\rightarrow$ toàn bộ tự động hóa, Dashboard, Local Alert và Voice Assist cục bộ vẫn chạy tức thời không cần Internet!

---

## 2. KIỂM THỬ LUỒNG HAI CHIỀU END-TO-END (E2E DRAFT)

| Luồng E2E | Điểm đầu $\rightarrow$ Điểm cuối | Kết quả kiểm chứng |
| :--- | :--- | :--- |
| **Uplink Tự động** | Wokwi/Virtual ESP32 $\rightarrow$ MQTT $\rightarrow$ Node-RED (Rule 1 & 2) $\rightarrow$ Home Assistant Gauge/Graph | Cập nhật đúng 2s/lần; Relay tự kích theo Hysteresis & PIR+LDR |
| **Downlink Điều khiển tay** | Home Assistant Switch / Voice Assist (*"Bật điều hòa phòng khách"*) $\rightarrow$ MQTT (`mode/set=MANUAL`, `fan/set=ON`) $\rightarrow$ ESP32 Relay 1 $\rightarrow$ Phản hồi `fan/state=ON` | Đổi sang `MANUAL`, Relay bật sáng ngay, không bị Node-RED ghi đè |
| **Luồng Bất thường** | Virtual ESP32 bơm `48.5°C` / `NaN` / rút socket $\rightarrow$ Node-RED Abnormal Tab $\rightarrow$ Home Assistant `Persistent Notification` + Cưỡng bức Relay 1 | Bật cảnh báo đỏ tức thời và cưỡng bức làm mát đúng thiết kế |
