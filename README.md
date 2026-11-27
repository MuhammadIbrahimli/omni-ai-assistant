# Omni AI Assistant

Omni AI Assistant is a multi-channel customer support assistant for an online perfume store. A shared FastAPI core connects language-model providers, a JSON knowledge base, conversation history, and channel adapters for Telegram, Instagram, and WhatsApp.

## Architecture

- **Core:** FastAPI, asynchronous SQLite storage, client and message history
- **Knowledge base:** JSON files in `knowledge_base/`
- **LLM providers:** Groq with Google Gemini as a fallback provider
- **Channels:** Telegram via aiogram; Instagram and WhatsApp via verified webhooks
- **Human escalation:** replies marked `[NEEDS_HUMAN]` are escalated to a manager through Telegram

See [PROJECT_STATE.md](PROJECT_STATE.md) for the module map and current implementation notes.

## Requirements

- Python 3.10+
- API credentials for the selected model provider
- Telegram credentials and, when enabled, Meta credentials for Instagram or WhatsApp webhooks

## Local setup

```bash
git clone https://github.com/MuhammadIbrahimli/omni-ai-assistant.git
cd omni-ai-assistant
python -m venv .venv
```

Activate the virtual environment and install dependencies:

```bash
# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

Copy `.env.example` to `.env` and set the credentials and configuration required for the channels you enable. Never commit API keys, bot tokens, or webhook secrets.

Start the API:

```bash
uvicorn app.main:app --reload
```

For Telegram polling during local development, use:

```bash
python run_telegram_polling.py
```

The API health endpoint is `/health`. Instagram and WhatsApp webhook URLs are registered by the FastAPI application; configure their verification tokens and public callback URLs with Meta before enabling those channels.

## Knowledge base

Store business and product information in `knowledge_base/`. Keep the content current and verify model responses before using the assistant with customers. Human escalation is part of the workflow for questions the assistant should not answer automatically.

## Tests

```bash
pytest
```

## License

See [LICENSE](LICENSE).