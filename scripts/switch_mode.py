# -*- coding: utf-8 -*-
"""
Công cụ chuyển đổi nhanh 1 lệnh giữa 2 chế độ MQTT Broker cho Hệ thống SmartHome Nhóm 4 (HUIT):
  - online  : Trỏ cả Node-RED và Home Assistant sang broker.hivemq.com:1883 (chạy với Wokwi Cloud)
  - offline : Trỏ cả Node-RED và Home Assistant sang mosquitto:1883 nội bộ (chạy 100% Local LAN không cần Internet)
  - status  : Kiểm tra chế độ hiện tại của Node-RED và Home Assistant

Cách dùng:
  python scripts/switch_mode.py offline
  python scripts/switch_mode.py online
  python scripts/switch_mode.py status
"""

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HA_CONFIG_ENTRIES = os.path.join(PROJECT_ROOT, "homeassistant", "config", ".storage", "core.config_entries")
FLOWS_ONLINE = os.path.join(PROJECT_ROOT, "SmartHome_Local_Simulation", "flows.json")
FLOWS_OFFLINE = os.path.join(PROJECT_ROOT, "SmartHome_Local_Simulation", "flows_local_offline.json")

NODERED_URL = "http://localhost:1880/flows"
HA_URL = "http://localhost:8123/"

MODES = {
    "online": {
        "label": "WOKWI ONLINE (HiveMQ Public Broker)",
        "broker": "broker.hivemq.com",
        "port": 1883,
        "flows_file": FLOWS_ONLINE,
        "hint": "Mở VSCode -> SmartHome_Local_Simulation/diagram.json -> bấm Play để chạy Wokwi!",
    },
    "offline": {
        "label": "LOCAL OFFLINE (Eclipse Mosquitto Docker nội bộ)",
        "broker": "mosquitto",
        "port": 1883,
        "flows_file": FLOWS_OFFLINE,
        "hint": "Có thể tắt Wi-Fi và chạy: python scripts/virtual_esp32_local.py --broker localhost",
    },
}


def run_cmd(cmd, check=True):
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and res.returncode != 0:
        raise RuntimeError(f"Lệnh thất bại ({' '.join(cmd)}): {res.stderr.strip() or res.stdout.strip()}")
    return res


def get_nodered_broker():
    try:
        with urllib.request.urlopen(NODERED_URL, timeout=5) as resp:
            flows = json.loads(resp.read().decode("utf-8"))
        for node in flows:
            if node.get("type") == "mqtt-broker":
                return f"{node.get('broker')}:{node.get('port')}"
        return "(Không tìm thấy node mqtt-broker)"
    except Exception as e:
        return f"(Không kết nối được Node-RED: {e})"


def get_ha_broker():
    if not os.path.exists(HA_CONFIG_ENTRIES):
        return "(Chưa có file core.config_entries)"
    with open(HA_CONFIG_ENTRIES, "r", encoding="utf-8") as f:
        data = json.load(f)
    for entry in data.get("data", {}).get("entries", []):
        if entry.get("domain") == "mqtt":
            d = entry.get("data", {})
            return f"{d.get('broker')}:{d.get('port')} (discovery={d.get('discovery')})"
    return "(Chưa cấu hình MQTT trong Home Assistant)"


def show_status():
    nr = get_nodered_broker()
    ha = get_ha_broker()
    print("=" * 68)
    print("  TRẠNG THÁI CHẾ ĐỘ MQTT HIỆN TẠI (SMARTHOME NHÓM 4 - HUIT)")
    print("=" * 68)
    print(f"  • Node-RED (:1880)       : {nr}")
    print(f"  • Home Assistant (:8123) : {ha}")
    if nr.startswith("mosquitto:") and ha.startswith("mosquitto:"):
        print("  => Đang ở chế độ: LOCAL OFFLINE (100% nội bộ LAN, không cần Internet)")
    elif nr.startswith("broker.hivemq.com:") and ha.startswith("broker.hivemq.com:"):
        print("  => Đang ở chế độ: WOKWI ONLINE (HiveMQ Public Broker)")
    else:
        print("  => CẢNH BÁO: Node-RED và Home Assistant đang lệch Broker! Hãy chạy online hoặc offline.")
    print("=" * 68)


def switch_nodered(flows_path, expected_broker):
    with open(flows_path, "r", encoding="utf-8") as f:
        payload = f.read().encode("utf-8")

    req = urllib.request.Request(
        NODERED_URL,
        data=payload,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Node-RED-Deployment-Type": "full",
        },
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        if resp.status not in (200, 204):
            raise RuntimeError(f"Node-RED trả về HTTP {resp.status}")

    time.sleep(0.5)
    actual = get_nodered_broker()
    print(f"  [1/2] Node-RED đã nạp {os.path.basename(flows_path)} -> {actual}")
    if not actual.startswith(f"{expected_broker}:"):
        raise RuntimeError(f"Node-RED chưa chuyển đúng broker (hiện tại: {actual})")


def wait_ha_ready(timeout_sec=45):
    start = time.time()
    while time.time() - start < timeout_sec:
        try:
            with urllib.request.urlopen(HA_URL, timeout=3) as resp:
                if resp.status in (200, 302):
                    return round(time.time() - start, 1)
        except Exception:
            pass
        time.sleep(1.5)
    return None


def switch_ha(target_broker, target_port):
    if not os.path.exists(HA_CONFIG_ENTRIES):
        raise FileNotFoundError(f"Không tìm thấy {HA_CONFIG_ENTRIES}")

    print("  [2/2] Đang dừng tạm Home Assistant để cập nhật Broker an toàn...")
    run_cmd(["docker", "stop", "smarthome_homeassistant"])

    with open(HA_CONFIG_ENTRIES, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    updated = False
    for entry in cfg.get("data", {}).get("entries", []):
        if entry.get("domain") == "mqtt":
            entry["data"]["broker"] = target_broker
            entry["data"]["port"] = target_port
            entry["data"]["discovery"] = False
            entry["title"] = target_broker
            updated = True
            break

    if not updated:
        raise RuntimeError("Không tìm thấy mục tích hợp MQTT trong core.config_entries!")

    with open(HA_CONFIG_ENTRIES, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)

    print("        Đang khởi động lại Home Assistant...")
    run_cmd(["docker", "start", "smarthome_homeassistant"])

    elapsed = wait_ha_ready(timeout_sec=45)
    if elapsed is not None:
        print(f"        Home Assistant đã sẵn sàng sau {elapsed}s -> {get_ha_broker()}")
    else:
        print("        Home Assistant đang tiếp tục khởi động (vui lòng đợi vài giây rồi F5 trình duyệt).")


def switch_mode(mode_name):
    cfg = MODES[mode_name]
    print("=" * 68)
    print(f"  CHUYỂN HỆ THỐNG SANG CHẾ ĐỘ: {cfg['label']}")
    print("=" * 68)

    # Đảm bảo 3 container đang chạy trước khi thao tác
    run_cmd(["docker", "compose", "-f", os.path.join(PROJECT_ROOT, "docker-compose.yml"), "up", "-d"])

    switch_nodered(cfg["flows_file"], cfg["broker"])
    switch_ha(cfg["broker"], cfg["port"])

    print("-" * 68)
    print(f"  [HOÀN TẤT] Cả Node-RED và Home Assistant đã chuyển sang: {cfg['broker']}:{cfg['port']}")
    print("  Lưu ý: Bấm F5 (tải lại trang) trên trình duyệt Node-RED & Home Assistant.")
    print(f"  Bước tiếp theo: {cfg['hint']}")
    print("=" * 68)


def main():
    parser = argparse.ArgumentParser(description="Chuyển nhanh chế độ Online (HiveMQ) / Offline (Mosquitto Local)")
    parser.add_argument(
        "mode",
        choices=["online", "offline", "status"],
        help="online = Wokwi (HiveMQ) | offline = Local Mosquitto (không cần Internet) | status = xem trạng thái",
    )
    args = parser.parse_args()

    try:
        if args.mode == "status":
            show_status()
        else:
            switch_mode(args.mode)
    except Exception as e:
        print(f"\n[LỖI] {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
