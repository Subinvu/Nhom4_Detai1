# Nhom4_DeTai1 — Hệ thống Nhà thông minh Tự động hóa Cục bộ (Local Server)

Đồ án môn học **Mạng vạn vật (Internet of Things – IoT)** — Khoa Công nghệ Thông tin, Trường Đại học Công Thương TP. Hồ Chí Minh (HUIT).

- **Giảng viên hướng dẫn:** ThS. Võ Hoàng Hải
- **Nhóm thực hiện (Nhóm 4 – Đề tài 01):**
  - `2001230728` – **Vũ Minh Quân** – `14DHTH06` *(Nhóm trưởng)*
  - `2001230732` – **Trần Minh Quân** – `14DHTH06`
  - `2001230860` – **Phan Thái Tuấn** – `14DHTH07`

---

## 1. Kiến trúc hệ thống 4 tầng IoT

| Tầng | Thành phần triển khai | Vai trò chính |
|---|---|---|
| **Tầng 1 – Sensing & Actuation** | ESP32 DevKit-C v4 (Wokwi & PlatformIO C++), DHT22, PIR, LDR, 2x Relay NPN + 2 LED tải; `Virtual ESP32` Python | Đọc cảm biến biên (lọc LDR 5 mẫu → `0–100%`, debounce PIR `150 ms`), đóng/ngắt Relay và phản hồi trạng thái `.../state` |
| **Tầng 2 – Network & Transport** | Wi-Fi + MQTT Pub/Sub (`13` Topics V2, Retain, LWT); Dual Broker (`HiveMQ` / `Eclipse Mosquitto`) | Định tuyến dữ liệu hai chiều Uplink/Downlink độ trễ `< 200 ms` trong mạng LAN |
| **Tầng 3 – Middleware & Automation** | Node-RED Docker (`:1880`, `33` nodes, `2` tab) | Rule 1 Hysteresis (`26–28 °C`), Rule 2 Chiếu sáng ngữ cảnh (`PIR + LDR %` + Timer `10s` + `CANCEL`), `AUTO/MANUAL`, Audit Event Log và `3` kịch bản bất thường |
| **Tầng 4 – Application & Voice UI** | Home Assistant Core Docker (`:8123`) | `10` thực thể MQTT, Lovelace Dashboard `Phòng Khách`, `3` Local Persistent Alerts và trợ lý tiếng Việt **Assist** |

---

## 2. Cấu trúc thư mục

```text
├── docker-compose.yml                      # Khởi chạy đồng bộ 3 container (Mosquitto, Node-RED, Home Assistant)
├── mosquitto/config/mosquitto.conf         # Cấu hình Local MQTT Broker (TCP 1883, WS 9001, persistence)
├── SmartHome_Local_Simulation/
│   ├── src/main.cpp                        # Firmware ESP32 C++ (Non-blocking, lọc LDR, debounce PIR, LWT)
│   ├── diagram.json                        # Sơ đồ mạch Wokwi (10 linh kiện, 25 dây, 2 Relay NPN)
│   ├── platformio.ini & wokwi.toml         # Cấu hình biên dịch PlatformIO & mô phỏng Wokwi
│   ├── flows.json                          # Luồng Node-RED V3 (Wokwi Online - HiveMQ)
│   └── flows_local_offline.json            # Luồng Node-RED V3 (Local Offline - Mosquitto)
├── homeassistant/config/
│   ├── configuration.yaml                  # 10 thực thể MQTT & 5 intent_script giọng nói tiếng Việt
│   ├── dashboard_lovelace.yaml             # Giao diện Dashboard Phòng Khách (Gauge, Switch, History Graph)
│   ├── automations.yaml                    # 3 Local Persistent Alerts (Quá nhiệt / LWT Offline / Recovery)
│   └── custom_sentences/{vi,en}/           # Bộ mẫu câu song ngữ Việt – Anh cho Home Assistant Assist
├── scripts/
│   ├── virtual_esp32_local.py              # Trình giả lập ESP32 Python cho Local Offline & Auto-Test MQTT
│   ├── verify_project_integrity.py         # Kiểm tra toàn vẹn cấu hình chéo 4 tầng (100% PASS)
│   └── switch_mode.py                      # Chuyển nhanh 1 lệnh giữa chế độ online / offline
└── TaiLieu/                                # Báo cáo Word chuẩn HUIT, Slide bảo vệ, Excel tiến độ 8 tuần & Minh chứng
```

---

## 3. Hướng dẫn khởi chạy nhanh

### Khởi động cụm Local Server (3 containers)
```powershell
docker compose up -d
```
- **Node-RED:** `http://localhost:1880`
- **Home Assistant (`Phòng Khách`):** `http://localhost:8123`
- **Local MQTT Broker:** `localhost:1883` (TCP) / `localhost:9001` (WebSocket)

### Chuyển nhanh giữa 2 chế độ Online (Wokwi) & Local Offline (Mosquitto)
```powershell
# Xem chế độ hiện tại
python scripts/switch_mode.py status

# Chuyển sang Local Offline (tắt Wi-Fi vẫn chạy đủ 4 tầng)
python scripts/switch_mode.py offline
python scripts/virtual_esp32_local.py --broker localhost

# Chuyển lại Wokwi Online (HiveMQ)
python scripts/switch_mode.py online
```

### Kiểm tra toàn vẹn 4 tầng tự động
```powershell
python scripts/verify_project_integrity.py
```
