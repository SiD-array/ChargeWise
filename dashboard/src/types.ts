export type Method = "asap" | "cheapest" | "edf" | "ppo" | "oracle" | string;

export interface Session {
  port: number;
  arrival: number;
  departure: number;
  energy_kwh: number;
}

export interface Day {
  day_index: number;
  seed: number;
  prices: number[];
  sessions: Session[];
}

export interface StatBlock {
  mean: number;
  ci95_low: number;
  ci95_high: number;
  n: number;
}

export interface DayMetrics {
  cost: number;
  unmet_kwh: number;
  objective: number;
  pct_fully_charged: number;
  peak_load_kw: number;
  energy_delivered_kwh: number;
  n_cars: number;
  n_fully_charged: number;
}

export interface ConfigData {
  n_ports: number;
  max_rate_kw: number;
  station_limit_kw: number;
  unmet_penalty: number;
  action_levels: number[];
  n_test_days: number;
  methods: Method[];
  data_label: string;
  oracle_note: string;
  honest_notes: string[];
}

export interface MetricsData {
  per_day: Record<string, DayMetrics[]>;
  summary: Record<string, Record<string, StatBlock>>;
  honest_notes: string[];
}

export interface LearningCurveData {
  curve: { timesteps: number; mean_reward: number }[];
  ablation: {
    timesteps: number;
    runs: Record<
      string,
      {
        unmet_penalty_train: number;
        eval_objective_mean: number;
        eval_unmet_kwh_mean: number;
      }
    >;
  } | null;
}

export const METHOD_LABELS: Record<string, string> = {
  asap: "ASAP",
  cheapest: "Cheapest-hours",
  edf: "EDF",
  ppo: "PPO",
  oracle: "Oracle",
};

export const METHOD_COLORS: Record<string, string> = {
  asap: "#e76f51",
  cheapest: "#2ec4b6",
  edf: "#4cc9f0",
  ppo: "#f0a202",
  oracle: "#c5d0db",
};
