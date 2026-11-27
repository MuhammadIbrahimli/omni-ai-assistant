# Project State

## Architecture overview

Omni AI Assistant is a multi-channel assistant for an online perfume store. A shared core handles language-model calls, product and business knowledge, and conversation storage. Channel adapters connect Telegram, Instagram, and WhatsApp to one FastAPI application.

## Module status

| Module | Status | Responsibility |
| --- | --- | --- |
| `app/main.py` | Complete | FastAPI app, health endpoint, data directory, database startup, logging |
| `app/config.py` | Complete | Settings loaded with pydantic-settings |
| `app/core/database.py` | Complete | Async SQLAlchemy engine, sessions, schema initialization |
| `app/models/db_models.py` | Complete | Client and message models |
| `app/core/knowledge_base.py` | Complete | JSON knowledge loading, system prompt, escalation instructions |
| `app/core/conversation_store.py` | Complete | Client and message persistence |
| `app/core/llm.py` | Complete | Groq and Gemini providers, reply generation, human-escalation marker |
| `app/core/escalation.py` | Complete | Manager notification through Telegram Bot API |
| `knowledge_base/*.json` | Complete | Business and product content |
| `tests/test_llm_responses.py` | Complete | Core reply-generation tests |
| `app/channels/base.py` | Complete | Abstract channel adapter |
| `app/channels/telegram.py` | Complete | aiogram polling and webhook support |
| `app/channels/instagram.py` | Complete | Meta GET/POST webhook and Graph API message sending |
| `app/channels/whatsapp.py` | Complete | Meta GET/POST webhook and Cloud API message sending |

## Main interfaces

```python
class ChannelAdapter(ABC):
    async def handle_incoming(self, *args, **kwargs) -> None: ...
    async def send_message(self, external_id: str, text: str) -> None: ...

async def generate_reply(
    channel: str,
    external_id: str,
    user_message: str,
    user_name: str | None = None,
) -> str: ...

def build_system_prompt() -> str: ...

async def get_or_create_client(session, channel, external_id, name=None): ...
async def save_message(session, client_id, role, content): ...
async def get_history(session, client_id, limit=10): ...
async def mark_needs_human(session, client_id): ...
async def notify_manager(channel, external_id, user_message): ...
```

Instagram and WhatsApp expose GET verification and POST message endpoints under their respective webhook paths. Telegram can use polling locally or the FastAPI webhook in a deployed configuration.

## Design conventions

- Use asynchronous I/O for application and provider calls.
- Use the standard `logging` module rather than `print()`.
- Keep SQLite data under the persistent `./data` directory when running in Docker.
- Store store-specific facts in JSON files under `knowledge_base/`.
- Use `python run_telegram_polling.py` for local Telegram polling.
- For Telegram webhooks, configure `TELEGRAM_MODE=webhook` and a public webhook URL.
- The `[NEEDS_HUMAN]` marker triggers escalation and a manager notification.
- Catch malformed webhook payloads so a single invalid request does not terminate the server.

## Environment variables

| Variable | Purpose |
| --- | --- |
| `GROQ_API_KEY` | Groq model provider key |
| `GEMINI_API_KEY` | Google Gemini fallback provider key |
| `TELEGRAM_BOT_TOKEN` | Telegram bot token |
| `TELEGRAM_MODE` | `polling` locally or `webhook` in a deployed setup |
| `TELEGRAM_WEBHOOK_URL` | Public Telegram webhook URL |
| `TELEGRAM_WEBHOOK_SECRET` | Optional webhook verification secret |
| `INSTAGRAM_VERIFY_TOKEN` | Instagram webhook verification token |
| `INSTAGRAM_PAGE_ACCESS_TOKEN` | Instagram Graph API page access token |
| `WHATSAPP_VERIFY_TOKEN` | WhatsApp webhook verification token |
| `WHATSAPP_ACCESS_TOKEN` | WhatsApp Cloud API access token |
| `WHATSAPP_PHONE_NUMBER_ID` | WhatsApp Business phone number ID |
| `MANAGER_TELEGRAM_CHAT_ID` | Manager chat for escalations |
| `DATABASE_URL` | Database URL; defaults to SQLite in `./data/data.db` |

Use `.env.example` as the source of truth for defaults. Keep credentials private.

## Project status

This document records the repository's prior status note that the first five implementation stages were complete. Verify provider credentials, webhook configuration, and deployment settings in the target environment before treating a channel as live.