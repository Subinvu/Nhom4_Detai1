"""
Script kiểm tra tính toàn vẹn kiến trúc 4 tầng (Cross-Layer Integrity Checker)
cho Dự án Hệ thống Nhà thông minh Cục bộ - Nhóm 4 (HUIT).
"""

import json
import os
import re
import sys
import yaml

ROOT = r"c:\HUIT\Semeter1_2026-2027\IOT\project"


class HaLoader(yaml.SafeLoader):
    pass


HaLoader.add_constructor("!include", lambda loader, node: f"!include({loader.construct_scalar(node)})")


def check_wokwi():
    path = os.path.join(ROOT, "SmartHome_Local_Simulation", "diagram.json")
    d = json.load(open(path, encoding="utf-8"))
    parts = {p["id"]: p["type"] for p in d["parts"]}
    assert "esp" in parts and parts["esp"] == "board-esp32-devkit-c-v4"
    assert "dht" in parts and parts["dht"] == "wokwi-dht22"
    assert "pir" in parts and parts["pir"] == "wokwi-pir-motion-sensor"
    assert "ldr" in parts and parts["ldr"] == "wokwi-photoresistor-sensor"
    assert "relay_fan" in parts and parts["relay_fan"] == "wokwi-relay-module"
    assert "relay_light" in parts and parts["relay_light"] == "wokwi-relay-module"

    valid_ids = set(parts.keys()) | {"$serialMonitor"}
    for c in d["connections"]:
        for ep in (c[0], c[1]):
            pid = ep.split(":")[0]
            assert pid in valid_ids, f"Lỗi nối dây Wokwi tới part không tồn tại: {ep}"
    print(f"[PASS] Layer 1 (Wokwi): {len(parts)} linh kiện (gồm 2 Relay), {len(d['connections'])} dây nối hợp lệ.")


def check_firmware():
    path = os.path.join(ROOT, "SmartHome_Local_Simulation", "src", "main.cpp")
    src = open(path, encoding="utf-8").read()
    required_topics = [
        "huit/smarthome/temp",
        "huit/smarthome/humid",
        "huit/smarthome/light",
        "huit/smarthome/motion",
        "huit/smarthome/fan/set",
        "huit/smarthome/fan/state",
        "huit/smarthome/light/set",
        "huit/smarthome/light/state",
        "huit/smarthome/status",
        "huit/smarthome/alerts",
    ]
    for topic in required_topics:
        assert topic in src, f"Thiếu topic trong main.cpp: {topic}"
    assert "readFilteredLDR" in src and "convertLdrToBrightnessPct" in src
    assert "WiFi.reconnect()" in src
    bin_path = os.path.join(ROOT, "SmartHome_Local_Simulation", ".pio", "build", "esp32dev", "firmware.bin")
    assert os.path.exists(bin_path), "Chưa có file firmware.bin đã biên dịch!"
    print(f"[PASS] Layer 1-2 (Firmware): Đủ {len(required_topics)} topics, đã biên dịch firmware.bin ({os.path.getsize(bin_path)} bytes).")


def check_nodered(filename, expected_broker):
    path = os.path.join(ROOT, "SmartHome_Local_Simulation", filename)
    nodes = json.load(open(path, encoding="utf-8"))
    ids = {n["id"] for n in nodes}
    for n in nodes:
        for out in n.get("wires", []):
            for target in out:
                assert target in ids, f"{filename}: wire trỏ tới node không tồn tại: {target}"
    brokers = [n for n in nodes if n.get("type") == "mqtt-broker"]
    assert brokers and brokers[0]["broker"] == expected_broker, f"{filename}: broker không khớp {expected_broker}"

    # Xác nhận đã vá lỗi CANCEL timer ở Rule 2
    light_node = next(n for n in nodes if n["id"] == "fn_lighting_rule")
    assert "CANCEL" in light_node["func"], "Rule 2 chưa gửi CANCEL hủy timer!"
    assert "operation_mode" in light_node["func"], "Rule 2 chưa kiểm tra AUTO/MANUAL!"

    # Xác nhận đầy đủ 3 luồng Abnormal
    for nid in ("fn_lwt_monitor", "trigger_watchdog_15s", "fn_watchdog_handler", "fn_overheat_validator"):
        assert nid in ids, f"{filename}: thiếu node Abnormal {nid}"
    print(f"[PASS] Layer 3 (Node-RED {filename}): {len(nodes)} nodes, broker={expected_broker}, đủ 2 Rules + Mode + 3 Abnormal.")


def check_homeassistant_and_docker():
    compose = yaml.safe_load(open(os.path.join(ROOT, "docker-compose.yml"), encoding="utf-8"))
    for svc in ("mosquitto", "nodered", "homeassistant"):
        assert svc in compose["services"], f"docker-compose.yml thiếu dịch vụ {svc}"

    ha_cfg = yaml.load(
        open(os.path.join(ROOT, "homeassistant", "config", "configuration.yaml"), encoding="utf-8"),
        Loader=HaLoader,
    )
    assert len(ha_cfg["mqtt"]["sensor"]) == 4
    assert len(ha_cfg["mqtt"]["binary_sensor"]) == 3
    assert len(ha_cfg["mqtt"]["switch"]) == 2
    assert len(ha_cfg["mqtt"]["select"]) == 1
    assert "BatDieuHoaPhongKhach" in ha_cfg["intent_script"]

    auto_cfg = yaml.safe_load(open(os.path.join(ROOT, "homeassistant", "config", "automations.yaml"), encoding="utf-8"))
    assert len(auto_cfg) >= 3, "automations.yaml phải có đủ 3 Local Alert automations"

    for lang in ("vi", "en"):
        s_path = os.path.join(ROOT, "homeassistant", "config", "custom_sentences", lang, "smarthome.yaml")
        s_cfg = yaml.safe_load(open(s_path, encoding="utf-8"))
        assert "BatDieuHoaPhongKhach" in s_cfg["intents"]

    dash = yaml.safe_load(open(os.path.join(ROOT, "homeassistant", "config", "dashboard_lovelace.yaml"), encoding="utf-8"))
    assert len(dash["views"][0]["cards"]) >= 4
    print("[PASS] Layer 4 (Docker + Home Assistant): Đủ 3 services, 10 thực thể MQTT, 3 Local Alerts, Voice vi/en & Dashboard.")


def main():
    check_wokwi()
    check_firmware()
    check_nodered("flows.json", "broker.hivemq.com")
    check_nodered("flows_local_offline.json", "mosquitto")
    check_homeassistant_and_docker()
    print("\n=== TẤT CẢ KIỂM TRA TOÀN VẸN KIẾN TRÚC 4 TẦNG ĐỀU ĐẠT (100% PASS) ===")


if __name__ == "__main__":
    main()
