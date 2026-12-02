import json
import os
from typing import Literal

from pydantic import BaseModel
from openai import OpenAI

from aws.forecast.service import get_forecast
from aws.anomalies.service import get_anomalies
from aws.insights.prompt import SYSTEM_PROMPT


class Recommendation(BaseModel):
    title: str
    description: str
    potential_saving: Literal["Alto", "Medio", "Bajo", "No determinado"]
    priority: Literal["Alta", "Media", "Baja"]


class InsightsSchema(BaseModel):
    executive_summary: str
    recommendations: list[Recommendation]
    anomaly_analysis: str


def get_mock_insights():
    return {
        "executive_summary": (
            "El análisis de los últimos 30 días muestra un gasto "
            "de USD 12.912,57. El modelo Random Forest proyecta "
            "un gasto de USD 12.906,50 para los próximos 30 días, "
            "lo que representa una variación estimada de -0,05%."
        ),
        "recommendations": [
            {
                "title": "Revisar instancias EC2",
                "description": (
                    "Analizar la utilización de CPU y memoria "
                    "para identificar instancias sobredimensionadas."
                ),
                "potential_saving": "Medio",
                "priority": "Alta",
            },
            {
                "title": "Controlar el almacenamiento S3",
                "description": (
                    "Revisar objetos antiguos y evaluar políticas "
                    "de ciclo de vida para reducir costos."
                ),
                "potential_saving": "Bajo",
                "priority": "Media",
            },
            {
                "title": "Monitorear la evolución del gasto",
                "description": (
                    "Comparar periódicamente los costos reales "
                    "con las predicciones del modelo."
                ),
                "potential_saving": "No determinado",
                "priority": "Media",
            },
        ],
        "anomaly_analysis": (
            "Se detectó un incremento inusual en el costo de "
            "Amazon EC2. Se recomienda revisar el consumo del "
            "servicio y comparar su evolución con los períodos anteriores."
        ),
    }


def build_analysis_context():
    forecast = get_forecast()
    anomalies = get_anomalies()

    return {
        "cloud": "AWS",
        "forecast": {
            "model": forecast.get("model"),
            "source": forecast.get("source"),
            "summary": forecast.get("summary"),
            "historical_records": len(forecast.get("historical", [])),
            "forecast_records": len(forecast.get("forecast", [])),
            "recent_history": forecast.get("historical", [])[-30:],
            "predictions": forecast.get("forecast", []),
        },
        "anomalies": anomalies.get("anomalies", []),
        "anomaly_count": anomalies.get("total", 0),
    }


def get_insights():
    source = os.getenv("INSIGHTS_DATA_SOURCE", "mock").lower()


    if source == "mock":
        return {
            "success": True,
            "cloud": "AWS",
            "source": "mock",
            "insights": get_mock_insights(),
        }

    if source != "openai":
        raise ValueError(
            f"Fuente de insights no reconocida: {source}"
        )

    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        raise ValueError(
            "No está configurada la variable OPENAI_API_KEY."
        )

    context = build_analysis_context()

    client = OpenAI(api_key=api_key)

    completion = client.chat.completions.parse(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": (
                    "Analizá los siguientes datos de infraestructura AWS "
                    "y generá los insights solicitados:\n\n"
                    + json.dumps(context, ensure_ascii=False)
                ),
            },
        ],
        response_format=InsightsSchema,
    )

    message = completion.choices[0].message

    if message.refusal:
        raise RuntimeError(
            "El modelo no pudo generar los insights solicitados."
        )

    if message.parsed is None:
        raise RuntimeError(
            "OpenAI no devolvió una respuesta estructurada válida."
        )

    return {
        "success": True,
        "cloud": "AWS",
        "source": "openai",
        "insights": message.parsed.model_dump(),
    }