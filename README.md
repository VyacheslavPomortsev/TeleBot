# Telegram Photo-Task Bot (AI Validation)

Готовый репозиторий: backend-валидатор (FastAPI) + Telegram бот (python-telegram-bot). Есть также опциональный Node/TS валидатор и бот.

## Быстрый старт (Docker Compose)

1. Создай `.env` рядом с `docker-compose.yml`:
```
BOT_TOKEN=xxx:yyyy
OPENAI_API_KEY=sk-...
# или
ANTHROPIC_API_KEY=sk-ant-...
PROVIDER=openai   # или anthropic
MODEL=gpt-4o-mini
```
2. Запусти:
```
docker compose up --build
```
- Валидатор поднимется на `http://localhost:8000`
- Бот подключится к Telegram токену и будет звать валидатор

## Локально (без Docker)

### Валидация (Python/FastAPI)
```
cd app
pip install -r requirements.txt
export OPENAI_API_KEY=sk-...
export PROVIDER=openai
uvicorn app.main:app --reload --port 8000
```

### Бот (Python)
```
cd bot
pip install -r requirements.txt
export BOT_TOKEN=xxx:yyyy
export VALIDATOR_URL=http://localhost:8000/validate
python telegram_bot.py
```

## Node/TS вариант (опционально)
```
cd node
npm i
export OPENAI_API_KEY=sk-...
npm run build
node dist/server.js    # валидатор
# отдельно
node dist/bot.js       # бот
```

## Структура
- `system_prompt_ru.txt` — системные инструкции модели
- `app/` — FastAPI валидатор + EXIF-античит
- `bot/` — Telegram-бот (Python)
- `node/` — опционально TypeScript реализации валидатора и бота
- `docker-compose.yml` — быстрый старт в контейнерах

## Примечания
- Ответ модели — строго JSON, схема проверяется на бэкенде.
- Античит: объединение сигнала модели и EXIF-эвристик.
- При `approve` бот скрывает кнопку Start (флаг выполнения).

PR/Issues приветствуются ✨
