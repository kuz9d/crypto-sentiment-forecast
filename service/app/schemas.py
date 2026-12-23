from datetime import datetime, timedelta, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.features import MIN_CANDLES


def to_utc_naive(value: datetime) -> datetime:
    # внутри сервиса все время хранится в UTC без часового пояса
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


class Candle(BaseModel):
    open_time: datetime = Field(description="Время открытия часовой свечи, UTC")
    high: float = Field(gt=0, description="Максимальная цена на споте, USDT")
    low: float = Field(gt=0, description="Минимальная цена на споте, USDT")
    close: float = Field(gt=0, description="Цена закрытия на споте, USDT")
    volume: float = Field(ge=0, description="Объем на споте, BTC")
    quote_volume: float = Field(ge=0, description="Оборот на споте, USDT")
    taker_buy_volume: float = Field(ge=0, description="Объем покупок тейкеров на споте, BTC")
    fut_close: float = Field(gt=0, description="Цена закрытия бессрочного фьючерса, USDT")
    fut_quote_volume: float = Field(ge=0, description="Оборот бессрочного фьючерса, USDT")

    @field_validator("open_time")
    @classmethod
    def normalize_time(cls, value: datetime) -> datetime:
        return to_utc_naive(value)

    @model_validator(mode="after")
    def check_high_low(self):
        if self.high < self.low:
            raise ValueError("high не может быть меньше low")
        return self


class ForwardRequest(BaseModel):
    candles: list[Candle] = Field(
        min_length=MIN_CANDLES,
        max_length=2000,
        description=f"Часовые свечи BTCUSDT подряд, от старых к новым. Нужно не меньше {MIN_CANDLES} штук.",
    )

    @model_validator(mode="after")
    def check_hourly_step(self):
        # свечи должны идти подряд с шагом ровно один час, иначе лаги съедут
        for i in range(1, len(self.candles)):
            step = self.candles[i].open_time - self.candles[i - 1].open_time
            if step != timedelta(hours=1):
                raise ValueError(
                    f"Свечи должны идти подряд с шагом в один час. Проверьте свечу {self.candles[i].open_time}"
                )
        return self


class ForwardResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(description="Номер прогноза в истории")
    target_time: datetime = Field(description="Час, на который сделан прогноз, UTC")
    predicted_range_pct: float = Field(description="Ожидаемый размах свечи ln(high/low), %")
    last_close: float = Field(description="Последняя цена закрытия из запроса")
    model_version: str
    created_at: datetime


class PredictionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    target_time: datetime
    last_close: float
    predicted_range_pct: float
    model_version: str
    candles_count: int


class DeleteResponse(BaseModel):
    deleted: int = Field(description="Сколько записей удалено")


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(description="Срок действия токена в секундах")


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str


class ModelInfo(BaseModel):
    version: str
    target: str
    features: list[str]
    min_candles: int
    trained_on: str
    tested_on: str
    test_metrics: dict[str, float]


class InfoResponse(BaseModel):
    service: str
    description: str
    model: ModelInfo


class HealthResponse(BaseModel):
    status: str
    database: str
    model_loaded: bool
