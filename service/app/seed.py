"""Создает начального пользователя из переменных ADMIN_USERNAME и ADMIN_PASSWORD.

Запуск
    python -m app.seed
"""

from app import crud
from app.config import settings
from app.database import SessionLocal
from app.security import hash_password


def main() -> None:
    db = SessionLocal()
    try:
        if crud.get_user_by_username(db, settings.admin_username) is None:
            crud.create_user(db, settings.admin_username, hash_password(settings.admin_password))
            print("Пользователь", settings.admin_username, "создан")
        else:
            print("Пользователь", settings.admin_username, "уже есть")
    finally:
        db.close()


if __name__ == "__main__":
    main()
