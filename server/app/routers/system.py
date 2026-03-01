"""
MyHome — System API router.
Hub status, uptime, device counts.
"""

import time
from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Device
from app.schemas import SystemStatus
from app.config import settings

router = APIRouter(prefix="/api/system", tags=["system"])

_start_time = time.time()


@router.get("/status", response_model=SystemStatus)
async def system_status(db: AsyncSession = Depends(get_db)):
    total = (await db.execute(select(func.count(Device.id)))).scalar() or 0
    online = (await db.execute(
        select(func.count(Device.id)).where(Device.is_online == True)
    )).scalar() or 0

    from app.services.mqtt_service import mqtt_service

    return SystemStatus(
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        uptime_seconds=time.time() - _start_time,
        devices_total=total,
        devices_online=online,
        mqtt_connected=mqtt_service.is_connected,
    )
