/*
 * MyHome — Relay Module
 * ESP32 firmware for controlling a relay via MQTT commands.
 *
 * Wiring:
 *   Relay IN  → GPIO 5
 *   Relay VCC → 5V (or 3.3V depending on module)
 *   Relay GND → GND
 */

#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>

// ── Configuration ───────────────────────────────────────────────────────────
#define DEVICE_ID     "relay_01"
#define DEVICE_TYPE   "relay"
#define DEVICE_NAME   "Свет кухня"

#define WIFI_SSID     "YOUR_WIFI_SSID"
#define WIFI_PASS     "YOUR_WIFI_PASS"
#define MQTT_HOST     "192.168.1.100"
#define MQTT_PORT     1883
#define MQTT_PREFIX   "myhome"

#define RELAY_PIN     5
#define STATUS_INTERVAL_MS 10000  // Report state every 10s

// ── Globals ─────────────────────────────────────────────────────────────────
WiFiClient espClient;
PubSubClient mqtt(espClient);

bool relayState = false;
unsigned long lastStatus = 0;

String topicData    = String(MQTT_PREFIX) + "/devices/" + DEVICE_ID + "/data";
String topicStatus  = String(MQTT_PREFIX) + "/devices/" + DEVICE_ID + "/status";
String topicCommand = String(MQTT_PREFIX) + "/devices/" + DEVICE_ID + "/command";
String topicDiscovery = String(MQTT_PREFIX) + "/hub/discovery";

// ── Relay Control ───────────────────────────────────────────────────────────
void setRelay(bool state) {
    relayState = state;
    digitalWrite(RELAY_PIN, state ? HIGH : LOW);
    Serial.print("Relay: ");
    Serial.println(state ? "ON" : "OFF");

    // Publish current state
    JsonDocument doc;
    doc["state"] = state ? "on" : "off";
    String payload;
    serializeJson(doc, payload);
    mqtt.publish(topicData.c_str(), payload.c_str());
}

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
    Serial.print("Command: ");
    Serial.println(msg);

    JsonDocument doc;
    if (deserializeJson(doc, msg) == DeserializationError::Ok) {
        String action = doc["action"] | "";
        if (action == "on") {
            setRelay(true);
        } else if (action == "off") {
            setRelay(false);
        } else if (action == "toggle") {
            setRelay(!relayState);
        }
    }
}

// ── MQTT Connect ────────────────────────────────────────────────────────────
void connectMQTT() {
    while (!mqtt.connected()) {
        Serial.print("Connecting to MQTT...");
        if (mqtt.connect(DEVICE_ID, NULL, NULL, topicStatus.c_str(), 1, true, "\"offline\"")) {
            Serial.println("connected!");
            mqtt.subscribe(topicCommand.c_str());
            mqtt.publish(topicStatus.c_str(), "\"online\"", true);

            // Discovery
            JsonDocument doc;
            doc["id"] = DEVICE_ID;
            doc["type"] = DEVICE_TYPE;
            doc["name"] = DEVICE_NAME;
            String discovery;
            serializeJson(doc, discovery);
            mqtt.publish(topicDiscovery.c_str(), discovery.c_str());

            // Publish initial state
            setRelay(relayState);
        } else {
            Serial.print("failed, rc=");
            Serial.print(mqtt.state());
            Serial.println(", retry in 5s...");
            delay(5000);
        }
    }
}

// ── Setup ───────────────────────────────────────────────────────────────────
void setup() {
    Serial.begin(115200);
    Serial.println("\n=== MyHome Relay Module ===");

    pinMode(RELAY_PIN, OUTPUT);
    digitalWrite(RELAY_PIN, LOW);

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

    // Periodically report state
    if (millis() - lastStatus >= STATUS_INTERVAL_MS) {
        lastStatus = millis();
        JsonDocument doc;
        doc["state"] = relayState ? "on" : "off";
        String payload;
        serializeJson(doc, payload);
        mqtt.publish(topicData.c_str(), payload.c_str());
    }
}
