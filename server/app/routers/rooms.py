"""
MyHome — Rooms API router.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Room, Device
from app.schemas import RoomCreate, RoomUpdate, RoomResponse

router = APIRouter(prefix="/api/rooms", tags=["rooms"])


@router.get("", response_model=list[RoomResponse])
async def list_rooms(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Room).order_by(Room.sort_order))
    return result.scalars().all()


@router.post("", response_model=RoomResponse, status_code=201)
async def create_room(data: RoomCreate, db: AsyncSession = Depends(get_db)):
    room = Room(**data.model_dump())
    db.add(room)
    await db.commit()
    await db.refresh(room)
    return room


@router.put("/{id}", response_model=RoomResponse)
async def update_room(id: int, data: RoomUpdate, db: AsyncSession = Depends(get_db)):
    room = await db.get(Room, id)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(room, key, value)

    await db.commit()
    await db.refresh(room)
    return room


@router.delete("/{id}", status_code=204)
async def delete_room(id: int, db: AsyncSession = Depends(get_db)):
    room = await db.get(Room, id)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    # Detach devices so they don't reference a deleted room
    await db.execute(update(Device).where(Device.room_id == id).values(room_id=None))
    await db.delete(room)
    await db.commit()
