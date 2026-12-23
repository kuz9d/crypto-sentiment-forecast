from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # настройки читаются из переменных окружения или из файла .env
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str

    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60

    # пользователь, которого создает скрипт app/seed.py
    admin_username: str
    admin_password: str

    weights_path: str = "weights/range_model.joblib"


settings = Settings()
