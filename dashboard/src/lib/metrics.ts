import type { Day, DayMetrics, Session } from "../types";

/** Cumulative electricity cost through hour h (inclusive), using delivered kW. */
export function cumulativeCost(
  schedule: number[][],
  prices: number[],
  throughHour: number,
): number {
  let cost = 0;
  const last = Math.min(throughHour, prices.length - 1);
  for (let h = 0; h <= last; h++) {
    const power = schedule[h]?.reduce((a, b) => a + b, 0) ?? 0;
    cost += power * prices[h];
  }
  return cost;
}

export function hourCost(schedule: number[][], prices: number[], hour: number): number {
  const power = schedule[hour]?.reduce((a, b) => a + b, 0) ?? 0;
  return power * prices[hour];
}

export function deliveredForSession(schedule: number[][], s: Session): number {
  let e = 0;
  for (let h = s.arrival; h < s.departure; h++) {
    e += schedule[h]?.[s.port] ?? 0;
  }
  return e;
}

export function unmetForDay(schedule: number[][], sessions: Session[]): number {
  return sessions.reduce((acc, s) => {
    const delivered = deliveredForSession(schedule, s);
    return acc + Math.max(0, s.energy_kwh - delivered);
  }, 0);
}

export function activeSessions(day: Day, hour: number): Session[] {
  return day.sessions.filter((s) => s.arrival <= hour && hour < s.departure);
}

export function fmtMoney(v: number): string {
  return `$${v.toFixed(2)}`;
}

export function fmtNum(v: number, digits = 2): string {
  return v.toFixed(digits);
}

export function winRate(
  a: DayMetrics[],
  b: DayMetrics[],
  key: keyof DayMetrics = "objective",
): { wins: number; ties: number; losses: number } {
  let wins = 0;
  let ties = 0;
  let losses = 0;
  const n = Math.min(a.length, b.length);
  for (let i = 0; i < n; i++) {
    const av = Number(a[i][key]);
    const bv = Number(b[i][key]);
    if (Math.abs(av - bv) <= 1e-9) ties += 1;
    else if (av < bv) wins += 1;
    else losses += 1;
  }
  return { wins, ties, losses };
}
