"""
MyHome — Devices API router.
CRUD operations for IoT devices + command dispatch.
"""

import logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Device
from app.schemas import DeviceCreate, DeviceUpdate, DeviceResponse, DeviceCommand

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/devices", tags=["devices"])


@router.get("", response_model=list[DeviceResponse])
async def list_devices(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Device).order_by(Device.name))
    return result.scalars().all()


@router.get("/{device_id}", response_model=DeviceResponse)
async def get_device(device_id: int, db: AsyncSession = Depends(get_db)):
    device = await db.get(Device, device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    return device


@router.post("", response_model=DeviceResponse, status_code=201)
async def create_device(data: DeviceCreate, db: AsyncSession = Depends(get_db)):
    # Check uniqueness
    existing = await db.execute(select(Device).where(Device.device_id == data.device_id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail=f"Device '{data.device_id}' already exists")

    device = Device(**data.model_dump())
    db.add(device)
    await db.commit()
    await db.refresh(device)
    logger.info(f"Device created: {device.device_id} ({device.device_type})")
    return device


@router.put("/{device_id}", response_model=DeviceResponse)
async def update_device(device_id: int, data: DeviceUpdate, db: AsyncSession = Depends(get_db)):
    device = await db.get(Device, device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(device, key, value)

    await db.commit()
    await db.refresh(device)
    return device


@router.delete("/{device_id}", status_code=204)
async def delete_device(device_id: int, db: AsyncSession = Depends(get_db)):
    device = await db.get(Device, device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    await db.delete(device)
    await db.commit()


@router.post("/{device_id}/command")
async def send_command(device_id: int, cmd: DeviceCommand, db: AsyncSession = Depends(get_db)):
    """Send a command to a device via MQTT."""
    device = await db.get(Device, device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    # Import here to avoid circular dependency
    from app.services.mqtt_service import mqtt_service
    await mqtt_service.send_command(device.device_id, cmd.model_dump())
    return {"status": "sent", "device_id": device.device_id, "command": cmd.model_dump()}
