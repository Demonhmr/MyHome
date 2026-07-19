# MyHome — подробная инструкция по запуску

Три сценария: **продакшен** (Docker, одна команда), **разработка** (горячая перезагрузка кода) и **подключение реального железа** (ESP32).

---

## 0. Что понадобится

| Сценарий | Требования |
|----------|-----------|
| Продакшен | Docker + Docker Compose (на Raspberry Pi, домашнем сервере или любом Linux/Windows/Mac) |
| Разработка | Python 3.11+, Node.js 18+, Docker (только для MQTT-брокера) |
| Железо | ESP32, датчик DHT22 / реле, VS Code + расширение PlatformIO (или PlatformIO CLI) |

Получить код:

```bash
git clone https://github.com/Demonhmr/MyHome
cd MyHome
git checkout modernization   # пока изменения не смержены в main
```

---

## 1. Продакшен: весь стек одной командой (Docker)

```bash
docker compose up -d --build
```

Что произойдёт:
1. Соберётся React-фронтенд (внутри Docker, Node на машине не нужен).
2. Поднимется MQTT-брокер Mosquitto (порт **1883**, WebSocket **9001**).
3. Поднимется сервер FastAPI (порт **8000**), который сам создаст базу SQLite в Docker-томе `myhome_data` и раздаёт веб-интерфейс.

Проверка:

```bash
docker compose ps                          # оба контейнера Up
curl http://localhost:8000/health          # {"status":"ok"}
curl http://localhost:8000/api/system/status   # "mqtt_connected": true
```

Интерфейс: **http://\<IP-машины\>:8000** (Dashboard и Администрирование).

Полезные команды:

```bash
docker compose logs -f server     # логи сервера
docker compose logs -f mosquitto  # логи брокера
docker compose restart server     # перезапуск сервера
docker compose up -d --build      # обновить после изменения кода
docker compose down               # остановить (база и данные сохраняются в томах)
docker compose down -v            # остановить и СТЕРЕТЬ базу и данные MQTT
```

---

## 2. Разработка: backend + frontend с горячей перезагрузкой

Понадобятся три терминала (плюс четвёртый для эмулятора).

### Терминал 1 — MQTT-брокер

```bash
docker compose up mosquitto -d
```

### Терминал 2 — Backend (FastAPI)

```bash
cd server
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

В логе должно появиться `Connected to MQTT broker at localhost:1883`.
Swagger-документация API: http://localhost:8000/docs

Настройки можно переопределить через `server/.env` (см. `server/.env.example`):
`DATABASE_URL`, `MQTT_BROKER_HOST`, `DEBUG`, `DEVICE_OFFLINE_TIMEOUT` и др.

### Терминал 3 — Frontend (Vite)

```bash
cd web
npm install
npm run dev
```

Интерфейс разработки: **http://localhost:5173** — все запросы `/api` и `/ws`
автоматически проксируются на backend (порт 8000).

> В продакшен-режиме фронтенд собирается командой `npm run build` в
> `server/static` и раздаётся самим FastAPI на порту 8000 — Vite тогда не нужен.

### Терминал 4 — Эмулятор устройств (вместо реального железа)

```bash
cd tools
pip install -r requirements.txt    # можно в тот же venv, что и сервер
python device_simulator.py --devices 5
```

Флаги: `--devices 1..5` (сколько устройств), `--broker <host>`, `--port <port>`,
`--interval <сек>` (частота данных, по умолчанию 5).

Эмулирует 2 датчика DHT, 2 реле и серво-привод. Устройства **сами появятся**
в интерфейсе через MQTT-discovery в течение пары секунд. Реле и привод
реагируют на команды из интерфейса; `Ctrl+C` корректно уводит их в offline
(а «выдернутый шнур» — `kill -9` — отработает через LWT/watchdog).

---

## 3. Первые шаги в интерфейсе

1. Откройте **Администрирование**.
2. В блоке «Статус системы» убедитесь, что MQTT — «✓ подключено».
3. Создайте комнаты (например, «Гостиная», «Кухня»).
4. У каждого устройства нажмите ✏️ и назначьте имя и комнату.
5. Откройте **Dashboard** — виджеты сгруппированы по комнатам:
   датчики показывают температуру/влажность и время последнего обновления,
   реле включаются тумблером, привод управляется слайдером.

Устройства также можно завести вручную (кнопка «Добавить»), не дожидаясь
discovery — например, заранее, до прошивки железа.

---

## 4. Подключение реального устройства (ESP32)

### Прошивка

1. Откройте `firmware/sensor_dht` или `firmware/relay_module` в VS Code
   с расширением PlatformIO (или используйте `pio` из командной строки).
2. В `src/main.cpp` заполните конфигурацию:

```cpp
#define DEVICE_ID     "sensor_dht_02"     // УНИКАЛЬНЫЙ для каждого устройства!
#define DEVICE_NAME   "Датчик спальня"
#define WIFI_SSID     "имя_вашей_сети"
#define WIFI_PASS     "пароль"
#define MQTT_HOST     "192.168.1.100"     // IP машины, где крутится Mosquitto
```

3. Подключите плату по USB и прошейте:

```bash
pio run -t upload
pio device monitor        # смотреть лог: подключение к WiFi/MQTT
```

### Подключение проводов

**Датчик DHT22:** DATA → GPIO 4, VCC → 3.3V, GND → GND.
**Реле:** IN → GPIO 5, VCC → 5V (или 3.3V — смотрите модуль), GND → GND.

После включения устройство само зарегистрируется на хабе (discovery)
и появится в интерфейсе. При потере питания оно станет «offline»
через LWT или максимум через 30 секунд (watchdog).

---

## 5. Тесты

```bash
cd server
pip install -r requirements-dev.txt
pytest        # 6 smoke-тестов API
```

---

## 6. Типовые проблемы

| Симптом | Причина и решение |
|---------|-------------------|
| В админке «MQTT: ✗ отключено» | Брокер не запущен: `docker compose up mosquitto -d`. Если сервер в Docker — проверьте `docker compose logs mosquitto` |
| Устройства не появляются | Смотрите, доходят ли сообщения до брокера: `docker exec myhome_mqtt mosquitto_sub -t 'myhome/#' -v` |
| Устройство «offline», хотя работает | Проверьте `MQTT_HOST` в прошивке (IP хаба), общую WiFi-сеть и лог `pio device monitor` |
| Кнопки не работают, ошибка 503 | Сервер потерял связь с брокером — он переподключится сам в течение 5 с; см. `docker compose logs -f server` |
| Порт 8000 или 1883 занят | Поменяйте маппинг портов в `docker-compose.yml` (например `"8080:8000"`) |
| Изменил код — ничего не поменялось (Docker) | Пересоберите образ: `docker compose up -d --build` |
| `npm run dev` не видит API | Backend должен слушать порт 8000 — прокси Vite настроен на `localhost:8000` |
