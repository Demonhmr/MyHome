"""
MyHome — MQTT Service.
Bridges MQTT messages to the FastAPI app (device data, status updates).
Runs as an asyncio background task alongside FastAPI.
"""

import asyncio
import json
import logging
from datetime import datetime, timezone

import aiomqtt
from sqlalchemy import select

from app.config import settings
from app.database import async_session
from app.models import Device

logger = logging.getLogger(__name__)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class MQTTNotConnectedError(RuntimeError):
    """Raised when a command is sent while the broker is unreachable."""


class MQTTService:
    def __init__(self):
        self._client: aiomqtt.Client | None = None
        self._task: asyncio.Task | None = None
        self._watchdog_task: asyncio.Task | None = None
        self.is_connected: bool = False
        self._ws_manager = None  # Set by main.py after init

    def set_ws_manager(self, ws_manager):
        self._ws_manager = ws_manager

    async def start(self):
        """Start the MQTT listener and the offline watchdog as background tasks."""
        self._task = asyncio.create_task(self._run())
        self._watchdog_task = asyncio.create_task(self._watchdog())
        logger.info("MQTT service started")

    async def stop(self):
        for task in (self._task, self._watchdog_task):
            if task:
                task.cancel()
                try:
                    await task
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
                            payload = message.payload.decode(errors="replace")

                        await self._handle_message(topic, payload)

            except aiomqtt.MqttError as e:
                self.is_connected = False
                self._client = None
                logger.warning(f"MQTT connection lost: {e}. Reconnecting in 5s...")
                await asyncio.sleep(5)
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.is_connected = False
                self._client = None
                logger.error(f"MQTT error: {e}", exc_info=True)
                await asyncio.sleep(5)

    async def _handle_message(self, topic: str, payload):
        """Route incoming MQTT messages to appropriate handlers."""
        prefix = settings.MQTT_TOPIC_PREFIX
        parts = topic.split("/")

        # {prefix}/devices/{device_id}/{status|data}
        if len(parts) == 4 and parts[0] == prefix and parts[1] == "devices":
            device_id, msg_type = parts[2], parts[3]
            if msg_type == "status":
                await self._handle_status(device_id, payload)
            elif msg_type == "data":
                await self._handle_data(device_id, payload)

        # {prefix}/hub/discovery
        elif topic == f"{prefix}/hub/discovery":
            await self._handle_discovery(payload)

    async def _handle_status(self, device_id: str, payload):
        """Update device online/offline status."""
        is_online = payload in ("online", True, 1)
        async with async_session() as db:
            result = await db.execute(select(Device).where(Device.device_id == device_id))
            device = result.scalar_one_or_none()
            if device:
                device.is_online = is_online
                device.last_seen = utcnow()
                await db.commit()
                logger.info(f"Device {device_id}: {'online' if is_online else 'offline'}")
                await self._broadcast_status(device_id, is_online)

    async def _handle_data(self, device_id: str, payload):
        """Store latest sensor data and broadcast to WebSocket."""
        if not isinstance(payload, dict):
            logger.warning(f"Ignoring non-JSON data payload from {device_id}: {payload!r}")
            return

        async with async_session() as db:
            result = await db.execute(select(Device).where(Device.device_id == device_id))
            device = result.scalar_one_or_none()
            if device:
                device.last_data = payload
                device.last_seen = utcnow()
                device.is_online = True
                await db.commit()

                if self._ws_manager:
                    await self._ws_manager.broadcast({
                        "type": "device_data",
                        "device_id": device_id,
                        "data": payload,
                    })

    async def _handle_discovery(self, payload):
        """Auto-register a new device from MQTT discovery."""
        if not isinstance(payload, dict):
            return
        device_id = payload.get("id")
        if not device_id:
            return

        async with async_session() as db:
            result = await db.execute(select(Device).where(Device.device_id == device_id))
            if result.scalar_one_or_none():
                return  # Already registered

            device = Device(
                device_id=device_id,
                name=payload.get("name", device_id),
                device_type=payload.get("type", "unknown"),
                is_online=True,
                last_seen=utcnow(),
            )
            db.add(device)
            await db.commit()
            logger.info(f"Auto-discovered device: {device_id} ({device.device_type})")

    async def _watchdog(self):
        """Mark devices offline when they stop reporting (e.g. power loss without LWT)."""
        timeout = settings.DEVICE_OFFLINE_TIMEOUT
        while True:
            await asyncio.sleep(settings.WATCHDOG_INTERVAL)
            try:
                now = utcnow()
                async with async_session() as db:
                    result = await db.execute(select(Device).where(Device.is_online == True))
                    for device in result.scalars().all():
                        last_seen = device.last_seen
                        if last_seen is None:
                            continue
                        if last_seen.tzinfo is None:
                            last_seen = last_seen.replace(tzinfo=timezone.utc)
                        if (now - last_seen).total_seconds() > timeout:
                            device.is_online = False
                            logger.info(f"Device {device.device_id} marked offline (no data for {timeout}s)")
                            await self._broadcast_status(device.device_id, False)
                    await db.commit()
            except asyncio.CancelledError:
                raise
            except Exception as e:
                logger.error(f"Watchdog error: {e}", exc_info=True)

    async def _broadcast_status(self, device_id: str, is_online: bool):
        if self._ws_manager:
            await self._ws_manager.broadcast({
                "type": "device_status",
                "device_id": device_id,
                "is_online": is_online,
            })

    async def send_command(self, device_id: str, command: dict):
        """Publish a command to a device via MQTT."""
        if not self._client or not self.is_connected:
            raise MQTTNotConnectedError("MQTT broker is not connected")

        topic = f"{settings.MQTT_TOPIC_PREFIX}/devices/{device_id}/command"
        await self._client.publish(topic, json.dumps(command))
        logger.info(f"Command sent to {device_id}: {command}")


# Singleton instance
mqtt_service = MQTTService()
