"""
MyHome — Devices API router.
CRUD operations for IoT devices + command dispatch.

Path parameter `id` is the numeric database key; the string `device_id`
field is the device's MQTT identifier.
"""

import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Device
from app.schemas import DeviceCreate, DeviceUpdate, DeviceResponse, DeviceCommand
from app.services.mqtt_service import mqtt_service, MQTTNotConnectedError

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/devices", tags=["devices"])


@router.get("", response_model=list[DeviceResponse])
async def list_devices(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Device).order_by(Device.name))
    return result.scalars().all()


@router.get("/{id}", response_model=DeviceResponse)
async def get_device(id: int, db: AsyncSession = Depends(get_db)):
    device = await db.get(Device, id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    return device


@router.post("", response_model=DeviceResponse, status_code=201)
async def create_device(data: DeviceCreate, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(Device).where(Device.device_id == data.device_id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail=f"Device '{data.device_id}' already exists")

    device = Device(**data.model_dump())
    db.add(device)
    await db.commit()
    await db.refresh(device)
    logger.info(f"Device created: {device.device_id} ({device.device_type})")
    return device


@router.put("/{id}", response_model=DeviceResponse)
async def update_device(id: int, data: DeviceUpdate, db: AsyncSession = Depends(get_db)):
    device = await db.get(Device, id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(device, key, value)

    await db.commit()
    await db.refresh(device)
    return device


@router.delete("/{id}", status_code=204)
async def delete_device(id: int, db: AsyncSession = Depends(get_db)):
    device = await db.get(Device, id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    await db.delete(device)
    await db.commit()


@router.post("/{id}/command")
async def send_command(id: int, cmd: DeviceCommand, db: AsyncSession = Depends(get_db)):
    """Send a command to a device via MQTT."""
    device = await db.get(Device, id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    try:
        await mqtt_service.send_command(device.device_id, cmd.model_dump())
    except MQTTNotConnectedError:
        raise HTTPException(status_code=503, detail="MQTT broker is not connected")
    return {"status": "sent", "device_id": device.device_id, "command": cmd.model_dump()}
