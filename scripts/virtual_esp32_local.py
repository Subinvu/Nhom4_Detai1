"""
Virtual ESP32 Simulator cho Đề tài Hệ thống Nhà thông minh Cục bộ (Nhóm 4 - HUIT).
Dùng cho:
  1. Demo chế độ Local Server Offline (kết nối thẳng tới Docker Mosquitto localhost:1883 khi ngắt Internet).
  2. Kiểm thử các kịch bản bất thường (Tuần 11): Quá nhiệt >=45°C, Lỗi cảm biến NaN, Watchdog Timeout 15s, LWT Offline.
  3. Kiểm thử tự động E2E (--auto-test).

Cách chạy:
  - Demo Local Offline (mặc định):  python scripts/virtual_esp32_local.py
  - Demo cùng HiveMQ Online:        python scripts/virtual_esp32_local.py --broker broker.hivemq.com
  - Chạy kiểm thử E2E tự động:      python scripts/virtual_esp32_local.py --broker broker.hivemq.com --auto-test
"""

import argparse
import json
import socket
import sys
import threading
import time
import paho.mqtt.client as mqtt


class VirtualESP32:
    def __init__(self, broker: str, port: int = 1883):
        self.broker = broker
        self.port = port
        self.temp = 25.0
        self.humid = 60.0
        self.light_pct = 75
        self.motion = 0
        self.fan_state = "OFF"
        self.light_state = "OFF"
        self.telemetry_paused = False
        self.running = True
        self.connected_event = threading.Event()
        self.received_commands = []

        self.client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"VirtualESP32-HUIT-{int(time.time()) % 10000}",
        )
        # Thiết lập LWT giống hệt firmware ESP32 thật
        self.client.will_set("huit/smarthome/status", payload="offline", qos=1, retain=True)
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.client.on_disconnect = self._on_disconnect

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code == 0:
            print(f"[ESP32-Ảo] Kết nối MQTT thành công tới {self.broker}:{self.port}")
            client.publish("huit/smarthome/status", "online", qos=1, retain=True)
            client.subscribe("huit/smarthome/fan/set", qos=1)
            client.subscribe("huit/smarthome/light/set", qos=1)
            self.publish_states()
            self.connected_event.set()
        else:
            print(f"[ESP32-Ảo] Lỗi kết nối MQTT: reason_code={reason_code}")

    def _on_disconnect(self, client, userdata, flags, reason_code, properties):
        print(f"[ESP32-Ảo] Đã ngắt kết nối MQTT (rc={reason_code})")
        self.connected_event.clear()

    def _on_message(self, client, userdata, msg):
        topic = msg.topic
        payload = msg.payload.decode("utf-8", errors="ignore").strip().upper()
        self.received_commands.append((topic, payload))
        print(f"\n  << [DOWNLINK NHẬN ĐƯỢC] {topic} = {payload}")

        if topic == "huit/smarthome/fan/set" and payload in ("ON", "OFF"):
            self.fan_state = payload
            client.publish("huit/smarthome/fan/state", self.fan_state, qos=1, retain=True)
            print(f"  => [RELAY 1 - ĐIỀU HÒA/QUẠT]: {self.fan_state}")
        elif topic == "huit/smarthome/light/set" and payload in ("ON", "OFF"):
            self.light_state = payload
            client.publish("huit/smarthome/light/state", self.light_state, qos=1, retain=True)
            print(f"  => [RELAY 2 - ĐÈN PHÒNG KHÁCH]: {self.light_state}")

    def publish_states(self):
        self.client.publish("huit/smarthome/fan/state", self.fan_state, qos=1, retain=True)
        self.client.publish("huit/smarthome/light/state", self.light_state, qos=1, retain=True)

    def publish_telemetry(self):
        if not self.connected_event.is_set() or self.telemetry_paused:
            return
        self.client.publish("huit/smarthome/temp", f"{self.temp:.1f}", qos=0)
        self.client.publish("huit/smarthome/humid", f"{self.humid:.1f}", qos=0)
        self.client.publish("huit/smarthome/light", str(self.light_pct), qos=0)
        self.client.publish("huit/smarthome/motion", str(self.motion), qos=0)

    def _telemetry_loop(self):
        while self.running:
            self.publish_telemetry()
            time.sleep(2.0)

    def start(self):
        self.client.connect(self.broker, self.port, keepalive=15)
        self.client.loop_start()
        if not self.connected_event.wait(timeout=8):
            raise RuntimeError(f"Không thể kết nối tới MQTT Broker {self.broker}:{self.port}")
        t = threading.Thread(target=self._telemetry_loop, daemon=True)
        t.start()

    def simulate_abrupt_power_loss(self):
        """Đóng socket thô (không gửi gói DISCONNECT) để Broker tự kích hoạt LWT offline."""
        print("[ABNORMAL-LWT] Giả lập rút nguồn ESP32 đột ngột (không gửi DISCONNECT)...")
        self.telemetry_paused = True
        sock = self.client.socket()
        if sock is not None:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            sock.close()
        self.client.loop_stop()
        self.connected_event.clear()
        print("[ABNORMAL-LWT] Đã ngắt socket đột ngột! Broker sẽ phát LWT 'offline' sau thời gian keepalive.")

    def inject_sensor_nan(self):
        print("[ABNORMAL-SENSOR] Bơm dữ liệu lỗi 'NaN' vào topic nhiệt độ...")
        self.client.publish("huit/smarthome/temp", "NaN", qos=0)
        alert = json.dumps({
            "level": "ERROR",
            "source": "VIRTUAL_ESP32_DHT22",
            "message": "Lỗi đọc cảm biến DHT22 (NaN) - Giả lập kiểm thử",
        }, ensure_ascii=False)
        self.client.publish("huit/smarthome/alerts", alert, qos=1)

    def stop_gracefully(self):
        self.running = False
        if self.connected_event.is_set():
            self.client.publish("huit/smarthome/status", "offline", qos=1, retain=True)
            time.sleep(0.3)
        self.client.loop_stop()
        self.client.disconnect()


def run_interactive(esp: VirtualESP32):
    menu = """
================ VIRTUAL ESP32 SIMULATOR (LOCAL / ABNORMAL) ================
[1] Trạng thái bình thường (T=25°C, Sáng=75%, PIR=0)
[2] Kịch bản Nóng (T=30°C)             -> Test Rule 1 Hysteresis BẬT Quạt
[3] Kịch bản Vùng trễ (T=27°C)         -> Test Deadband giữ trạng thái Quạt
[4] Kịch bản Mát (T=24°C)              -> Test Rule 1 Hysteresis TẮT Quạt
[5] Kịch bản Tối + Có người (20%, 1)   -> Test Rule 2 BẬT Đèn
[6] Kịch bản Hết người (PIR=0)         -> Test Off-Delay Timer 10s
[7] [ABNORMAL] Quá nhiệt (T=48.5°C)    -> Test Cưỡng bức bật Quạt + Alert đỏ
[8] [ABNORMAL] Lỗi cảm biến (NaN)      -> Test Validator Alert
[9] [ABNORMAL] Tạm dừng gửi dữ liệu    -> Test Watchdog Timeout 15s (bấm lại để mở)
[p] [ABNORMAL] Rút nguồn đột ngột      -> Test LWT 'offline' (sau đó thoát)
[0] Thoát an toàn
============================================================================
"""
    print(menu)
    while esp.running:
        try:
            choice = input("Chọn kịch bản > ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            break

        if choice == "1":
            esp.telemetry_paused = False
            esp.temp, esp.light_pct, esp.motion = 25.0, 75, 0
            print("=> Đã đặt: Bình thường (T=25°C, Light=75%, PIR=0)")
        elif choice == "2":
            esp.telemetry_paused = False
            esp.temp = 30.0
            print("=> Đã đặt: Nóng (T=30.0°C >= 28°C)")
        elif choice == "3":
            esp.telemetry_paused = False
            esp.temp = 27.0
            print("=> Đã đặt: Vùng trễ Hysteresis (T=27.0°C)")
        elif choice == "4":
            esp.telemetry_paused = False
            esp.temp = 24.0
            print("=> Đã đặt: Mát (T=24.0°C <= 26°C)")
        elif choice == "5":
            esp.telemetry_paused = False
            esp.light_pct, esp.motion = 20, 1
            esp.publish_telemetry()
            print("=> Đã đặt: Tối (20%) + Có người (PIR=1)")
        elif choice == "6":
            esp.telemetry_paused = False
            esp.motion = 0
            esp.publish_telemetry()
            print("=> Đã đặt: Hết người (PIR=0) -> Đếm lùi 10s tắt đèn")
        elif choice == "7":
            esp.telemetry_paused = False
            esp.temp = 48.5
            esp.publish_telemetry()
            print("=> [ABNORMAL] Đã bơm Quá nhiệt 48.5°C!")
        elif choice == "8":
            esp.inject_sensor_nan()
        elif choice == "9":
            esp.telemetry_paused = not esp.telemetry_paused
            print(f"=> Telemetry Paused = {esp.telemetry_paused} (giữ True > 15s để kích Watchdog)")
        elif choice == "p":
            esp.simulate_abrupt_power_loss()
            esp.running = False
            return
        elif choice == "0":
            break
        else:
            print("Lựa chọn không hợp lệ.")

    esp.stop_gracefully()


def run_auto_test(esp: VirtualESP32):
    print("\n--- BẮT ĐẦU KIỂM THỬ TỰ ĐỘNG UPLINK/DOWNLINK & ABNORMAL ---")
    # Test Downlink loopback
    esp.client.publish("huit/smarthome/light/set", "ON", qos=1)
    esp.client.publish("huit/smarthome/fan/set", "ON", qos=1)
    time.sleep(1.5)
    assert esp.light_state == "ON", "FAIL: Light downlink ON"
    assert esp.fan_state == "ON", "FAIL: Fan downlink ON"
    print("[PASS] Downlink ON cho cả 2 Relay hoạt động ổn định.")

    esp.client.publish("huit/smarthome/light/set", "OFF", qos=1)
    esp.client.publish("huit/smarthome/fan/set", "OFF", qos=1)
    time.sleep(1.5)
    assert esp.light_state == "OFF" and esp.fan_state == "OFF", "FAIL: Downlink OFF"
    print("[PASS] Downlink OFF & State Feedback hoạt động ổn định.")

    # Test Abnormal telemetry injection
    esp.temp = 48.5
    esp.publish_telemetry()
    time.sleep(1.0)
    esp.inject_sensor_nan()
    time.sleep(1.0)
    esp.temp = 25.0
    esp.publish_telemetry()
    print("[PASS] Gửi gói tin Telemetry bình thường, Quá nhiệt (48.5°C) và Lỗi cảm biến (NaN) thành công.")
    esp.stop_gracefully()
    print("--- HOÀN TẤT KIỂM THỬ TỰ ĐỘNG ---\n")


def main():
    parser = argparse.ArgumentParser(description="Virtual ESP32 Simulator (HUIT SmartHome)")
    parser.add_argument("--broker", default="localhost", help="Địa chỉ MQTT Broker (mặc định: localhost cho Local Offline)")
    parser.add_argument("--port", type=int, default=1883, help="Cổng MQTT (mặc định: 1883)")
    parser.add_argument("--auto-test", action="store_true", help="Chạy chuỗi kiểm thử tự động rồi thoát")
    args = parser.parse_args()

    esp = VirtualESP32(args.broker, args.port)
    try:
        esp.start()
        if args.auto_test:
            run_auto_test(esp)
        else:
            run_interactive(esp)
    except Exception as exc:
        print(f"[LỖI] {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
