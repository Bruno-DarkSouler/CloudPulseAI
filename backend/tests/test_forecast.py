
from datetime import date, timedelta

import pytest

from aws.forecast.service import (
    FORECAST_DAYS,
    MINIMUM_TRAINING_RECORDS,
    get_forecast,
    get_mock_history,
    train_model,
)


def test_mock_history_generates_180_records():
    history = get_mock_history()

    assert len(history) == 180
    assert all("date" in record for record in history)
    assert all("cost" in record for record in history)
    assert all(record["cost"] >= 0 for record in history)


def test_random_forest_trains_with_sufficient_data():
    history = get_mock_history()

    model = train_model(history)

    assert model is not None
    assert model.__class__.__name__ == "RandomForestRegressor"


def test_random_forest_rejects_insufficient_data():
    history = get_mock_history(
        days=MINIMUM_TRAINING_RECORDS - 1
    )

    with pytest.raises(ValueError):
        train_model(history)


def test_forecast_generates_30_predictions(monkeypatch):
    monkeypatch.setenv("FORECAST_DATA_SOURCE", "mock")

    result = get_forecast()

    assert result["success"] is True
    assert result["source"] == "mock"
    assert result["model"] == "RandomForestRegressor"
    assert len(result["historical"]) == 180
    assert len(result["forecast"]) == FORECAST_DAYS


def test_forecast_dates_are_consecutive_and_future(monkeypatch):
    monkeypatch.setenv("FORECAST_DATA_SOURCE", "mock")

    result = get_forecast()

    forecast_dates = [
        date.fromisoformat(record["date"])
        for record in result["forecast"]
    ]

    assert forecast_dates[0] == date.today()
    assert forecast_dates[-1] == date.today() + timedelta(days=29)

    for previous, current in zip(
        forecast_dates,
        forecast_dates[1:]
    ):
        assert current - previous == timedelta(days=1)


def test_forecast_costs_are_nonnegative(monkeypatch):
    monkeypatch.setenv("FORECAST_DATA_SOURCE", "mock")

    result = get_forecast()

    assert all(
        record["predicted_cost"] >= 0
        for record in result["forecast"]
    )
