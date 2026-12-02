# BÁO CÁO NGHIỆM THU TUẦN 10: APPLICATION & ĐỦ 4 TẦNG (FULL 4-LAYER IOT)

**Đề tài:** Hệ thống Nhà thông minh tự động hóa cục bộ (Local Server)  
**Nhóm:** Nhóm 4 (Vũ Minh Quân, Trần Minh Quân, Phan Thái Tuấn)  
**Tỷ trọng:** 15% (Tiến độ lũy kế: 65%)  
**Trạng thái:** HOÀN THÀNH (Đạt Milestone Full 4-Layer IoT)

---

## 1. HẠ TẦNG LOCAL SERVER 3 DỊCH VỤ (DOCKER COMPOSE)

Toàn bộ phần mềm máy chủ được đóng gói trong [`docker-compose.yml`](file:///c:/HUIT/Semeter1_2026-2027/IOT/project/docker-compose.yml) chạy trên cùng mạng ảo nội bộ `smarthome_local_net`:

| Container | Image | Cổng | Vai trò trong kiến trúc 4 tầng |
| :--- | :--- | :---: | :--- |
| `smarthome_mosquitto` | `eclipse-mosquitto:2` | `1883`, `9001` | **Tầng 2:** MQTT Broker cục bộ phục vụ vận hành Offline |
| `smarthome_nodered` | `nodered/node-red:latest` | `1880` | **Tầng 3:** Middleware xử lý Hysteresis, Smart Lighting, Auto/Manual & Watchdog |
| `smarthome_homeassistant` | `ghcr.io/home-assistant/home-assistant:stable` | `8123` | **Tầng 4:** Dashboard giám sát, điều khiển từ xa, Local Alert & Voice Assist |

---

## 2. CẬP NHẬT DANH MỤC TOPIC MQTT (V2 – PHỤC VỤ FULL 4-LAYER)

Ngoài 9 topic lõi của Tuần 8, hệ thống chuẩn hóa thêm các topic đồng bộ chế độ và cảnh báo:

| Topic | Hướng | Payload | Retain | Mục đích |
| :--- | :--- | :--- | :---: | :--- |
| `huit/smarthome/light` | Uplink | `0` – `100` (%) | False | Độ sáng phòng đã hiệu chuẩn đúng chiều sáng/tối của LDR Wokwi |
| `huit/smarthome/mode/set` | Downlink | `AUTO` / `MANUAL` | False | Chuyển chế độ từ Dashboard / Giọng nói để tránh xung đột tự động |
| `huit/smarthome/mode/state` | Uplink | `AUTO` / `MANUAL` | True | Trạng thái chế độ vận hành hiện tại |
| `huit/smarthome/alerts` | Uplink | JSON `{level, source, message}` | False | Cảnh báo lỗi cảm biến, quá nhiệt hoặc mất kết nối |
| `huit/smarthome/abnormal` | Uplink | `ON` / `OFF` | True | Cờ trạng thái bất thường hiển thị thẻ đỏ trên Home Assistant |

---

## 3. TRIỂN KHAI TẦNG 4 TRÊN HOME ASSISTANT

### 3.1. Khai báo Thực thể Tự động (`configuration.yaml`)
Toàn bộ thực thể được định nghĩa chuẩn trong [`configuration.yaml`](file:///c:/HUIT/Semeter1_2026-2027/IOT/project/homeassistant/config/configuration.yaml):
* **4 Sensors:** Nhiệt độ (°C), Độ ẩm (%), Độ sáng (%), Cảnh báo hệ thống.
* **3 Binary Sensors:** Chuyển động PIR, Trạng thái kết nối ESP32 (LWT), Cờ cảnh báo bất thường.
* **2 Switches (Remote Command):** `Điều hòa phòng khách` và `Đèn phòng khách` (đồng bộ 2 chiều qua `.../set` và `.../state`).
* **1 Select:** `Chế độ vận hành` (`AUTO` / `MANUAL`).

### 3.2. Dashboard Trực quan & Local Persistent Alerts
* Giao diện Lovelace cấu hình sẵn tại [`dashboard_lovelace.yaml`](file:///c:/HUIT/Semeter1_2026-2027/IOT/project/homeassistant/config/dashboard_lovelace.yaml): gồm 3 đồng hồ Gauge, bảng công tắc điều khiển, khung trạng thái cảnh báo và đồ thị lịch sử (History Graph).
* **Cảnh báo cục bộ (Local Alert):** 3 Automation trong [`automations.yaml`](file:///c:/HUIT/Semeter1_2026-2027/IOT/project/homeassistant/config/automations.yaml) tự động bật **Persistent Notification** khi nhận cảnh báo MQTT hoặc khi ESP32 chuyển sang `offline` — hoạt động hoàn toàn nội bộ không phụ thuộc Internet.

### 3.3. Điều khiển Giọng nói (Home Assistant Assist + Tùy chọn Google Assistant)
* Đã định nghĩa Custom Sentences tiếng Việt tại [`custom_sentences/vi/smarthome.yaml`](file:///c:/HUIT/Semeter1_2026-2027/IOT/project/homeassistant/config/custom_sentences/vi/smarthome.yaml) và `intent_script` cho các câu lệnh:
  * *"Bật điều hòa phòng khách"* / *"Tắt điều hòa phòng khách"*
  * *"Bật đèn phòng khách"* / *"Tắt đèn phòng khách"*
  * *"Bật chế độ tự động"*
* **Cơ chế chống ghi đè thông minh:** Khi người dùng ra lệnh giọng nói bật/tắt thiết bị, `intent_script` tự động chuyển chế độ sang `MANUAL` rồi mới gửi lệnh Relay để Node-RED không ghi đè lại theo ngưỡng cảm biến sau 2 giây.

---

## 4. HƯỚNG DẪN KHỞI CHẠY & CẤU HÌNH NHANH (3 PHÚT)

1. Bật **Docker Desktop**, dừng container cũ nếu còn:
   ```powershell
   docker stop mynodered; docker rm mynodered
   ```
2. Khởi chạy toàn bộ 3 dịch vụ tại thư mục dự án:
   ```powershell
   docker compose up -d
   ```
3. Mở **Home Assistant** tại `http://localhost:8123`:
   * Tạo tài khoản Admin lần đầu (chọn ngôn ngữ Tiếng Việt hoặc English).
   * Vào **Settings → Devices & Services → Add Integration → MQTT**:
     * Nếu demo cùng **Wokwi Online**: nhập Broker `broker.hivemq.com`, Port `1883`.
     * Nếu demo **Local Server Offline**: nhập Broker `mosquitto`, Port `1883`.
   * Vào **Developer Tools → YAML → Restart** để nạp toàn bộ thực thể từ `configuration.yaml`.
   * Tại trang **Overview**, bấm biểu tượng bút chì (**Edit Dashboard**) → Menu 3 chấm → **Raw configuration editor** → dán nội dung file [`dashboard_lovelace.yaml`](file:///c:/HUIT/Semeter1_2026-2027/IOT/project/homeassistant/config/dashboard_lovelace.yaml) → **Save**.
4. Mở **Assist** (biểu tượng micro/hội thoại ở góc trên bên phải Home Assistant) và nói/nhập: **`Bật điều hòa phòng khách`** để kiểm chứng Relay 1 + Đèn Xanh trên Wokwi bật sáng!
