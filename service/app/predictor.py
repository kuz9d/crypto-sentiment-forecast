from functools import lru_cache

import joblib
import pandas as pd

from app.config import settings
from app.features import build_features
from app.schemas import Candle


class Predictor:
    def __init__(self, path: str):
        bundle = joblib.load(path)
        self.model = bundle["model"]
        self.features = bundle["features"]
        self.version = bundle["version"]
        self.info = {key: value for key, value in bundle.items() if key != "model"}

    def predict(self, candles: list[Candle]) -> float:
        # из свечей собираем таблицу, считаем признаки и берем строку для последнего часа
        table = pd.DataFrame([candle.model_dump() for candle in candles]).set_index("open_time")
        table.index = pd.DatetimeIndex(table.index)
        row = build_features(table).iloc[[-1]]

        if row.isna().any(axis=None):
            missing = ", ".join(row.columns[row.isna().any()])
            raise ValueError(
                f"Не получилось посчитать признаки {missing}. "
                "Проверьте, что в свечах нет часов с нулевым объемом."
            )
        return float(self.model.predict(row[self.features])[0])


@lru_cache
def get_predictor() -> Predictor:
    # модель читается с диска один раз и потом живет в памяти
    return Predictor(settings.weights_path)
