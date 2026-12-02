import { apiGet } from "./api";

const AWS_API_URL = import.meta.env.VITE_AWS_API_URL;

export async function getAwsAnomalies() {
  const params = new URLSearchParams({ cloud: "AWS" });
  const data = await apiGet(
    AWS_API_URL,
    `/api/v1/anomalies?${params.toString()}`
  );

  if (!data || data.success !== true || !Array.isArray(data.anomalies)) {
    throw new Error("AWS devolvió una respuesta de anomalías inválida.");
  }

  return {
    anomalies: data.anomalies,
    total: Number(data.total ?? data.anomalies.length),
    source: data.source ?? "unknown",
    cloud: data.cloud ?? "AWS",
  };
}

export async function getAwsForecast() {
  const data = await apiGet(
    AWS_API_URL,
    "/api/v1/forecast"
  );

  if (
    !data ||
    data.success !== true ||
    !Array.isArray(data.historical) ||
    !Array.isArray(data.forecast) ||
    !data.summary
  ) {
    throw new Error("AWS devolvió una respuesta de predicción inválida.");
  }

  return {
    historical: data.historical,
    forecast: data.forecast,
    summary: data.summary,
    source: data.source ?? "unknown",
    model: data.model ?? "unknown",
    cloud: data.cloud ?? "AWS",
  };
}

export async function getAwsInsights() {
  const data = await apiGet(
    AWS_API_URL,
    "/api/v1/insights"
  );

  if (
    !data ||
    data.success !== true ||
    !data.insights ||
    typeof data.insights.executive_summary !== "string" ||
    !Array.isArray(data.insights.recommendations) ||
    typeof data.insights.anomaly_analysis !== "string"
  ) {
    throw new Error("AWS devolvió una respuesta de insights inválida.");
  }

  return {
    insights: data.insights,
    source: data.source ?? "unknown",
    cloud: data.cloud ?? "AWS",
  };
}