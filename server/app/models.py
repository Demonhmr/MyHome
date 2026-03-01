"""
MyHome — SQLAlchemy ORM models.
"""

from datetime import datetime
from sqlalchemy import String, Integer, Float, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128))
    device_type: Mapped[str] = mapped_column(String(32))  # sensor_dht, relay, motor_servo, rgb_led, etc.
    room_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("rooms.id"), nullable=True)
    is_online: Mapped[bool] = mapped_column(Boolean, default=False)
    last_seen: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    config: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # device-specific settings
    last_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # latest sensor readings
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    room: Mapped["Room | None"] = relationship("Room", back_populates="devices")
    widgets: Mapped[list["Widget"]] = relationship("Widget", back_populates="device", cascade="all, delete-orphan")


class Room(Base):
    __tablename__ = "rooms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128))
    icon: Mapped[str] = mapped_column(String(32), default="home")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    devices: Mapped[list["Device"]] = relationship("Device", back_populates="room")


class Widget(Base):
    __tablename__ = "widgets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[int] = mapped_column(Integer, ForeignKey("devices.id"))
    widget_type: Mapped[str] = mapped_column(String(32))  # temperature_card, toggle, slider, status, color_picker
    title: Mapped[str] = mapped_column(String(128))
    config: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # unit, min, max, icon, etc.
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    room_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("rooms.id"), nullable=True)

    device: Mapped["Device"] = relationship("Device", back_populates="widgets")
