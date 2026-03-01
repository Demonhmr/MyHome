# 🏠 MyHome — Smart Home Platform

Веб-платформа для управления устройствами умного дома на базе ESP32 / Raspberry Pi Pico W.

## Архитектура

| Уровень | Технология |
|---------|-----------|
| **Hub** (Raspberry Pi Zero W) | Python FastAPI + Mosquitto + SQLite |
| **Frontend** | React + Vite |
| **Устройства** | ESP32 / Pico W (PlatformIO + Arduino) |

## Быстрый старт (разработка)

```bash
# 1. Backend
cd server
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 2. Frontend
cd web
npm install
npm run dev

# 3. MQTT-брокер (нужен Docker)
docker compose up mosquitto -d

# 4. Эмулятор устройств
cd tools
python device_simulator.py --devices 3
```

## Структура

```
MyHome/
├── server/         # FastAPI backend
├── web/            # React frontend
├── firmware/       # PlatformIO прошивки (ESP32/Pico)
├── tools/          # Эмулятор устройств
├── deploy/         # Конфиги для RPi
└── docs/           # Документация
```
