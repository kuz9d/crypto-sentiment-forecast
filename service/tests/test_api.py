from datetime import datetime, timedelta, timezone

import jwt
import pytest


def test_info_describes_service(client):
    response = client.get("/info")

    assert response.status_code == 200
    body = response.json()
    assert body["service"] == "crypto-sentiment-forecast"
    assert "размах" in body["description"]
    assert body["model"]["version"] == "lasso-range-v1"
    assert body["model"]["min_candles"] == 168


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok", "model_loaded": True}


def test_forward_returns_prediction(client, candles):
    response = client.post("/forward", json={"candles": candles})

    assert response.status_code == 200
    body = response.json()
    # последняя свеча в данных открылась 7 июня в 23.00, значит прогноз на полночь 8 июня
    assert body["target_time"] == "2026-06-08T00:00:00"
    assert body["last_close"] == candles[-1]["close"]
    assert body["model_version"] == "lasso-range-v1"
    # то же число модель дает в ноутбуке на этих данных
    assert body["predicted_range_pct"] == pytest.approx(1.06328, abs=1e-4)

    # прогноз попал в историю
    history = client.get("/history").json()
    assert [item["id"] for item in history] == [body["id"]]


def test_forward_rejects_too_few_candles(client, candles):
    response = client.post("/forward", json={"candles": candles[:100]})
    assert response.status_code == 422


def test_forward_rejects_negative_price(client, candles):
    candles[-1]["close"] = -1
    response = client.post("/forward", json={"candles": candles})
    assert response.status_code == 422


def test_forward_rejects_gap_in_time(client, candles):
    # убираем одну свечу из середины и добавляем еще одну в начало, чтобы длина осталась прежней
    broken = candles[:50] + candles[51:]
    first_time = datetime.fromisoformat(broken[0]["open_time"]) - timedelta(hours=1)
    broken.insert(0, {**broken[0], "open_time": first_time.isoformat()})

    response = client.post("/forward", json={"candles": broken})
    assert response.status_code == 422


def test_forward_rejects_hour_without_trades(client, candles):
    candles[-1]["volume"] = 0
    response = client.post("/forward", json={"candles": candles})
    assert response.status_code == 422
    assert client.get("/history").json() == []


def test_login_with_wrong_password(client):
    response = client.post("/auth/token", data={"username": "tester", "password": "wrong"})
    assert response.status_code == 401


def test_token_has_user_id_and_expiration(client):
    response = client.post("/auth/token", data={"username": "tester", "password": "tester-password"})

    assert response.status_code == 200
    payload = jwt.decode(response.json()["access_token"], options={"verify_signature": False})
    assert payload["sub"] == "1"
    assert payload["exp"] > datetime.now(timezone.utc).timestamp()


def test_protected_route_with_valid_token(client, auth_headers):
    response = client.get("/auth/me", headers=auth_headers)
    assert response.status_code == 200
    assert response.json() == {"id": 1, "username": "tester"}


def test_protected_route_without_token(client):
    assert client.get("/auth/me").status_code == 401
    assert client.delete("/history").status_code == 401


def test_protected_route_with_broken_token(client):
    response = client.get("/auth/me", headers={"Authorization": "Bearer not-a-token"})
    assert response.status_code == 401


def test_protected_route_with_wrong_signature(client):
    payload = {"sub": "1", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)}
    token = jwt.encode(payload, "another-secret-that-the-service-does-not-know", "HS256")
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_protected_route_with_expired_token(client):
    expired = {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)}
    token = jwt.encode(expired, "test-secret-only-for-pytest-0123456789", "HS256")
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_history_pages_have_no_gaps_and_repeats(client, five_predictions):
    first = client.get("/history", params={"limit": 2, "offset": 0}).json()
    second = client.get("/history", params={"limit": 2, "offset": 2}).json()
    third = client.get("/history", params={"limit": 2, "offset": 4}).json()

    assert [item["id"] for item in first] == [1, 2]
    assert [item["id"] for item in second] == [3, 4]
    assert [item["id"] for item in third] == [5]


def test_history_filter_is_applied_before_paging(client, five_predictions):
    response = client.get("/history", params={"model_version": "model-b", "limit": 1, "offset": 1})

    assert response.status_code == 200
    # у model-b записи 4 и 5, вторая страница по одной записи это запись 5
    assert [item["id"] for item in response.json()] == [5]


def test_history_filter_by_date(client, five_predictions):
    response = client.get("/history", params={"date_from": "2026-06-01T03:00:00"})
    assert [item["id"] for item in response.json()] == [4, 5]


def test_history_filter_without_matches(client, five_predictions):
    response = client.get("/history", params={"model_version": "no-such-model"})
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": -5}, {"offset": -1}])
def test_history_rejects_bad_paging(client, params):
    assert client.get("/history", params=params).status_code == 422


def test_get_missing_prediction(client):
    assert client.get("/history/999").status_code == 404


def test_delete_without_token_changes_nothing(client, five_predictions):
    assert client.delete("/history/1").status_code == 401
    assert client.delete("/history").status_code == 401
    assert len(client.get("/history").json()) == 5


def test_delete_one_with_token(client, five_predictions, auth_headers):
    response = client.delete("/history/2", headers=auth_headers)

    assert response.status_code == 200
    assert response.json() == {"deleted": 1}
    assert [item["id"] for item in client.get("/history").json()] == [1, 3, 4, 5]
    assert client.get("/history/2").status_code == 404


def test_delete_missing_prediction(client, auth_headers):
    assert client.delete("/history/999", headers=auth_headers).status_code == 404


def test_delete_all_with_token(client, five_predictions, auth_headers):
    response = client.delete("/history", headers=auth_headers)

    assert response.json() == {"deleted": 5}
    assert client.get("/history").json() == []
