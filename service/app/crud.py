from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import Prediction, User


def get_user(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def get_user_by_username(db: Session, username: str) -> User | None:
    return db.scalar(select(User).where(User.username == username))


def create_user(db: Session, username: str, password_hash: str) -> User:
    user = User(username=username, password_hash=password_hash)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def create_prediction(
    db: Session,
    target_time: datetime,
    last_close: float,
    predicted_range_pct: float,
    model_version: str,
    candles_count: int,
) -> Prediction:
    prediction = Prediction(
        target_time=target_time,
        last_close=last_close,
        predicted_range_pct=predicted_range_pct,
        model_version=model_version,
        candles_count=candles_count,
    )
    db.add(prediction)
    db.commit()
    db.refresh(prediction)
    return prediction


def get_prediction(db: Session, prediction_id: int) -> Prediction | None:
    return db.get(Prediction, prediction_id)


def list_predictions(
    db: Session,
    limit: int,
    offset: int,
    model_version: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> list[Prediction]:
    query = select(Prediction)

    # сначала фильтры
    if model_version is not None:
        query = query.where(Prediction.model_version == model_version)
    if date_from is not None:
        query = query.where(Prediction.target_time >= date_from)
    if date_to is not None:
        query = query.where(Prediction.target_time <= date_to)

    # потом сортировка по номеру и только после этого страница
    query = query.order_by(Prediction.id).limit(limit).offset(offset)
    return list(db.scalars(query))


def delete_prediction(db: Session, prediction: Prediction) -> None:
    db.delete(prediction)
    db.commit()


def delete_all_predictions(db: Session) -> int:
    result = db.execute(delete(Prediction))
    db.commit()
    return result.rowcount
