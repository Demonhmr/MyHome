/*
 * MyHome — DHT22 Temperature/Humidity Sensor
 * ESP32 firmware for publishing sensor data to MQTT.
 *
 * Wiring:
 *   DHT22 DATA → GPIO 4
 *   DHT22 VCC  → 3.3V
 *   DHT22 GND  → GND
 */

#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <DHT.h>

// ── Configuration ───────────────────────────────────────────────────────────
#define DEVICE_ID     "sensor_dht_01"
#define DEVICE_TYPE   "sensor_dht"
#define DEVICE_NAME   "Датчик гостиная"

#define WIFI_SSID     "YOUR_WIFI_SSID"
#define WIFI_PASS     "YOUR_WIFI_PASS"
#define MQTT_HOST     "192.168.1.100"  // Raspberry Pi IP
#define MQTT_PORT     1883
#define MQTT_PREFIX   "myhome"

#define DHT_PIN       4
#define DHT_TYPE      DHT22
#define PUBLISH_INTERVAL_MS 5000

// ── Globals ─────────────────────────────────────────────────────────────────
WiFiClient espClient;
PubSubClient mqtt(espClient);
DHT dht(DHT_PIN, DHT_TYPE);

unsigned long lastPublish = 0;

// ── MQTT Topics ─────────────────────────────────────────────────────────────
String topicData    = String(MQTT_PREFIX) + "/devices/" + DEVICE_ID + "/data";
String topicStatus  = String(MQTT_PREFIX) + "/devices/" + DEVICE_ID + "/status";
String topicCommand = String(MQTT_PREFIX) + "/devices/" + DEVICE_ID + "/command";
String topicDiscovery = String(MQTT_PREFIX) + "/hub/discovery";

// ── Wi-Fi ───────────────────────────────────────────────────────────────────
void setupWiFi() {
    Serial.print("Connecting to WiFi");
    WiFi.mode(WIFI_STA);
    WiFi.begin(WIFI_SSID, WIFI_PASS);

    while (WiFi.status() != WL_CONNECTED) {
        delay(500);
        Serial.print(".");
    }

    Serial.println();
    Serial.print("Connected! IP: ");
    Serial.println(WiFi.localIP());
}

void ensureWiFi() {
    if (WiFi.status() == WL_CONNECTED) return;
    Serial.println("WiFi lost, reconnecting...");
    WiFi.disconnect();
    setupWiFi();
}

// ── MQTT Callback ───────────────────────────────────────────────────────────
void mqttCallback(char* topic, byte* payload, unsigned int length) {
    String msg;
    for (unsigned int i = 0; i < length; i++) {
        msg += (char)payload[i];
    }
    Serial.print("Command received: ");
    Serial.println(msg);

    // Sensor doesn't handle commands, but could adjust interval etc.
}

// ── MQTT Connect ────────────────────────────────────────────────────────────
void connectMQTT() {
    while (!mqtt.connected()) {
        Serial.print("Connecting to MQTT...");

        // Set LWT (Last Will and Testament) — auto offline on disconnect
        if (mqtt.connect(DEVICE_ID, NULL, NULL, topicStatus.c_str(), 1, true, "\"offline\"")) {
            Serial.println("connected!");

            // Subscribe to commands
            mqtt.subscribe(topicCommand.c_str());

            // Announce online
            mqtt.publish(topicStatus.c_str(), "\"online\"", true);

            // Discovery announcement
            JsonDocument doc;
            doc["id"] = DEVICE_ID;
            doc["type"] = DEVICE_TYPE;
            doc["name"] = DEVICE_NAME;
            String discovery;
            serializeJson(doc, discovery);
            mqtt.publish(topicDiscovery.c_str(), discovery.c_str());

            Serial.println("Announced to hub");
        } else {
            Serial.print("failed, rc=");
            Serial.print(mqtt.state());
            Serial.println(", retrying in 5s...");
            delay(5000);
        }
    }
}

// ── Setup ───────────────────────────────────────────────────────────────────
void setup() {
    Serial.begin(115200);
    Serial.println("\n=== MyHome Sensor DHT22 ===");

    dht.begin();
    setupWiFi();

    mqtt.setServer(MQTT_HOST, MQTT_PORT);
    mqtt.setCallback(mqttCallback);
}

// ── Loop ────────────────────────────────────────────────────────────────────
void loop() {
    ensureWiFi();
    if (!mqtt.connected()) {
        connectMQTT();
    }
    mqtt.loop();

    if (millis() - lastPublish >= PUBLISH_INTERVAL_MS) {
        lastPublish = millis();

        float temperature = dht.readTemperature();
        float humidity = dht.readHumidity();

        if (isnan(temperature) || isnan(humidity)) {
            Serial.println("DHT read failed!");
            return;
        }

        // Publish sensor data
        JsonDocument doc;
        doc["temperature"] = round(temperature * 10.0) / 10.0;
        doc["humidity"] = round(humidity * 10.0) / 10.0;

        String payload;
        serializeJson(doc, payload);
        mqtt.publish(topicData.c_str(), payload.c_str());

        Serial.print("Published: ");
        Serial.println(payload);
    }
}
