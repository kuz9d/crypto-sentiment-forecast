from fastapi import APIRouter, HTTPException, status
from sqlalchemy import text

from app.deps import DbSession, ModelDep
from app.schemas import HealthResponse, InfoResponse, ModelInfo

router = APIRouter(tags=["Сервис"])


@router.get("/info", response_model=InfoResponse, summary="Что это за сервис и какая в нем модель")
def info(predictor: ModelDep):
    return InfoResponse(
        service="crypto-sentiment-forecast",
        description=(
            "Сервис годового проекта по предсказанию котировок криптовалют. "
            "По последней неделе часовых свечей BTCUSDT прогнозирует размах следующей часовой свечи."
        ),
        model=ModelInfo(**predictor.info),
    )


@router.get("/health", response_model=HealthResponse, summary="Проверка, что сервис и база живы")
def health(db: DbSession, predictor: ModelDep):
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="База данных недоступна") from None
    return HealthResponse(status="ok", database="ok", model_loaded=predictor.model is not None)
