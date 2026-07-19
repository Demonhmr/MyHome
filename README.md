# 🏠 MyHome — Smart Home Platform

Веб-платформа для управления устройствами умного дома на базе ESP32 / Raspberry Pi Pico W.

## Архитектура

| Уровень | Технология |
|---------|-----------|
| **Hub** (Raspberry Pi Zero W) | Python FastAPI + Mosquitto + SQLite |
| **Frontend** | React + Vite + Zustand |
| **Устройства** | ESP32 / Pico W (PlatformIO + Arduino) |

Устройства общаются с хабом по MQTT (`myhome/devices/{id}/data|status|command`),
автоматически регистрируются через `myhome/hub/discovery`, статус offline
определяется по LWT и watchdog-таймауту (30 с без данных). Интерфейс получает
обновления в реальном времени по WebSocket.

📖 **Подробная инструкция по запуску (продакшен, разработка, прошивка железа): [docs/SETUP.md](docs/SETUP.md)**

## Запуск в продакшене (Docker)

```bash
docker compose up -d --build
```

Соберёт фронтенд, поднимет Mosquitto и сервер. Интерфейс: `http://<host>:8000`.

## Быстрый старт (разработка)

```bash
# 1. MQTT-брокер (нужен Docker)
docker compose up mosquitto -d

# 2. Backend
cd server
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 3. Frontend (dev-сервер на :5173, проксирует /api и /ws на :8000)
cd web
npm install
npm run dev

# 4. Эмулятор устройств
cd tools
pip install -r requirements.txt
python device_simulator.py --devices 5
```

## Тесты

```bash
cd server
pip install -r requirements-dev.txt
pytest
```

## Структура

```
MyHome/
├── server/         # FastAPI backend (+ tests/)
├── web/            # React frontend
├── firmware/       # PlatformIO прошивки (ESP32): sensor_dht, relay_module
├── tools/          # Эмулятор устройств
├── deploy/         # Конфиг Mosquitto
├── docs/           # Инструкция по запуску (SETUP.md)
├── Dockerfile      # Образ хаба (frontend + backend)
└── docker-compose.yml
```

## Устройства

Поддерживаемые типы: `sensor_dht` (температура/влажность), `relay` (вкл/выкл/toggle),
`motor_servo` (позиция 0–100). Устройство появляется в системе автоматически после
первого discovery-сообщения; имя и комнату можно изменить в разделе «Администрирование».

Прошивки: в `firmware/*/src/main.cpp` задайте `WIFI_SSID`, `WIFI_PASS`, `MQTT_HOST`
и уникальный `DEVICE_ID`, затем `pio run -t upload`.
