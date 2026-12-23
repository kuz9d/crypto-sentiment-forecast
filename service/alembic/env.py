from logging.config import fileConfig

from sqlalchemy import create_engine

from alembic import context

# таблицы нужно импортировать, чтобы Alembic о них узнал
from app import models  # noqa: F401
from app.config import settings
from app.database import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations() -> None:
    # адрес базы берем из тех же настроек, что и само приложение
    engine = create_engine(settings.database_url)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


run_migrations()
