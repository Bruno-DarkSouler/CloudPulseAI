import math
import random
from datetime import date, timedelta


def get_mock_history(days=180):
    """
    Genera 180 días de costos ficticios y reproducibles.
    Estos datos son exclusivamente para pruebas.
    """
    rng = random.Random(42)

    today = date.today()
    start_date = today - timedelta(days=days)

    records = []

    for index in range(days):
        current_date = start_date + timedelta(days=index)

        trend = 300 + index * 0.8
        weekly_pattern = 18 * math.sin(index * 2 * math.pi / 7)
        monthly_pattern = 25 * math.sin(index * 2 * math.pi / 30)
        noise = rng.uniform(-12, 12)

        cost = max(
            0,
            trend + weekly_pattern + monthly_pattern + noise
        )

        records.append({
            "date": current_date.isoformat(),
            "cost": round(cost, 2),
        })

    return records
