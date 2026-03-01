"""
MyHome — Device Simulator.
Simulates IoT devices publishing data to MQTT for development without hardware.

Usage:
    python device_simulator.py                 # 3 devices, runs indefinitely
    python device_simulator.py --devices 5     # 5 devices
    python device_simulator.py --broker 192.168.1.10  # custom broker
"""

import argparse
import json
import random
import time
import threading
import paho.mqtt.client as mqtt

TOPIC_PREFIX = "myhome"

# Simulated device templates
DEVICE_TEMPLATES = [
    {
        "id": "sensor_dht_01",
        "type": "sensor_dht",
        "name": "Датчик гостиная",
        "data_fn": lambda: {
            "temperature": round(20 + random.uniform(-3, 5), 1),
            "humidity": round(40 + random.uniform(-10, 20), 1),
        },
    },
    {
        "id": "sensor_dht_02",
        "type": "sensor_dht",
        "name": "Датчик спальня",
        "data_fn": lambda: {
            "temperature": round(18 + random.uniform(-2, 4), 1),
            "humidity": round(45 + random.uniform(-5, 15), 1),
        },
    },
    {
        "id": "relay_01",
        "type": "relay",
        "name": "Свет кухня",
        "data_fn": lambda: {"state": random.choice(["on", "off"])},
    },
    {
        "id": "relay_02",
        "type": "relay",
        "name": "Свет коридор",
        "data_fn": lambda: {"state": random.choice(["on", "off"])},
    },
    {
        "id": "motor_servo_01",
        "type": "motor_servo",
        "name": "Привод штора",
        "data_fn": lambda: {"position": random.randint(0, 100)},
    },
]


class SimulatedDevice:
    def __init__(self, client: mqtt.Client, template: dict):
        self.client = client
        self.device_id = template["id"]
        self.device_type = template["type"]
        self.name = template["name"]
        self.data_fn = template["data_fn"]
        self._state = {}

    def announce(self):
        """Send discovery message."""
        topic = f"{TOPIC_PREFIX}/hub/discovery"
        payload = {"id": self.device_id, "type": self.device_type, "name": self.name}
        self.client.publish(topic, json.dumps(payload))
        print(f"  📢 {self.device_id} announced")

        # Set online status
        topic = f"{TOPIC_PREFIX}/devices/{self.device_id}/status"
        self.client.publish(topic, json.dumps("online"))

    def publish_data(self):
        """Publish simulated sensor data."""
        data = self.data_fn()
        topic = f"{TOPIC_PREFIX}/devices/{self.device_id}/data"
        self.client.publish(topic, json.dumps(data))
        print(f"  📊 {self.device_id}: {data}")

    def on_command(self, payload: dict):
        """Handle incoming command."""
        action = payload.get("action", "")
        value = payload.get("value")
        print(f"  🎯 {self.device_id} received command: {action} = {value}")
        self._state["last_command"] = payload


def main():
    parser = argparse.ArgumentParser(description="MyHome Device Simulator")
    parser.add_argument("--devices", type=int, default=3, help="Number of devices to simulate")
    parser.add_argument("--broker", type=str, default="localhost", help="MQTT broker host")
    parser.add_argument("--port", type=int, default=1883, help="MQTT broker port")
    parser.add_argument("--interval", type=int, default=5, help="Data publish interval (seconds)")
    args = parser.parse_args()

    # MQTT client
    client = mqtt.Client(client_id="myhome_simulator", protocol=mqtt.MQTTv311)

    # Create simulated devices
    templates = DEVICE_TEMPLATES[: args.devices]
    devices = [SimulatedDevice(client, t) for t in templates]
    device_map = {d.device_id: d for d in devices}

    def on_connect(client, userdata, flags, rc):
        print(f"\n✅ Connected to MQTT broker at {args.broker}:{args.port}")
        # Subscribe to commands for all simulated devices
        for d in devices:
            topic = f"{TOPIC_PREFIX}/devices/{d.device_id}/command"
            client.subscribe(topic)

        # Announce all devices
        print("\n📢 Announcing devices:")
        for d in devices:
            d.announce()
        print()

    def on_message(client, userdata, msg):
        parts = msg.topic.split("/")
        if len(parts) == 4 and parts[3] == "command":
            device_id = parts[2]
            if device_id in device_map:
                try:
                    payload = json.loads(msg.payload.decode())
                    device_map[device_id].on_command(payload)
                except json.JSONDecodeError:
                    pass

    client.on_connect = on_connect
    client.on_message = on_message

    print(f"🏠 MyHome Device Simulator")
    print(f"   Devices: {len(devices)}")
    print(f"   Broker:  {args.broker}:{args.port}")
    print(f"   Interval: {args.interval}s")
    print(f"\n⏳ Connecting...")

    try:
        client.connect(args.broker, args.port, keepalive=60)
        client.loop_start()
        time.sleep(2)  # Wait for connection

        print(f"📊 Publishing data every {args.interval}s (Ctrl+C to stop)\n")
        while True:
            for d in devices:
                d.publish_data()
            print()
            time.sleep(args.interval)

    except KeyboardInterrupt:
        print("\n\n🛑 Simulator stopped")
    finally:
        # Send offline status
        for d in devices:
            topic = f"{TOPIC_PREFIX}/devices/{d.device_id}/status"
            client.publish(topic, json.dumps("offline"))
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
