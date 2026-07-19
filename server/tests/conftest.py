"""
Test fixtures. The temp DB URL must be set before app.config is imported.
"""

import os
import tempfile

_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_db.name}"
os.environ["DEBUG"] = "false"

import httpx
import pytest_asyncio

from app.main import app
from app.database import init_db


@pytest_asyncio.fixture()
async def client():
    await init_db()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
