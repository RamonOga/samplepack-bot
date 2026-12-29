# samplepack-bot

Telegram-бот, раздающий MP3-архивы (сэмпл-паки) за подписку на канал.

Поток: `/start` → меню (описание бота **О1** + кнопки файлов) → описание архива
**О2** + кнопки `[Подписаться]` `[Скачать]`. «Скачать» отдаёт архив только
подписчикам канала (проверка `getChatMember` в момент нажатия).

* Python 3.12, aiogram 3, SQLite (файл).
* Связь с Telegram — **long polling**: входящих портов нет, webhook не нужен.
* Файлы ≤ лимита getFile (~20 МБ) отдаются напрямую `sendDocument`.

## Переменные окружения

| Переменная | Обязательная | Описание |
|---|---|---|
| `BOT_TOKEN` | да | Токен бота от `@BotFather` |
| `CHANNEL_ID` | да | ID канала (например `-1001234567890`), проверяется `getChatMember` |
| `CHANNEL_URL` | да | Ссылка на канал (например `https://t.me/djgoid710`) для кнопки «Подписаться» |
| `ADMIN_ID` | да | Telegram user-id единственного админа |
| `O1_TEXT` | нет | Глобальное описание бота (О1); по умолчанию — заглушка |
| `MAX_ARCHIVE_SIZE_BYTES` | нет | Лимит размера архива при /admin-загрузке; по умолчанию `20971520` (20 МБ) |
| `DATA_DIR` | нет | Каталог SQLite; по умолчанию `data` |
| `FILES_DIR` | нет | Каталог архивов; по умолчанию `files` |
| `DB_PATH` | нет | Путь к БД; по умолчанию `DATA_DIR/bot.db` |

Значения секретов в репозиторий не класть — только имена переменных (см.
`.env.example`).

## Локальный запуск

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env            # заполни реальные значения
.venv/bin/python main.py
```

Запуск в Docker Compose:

```bash
cp .env.example .env            # заполни реальные значения
docker compose up --build
```

## Тесты и линтер

```bash
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest                # тесты
.venv/bin/ruff check .          # линтер
```

## Данные (SQLite)

```text
settings(id, o1_text, channel_id, channel_url, admin_id)   # одна строка
files(id, slug, button_label, description_o2, archive_path,
      size_bytes, active, created_at)
download_log(id, user_id, file_id, ts, ok)                 # аналитика (опц.)
```

Slug генерируется из названия (button_label), уникален, «на вырост».

## /admin

Один админ (`ADMIN_ID`); вход и каждое действие сверяются с
`message.from_user.id`. Действия: добавить файл (архив ≤ лимита → название →
описание О2), список, скрыть/показать, удалить (запись + файл с диска).
