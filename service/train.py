"""Обучает модель для сервиса и сохраняет ее в weights/range_model.joblib.

Модель та же, что победила в ML-3-checkpoint.ipynb. Это Lasso на логарифме размаха
следующей часовой свечи. Признаки считаются тем же кодом, которым их потом считает сервис.

Запуск из папки service
    python train.py
"""

import argparse
from datetime import date
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.linear_model import Lasso
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from app.features import FEATURES, MIN_CANDLES, build_features, candle_range

SPLIT_DATE = "2025-01-01"
MODEL_VERSION = "lasso-range-v1"
# сила регуляризации подобрана в ноутбуке через GridSearchCV и TimeSeriesSplit
ALPHA = 0.0001


def make_model() -> TransformedTargetRegressor:
    num_cols = [c for c in FEATURES if c != "hour"]
    prep = ColumnTransformer([
        ("num", StandardScaler(), num_cols),
        ("cat", OneHotEncoder(drop="first", sparse_output=False), ["hour"]),
    ])
    pipe = Pipeline([("prep", prep), ("model", Lasso(alpha=ALPHA, max_iter=10000))])
    # модель учится на логарифме размаха, а прогноз возвращает в процентах
    return TransformedTargetRegressor(regressor=pipe, func=np.log, inverse_func=np.exp)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="../data/btc_1h_dataset.csv.gz")
    parser.add_argument("--out", default="weights/range_model.joblib")
    args = parser.parse_args()

    candles = pd.read_csv(args.data, index_col="time", parse_dates=True)

    data = build_features(candles)
    data["target"] = candle_range(candles).shift(-1)
    data = data.dropna()

    train = data[data.index < SPLIT_DATE]
    test = data[data.index >= SPLIT_DATE]
    print("Строк в обучении", len(train), "в тесте", len(test))

    model = make_model().fit(train[FEATURES], train["target"])

    pred = model.predict(test[FEATURES])
    metrics = {
        "mae": float(mean_absolute_error(test["target"], pred)),
        "rmse": float(np.sqrt(mean_squared_error(test["target"], pred))),
        "r2": float(r2_score(test["target"], pred)),
    }
    print("Качество на тесте", {name: round(value, 4) for name, value in metrics.items()})

    bundle = {
        "model": model,
        "features": FEATURES,
        "version": MODEL_VERSION,
        "target": "размах следующей часовой свечи BTCUSDT, %",
        "min_candles": MIN_CANDLES,
        "trained_on": f"{train.index.min():%Y-%m-%d} .. {train.index.max():%Y-%m-%d}",
        "tested_on": f"{test.index.min():%Y-%m-%d} .. {test.index.max():%Y-%m-%d}",
        "test_metrics": metrics,
        "trained_at": date.today().isoformat(),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, out)
    print("Модель сохранена в", out)


if __name__ == "__main__":
    main()
