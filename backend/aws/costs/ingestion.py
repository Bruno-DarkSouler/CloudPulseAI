import os
from datetime import date, timedelta

import boto3

from aws.costs.repository import save_daily_costs


CE_REGION = "us-east-1"


def get_cost_data(start_date, end_date):
    """
    Consulta los costos diarios agrupados por servicio
    mediante AWS Cost Explorer.
    """
    client = boto3.client(
        "ce",
        region_name=CE_REGION,
    )

    results = []
    next_token = None

    while True:
        params = {
            "TimePeriod": {
                "Start": start_date,
                "End": end_date,
            },
            "Granularity": "DAILY",
            "Metrics": ["UnblendedCost"],
            "GroupBy": [
                {
                    "Type": "DIMENSION",
                    "Key": "SERVICE",
                }
            ],
        }

        if next_token:
            params["NextPageToken"] = next_token

        response = client.get_cost_and_usage(**params)

        results.extend(response.get("ResultsByTime", []))

        next_token = response.get("NextPageToken")

        if not next_token:
            break

    return results


def ingest_costs(days=30):
    """
    Obtiene los últimos días completos de costos
    y los almacena en DynamoDB.
    """
    today = date.today()

    start_date = today - timedelta(days=days)
    end_date = today

    results = get_cost_data(
        start_date.isoformat(),
        end_date.isoformat(),
    )

    # Identificamos todos los servicios que tuvieron
    # algún registro durante el período.
    services = set()

    for daily_result in results:
        for group in daily_result.get("Groups", []):
            services.add(group["Keys"][0])

    if not services:
        return {
            "success": True,
            "message": "Cost Explorer no devolvió costos por servicio.",
            "services": 0,
            "records_saved": 0,
        }

    records = []

    # Creamos un registro diario por servicio.
    # Si un servicio no tuvo gasto ese día, su costo será 0.
    for daily_result in results:
        current_date = daily_result["TimePeriod"]["Start"]

        daily_costs = {}

        for group in daily_result.get("Groups", []):
            service = group["Keys"][0]
            amount = group["Metrics"]["UnblendedCost"]["Amount"]
            currency = group["Metrics"]["UnblendedCost"]["Unit"]

            daily_costs[service] = {
                "cost": float(amount),
                "currency": currency,
            }

        for service in services:
            cost_data = daily_costs.get(
                service,
                {"cost": 0.0, "currency": "USD"},
            )

            records.append({
                "service": service,
                "date": current_date,
                "cost": cost_data["cost"],
                "currency": cost_data["currency"],
                "estimated": daily_result.get("Estimated", False),
            })

    saved = save_daily_costs(records)

    return {
        "success": True,
        "services": len(services),
        "records_saved": saved,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
    }
