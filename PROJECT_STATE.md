# Состояние проекта



## Обзор архитектуры



Мультиканальный ИИ-ассистент для интернет-магазина парфюмерии. Архитектура: **ядро (core)** — LLM, база знаний, хранилище диалогов — и **плагинные адаптеры каналов** (Telegram, Instagram, WhatsApp), подключаемые к единому FastAPI-приложению.



## Модули и их статус



| Модуль | Статус | Описание |

|---|---|---|

| app/main.py | ✅ done | FastAPI app, /health, автосоздание data/, init_db в lifespan, логирование |

| app/config.py | ✅ done | pydantic-settings, список переменных |

| app/core/database.py | ✅ done | Async SQLAlchemy engine, sessionmaker, Base, init_db |

| app/models/db_models.py | ✅ done | Модели Client, Message |

| app/core/knowledge_base.py | ✅ done | Загрузка JSON, build_system_prompt, инструкция эскалации |

| app/core/conversation_store.py | ✅ done | CRUD клиентов и сообщений |

| app/core/llm.py | ✅ done | Groq + Gemini провайдеры, generate_reply, перехват [NEEDS_HUMAN] |

| app/core/escalation.py | ✅ done | Уведомление менеджера через Telegram Bot API |

| knowledge_base/*.json | ✅ done | business_info.json, products.json |

| tests/test_llm_responses.py | ✅ done | Тест generate_reply без каналов |

| app/channels/base.py | ✅ done | Абстрактный ChannelAdapter |

| app/channels/telegram.py | ✅ done | Aiogram 3.x, polling + webhook, try/except на webhook |

| app/channels/instagram.py | ✅ done | Webhook GET/POST, Graph API send, защита от echo, try/except |

| app/channels/whatsapp.py | ✅ done | Webhook GET/POST, Cloud API send, защита от statuses, try/except |



## Ключевые интерфейсы и сигнатуры функций



```python

class ChannelAdapter(ABC):

    async def handle_incoming(self, *args, **kwargs) -> None

    async def send_message(self, external_id: str, text: str) -> None



async def generate_reply(

    channel: str,

    external_id: str,

    user_message: str,

    user_name: str | None = None,

) -> str



def build_system_prompt() -> str



async def get_or_create_client(

    session: AsyncSession,

    channel: str,

    external_id: str,

    name: str | None = None,

) -> Client



async def save_message(

    session: AsyncSession,

    client_id: int,

    role: str,

    content: str,

) -> Message



async def get_history(

    session: AsyncSession,

    client_id: int,

    limit: int = 10,

) -> list[dict]



async def mark_needs_human(session: AsyncSession, client_id: int) -> None



async def notify_manager(channel: str, external_id: str, user_message: str) -> None



# Instagram webhook (app/channels/instagram.py)

# GET  /webhook/instagram  — Meta hub.verify_token → hub.challenge (text/plain)

# POST /webhook/instagram  — JSON payload → InstagramAdapter.handle_incoming



# WhatsApp webhook (app/channels/whatsapp.py)

# GET  /webhook/whatsapp  — Meta hub.verify_token → hub.challenge (text/plain)

# POST /webhook/whatsapp  — JSON payload → WhatsAppAdapter.handle_incoming



class LLMProvider(ABC):

    async def complete(self, messages: list[dict]) -> str

```



## Принятые решения и конвенции



- Async everywhere

- Логирование через `logging`, не `print()`

- База данных SQLite сохраняется в постоянный volume в Docker (папка `./data`)

- База знаний — JSON-файлы в `knowledge_base/`

- Telegram: локально — `python run_telegram_polling.py`, продакшен — `TELEGRAM_MODE=webhook` + FastAPI `/webhook/telegram`

- Эскалация: маркер `[NEEDS_HUMAN]` в ответе LLM → `mark_needs_human` + уведомление в Telegram менеджеру

- Webhook-парсинг во всех адаптерах обёрнут в `try/except` — некорректный payload не роняет сервер



## Переменные окружения



| Переменная | Назначение |

|---|---|

| `GROQ_API_KEY` | API-ключ Groq для LLM |

| `GEMINI_API_KEY` | API-ключ Google Gemini (резервный LLM) |

| `TELEGRAM_BOT_TOKEN` | Токен Telegram-бота |

| `TELEGRAM_MODE` | Режим Telegram: `polling` (локально) или `webhook` (продакшен) |

| `TELEGRAM_WEBHOOK_URL` | Публичный URL webhook (нужен при `TELEGRAM_MODE=webhook`) |

| `TELEGRAM_WEBHOOK_SECRET` | Секретный токен для верификации webhook (опционально) |

| `INSTAGRAM_VERIFY_TOKEN` | Токен верификации webhook Instagram |

| `INSTAGRAM_PAGE_ACCESS_TOKEN` | Page Access Token Instagram Graph API |

| `WHATSAPP_VERIFY_TOKEN` | Токен верификации webhook WhatsApp |

| `WHATSAPP_ACCESS_TOKEN` | Access Token WhatsApp Cloud API |

| `WHATSAPP_PHONE_NUMBER_ID` | ID номера телефона WhatsApp Business |

| `MANAGER_TELEGRAM_CHAT_ID` | Chat ID менеджера для эскалации |

| `DATABASE_URL` | URL подключения к БД (по умолчанию SQLite в `./data/data.db`) |



## Проект завершён — этапы 1-5 выполнены полностью. Система готова к деплою.

