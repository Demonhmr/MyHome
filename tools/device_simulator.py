"""
MyHome — Device Simulator.
Simulates IoT devices publishing data to MQTT for development without hardware.

Each simulated device gets its own MQTT connection with an LWT ("offline"),
so killing the simulator behaves like real hardware losing power.
Actuators (relay, servo) hold state and react to commands, mirroring firmware.

Usage:
    python device_simulator.py                 # 3 devices, runs indefinitely
    python device_simulator.py --devices 5     # 5 devices
    python device_simulator.py --broker 192.168.1.10  # custom broker
"""

import argparse
import json
import random
import time

import paho.mqtt.client as mqtt

TOPIC_PREFIX = "myhome"


def dht_data(base_temp: float, base_hum: float):
    return lambda state: {
        "temperature": round(base_temp + random.uniform(-3, 5), 1),
        "humidity": round(base_hum + random.uniform(-10, 20), 1),
    }


DEVICE_TEMPLATES = [
    {"id": "sensor_dht_01", "type": "sensor_dht", "name": "Датчик гостиная", "data_fn": dht_data(20, 40)},
    {"id": "sensor_dht_02", "type": "sensor_dht", "name": "Датчик спальня", "data_fn": dht_data(18, 45)},
    {"id": "relay_01", "type": "relay", "name": "Свет кухня", "state": {"state": "off"}},
    {"id": "relay_02", "type": "relay", "name": "Свет коридор", "state": {"state": "off"}},
    {"id": "motor_servo_01", "type": "motor_servo", "name": "Привод штора", "state": {"position": 0}},
]


class SimulatedDevice:
    """One device = one MQTT connection, mirroring real firmware (incl. LWT)."""

    def __init__(self, template: dict, broker: str, port: int):
        self.device_id = template["id"]
        self.device_type = template["type"]
        self.name = template["name"]
        self.data_fn = template.get("data_fn")
        self.state = dict(template.get("state", {}))

        self.topic_data = f"{TOPIC_PREFIX}/devices/{self.device_id}/data"
        self.topic_status = f"{TOPIC_PREFIX}/devices/{self.device_id}/status"
        self.topic_command = f"{TOPIC_PREFIX}/devices/{self.device_id}/command"
        self.topic_discovery = f"{TOPIC_PREFIX}/hub/discovery"

        self.client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"sim_{self.device_id}",
            protocol=mqtt.MQTTv311,
        )
        # LWT: broker announces "offline" if this connection dies unexpectedly
        self.client.will_set(self.topic_status, json.dumps("offline"), qos=1, retain=True)
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self._broker = broker
        self._port = port

    def start(self):
        self.client.connect(self._broker, self._port, keepalive=15)
        self.client.loop_start()

    def stop(self):
        self.client.publish(self.topic_status, json.dumps("offline"), qos=1, retain=True)
        self.client.loop_stop()
        self.client.disconnect()

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        client.subscribe(self.topic_command)
        client.publish(self.topic_status, json.dumps("online"), qos=1, retain=True)
        client.publish(self.topic_discovery, json.dumps({
            "id": self.device_id, "type": self.device_type, "name": self.name,
        }))
        print(f"  📢 {self.device_id} connected & announced")

    def _on_message(self, client, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode())
        except json.JSONDecodeError:
            return
        action = payload.get("action", "")
        value = payload.get("value")
        print(f"  🎯 {self.device_id} command: {action} = {value}")

        if self.device_type == "relay":
            if action == "on":
                self.state["state"] = "on"
            elif action == "off":
                self.state["state"] = "off"
            elif action == "toggle":
                self.state["state"] = "off" if self.state.get("state") == "on" else "on"
        elif self.device_type == "motor_servo" and action == "set":
            try:
                self.state["position"] = max(0, min(100, int(value)))
            except (TypeError, ValueError):
                return

        # Actuators echo their new state right away, like real firmware
        self.publish_data()

    def publish_data(self):
        data = self.data_fn(self.state) if self.data_fn else self.state
        self.client.publish(self.topic_data, json.dumps(data))
        print(f"  📊 {self.device_id}: {data}")


def main():
    parser = argparse.ArgumentParser(description="MyHome Device Simulator")
    parser.add_argument("--devices", type=int, default=3, help="Number of devices to simulate")
    parser.add_argument("--broker", type=str, default="localhost", help="MQTT broker host")
    parser.add_argument("--port", type=int, default=1883, help="MQTT broker port")
    parser.add_argument("--interval", type=int, default=5, help="Data publish interval (seconds)")
    args = parser.parse_args()

    templates = DEVICE_TEMPLATES[: args.devices]
    devices = [SimulatedDevice(t, args.broker, args.port) for t in templates]

    print("🏠 MyHome Device Simulator")
    print(f"   Devices: {len(devices)}")
    print(f"   Broker:  {args.broker}:{args.port}")
    print(f"   Interval: {args.interval}s")
    print("\n⏳ Connecting...")

    try:
        for d in devices:
            d.start()
        time.sleep(2)  # Wait for connections

        print(f"\n📊 Publishing data every {args.interval}s (Ctrl+C to stop)\n")
        while True:
            for d in devices:
                d.publish_data()
            print()
            time.sleep(args.interval)

    except KeyboardInterrupt:
        print("\n\n🛑 Simulator stopped")
    finally:
        for d in devices:
            d.stop()


if __name__ == "__main__":
    main()
