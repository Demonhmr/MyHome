"""
MyHome — MQTT Service.
Bridges MQTT messages to the FastAPI app (device data, status updates).
Runs as an asyncio background task alongside FastAPI.
"""

import asyncio
import json
import logging
from datetime import datetime

import aiomqtt

from app.config import settings
from app.database import async_session
from app.models import Device

logger = logging.getLogger(__name__)


class MQTTService:
    def __init__(self):
        self._client: aiomqtt.Client | None = None
        self._task: asyncio.Task | None = None
        self.is_connected: bool = False
        self._ws_manager = None  # Set by main.py after init

    def set_ws_manager(self, ws_manager):
        self._ws_manager = ws_manager

    async def start(self):
        """Start the MQTT listener as a background task."""
        self._task = asyncio.create_task(self._run())
        logger.info("MQTT service started")

    async def stop(self):
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self.is_connected = False
        logger.info("MQTT service stopped")

    async def _run(self):
        prefix = settings.MQTT_TOPIC_PREFIX
        while True:
            try:
                async with aiomqtt.Client(
                    hostname=settings.MQTT_BROKER_HOST,
                    port=settings.MQTT_BROKER_PORT,
                ) as client:
                    self._client = client
                    self.is_connected = True
                    logger.info(f"Connected to MQTT broker at {settings.MQTT_BROKER_HOST}:{settings.MQTT_BROKER_PORT}")

                    # Subscribe to all device topics
                    await client.subscribe(f"{prefix}/devices/+/status")
                    await client.subscribe(f"{prefix}/devices/+/data")
                    await client.subscribe(f"{prefix}/hub/discovery")

                    async for message in client.messages:
                        topic = str(message.topic)
                        try:
                            payload = json.loads(message.payload.decode())
                        except (json.JSONDecodeError, UnicodeDecodeError):
                            payload = message.payload.decode()

                        await self._handle_message(topic, payload)

            except aiomqtt.MqttError as e:
                self.is_connected = False
                logger.warning(f"MQTT connection lost: {e}. Reconnecting in 5s...")
                await asyncio.sleep(5)
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.is_connected = False
                logger.error(f"MQTT error: {e}", exc_info=True)
                await asyncio.sleep(5)

    async def _handle_message(self, topic: str, payload):
        """Route incoming MQTT messages to appropriate handlers."""
        prefix = settings.MQTT_TOPIC_PREFIX
        parts = topic.split("/")

        # myhome/devices/{device_id}/status
        if len(parts) == 4 and parts[2] != "hub":
            device_id = parts[2]
            msg_type = parts[3]

            if msg_type == "status":
                await self._handle_status(device_id, payload)
            elif msg_type == "data":
                await self._handle_data(device_id, payload)

        # myhome/hub/discovery
        elif topic == f"{prefix}/hub/discovery":
            await self._handle_discovery(payload)

    async def _handle_status(self, device_id: str, payload):
        """Update device online/offline status."""
        is_online = payload in ("online", True, 1)
        async with async_session() as db:
            from sqlalchemy import select
            result = await db.execute(select(Device).where(Device.device_id == device_id))
            device = result.scalar_one_or_none()
            if device:
                device.is_online = is_online
                device.last_seen = datetime.utcnow()
                await db.commit()
                logger.info(f"Device {device_id}: {'online' if is_online else 'offline'}")

                # Broadcast to WebSocket clients
                if self._ws_manager:
                    await self._ws_manager.broadcast({
                        "type": "device_status",
                        "device_id": device_id,
                        "is_online": is_online,
                    })

    async def _handle_data(self, device_id: str, payload: dict):
        """Store latest sensor data and broadcast to WebSocket."""
        async with async_session() as db:
            from sqlalchemy import select
            result = await db.execute(select(Device).where(Device.device_id == device_id))
            device = result.scalar_one_or_none()
            if device:
                device.last_data = payload
                device.last_seen = datetime.utcnow()
                device.is_online = True
                await db.commit()

                # Broadcast to WebSocket clients
                if self._ws_manager:
                    await self._ws_manager.broadcast({
                        "type": "device_data",
                        "device_id": device_id,
                        "data": payload,
                    })

    async def _handle_discovery(self, payload: dict):
        """Auto-register a new device from MQTT discovery."""
        device_id = payload.get("id")
        if not device_id:
            return

        async with async_session() as db:
            from sqlalchemy import select
            result = await db.execute(select(Device).where(Device.device_id == device_id))
            if result.scalar_one_or_none():
                return  # Already registered

            device = Device(
                device_id=device_id,
                name=payload.get("name", device_id),
                device_type=payload.get("type", "unknown"),
                is_online=True,
                last_seen=datetime.utcnow(),
            )
            db.add(device)
            await db.commit()
            logger.info(f"Auto-discovered device: {device_id} ({device.device_type})")

    async def send_command(self, device_id: str, command: dict):
        """Publish a command to a device via MQTT."""
        if not self._client or not self.is_connected:
            logger.warning("MQTT not connected, cannot send command")
            return

        topic = f"{settings.MQTT_TOPIC_PREFIX}/devices/{device_id}/command"
        await self._client.publish(topic, json.dumps(command))
        logger.info(f"Command sent to {device_id}: {command}")


# Singleton instance
mqtt_service = MQTTService()
