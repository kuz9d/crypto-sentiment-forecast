#!/bin/sh
# порядок запуска внутри контейнера
set -e

# 1. создаем или обновляем таблицы
alembic upgrade head

# 2. создаем начального пользователя, если его еще нет
python -m app.seed

# 3. запускаем сам сервис
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
