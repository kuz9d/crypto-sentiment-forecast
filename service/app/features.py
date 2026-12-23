import numpy as np
import pandas as pd

# столько последних часовых свечей нужно, чтобы посчитать все признаки (это одна неделя)
MIN_CANDLES = 168

LAGS = ["range_lag1", "range_lag2", "range_lag3", "range_lag24", "range_lag168"]
MEANS = ["range_mean24", "range_mean168"]
CALENDAR = ["hour", "is_weekend"]
MARKET = ["abs_ret", "ret", "volume_rel", "fut_volume_rel", "fut_spot_ratio", "basis_bp", "taker_buy_share"]
FEATURES = LAGS + MEANS + CALENDAR + MARKET


def candle_range(candles: pd.DataFrame) -> pd.Series:
    # размах свечи в процентах, в часы без торгов он не определен
    no_trades = candles["volume"] == 0
    return (np.log(candles["high"] / candles["low"]) * 100).mask(no_trades)


def build_features(candles: pd.DataFrame) -> pd.DataFrame:
    # candles это часовые свечи по порядку, индекс это время открытия свечи
    # каждая строка результата описывает то, что известно к закрытию этого часа,
    # а прогноз по ней делается на следующий час
    no_trades = candles["volume"] == 0
    after_pause = no_trades.shift(1, fill_value=False) & ~no_trades

    price_range = candle_range(candles)
    log_range = np.log(price_range)
    ret = (np.log(candles["close"]).diff() * 100).mask(no_trades | after_pause)

    feat = pd.DataFrame(index=candles.index)

    # размах последних часов, того же часа вчера и неделю назад
    feat["range_lag1"] = log_range
    feat["range_lag2"] = log_range.shift(1)
    feat["range_lag3"] = log_range.shift(2)
    feat["range_lag24"] = log_range.shift(23)
    feat["range_lag168"] = log_range.shift(167)

    # средний размах за сутки и за неделю
    feat["range_mean24"] = np.log(price_range.rolling(24, min_periods=20).mean())
    feat["range_mean168"] = np.log(price_range.rolling(168, min_periods=140).mean())

    # календарь того часа, который прогнозируем
    next_hour = candles.index + pd.Timedelta(hours=1)
    feat["hour"] = next_hour.hour
    feat["is_weekend"] = (next_hour.dayofweek >= 5).astype(int)

    # доходность, объем и фьючерсы
    spot_turnover = candles["quote_volume"].where(candles["quote_volume"] > 0)
    fut_turnover = candles["fut_quote_volume"].where(candles["fut_quote_volume"] > 0)

    feat["abs_ret"] = ret.abs()
    feat["ret"] = ret
    feat["volume_rel"] = np.log(spot_turnover / spot_turnover.rolling(168, min_periods=140).median())
    feat["fut_volume_rel"] = np.log(fut_turnover / fut_turnover.rolling(168, min_periods=140).median())
    feat["fut_spot_ratio"] = np.log(fut_turnover / spot_turnover)
    feat["basis_bp"] = ((candles["fut_close"] / candles["close"] - 1) * 10_000).mask(no_trades)
    feat["taker_buy_share"] = candles["taker_buy_volume"] / candles["volume"].where(candles["volume"] > 0)

    return feat[FEATURES]
