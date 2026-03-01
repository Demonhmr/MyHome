"""
MyHome — Widgets API router.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Widget
from app.schemas import WidgetCreate, WidgetUpdate, WidgetResponse

router = APIRouter(prefix="/api/widgets", tags=["widgets"])


@router.get("", response_model=list[WidgetResponse])
async def list_widgets(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Widget).order_by(Widget.sort_order))
    return result.scalars().all()


@router.post("", response_model=WidgetResponse, status_code=201)
async def create_widget(data: WidgetCreate, db: AsyncSession = Depends(get_db)):
    widget = Widget(**data.model_dump())
    db.add(widget)
    await db.commit()
    await db.refresh(widget)
    return widget


@router.put("/{widget_id}", response_model=WidgetResponse)
async def update_widget(widget_id: int, data: WidgetUpdate, db: AsyncSession = Depends(get_db)):
    widget = await db.get(Widget, widget_id)
    if not widget:
        raise HTTPException(status_code=404, detail="Widget not found")

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(widget, key, value)

    await db.commit()
    await db.refresh(widget)
    return widget


@router.delete("/{widget_id}", status_code=204)
async def delete_widget(widget_id: int, db: AsyncSession = Depends(get_db)):
    widget = await db.get(Widget, widget_id)
    if not widget:
        raise HTTPException(status_code=404, detail="Widget not found")
    await db.delete(widget)
    await db.commit()
