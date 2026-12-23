from datetime import timedelta

from fastapi import APIRouter, HTTPException

from app import crud
from app.deps import DbSession, ModelDep
from app.schemas import ForwardRequest, ForwardResponse

router = APIRouter(tags=["Прогноз"])


@router.post("/forward", response_model=ForwardResponse, summary="Прогноз размаха следующей часовой свечи")
def forward(request: ForwardRequest, db: DbSession, predictor: ModelDep):
    try:
        predicted_range = predictor.predict(request.candles)
    except ValueError as error:
        # данные прошли проверку формата, но признаки по ним посчитать нельзя
        raise HTTPException(status_code=422, detail=str(error)) from None

    last_candle = request.candles[-1]
    prediction = crud.create_prediction(
        db,
        target_time=last_candle.open_time + timedelta(hours=1),
        last_close=last_candle.close,
        predicted_range_pct=predicted_range,
        model_version=predictor.version,
        candles_count=len(request.candles),
    )
    return prediction
