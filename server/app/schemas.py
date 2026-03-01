"""
MyHome — Pydantic schemas for request/response validation.
"""

from datetime import datetime
from pydantic import BaseModel, Field


# ── Device ───────────────────────────────────────────────────────────────────

class DeviceCreate(BaseModel):
    device_id: str = Field(..., max_length=64)
    name: str = Field(..., max_length=128)
    device_type: str = Field(..., max_length=32)
    room_id: int | None = None
    config: dict | None = None


class DeviceUpdate(BaseModel):
    name: str | None = None
    room_id: int | None = None
    config: dict | None = None


class DeviceResponse(BaseModel):
    id: int
    device_id: str
    name: str
    device_type: str
    room_id: int | None
    is_online: bool
    last_seen: datetime | None
    config: dict | None
    last_data: dict | None
    created_at: datetime

    model_config = {"from_attributes": True}


class DeviceCommand(BaseModel):
    action: str  # "on", "off", "set"
    value: str | int | float | None = None


# ── Room ─────────────────────────────────────────────────────────────────────

class RoomCreate(BaseModel):
    name: str = Field(..., max_length=128)
    icon: str = "home"
    sort_order: int = 0


class RoomUpdate(BaseModel):
    name: str | None = None
    icon: str | None = None
    sort_order: int | None = None


class RoomResponse(BaseModel):
    id: int
    name: str
    icon: str
    sort_order: int

    model_config = {"from_attributes": True}


# ── Widget ───────────────────────────────────────────────────────────────────

class WidgetCreate(BaseModel):
    device_id: int
    widget_type: str = Field(..., max_length=32)
    title: str = Field(..., max_length=128)
    config: dict | None = None
    sort_order: int = 0
    room_id: int | None = None


class WidgetUpdate(BaseModel):
    title: str | None = None
    config: dict | None = None
    sort_order: int | None = None
    room_id: int | None = None


class WidgetResponse(BaseModel):
    id: int
    device_id: int
    widget_type: str
    title: str
    config: dict | None
    sort_order: int
    room_id: int | None

    model_config = {"from_attributes": True}


# ── System ───────────────────────────────────────────────────────────────────

class SystemStatus(BaseModel):
    app_name: str
    version: str
    uptime_seconds: float
    devices_total: int
    devices_online: int
    mqtt_connected: bool
