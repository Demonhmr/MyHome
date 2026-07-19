"""
Smoke tests for the MyHome API.
MQTT is intentionally not started (no lifespan), so command dispatch
must answer 503.
"""


async def test_health(client):
    res = await client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


async def test_device_crud(client):
    # Create
    res = await client.post("/api/devices", json={
        "device_id": "test_sensor_01",
        "name": "Тестовый датчик",
        "device_type": "sensor_dht",
    })
    assert res.status_code == 201
    device = res.json()
    assert device["device_id"] == "test_sensor_01"
    assert device["is_online"] is False

    # Duplicate device_id → 409
    res = await client.post("/api/devices", json={
        "device_id": "test_sensor_01",
        "name": "Дубль",
        "device_type": "sensor_dht",
    })
    assert res.status_code == 409

    # List + get
    res = await client.get("/api/devices")
    assert res.status_code == 200
    assert any(d["id"] == device["id"] for d in res.json())

    res = await client.get(f"/api/devices/{device['id']}")
    assert res.status_code == 200

    # Update
    res = await client.put(f"/api/devices/{device['id']}", json={"name": "Новое имя"})
    assert res.status_code == 200
    assert res.json()["name"] == "Новое имя"

    # Delete
    res = await client.delete(f"/api/devices/{device['id']}")
    assert res.status_code == 204
    res = await client.get(f"/api/devices/{device['id']}")
    assert res.status_code == 404


async def test_room_crud_and_device_detach(client):
    res = await client.post("/api/rooms", json={"name": "Гостиная"})
    assert res.status_code == 201
    room = res.json()

    res = await client.post("/api/devices", json={
        "device_id": "test_relay_room",
        "name": "Реле",
        "device_type": "relay",
        "room_id": room["id"],
    })
    assert res.status_code == 201
    device = res.json()
    assert device["room_id"] == room["id"]

    # Deleting the room must detach its devices, not orphan them
    res = await client.delete(f"/api/rooms/{room['id']}")
    assert res.status_code == 204

    res = await client.get(f"/api/devices/{device['id']}")
    assert res.status_code == 200
    assert res.json()["room_id"] is None

    await client.delete(f"/api/devices/{device['id']}")


async def test_command_without_mqtt_returns_503(client):
    res = await client.post("/api/devices", json={
        "device_id": "test_relay_cmd",
        "name": "Реле",
        "device_type": "relay",
    })
    device = res.json()

    res = await client.post(f"/api/devices/{device['id']}/command", json={"action": "on"})
    assert res.status_code == 503

    await client.delete(f"/api/devices/{device['id']}")


async def test_unknown_device_404(client):
    assert (await client.get("/api/devices/999999")).status_code == 404
    assert (await client.put("/api/devices/999999", json={"name": "x"})).status_code == 404
    assert (await client.delete("/api/devices/999999")).status_code == 404


async def test_system_status(client):
    res = await client.get("/api/system/status")
    assert res.status_code == 200
    body = res.json()
    assert body["mqtt_connected"] is False
    assert body["devices_total"] >= 0
