import os
from datetime import date, datetime, timedelta, timezone
from statistics import mean, pstdev


def detect_anomalies(records, threshold=2.0):
    """
    Detecta valores atípicos mediante Z-score.
    Cada registro debe contener service y costs.
    """
    anomalies = []

    for record in records:
        service = record["service"]
        costs = record["costs"]

        if len(costs) < 4:
            continue

        historical = costs[:-1]
        current = costs[-1]

        average = mean(historical)
        deviation = pstdev(historical)

        if deviation == 0:
            continue

        z_score = (current - average) / deviation

        if abs(z_score) >= threshold:
            anomalies.append({
                "id": f"anom-{service.lower().replace(' ', '-')}",
                "service": service,
                "description": (
                    "Gasto superior al comportamiento histórico."
                    if z_score > 0
                    else "Gasto inferior al comportamiento histórico."
                ),
                "value": round(current, 2),
                "average": round(average, 2),
                "z_score": round(z_score, 2),
                "severity": (
                    "high" if abs(z_score) >= 3 else "medium"
                ),
                "detected_at": datetime.now(
                    timezone.utc
                ).isoformat(),
            })

    return anomalies


def get_anomaly_records(source):
    """
    Obtiene los registros desde la fuente seleccionada.
    """
    if source == "mock":
        from aws.anomalies.mock_data import MOCK_COSTS

        return MOCK_COSTS

    if source == "aws":
        from aws.costs.repository import get_cost_history

        end_date = date.today()
        start_date = end_date - timedelta(days=29)

        history = get_cost_history(
            start_date.isoformat(),
            end_date.isoformat(),
        )

        return [
            {
                "service": service,
                "costs": [
                    record["cost"]
                    for record in records
                ],
            }
            for service, records in history.items()
        ]

    raise ValueError(
        f"Fuente de datos no válida: {source}. "
        "Usá 'aws' o 'mock'."
    )


def get_anomalies():
    source = os.getenv("ANOMALY_DATA_SOURCE", "aws").strip().lower()

    records = get_anomaly_records(source)
    anomalies = detect_anomalies(records)

    return {
        "success": True,
        "cloud": "AWS",
        "total": len(anomalies),
        "anomalies": anomalies,
        "source": source,
    }