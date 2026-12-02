# BÁO CÁO NGHIỆM THU TUẦN 9: MIDDLEWARE / AUTOMATION (NODE-RED)

**Đề tài:** Hệ thống Nhà thông minh tự động hóa cục bộ (Local Server)  
**Nhóm:** Nhóm 4  
**Thành viên:** Vũ Minh Quân, Trần Minh Quân, Phan Thái Tuấn  
**Tỷ trọng:** 15%  
**Trạng thái:** HOÀN THÀNH (Đạt tiêu chuẩn nghiệm thu: có xử lý nghiệp vụ, không chỉ forward)

---

## 1. THÔNG TIN FLOW VÀ TÀI NGUYÊN (FLOW EXPORT)
* **File cấu hình Flow:** [`flows.json`](file:///c:/HUIT/Semeter1_2026-2027/IOT/project/SmartHome_Local_Simulation/flows.json)
* **Nền tảng Middleware:** Node-RED (chạy containerized qua Docker trên cổng `1880`).
* **Broker liên kết:** `broker.hivemq.com:1883` (Topic Prefix: `huit/smarthome/...`).
* **Cơ chế hoạt động:** Hứng dữ liệu cảm biến Uplink từ ESP32 Wokwi $\rightarrow$ Xử lý logic nghiệp vụ $\rightarrow$ Điều hướng Downlink trả lệnh xuống cơ cấu chấp hành (LED/Quạt) $\rightarrow$ Ghi Event Log.

---

## 2. CHI TIẾT 2 KỊCH BẢN TỰ ĐỘNG HÓA NGHIỆP VỤ (AUTOMATION RULES)

Hệ thống được thiết kế xử lý nghiệp vụ thuật toán nội tại, giải quyết triệt để 2 vấn đề lớn trong các hệ thống Smart Home cơ bản:

### Kịch bản 1: Điều khiển Điều hòa / Quạt theo Dải trễ Hysteresis
* **Vấn đề thực tế:** Nếu chỉ so sánh ngưỡng đơn giản (ví dụ: `T > 28°C bật, T <= 28°C tắt`), khi nhiệt độ dao động quanh 27.9°C – 28.1°C, rơ-le và động cơ máy nén sẽ bị đóng/ngắt liên tục (chattering/hunting), gây sụt áp, quá tải và làm hỏng thiết bị.
* **Thuật toán Hysteresis trong Node-RED:**
  * **Ngưỡng trần (Upper Limit):** $T \ge 28.0^\circ\text{C}$ $\rightarrow$ Kích hoạt BẬT Quạt/Máy lạnh (`huit/smarthome/fan/set: ON`).
  * **Ngưỡng sàn (Lower Limit):** $T \le 26.0^\circ\text{C}$ $\rightarrow$ Kích hoạt TẮT Quạt/Máy lạnh (`huit/smarthome/fan/set: OFF`).
  * **Vùng trễ (Deadband 26°C - 28°C):** Giữ nguyên trạng thái hoạt động trước đó thông qua biến lưu trữ `flow.get('fan_state')`. Không phát sinh lệnh thừa.

### Kịch bản 2: Chiếu sáng Ngữ cảnh (Context-Aware Lighting) kết hợp Off-Delay Timer
* **Vấn đề thực tế (Slide 10):** Cảm biến PIR có điểm mù cơ học: khi người dùng ngồi đọc sách, xem TV, ít cử động, PIR sẽ về 0 và đèn bị tắt phụt đột ngột. Hoặc ban ngày có người nhưng phòng đã đủ sáng thì bật đèn sẽ gây lãng phí điện năng.
* **Thuật toán Ngữ cảnh trong Node-RED:**
  * **Ngữ cảnh Kích hoạt (Turn ON):** Kết hợp đồng thời 2 điều kiện:
    $$\text{Điều kiện Bật} = (\text{PIR} == 1) \text{ AND } (\text{LDR} < 1500 \text{ - Trời tối})$$
  * **Bộ đếm thời gian trễ (Off-Delay Timer):** Khi phát hiện không còn chuyển động (`PIR == 0`), Node-RED **không tắt đèn ngay**, mà kích hoạt một Trigger Timer đếm lùi **10 giây** (trong thực tế là 5-10 phút).
  * **Cơ chế Reset Timer:** Nếu trong khoảng thời gian đếm lùi 10 giây có chuyển động mới xuất hiện, bộ đếm lập tức bị hủy bỏ và đèn tiếp tục giữ sáng liên tục.
  * Chỉ khi hết trọn vẹn thời gian đếm lùi mà không có chuyển động, hệ thống mới gửi lệnh `huit/smarthome/light/set: OFF`.

---

## 3. HỆ THỐNG NHẬT KÝ SỰ KIỆN (EVENT LOG & AUDIT TRAIL)

Mỗi lần một kịch bản tự động hóa được kích hoạt (state change), Node-RED tự động gắn nhãn Timestamp, phân loại Rule và sinh ra bản ghi Audit Log xuất ra cửa sổ Debug:

### Định dạng cấu trúc Event Log:
```json
{
  "timestamp": "2026-10-21T11:15:30.124Z",
  "rule": "RULE_1_CLIMATE_HYSTERESIS",
  "trigger": "Nhiệt độ (29.2°C) >= 28.0°C",
  "action": "BẬT MÁY LẠNH / QUẠT",
  "device": "FAN"
}
```

### Minh chứng Log thực tế (Hiển thị tại Debug Tab):
```text
[11:15:30] [RULE_1_CLIMATE_HYSTERESIS] BẬT MÁY LẠNH / QUẠT -> Lý do: Nhiệt độ (29.2°C) >= 28°C
[11:16:05] [RULE_2_SMART_LIGHTING] BẬT HỆ THỐNG ĐÈN -> Lý do: PIR=1 VÀ Light=820 (< 1500)
[11:16:40] [RULE_2_SMART_LIGHTING] TẮT HỆ THỐNG ĐÈN TIẾT KIỆM ĐIỆN -> Lý do: Hết người quá 10s (Off-delay timer hoàn tất)
[11:18:12] [RULE_1_CLIMATE_HYSTERESIS] TẮT MÁY LẠNH / QUẠT -> Lý do: Nhiệt độ (25.8°C) <= 26°C
```

---

## 4. TIÊU CHÍ NGHIỆM THU ĐẠT ĐƯỢC
1. **Flow / Export:** Đã đóng gói file [flows.json](file:///c:/HUIT/Semeter1_2026-2027/IOT/project/SmartHome_Local_Simulation/flows.json) chuẩn định dạng Node-RED.
2. **$\ge 2$ Automation Rules:** Đầy đủ 2 Rule nghiệp vụ (Hysteresis nhiệt độ & Chiếu sáng ngữ cảnh kết hợp hẹn giờ).
3. **Event Log:** Cơ chế lưu trữ `flow.get('event_history')` và format log trực quan ra tab Debug.
4. **Command trả xuống thiết bị:** Phát lệnh Downlink chính xác tới `huit/smarthome/fan/set` và `huit/smarthome/light/set`.
