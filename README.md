# Omni AI Assistant

Мультиканальный ИИ-ассистент для интернет-магазина парфюмерии. Единое ядро (LLM, база знаний, хранилище диалогов) и плагинные адаптеры каналов: Telegram, Instagram, WhatsApp.

## Чеклист запуска с нуля

### 1. Клонирование и окружение

```bash
git clone <repo-url> omni-ai-assistant
cd omni-ai-assistant
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux/macOS
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

### 2. Переменные окружения (`.env`)

| Переменная | Обязательность | Описание |
|---|---|---|
| `GROQ_API_KEY` | хотя бы один LLM | Ключ [Groq Console](https://console.groq.com/) |
| `GEMINI_API_KEY` | хотя бы один LLM | Ключ [Google AI Studio](https://aistudio.google.com/apikey) |
| `TELEGRAM_BOT_TOKEN` | для Telegram | Токен от [@BotFather](https://t.me/BotFather) |
| `TELEGRAM_MODE` | для Telegram | `polling` (локально) или `webhook` (продакшен) |
| `TELEGRAM_WEBHOOK_URL` | при webhook | Публичный URL, напр. `https://домен.com/webhook/telegram` |
| `TELEGRAM_WEBHOOK_SECRET` | опционально | Секрет для верификации webhook |
| `INSTAGRAM_VERIFY_TOKEN` | для Instagram | Произвольная строка для верификации webhook |
| `INSTAGRAM_PAGE_ACCESS_TOKEN` | для Instagram | Page Access Token из [Meta for Developers](https://developers.facebook.com/) |
| `WHATSAPP_VERIFY_TOKEN` | для WhatsApp | Произвольная строка для верификации webhook |
| `WHATSAPP_ACCESS_TOKEN` | для WhatsApp | Access Token WhatsApp Cloud API |
| `WHATSAPP_PHONE_NUMBER_ID` | для WhatsApp | ID номера телефона WhatsApp Business |
| `MANAGER_TELEGRAM_CHAT_ID` | для эскалации | Chat ID менеджера в Telegram |
| `DATABASE_URL` | опционально | По умолчанию `sqlite+aiosqlite:///./data/data.db` |

### 3. Запуск FastAPI-сервера

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Проверка:

```bash
curl http://localhost:8000/health
# {"status":"ok"}
```

### 4. Запуск Telegram (локально)

```env
TELEGRAM_MODE=polling
```

```bash
python run_telegram_polling.py
```

### 5. Настройка webhook-каналов (Instagram, WhatsApp, Telegram prod)

Для локальной разработки поднимите HTTPS-туннель:

```bash
ngrok http 8000
```

Укажите публичные URL в консолях Meta и Telegram:

| Канал | Callback URL |
|---|---|
| Instagram | `https://домен/webhook/instagram` |
| WhatsApp | `https://домен/webhook/whatsapp` |
| Telegram (webhook) | `https://домен/webhook/telegram` |

### 6. Docker (продакшен)

```bash
cp .env.example .env
# заполните .env
docker compose up --build
```

Папка `./data` монтируется в контейнер — SQLite сохраняется между перезапусками.

### 7. Проверка core без каналов

```bash
pytest tests/test_llm_responses.py -v -s
```

---

## Telegram-бот

### 1. Получить токен у BotFather

1. Откройте Telegram и найдите [@BotFather](https://t.me/BotFather).
2. Отправьте команду `/newbot` (или `/mybots` → выберите существующего бота → API Token).
3. Следуйте инструкциям: задайте имя и username бота.
4. BotFather пришлёт токен вида `123456789:ABCdefGHIjklMNOpqrsTUVwxyz` — скопируйте его.

### 2. Настроить `.env`

```env
TELEGRAM_BOT_TOKEN=ваш_токен_от_BotFather
GROQ_API_KEY=ваш_ключ_groq
TELEGRAM_MODE=polling
```

### 3. Запуск в режиме polling (локальная разработка)

```bash
python run_telegram_polling.py
```

### 4. Режим webhook (продакшен)

```env
TELEGRAM_MODE=webhook
TELEGRAM_WEBHOOK_URL=https://ваш-домен.com/webhook/telegram
```

Запустите FastAPI-сервер. При старте приложение зарегистрирует webhook у Telegram.

### 5. Chat ID менеджера для эскалации

1. Напишите боту [@userinfobot](https://t.me/userinfobot) или [@getidsbot](https://t.me/getidsbot).
2. Скопируйте ваш `chat id` в `MANAGER_TELEGRAM_CHAT_ID`.
3. При срабатывании маркера `[NEEDS_HUMAN]` бот отправит уведомление в этот чат.

---

## Настройка Instagram Direct

Instagram Direct работает через **Messenger API** (Meta Graph API).

### 1. Создать приложение в Meta for Developers

1. Откройте [Meta for Developers](https://developers.facebook.com/) и войдите в аккаунт.
2. **My Apps** → **Create App** → тип **Business**.
3. Задайте имя приложения и привяжите Business Account.

### 2. Связать Instagram Professional с Facebook-страницей

1. Переведите Instagram-аккаунт в **Professional** (Business или Creator).
2. Создайте или выберите **публичную Facebook-страницу** (Page).
3. Привяжите Facebook-страницу к Instagram Business/Creator аккаунту.

### 3. Подключить Messenger и получить Page Access Token

1. **Add Product** → **Messenger** → **Set Up**.
2. В **Instagram settings** подключите Instagram-аккаунт.
3. Сгенерируйте **Page Access Token** с правами `instagram_manage_messages`, `pages_messaging`.

### 4. Настроить Webhook

```env
INSTAGRAM_VERIFY_TOKEN=ваш_секретный_токен
INSTAGRAM_PAGE_ACCESS_TOKEN=ваш_page_access_token
```

**Messenger** → **Settings** → **Webhooks** → **Add Callback URL**:

- **Callback URL:** `https://домен/webhook/instagram`
- **Verify Token:** значение `INSTAGRAM_VERIFY_TOKEN`
- Подписка на поле `messages`

### 5. Проверка

```bash
curl "http://localhost:8000/webhook/instagram?hub.mode=subscribe&hub.verify_token=ваш_токен&hub.challenge=test_challenge"
# Ответ: test_challenge
```

---

## Настройка WhatsApp Cloud API

WhatsApp работает через официальный **WhatsApp Cloud API** от Meta.

### 1. Создать приложение и добавить WhatsApp

1. Откройте [Meta for Developers](https://developers.facebook.com/).
2. Создайте или выберите приложение типа **Business**.
3. **Add Product** → **WhatsApp** → **Set Up**.

### 2. Получить токены и Phone Number ID

1. В разделе **WhatsApp** → **API Setup** скопируйте:
   - **Temporary access token** (или сгенерируйте постоянный System User token)
   - **Phone number ID**
2. Запишите в `.env`:

```env
WHATSAPP_VERIFY_TOKEN=ваш_секретный_токен
WHATSAPP_ACCESS_TOKEN=ваш_access_token
WHATSAPP_PHONE_NUMBER_ID=ваш_phone_number_id
```

### 3. Настроить Webhook

**WhatsApp** → **Configuration** → **Webhook** → **Edit**:

- **Callback URL:** `https://домен/webhook/whatsapp`
- **Verify Token:** значение `WHATSAPP_VERIFY_TOKEN`
- Подписка на поле `messages`

### 4. Проверка

```bash
curl "http://localhost:8000/webhook/whatsapp?hub.mode=subscribe&hub.verify_token=ваш_токен&hub.challenge=test_challenge"
# Ответ: test_challenge
```

Тестовый POST:

```bash
curl -X POST http://localhost:8000/webhook/whatsapp \
  -H "Content-Type: application/json" \
  -d '{
    "object": "whatsapp_business_account",
    "entry": [{
      "id": "WABA_ID",
      "changes": [{
        "value": {
          "messaging_product": "whatsapp",
          "metadata": {"phone_number_id": "PHONE_ID"},
          "contacts": [{"profile": {"name": "Тест"}, "wa_id": "994501234567"}],
          "messages": [{
            "from": "994501234567",
            "id": "wamid.test",
            "timestamp": "1234567890",
            "text": {"body": "Сколько стоит доставка?"},
            "type": "text"
          }]
        },
        "field": "messages"
      }]
    }]
  }'
```

Уведомления о доставке/прочтении (`statuses`) автоматически игнорируются.

---

## Эскалация на менеджера

Система автоматически переводит сложные диалоги на живого менеджера:

1. LLM добавляет маркер `[NEEDS_HUMAN]` при запросе менеджера, сложном вопросе или сильном недовольстве.
2. Маркер вырезается из ответа клиенту.
3. В БД у клиента устанавливается флаг `needs_human = True`.
4. Менеджер получает уведомление в Telegram (`MANAGER_TELEGRAM_CHAT_ID`).

При полном отказе обоих LLM-провайдеров клиент получает fallback-сообщение, а диалог тоже помечается для менеджера.

---

## Roadmap

| Модуль | Статус |
|--------|--------|
| Core + LLM | ✅ |
| Telegram | ✅ |
| Instagram | ✅ |
| WhatsApp | ✅ |
| Эскалация на менеджера | ✅ |

Подробное состояние проекта — в [PROJECT_STATE.md](PROJECT_STATE.md).
