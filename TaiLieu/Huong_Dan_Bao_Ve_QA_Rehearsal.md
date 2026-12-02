# HƯỚNG DẪN BẢO VỆ, REHEARSAL & BỘ CÂU HỎI PHẢN BIỆN Q&A (TUẦN 13–14)

**Đề tài:** Hệ thống Nhà thông minh Tự động hóa Cục bộ (Local Server) – Nhóm 4 (HUIT)

---

## 1. PHÂN VAI THUYẾT TRÌNH & DEMO (3 THÀNH VIÊN)

> **Tiêu chí nghiệm thu Tuần 13:** *"Từng sinh viên giải thích được cả 4 tầng."* Vì vậy mỗi bạn phụ trách chính 1 mảng khi trình bày nhưng đều phải nắm chắc luồng dữ liệu tổng thể `ESP32 → MQTT → Node-RED → Home Assistant`.

* **Vũ Minh Quân (Mở đầu, Tầng 4 & Tổng kết):** Trình bày bài toán, so sánh Cloud vs Local, giới thiệu kiến trúc 4 tầng, demo Home Assistant Dashboard, Local Alerts & ra lệnh giọng nói (*"Bật điều hòa phòng khách"*), kết luận & hướng phát triển AI Camera.
* **Phan Thái Tuấn (Tầng 1–2 & Demo Wokwi/Offline):** Trình bày mạch mô phỏng Wokwi (2 Relay), kỹ thuật Firmware (lọc Moving Average LDR, hiệu chuẩn 0–100%, debounce PIR, LWT, non-blocking reconnect), chạy demo kéo cảm biến trên Wokwi và chạy script `virtual_esp32_local.py` chứng minh Offline Local.
* **Trần Minh Quân (Tầng 3 Middleware, Abnormal & System Test):** Trình bày Docker Stack 3 dịch vụ, giải thích thuật toán Hysteresis (26–28°C), Chiếu sáng ngữ cảnh + Reset Timer 10s, chế độ `AUTO/MANUAL`, 3 kịch bản bất thường (Watchdog 15s, Quá nhiệt $\ge 45^\circ\text{C}$, LWT) và kết quả 20 Test Cases.

---

## 2. CHECKLIST 5 PHÚT TRƯỚC KHI VÀO PHÒNG BẢO VỆ

1. Mở **Docker Desktop** (chờ biểu tượng cá voi xanh `Engine running`).
2. Nếu trước đây còn container rời `mynodered`, gỡ 1 lần duy nhất:
   ```powershell
   docker stop mynodered; docker rm mynodered
   ```
3. Khởi động toàn bộ 3 dịch vụ Local Server tại thư mục gốc dự án:
   ```powershell
   docker compose up -d
   ```
4. Mở 3 cửa sổ song song:
   * **VSCode Wokwi:** Mở [`diagram.json`](file:///c:/HUIT/Semeter1_2026-2027/IOT/project/SmartHome_Local_Simulation/diagram.json) → kiểm tra License còn hạn → bấm Play.
   * **Node-RED:** `http://localhost:1880` → Import [`flows.json`](file:///c:/HUIT/Semeter1_2026-2027/IOT/project/SmartHome_Local_Simulation/flows.json) → Deploy → mở tab Debug 🐞.
   * **Home Assistant:** `http://localhost:8123` → kiểm tra Dashboard đang cập nhật nhiệt độ/độ ẩm/ánh sáng thực tế.
5. Chuẩn bị sẵn 1 cửa sổ Terminal tại thư mục dự án để sẵn sàng gõ nhanh demo bất thường / Local Offline:
   ```powershell
   python scripts/virtual_esp32_local.py --broker broker.hivemq.com
   ```

---

## 3. TOP 10 CÂU HỎI PHẢN BIỆN THƯỜNG GẶP & CÁCH TRẢ LỜI GHI ĐIỂM

1. **Hội đồng hỏi:** *"Đề tài làm bằng mô phỏng Wokwi, vậy khi mua phần cứng thật về có phải viết lại toàn bộ hệ thống không?"*
   * **Trả lời:** Dạ không ạ. Nhờ thiết kế tách bạch 4 tầng theo chuẩn MQTT, toàn bộ Tầng 2–3–4 (Mosquitto, Node-RED, Home Assistant) giữ nguyên 100%. Ở Tầng 1, nhóm đã lập trình bằng C++/PlatformIO chuẩn chân GPIO ESP32 thật (`4, 5, 34, 18, 19`); khi lắp mạch thật chỉ cần đổi đúng 2 dòng SSID Wi-Fi và IP Local Broker trong [`main.cpp`](file:///c:/HUIT/Semeter1_2026-2027/IOT/project/SmartHome_Local_Simulation/src/main.cpp) rồi nạp xuống là chạy ngay.

2. **Hội đồng hỏi:** *"Tại sao không bật/tắt quạt tại đúng 1 ngưỡng 28°C mà phải dùng Hysteresis 26°C – 28°C?"*
   * **Trả lời:** Nếu dùng 1 ngưỡng cứng 28°C, khi nhiệt độ phòng dao động 27.9°C – 28.1°C, Relay và máy nén điều hòa sẽ bị đóng/ngắt liên tục (chattering/hunting), gây tia lửa điện, dòng khởi động cao và hư hỏng thiết bị. Dải trễ 2°C tạo vùng chết (deadband) giúp thiết bị vận hành êm ái và bền bỉ.

3. **Hội đồng hỏi:** *"Nếu người dùng ngồi yên đọc sách hoặc xem TV không cử động, cảm biến PIR về 0 thì đèn tắt mất à?"*
   * **Trả lời:** Đây chính là hạn chế vật lý mà nhóm đã phân tích (Slide 14). Hiện tại nhóm xử lý ở tầng Middleware bằng **Off-Delay Timer** (demo 10 giây, thực tế đặt 5–10 phút): khi hết người đèn không tắt ngay, và chỉ cần có một cử động nhỏ thì Node-RED gửi lệnh `CANCEL` hủy bộ đếm lùi để giữ sáng liên tục. Hướng nâng cấp tương lai là thay/bổ sung Camera AI (CNN/YOLO) đếm người trực tiếp.

4. **Hội đồng hỏi:** *"Nếu phòng đang 24°C (dưới ngưỡng bật), tôi bấm nút hoặc nói 'Bật điều hòa phòng khách', hệ thống có bị tự động tắt lại ngay không?"*
   * **Trả lời:** Không ạ. Nhóm đã thiết kế cặp topic `mode/set` – `mode/state` (`AUTO`/`MANUAL`) và đồng bộ trạng thái ngược từ `.../state`. Khi người dùng ra lệnh giọng nói hoặc chọn `MANUAL`, `intent_script` tự động chuyển hệ thống sang chế độ thủ công nên Node-RED tạm nhường quyền điều khiển cho người dùng, chỉ tự động hóa lại khi người dùng bật `AUTO` (hoặc khi xảy ra quá nhiệt khẩn cấp $\ge 45^\circ\text{C}$).

5. **Hội đồng hỏi:** *"LWT và Watchdog Timeout 15s khác nhau điểm nào, sao phải làm cả hai?"*
   * **Trả lời:** **LWT (Last Will and Testament)** do MQTT Broker phát `offline` khi kết nối TCP của ESP32 bị đứt đột ngột (rút nguồn/rớt Wi-Fi). Còn **Watchdog 15s** trên Node-RED bắt tình huống "treo mềm" (kết nối TCP vẫn giữ nhưng cảm biến hỏng hoặc vòng lặp đọc bị đứng không gửi dữ liệu mới). Kết hợp cả hai đảm bảo không bỏ sót bất kỳ lỗi mất tín hiệu nào.

6. **Hội đồng hỏi:** *"Trong quá trình làm mô phỏng, nhóm gặp lỗi kỹ thuật đáng nhớ nào và sửa ra sao?"*
   * **Trả lời:** Nêu 2 lỗi rất thực tế đã vá: (1) Chiều ADC của quang trở `wokwi-photoresistor-sensor` trên Wokwi tăng khi trời tối (~4063) và giảm khi trời sáng (~32), nhóm đã viết hàm `convertLdrToBrightnessPct()` hiệu chuẩn sang 0–100% độ sáng; (2) Lỗi quên gửi `CANCEL` hủy Timer 10s khi có người quay lại, đã sửa triệt để và kiểm chứng bằng script kiểm tra tự động.

7. **Hội đồng hỏi:** *"Wokwi đang dùng HiveMQ trên Internet, vậy nhóm chứng minh 'Local Server hoạt động Offline' kiểu gì?"*
   * **Trả lời:** Vì Wokwi chạy trên máy chủ giả lập của Wokwi nên cần Public Broker để kết nối vào laptop. Để chứng minh kiến trúc Local Offline, nhóm đã đóng gói sẵn **Eclipse Mosquitto** trong [`docker-compose.yml`](file:///c:/HUIT/Semeter1_2026-2027/IOT/project/docker-compose.yml), bộ luồng [`flows_local_offline.json`](file:///c:/HUIT/Semeter1_2026-2027/IOT/project/SmartHome_Local_Simulation/flows_local_offline.json) và script [`virtual_esp32_local.py`](file:///c:/HUIT/Semeter1_2026-2027/IOT/project/scripts/virtual_esp32_local.py). Khi tắt Wi-Fi laptop, toàn bộ luồng từ ESP32 ảo → Mosquitto → Node-RED → Home Assistant + Local Alert vẫn hoạt động tức thời 100%.

8. **Hội đồng hỏi:** *"Tại sao ESP32 lại gửi lại trạng thái `.../state` với cờ `retain = true`?"*
   * **Trả lời:** Gửi ngược `.../state` tạo vòng phản hồi khép kín (biết chắc Relay đã thực sự đóng/ngắt, không đoán mù theo lệnh gửi đi). Cờ `retain = true` giúp khi Home Assistant hoặc Node-RED vừa khởi động lại sẽ nhận ngay trạng thái mới nhất của thiết bị từ Broker mà không phải chờ gói tin kế tiếp.

9. **Hội đồng hỏi:** *"Tại sao không dùng hàm `delay()` trong `loop()` của ESP32?"*
   * **Trả lời:** Hàm `delay()` chặn toàn bộ CPU khiến `client.loop()` của MQTT không chạy được, dẫn đến mất lệnh điều khiển Downlink hoặc bị Broker ngắt kết nối vì quá hạn keepalive. Nhóm sử dụng hoàn toàn cơ chế non-blocking với `millis()`.

10. **Hội đồng hỏi:** *"Nếu xảy ra quá nhiệt nguy hiểm $\ge 45^\circ\text{C}$ lúc người dùng đang đặt chế độ `MANUAL` tắt quạt thì sao?"*
    * **Trả lời:** Luồng bảo vệ quá nhiệt (`fn_overheat_validator`) có độ ưu tiên an toàn cao nhất (Safety Override): khi nhiệt độ $\ge 45^\circ\text{C}$, Node-RED bỏ qua khóa `MANUAL`, lập tức cưỡng bức bật Quạt làm mát (`fan/set = ON`) đồng thời kích hoạt cảnh báo đỏ `CRITICAL` trên Home Assistant.
