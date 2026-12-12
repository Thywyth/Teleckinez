<div align="center">

**Локальний голосовий асистент для диспетчеризації та контролю станів IoT-пристроїв розумного будинку**

*Teleckinez is an offline smart-home voice assistant (Ukrainian and English).
It dispatches commands to devices over MQTT and does not say "done" until the
device's reported state matches the desired one; it detects devices that are
offline, silent, stuck or rejecting commands.*

![python](https://img.shields.io/badge/python-3.12%20%7C%203.13-blue)
![mqtt](https://img.shields.io/badge/protocol-MQTT-660066)
![offline](https://img.shields.io/badge/cloud-none-success)
![tests](https://img.shields.io/badge/tests-559-brightgreen)
![license](https://img.shields.io/badge/курсова%20робота-ЛНУ%202026-lightgrey)

</div>

## Ідея

Більшість голосових асистентів працюють за принципом «відправив і забув»:
команда пішла в мережу — асистент каже «Готово». Teleckinez **контролює
виконання**. Кожна команда проходить скінченний автомат станів і
завершується лише тоді, коли відомо, що сталося насправді:

| Результат | Відповідь асистента |
|---|---|
| стан пристрою збігся з бажаним | «Штори у вітальні відкрито» |
| пристрій не підтвердив команду після 3 спроб | «Світло у коридорі не відповідає» |
| підтвердив, але стан не змінився | «Штори у спальні: команду прийнято, але стан не змінився» |
| пристрій не в мережі (MQTT Last Will) | «Замок вхідних дверей зараз не в мережі» |
| пристрій відхилив команду | «Кондиціонер: пристрій відхилив команду (…)» |

```mermaid
flowchart LR
    U((🎤 Голос)) --> W[Wake word<br/>«Телекінез» / кнопка]
    W --> S[STT<br/>Vosk · Whisper]
    S --> N[NLU<br/>правила · LLM]
    N --> D[Диспетчер<br/>автомат станів команди]
    D -- "cmd (QoS 1)" --> B{{MQTT-брокер}}
    B -- "ack · state · LWT" --> T[Цифровий двійник<br/>desired vs reported]
    T --> D
    B <--> P[📡 Пристрої / симулятор]
    D --> R[Відповідь] --> V((🔊 Piper))
```

## Можливості

- **Повністю локально:** розпізнавання (Vosk, faster-whisper), розбір
  команд (правила + fuzzy, опційно локальна LLM через Ollama), синтез (Piper).
- **Українська та англійська:** «увімкни світло на кухні», «штори вітальня»,
  «вимкни все світло», «чи зачинені двері?», «turn off the bathroom light».
- **Контроль виконання:** підтвердження прийому, повтори з тим самим
  `cmd_id`, перевірка збігу стану, виявлення відключення (LWT), «зависання»
  (heartbeat) і змін стану без команди (drift) з голосовими сповіщеннями.
- **Симулятор 31 пристрою** (світло, штори, термостат, замок, ворота, чайник…)
  з фізикою і сімома видами збоїв; уміє імітувати прошивки Tasmota і Zigbee2MQTT.
- **Веб-панель:** дашборд, журнал команд із часом кожного етапу, керування
  збоями, налаштування без перезапуску.
- **Змінні рушії** за спільними інтерфейсами — вибір у `config/settings.yaml`.

## Швидкий старт (Windows)

Потрібні **Python 3.13** (або 3.12) і, за бажанням, **Docker Desktop**.
Усі команди — у PowerShell у теці проєкту.

1. Створити віртуальне середовище і активувати його:

   ```bash
   py -3.13 -m venv .venv
   ```

   ```bash
   .venv\Scripts\activate
   ```

2. Встановити залежності (`voice` — голос, `broker` — запасний брокер без
   Docker; `cuda` додайте лише для відеокарти NVIDIA):

   ```bash
   pip install -e ".[voice,broker]"
   ```

3. Завантажити моделі (≈1 ГБ у `models/`, один раз):

   ```bash
   python scripts/download_models.py
   ```

4. Запустити MQTT-брокер Mosquitto. Найпростіше — встановити його як
   службу Windows (запуститься сам і працюватиме у фоні):

   ```bash
   winget install EclipseFoundation.Mosquitto
   ```

   або в Docker:

   ```bash
   docker compose up -d mosquitto
   ```

   або без Mosquitto — запасний брокер на Python (у окремому терміналі):

   ```bash
   python -m teleckinez.broker
   ```

5. У новому терміналі (з активованим `.venv`) запустити симулятор пристроїв:

   ```bash
   python -m simulator
   ```

6. У ще одному терміналі запустити асистента:

   ```bash
   python -m teleckinez
   ```

   Веб-панель: <http://localhost:8000>. Скажіть «Телекінез», дочекайтеся
   сигналу і скажіть команду, або тримайте правий Ctrl і говоріть.
   Без мікрофона: `python -m teleckinez --text` (команди з клавіатури).

**Усе однією командою** (кроки 4–6: брокер, симулятор, асистент, відкриває
веб-панель; Ctrl+C зупиняє все):

```bash
powershell -ExecutionPolicy Bypass -File scripts\demo.ps1
```

Перед показом варто перевірити, що все на місці (моделі, мікрофон, динамік,
брокер, порти, відеокарта):

```bash
python scripts/preflight.py
```

## Підключення реальних пристроїв

Асистент спілкується з пристроями лише через MQTT-брокер, тому реальний
пристрій підключається так само, як симульований: він має під'єднатися до
того самого брокера і мати запис у `config/devices.yaml`. Підтримуються три
варіанти (поле `protocol`):

| `protocol` | Що це | Адреса (`address`) |
|---|---|---|
| `tasmota` | Wi-Fi реле, розетки, диммери з прошивкою [Tasmota](https://tasmota.github.io/docs/MQTT/) (типи `light`, `rgb_light`, `socket`) | `Topic` пристрою в Tasmota |
| `zigbee2mqtt` | Zigbee-лампи, штори, замки через USB-адаптер і [Zigbee2MQTT](https://www.zigbee2mqtt.io/) (типи `light`, `rgb_light`, `curtains`, `door_lock`) | `friendly_name` у Zigbee2MQTT |
| `native` (за замовч.) | власний пристрій (ESP32, Raspberry Pi), що говорить протоколом проєкту | не потрібна, топіки будуються з `id` |

### Крок 1. Відкрити брокер для локальної мережі

Брокер, встановлений через winget, працює як служба Windows і слухає лише
цей комп'ютер, тому пристрої в мережі до нього не достукаються. Замість нього
запустимо Mosquitto з конфігом проєкту, відкритим для мережі і з паролем.

1. У `config/mosquitto/mosquitto-windows.conf` замініть рядок
   `listener 1883 127.0.0.1` на `listener 1883`, а `allow_anonymous true` —
   на два рядки:

   ```
   allow_anonymous false
   password_file config/mosquitto/passwd
   ```

2. Створіть користувача `teleckinez` (команда двічі запитає пароль; файл
   `passwd` у git не потрапляє):

   ```powershell
   & "C:\Program Files\mosquitto\mosquitto_passwd.exe" -c config\mosquitto\passwd teleckinez
   ```

3. Зупиніть стандартну службу (PowerShell **від імені адміністратора**) і
   запустіть брокер проєкту (окремий термінал, Ctrl+C зупиняє):

   ```powershell
   Stop-Service mosquitto
   ```

   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\mosquitto.ps1
   ```

   Коли брандмауер Windows запитає, дозвольте доступ у приватних мережах.

4. У `config/settings.yaml` у секції `mqtt` розкоментуйте рядок
   `username: teleckinez`. Пароль у файлах не зберігається: перед запуском
   симулятора й асистента задайте його в кожному терміналі:

   ```powershell
   $env:TKZ_MQTT_PASSWORD = "ваш-пароль"
   ```

Пристроям потрібна IP-адреса цього комп'ютера в мережі (команда `ipconfig`,
рядок «IPv4-адреса») і той самий логін і пароль.

### Крок 2а. Пристрій на Tasmota

1. Відкрийте веб-інтерфейс пристрою (його IP-адреса в мережі) →
   *Configuration → Configure MQTT*.
2. Вкажіть **Host** — IP комп'ютера з брокером, **Port** `1883`, **User** /
   **Password** з кроку 1, **Topic** — коротке ім'я латиницею, наприклад
   `desk_lamp`. **Full Topic** залиште стандартним `%prefix%/%topic%/`.
3. Збережіть: пристрій перезавантажиться і з'явиться в брокері.
4. Додайте запис у `config/devices.yaml` (секція `devices:`):

   ```yaml
   - id: light.desk
     type: light
     room: bedroom
     names: {uk: [настільна лампа, настільну лампу], en: [desk lamp]}
     title: {uk: Настільна лампа, en: Desk lamp}
     protocol: tasmota
     address: desk_lamp          # той самий Topic, що в Tasmota
   ```

### Крок 2б. Zigbee-пристрій через Zigbee2MQTT

1. Підключіть USB-адаптер Zigbee (наприклад, Sonoff Zigbee 3.0 Dongle) і
   встановіть [Zigbee2MQTT](https://www.zigbee2mqtt.io/guide/installation/).
   У його `configuration.yaml` вкажіть той самий брокер:

   ```yaml
   mqtt:
     server: mqtt://localhost:1883
     user: teleckinez
     password: <пароль з кроку 1>
     base_topic: zigbee2mqtt
   availability:
     enabled: true
   ```

2. Увімкніть приєднання (`permit_join` у веб-інтерфейсі Zigbee2MQTT) і
   переведіть пристрій у режим сполучення (зазвичай — кілька разів увімкнути
   й вимкнути лампу або затиснути кнопку на датчику).
3. Дайте пристрою зрозуміле ім'я (`friendly_name`), наприклад
   `kitchen_bulb`, і додайте запис:

   ```yaml
   - id: light.kitchen_bulb
     type: rgb_light
     room: kitchen
     names: {uk: [лампа, лампу], en: [bulb, lamp]}
     protocol: zigbee2mqtt
     address: kitchen_bulb       # friendly_name у Zigbee2MQTT
   ```

### Крок 2в. Власний пристрій (протокол `native`)

Пристрій з `id` `socket.desk` працює з топіками `tkz/dev/socket.desk/…`
(QoS 1):

| Топік | Хто пише | Що |
|---|---|---|
| `…/availability` | пристрій, retained | `online` після підключення; `offline` — як **Last Will** |
| `…/state` | пристрій, retained | повний стан після кожної зміни і кожні `heartbeat_s` секунд |
| `…/cmd` | асистент | команда |
| `…/ack` | пристрій | підтвердження прийому або відмови |

Приклад обміну:

```
→ tkz/dev/socket.desk/cmd    {"cmd_id": "c-01J9Z", "action": "set", "params": {"on": true}, "ttl_s": 5}
← tkz/dev/socket.desk/ack    {"cmd_id": "c-01J9Z", "status": "accepted"}
← tkz/dev/socket.desk/state  {"on": true, "seq": 42}
```

Команда завжди абсолютна (`"on": true`, а не «перемкни»), тому повтор із тим
самим `cmd_id` безпечний: пристрій має не виконувати її вдруге, а лише
повторити ack. Невідомі значення відхиляйте:
`{"cmd_id": "...", "status": "rejected", "error": "value_out_of_range"}`.
Набір атрибутів для кожного типу пристрою — у
`src/teleckinez/devices/types.py`. Запис у `devices.yaml` — як вище, без
`protocol` і `address`.

### Крок 3. Перевірити

Симулятор імітує **всі** пристрої з `devices.yaml`, тому реальні пристрої
треба з нього виключити: або видаліть зайві записи, або запускайте симулятор
лише для решти (`--only` — список `id` через кому):

```bash
python -m simulator --only light.kitchen_main,curtains.living_room
```

Потім запустіть асистента в текстовому режимі і дайте команду:

```bash
python -m teleckinez --text
```

Наприклад, «увімкни настільну лампу». Асистент має відповісти «Настільну
лампу увімкнено». Якщо відповідь «не відповідає» або «не в мережі», перевірте
адресу брокера, логін і `address`. Подивитися, що реально йде через брокер:

```bash
& "C:\Program Files\mosquitto\mosquitto_sub.exe" -h localhost -u teleckinez -P <пароль> -t "#" -v
```

## Результати

Вимірювання 03.11.2026 на Ryzen 7 6800H / RTX 3060 Laptop. Голосові цифри
отримано на мовленні, синтезованому Piper (позначено «синт.»).

| Експеримент | Ключовий результат |
|---|---|
| E1 розпізнавання (синт., 696 кліпів) | Vosk з граматикою — 94,4 % правильних команд, 71 мс; Whisper small — 78,7 %, 142 мс (GPU) |
| E2 розбір команд (276 фраз) | правила 90,6 % за 0,04 мс; LLM qwen2.5:3b 64,5 % за 331 мс; гібрид 91,7 % |
| E3 затримка (синт.) | кінець фрази → звук відповіді: 0,17 с (Vosk), 0,29 с (Whisper) + 0,7 с паузи VAD |
| E4 збої (10 сценаріїв × 20) | правильна реакція в 198 з 200; відключення виявляється за 2 мс, «зависання» — за 7,55 с |
| E5 wake word (синт.) | FRR 0,9 % («Телекінез», Vosk) і 0 % («hey jarvis»); 0 хибних спрацювань на 32 хв мовлення |
| E6 масштаб | 10 → 100 пристроїв: затримка не змінюється (p50 61 мс), групова команда на 100 — 0,11 с |

## Структура репозиторію

```
config/       settings.yaml (рушії, таймаути), devices.yaml (кімнати, пристрої, синоніми)
src/teleckinez/
  core/       шина подій, моделі, конфігурація
  voice/      аудіо, wake word, VAD, STT, TTS, голосовий конвеєр
  nlu/        словник, розбір правилами і LLM, визначення пристроїв
  devices/    типи пристроїв, реєстр, цифрові двійники, health
  dispatch/   диспетчер, автомат станів команди, відповіді, сповіщення
  transport/  MQTT-клієнт, адаптери native / Tasmota / Zigbee2MQTT
  storage/    SQLite-журнал
  web/        FastAPI + WebSocket + статична веб-панель
simulator/    віртуальні пристрої, фізика, збої
scripts/      завантаження моделей, перевірка мікрофона і залежностей, запуск демо
tests/        pytest: юніт- та інтеграційні тести
```

---

Курсова робота, спеціальність 122 «Комп'ютерні науки», кафедра радіоелектронних і
комп'ютерних систем, Львівський національний університет імені Івана Франка, 2026.
