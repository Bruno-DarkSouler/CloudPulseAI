import os
from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Key


AWS_REGION = os.getenv("AWS_REGION", "us-east-2")
TABLE_NAME = os.getenv("COSTS_TABLE", "CloudPulseCosts")

dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
table = dynamodb.Table(TABLE_NAME)


def save_daily_costs(records):
    """
    Guarda registros diarios de costos en DynamoDB.

    Cada registro contiene:
    service, date, cost, currency y estimated.
    """
    saved = 0

    with table.batch_writer() as batch:
        for record in records:
            batch.put_item(
                Item={
                    "pk": "AWS",
                    "sk": f'{record["date"]}#{record["service"]}',
                    "service": record["service"],
                    "date": record["date"],
                    "cost": Decimal(str(record["cost"])),
                    "currency": record.get("currency", "USD"),
                    "source": "CostExplorer",
                    "estimated": record.get("estimated", False),
                }
            )
            saved += 1

    return saved


def get_cost_history(start_date, end_date):
    """
    Recupera los costos almacenados entre dos fechas,
    agrupados por servicio.
    """
    response = table.query(
        KeyConditionExpression=(
            Key("pk").eq("AWS")
            & Key("sk").between(
                f"{start_date}#",
                f"{end_date}#\uffff"
            )
        )
    )

    items = response.get("Items", [])

    while "LastEvaluatedKey" in response:
        response = table.query(
            KeyConditionExpression=(
                Key("pk").eq("AWS")
                & Key("sk").between(
                    f"{start_date}#",
                    f"{end_date}#\uffff"
                )
            ),
            ExclusiveStartKey=response["LastEvaluatedKey"],
        )
        items.extend(response.get("Items", []))

    history = {}

    for item in items:
        service = item["service"]

        history.setdefault(service, []).append({
            "date": item["date"],
            "cost": float(item["cost"]),
        })

    for service in history:
        history[service].sort(key=lambda record: record["date"])

    return history
