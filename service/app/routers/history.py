from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app import crud
from app.deps import CurrentUser, DbSession
from app.models import Prediction
from app.schemas import DeleteResponse, PredictionOut, to_utc_naive

router = APIRouter(prefix="/history", tags=["История прогнозов"])


def find_or_404(db: DbSession, prediction_id: int) -> Prediction:
    prediction = crud.get_prediction(db, prediction_id)
    if prediction is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"Прогноза с номером {prediction_id} нет")
    return prediction


@router.get("", response_model=list[PredictionOut], summary="История прогнозов по страницам")
def list_history(
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100, description="Сколько записей вернуть")] = 20,
    offset: Annotated[int, Query(ge=0, description="Сколько записей пропустить")] = 0,
    model_version: Annotated[str | None, Query(description="Только прогнозы этой версии модели")] = None,
    date_from: Annotated[datetime | None, Query(description="Прогнозы на этот час и позже, UTC")] = None,
    date_to: Annotated[datetime | None, Query(description="Прогнозы на этот час и раньше, UTC")] = None,
):
    return crud.list_predictions(
        db,
        limit=limit,
        offset=offset,
        model_version=model_version,
        date_from=to_utc_naive(date_from) if date_from else None,
        date_to=to_utc_naive(date_to) if date_to else None,
    )


@router.get("/{prediction_id}", response_model=PredictionOut, summary="Один прогноз по номеру")
def get_one(prediction_id: int, db: DbSession):
    return find_or_404(db, prediction_id)


@router.delete("/{prediction_id}", response_model=DeleteResponse, summary="Удалить один прогноз (нужен токен)")
def delete_one(prediction_id: int, db: DbSession, user: CurrentUser):
    crud.delete_prediction(db, find_or_404(db, prediction_id))
    return DeleteResponse(deleted=1)


@router.delete("", response_model=DeleteResponse, summary="Очистить всю историю (нужен токен)")
def delete_all(db: DbSession, user: CurrentUser):
    return DeleteResponse(deleted=crud.delete_all_predictions(db))
