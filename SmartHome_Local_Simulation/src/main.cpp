#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>

// ==========================================
// THÔNG TIN MẠNG & MQTT BROKER
// ==========================================
const char* ssid = "Wokwi-GUEST";
const char* password = "";

// Mặc định dùng HiveMQ Public Broker khi mô phỏng trên Wokwi.
// Khi nạp cho phần cứng thật trong mạng nội bộ, đổi sang IP máy chạy Mosquitto (vd: "192.168.1.100").
const char* mqtt_server = "broker.hivemq.com";
const int mqtt_port = 1883;

// ==========================================
// CẤU HÌNH CHÂN PHẦN CỨNG (PINOUT)
// ==========================================
#define DHTPIN 4
#define DHTTYPE DHT22
#define PIR_PIN 5
#define LDR_PIN 34

#define FAN_PIN 18      // Kích hoạt Relay 1 -> Quạt / Máy lạnh (Active HIGH - NPN)
#define LIGHT_PIN 19    // Kích hoạt Relay 2 -> Hệ thống đèn (Active HIGH - NPN)

DHT dht(DHTPIN, DHTTYPE);
WiFiClient espClient;
PubSubClient client(espClient);

// ==========================================
// QUẢN LÝ TRẠNG THÁI & BỘ LỌC (STATE & FILTER)
// ==========================================
bool fanState = false;
bool lightState = false;

// Chống dội (Debounce) cảm biến PIR
int lastRawMotion = LOW;
int stableMotionState = LOW;
unsigned long lastMotionDebounceTime = 0;
const unsigned long MOTION_DEBOUNCE_MS = 150;

// Bộ lọc trung bình trượt cho LDR (Moving Average Filter)
const int LDR_SAMPLES = 5;
int ldrBuffer[LDR_SAMPLES] = {0};
int ldrBufferIdx = 0;
long ldrSum = 0;
bool ldrBufferFilled = false;

// Quản lý thời gian Non-blocking
unsigned long lastTelemetryTime = 0;
unsigned long lastMqttReconnectAttempt = 0;
unsigned long lastWifiReconnectAttempt = 0;
const unsigned long TELEMETRY_INTERVAL = 2000;   // Đọc & gửi telemetry mỗi 2 giây
const unsigned long RECONNECT_INTERVAL = 5000;   // Thử kết nối lại mỗi 5 giây

// ==========================================
// BỘ LỌC & HIỆU CHUẨN TÍN HIỆU (CALIBRATION)
// ==========================================

// Lọc trung bình trượt 5 mẫu cho cảm biến quang trở LDR
int readFilteredLDR() {
  int rawValue = analogRead(LDR_PIN);

  if (!ldrBufferFilled) {
    for (int i = 0; i < LDR_SAMPLES; i++) {
      ldrBuffer[i] = rawValue;
    }
    ldrSum = (long)rawValue * LDR_SAMPLES;
    ldrBufferFilled = true;
  } else {
    ldrSum -= ldrBuffer[ldrBufferIdx];
    ldrBuffer[ldrBufferIdx] = rawValue;
    ldrSum += rawValue;
    ldrBufferIdx = (ldrBufferIdx + 1) % LDR_SAMPLES;
  }

  return (int)(ldrSum / LDR_SAMPLES);
}

// Hiệu chuẩn chiều điện áp module wokwi-photoresistor-sensor sang % độ sáng (0% = tối, 100% = sáng)
// Trên Wokwi: trời tối (0.1 lux) -> ADC cao (~4063); trời sáng (10000+ lux) -> ADC thấp (~32).
int convertLdrToBrightnessPct(int filteredAdc) {
  int clamped = constrain(filteredAdc, 32, 4063);
  return map(clamped, 4063, 32, 0, 100);
}

// ==========================================
// MQTT FUNCTIONS
// ==========================================

// Gửi trạng thái thực tế của Relay chấp hành (Feedback Loop)
void publishActuatorStates() {
  client.publish("huit/smarthome/fan/state", fanState ? "ON" : "OFF", true);
  client.publish("huit/smarthome/light/state", lightState ? "ON" : "OFF", true);
  Serial.printf("[State Sync] Fan Relay: %s | Light Relay: %s\n",
                fanState ? "ON" : "OFF", lightState ? "ON" : "OFF");
}

// Xử lý lệnh Downlink từ Middleware / Dashboard trả xuống ESP32
void callback(char* topic, byte* payload, unsigned int length) {
  String message = "";
  for (unsigned int i = 0; i < length; i++) {
    message += (char)payload[i];
  }
  message.trim();

  Serial.printf("[MQTT Downlink] Topic: [%s] | Payload: %s\n", topic, message.c_str());

  // Điều khiển Relay Đèn
  if (String(topic) == "huit/smarthome/light/set") {
    if (message.equalsIgnoreCase("ON")) {
      lightState = true;
      digitalWrite(LIGHT_PIN, HIGH);
    } else if (message.equalsIgnoreCase("OFF")) {
      lightState = false;
      digitalWrite(LIGHT_PIN, LOW);
    }
    client.publish("huit/smarthome/light/state", lightState ? "ON" : "OFF", true);
  }

  // Điều khiển Relay Quạt / Máy lạnh
  if (String(topic) == "huit/smarthome/fan/set") {
    if (message.equalsIgnoreCase("ON")) {
      fanState = true;
      digitalWrite(FAN_PIN, HIGH);
    } else if (message.equalsIgnoreCase("OFF")) {
      fanState = false;
      digitalWrite(FAN_PIN, LOW);
    }
    client.publish("huit/smarthome/fan/state", fanState ? "ON" : "OFF", true);
  }
}

// Kết nối MQTT Non-blocking kèm LWT (Last Will and Testament)
boolean reconnectMQTT() {
  Serial.print("Đang kết nối MQTT Broker...");
  String clientId = "ESP32-HUIT-Nhom4-" + String(random(0, 0xffff), HEX);

  if (client.connect(clientId.c_str(), "huit/smarthome/status", 1, true, "offline")) {
    Serial.println(" [THÀNH CÔNG]!");

    client.publish("huit/smarthome/status", "online", true);
    client.subscribe("huit/smarthome/light/set");
    client.subscribe("huit/smarthome/fan/set");

    publishActuatorStates();
    return true;
  } else {
    Serial.printf(" Thất bại, mã lỗi rc=%d\n", client.state());
    return false;
  }
}

void setup_wifi() {
  Serial.print("Đang kết nối WiFi: ");
  Serial.println(ssid);
  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);

  unsigned long startAttempt = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - startAttempt < 15000) {
    delay(500);
    Serial.print(".");
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.printf("\nWiFi đã kết nối! IP: %s\n", WiFi.localIP().toString().c_str());
  } else {
    Serial.println("\n[Cảnh báo] Chưa kết nối được WiFi lúc khởi động, sẽ thử lại nền trong loop().");
  }
}

// ==========================================
// SETUP & LOOP
// ==========================================
void setup() {
  Serial.begin(115200);
  analogReadResolution(12);

  pinMode(PIR_PIN, INPUT);
  pinMode(LDR_PIN, INPUT);
  pinMode(FAN_PIN, OUTPUT);
  pinMode(LIGHT_PIN, OUTPUT);

  digitalWrite(FAN_PIN, LOW);
  digitalWrite(LIGHT_PIN, LOW);

  dht.begin();
  setup_wifi();

  client.setServer(mqtt_server, mqtt_port);
  client.setCallback(callback);
}

void loop() {
  unsigned long now = millis();

  // 1. Tự động khôi phục Wi-Fi Non-blocking nếu mất kết nối giữa chừng
  if (WiFi.status() != WL_CONNECTED) {
    if (now - lastWifiReconnectAttempt > RECONNECT_INTERVAL) {
      lastWifiReconnectAttempt = now;
      Serial.println("[WiFi] Mất kết nối! Đang thử kết nối lại...");
      WiFi.reconnect();
    }
    return;
  }

  // 2. Quản lý tái kết nối MQTT Non-blocking
  if (!client.connected()) {
    if (now - lastMqttReconnectAttempt > RECONNECT_INTERVAL) {
      lastMqttReconnectAttempt = now;
      if (reconnectMQTT()) {
        lastMqttReconnectAttempt = 0;
      }
    }
  } else {
    client.loop();
  }

  // 3. Đọc PIR có chống dội (Debounce) & Publish tức thời khi trạng thái đổi
  int rawMotion = digitalRead(PIR_PIN);
  if (rawMotion != lastRawMotion) {
    lastMotionDebounceTime = now;
    lastRawMotion = rawMotion;
  }
  if ((now - lastMotionDebounceTime) >= MOTION_DEBOUNCE_MS) {
    if (rawMotion != stableMotionState) {
      stableMotionState = rawMotion;
      if (client.connected()) {
        client.publish("huit/smarthome/motion", String(stableMotionState).c_str());
        Serial.printf("[PIR Event] Trạng thái chuyển động đổi -> %d\n", stableMotionState);
      }
    }
  }

  // 4. Đọc và gửi Telemetry định kỳ mỗi 2 giây
  if (now - lastTelemetryTime >= TELEMETRY_INTERVAL) {
    lastTelemetryTime = now;

    float t = dht.readTemperature();
    float h = dht.readHumidity();
    int filteredAdc = readFilteredLDR();
    int lightPct = convertLdrToBrightnessPct(filteredAdc);

    // Kiểm tra dữ liệu cảm biến DHT22 hợp lệ
    bool dhtInvalid = isnan(t) || isnan(h) || t < -40.0 || t > 80.0 || h < 0.0 || h > 100.0;
    if (dhtInvalid) {
      Serial.println("[Cảnh báo] Lỗi đọc dữ liệu từ cảm biến DHT22 (NaN hoặc ngoài dải)!");
      if (client.connected()) {
        client.publish(
          "huit/smarthome/alerts",
          "{\"level\":\"ERROR\",\"source\":\"ESP32_DHT22\",\"message\":\"Lỗi đọc cảm biến DHT22 (NaN hoặc ngoài dải hợp lệ)\"}"
        );
      }
    } else if (client.connected()) {
      client.publish("huit/smarthome/temp", String(t, 1).c_str());
      client.publish("huit/smarthome/humid", String(h, 1).c_str());
      client.publish("huit/smarthome/light", String(lightPct).c_str());
      client.publish("huit/smarthome/motion", String(stableMotionState).c_str());

      Serial.printf("[Uplink] Temp: %.1f C | Humid: %.1f %% | Light: %d%% (ADC:%d) | Motion: %d\n",
                    t, h, lightPct, filteredAdc, stableMotionState);
    }
  }
}
