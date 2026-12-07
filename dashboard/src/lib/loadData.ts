import type {
  ConfigData,
  Day,
  LearningCurveData,
  MetricsData,
} from "../types";

async function fetchJson<T>(path: string): Promise<T> {
  const res = await fetch(path);
  if (!res.ok) {
    throw new Error(`Failed to load ${path}: ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export interface DashboardData {
  config: ConfigData;
  days: Day[];
  schedules: Record<string, number[][][]>;
  metrics: MetricsData;
  learningCurve: LearningCurveData;
}

export async function loadDashboardData(): Promise<DashboardData> {
  const [config, daysFile, schedulesFile, metrics, learningCurve] =
    await Promise.all([
      fetchJson<ConfigData>("/data/config.json"),
      fetchJson<{ days: Day[] }>("/data/days.json"),
      fetchJson<{ schedules: Record<string, number[][][]> }>("/data/schedules.json"),
      fetchJson<MetricsData>("/data/metrics.json"),
      fetchJson<LearningCurveData>("/data/learning_curve.json"),
    ]);

  return {
    config,
    days: daysFile.days,
    schedules: schedulesFile.schedules,
    metrics,
    learningCurve,
  };
}
