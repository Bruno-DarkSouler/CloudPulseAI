import os
from datetime import date, timedelta

from sklearn.ensemble import RandomForestRegressor

from aws.forecast.mock_data import get_mock_history


HISTORY_DAYS = 180
FORECAST_DAYS = 30
MINIMUM_TRAINING_RECORDS = 45


def get_aws_history():
    """
    Recupera los costos diarios almacenados en DynamoDB.
    Agrupa los costos de todos los servicios por fecha.
    """
    from aws.costs.repository import get_cost_history

    end_date = date.today()
    start_date = end_date - timedelta(days=HISTORY_DAYS - 1)

    history = get_cost_history(
        start_date.isoformat(),
        (end_date + timedelta(days=1)).isoformat(),
    )

    daily_totals = {}

    for records in history.values():
        for record in records:
            current_date = record["date"]

            daily_totals[current_date] = (
                daily_totals.get(current_date, 0)
                + record["cost"]
            )

    return [
        {
            "date": current_date.isoformat(),
            "cost": round(daily_totals.get(
                current_date.isoformat(), 0
            ), 2),
        }
        for current_date in (
            start_date + timedelta(days=index)
            for index in range(HISTORY_DAYS)
        )
    ]


def build_features(records, target_date, index):
    """
    Construye características temporales para Random Forest.
    """
    current_date = date.fromisoformat(target_date)

    costs = [
        record["cost"]
        for record in records[:index]
    ]

    return [
        index,
        current_date.weekday(),
        current_date.month,
        costs[-1],
        costs[-7],
        costs[-14],
        sum(costs[-7:]) / 7,
        sum(costs[-30:]) / 30,
    ]

def train_model(history):
    """
    Entrena un Random Forest con los costos históricos.
    """
    if len(history) < MINIMUM_TRAINING_RECORDS:
        raise ValueError(
            "No hay suficientes datos históricos para entrenar "
            f"el modelo. Se necesitan al menos "
            f"{MINIMUM_TRAINING_RECORDS} registros diarios."
        )

    features = []
    targets = []

    for index in range(30, len(history)):
        features.append(
        build_features(
            history,
            history[index]["date"],
            index,
        )
)
        targets.append(history[index]["cost"])

    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=8,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
    )

    model.fit(features, targets)

    return model


def generate_forecast(model, history):
    """
    Genera predicciones diarias de forma recursiva.
    """
    predictions = []

    extended_history = list(history)
    last_date = date.fromisoformat(history[-1]["date"])

    for index in range(FORECAST_DAYS):
        next_date = last_date + timedelta(days=index + 1)

        next_record = {
            "date": next_date.isoformat(),
            "cost": 0,
        }

        features = build_features(
            extended_history,
            next_date.isoformat(),
            len(extended_history),
        )

        predicted_cost = max(
            0,
            float(model.predict([features])[0])
        )

        next_record["cost"] = round(predicted_cost, 2)

        extended_history.append(next_record)

        predictions.append({
            "date": next_date.isoformat(),
            "predicted_cost": round(predicted_cost, 2),
        })

    return predictions


def get_forecast():
    """
    Entrena Random Forest y devuelve un forecast de 30 días.
    """
    source = os.getenv(
        "FORECAST_DATA_SOURCE",
        "aws",
    ).strip().lower()

    if source == "mock":
        history = get_mock_history()

    elif source == "aws":
        history = get_aws_history()

    else:
        raise ValueError(
            "FORECAST_DATA_SOURCE debe ser 'aws' o 'mock'."
        )

    model = train_model(history)

    forecast = generate_forecast(model, history)

    current_month = round(
        sum(record["cost"] for record in history[-30:]),
        2,
    )

    predicted_month = round(
        sum(record["predicted_cost"] for record in forecast),
        2,
    )

    variation = 0

    if current_month > 0:
        variation = (
            (predicted_month - current_month) / current_month
        ) * 100

    return {
        "success": True,
        "cloud": "AWS",
        "period": "30_days",
        "currency": "USD",
        "historical": history,
        "forecast": forecast,
        "summary": {
            "current_month": current_month,
            "predicted_month": predicted_month,
            "variation_percent": round(variation, 2),
        },
        "source": source,
        "model": "RandomForestRegressor",
    }