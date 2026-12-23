from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.predictor import get_predictor
from app.routers import auth, forecast, history, info


@asynccontextmanager
async def lifespan(app: FastAPI):
    # загружаем модель при старте, чтобы сразу узнать, если файла с весами нет
    get_predictor()
    yield


app = FastAPI(
    title="Crypto Sentiment Forecast",
    description=(
        "Сервис годового проекта. Принимает неделю часовых свечей BTCUSDT "
        "и возвращает прогноз размаха следующей часовой свечи."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(info.router)
app.include_router(auth.router)
app.include_router(forecast.router)
app.include_router(history.router)
