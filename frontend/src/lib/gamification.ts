import { apiRequest } from "./api";

export interface XPActivity {
  id: number;
  xp_delta: number;
  source_type: string;
  source_key: string;
  description: string;
  created_at: string;
}

export interface Achievement {
  slug: string;
  name: string;
  description: string;
  icon_name: string;
  unlocked: boolean;
  unlocked_at: string | null;
}

export interface Challenge {
  slug: string;
  title: string;
  description: string;
  period: "daily" | "weekly";
  metric: string;
  target_count: number;
  progress_count: number;
  xp_reward: number;
  status: "active" | "completed" | "expired";
  period_start: string;
  period_end: string;
  completed_at: string | null;
}

export interface GamificationProfile {
  total_xp: number;
  current_streak: number;
  longest_streak: number;
  last_activity_date: string | null;
  level: number;
}

export interface GamificationSummary {
  profile: GamificationProfile;
  achievements: Achievement[];
  challenges: Challenge[];
  recent_xp: XPActivity[];
}

export interface LeaderboardEntry {
  rank: number;
  user_id: number;
  display_name: string;
  total_xp: number;
  is_current_user: boolean;
}

export interface Leaderboard {
  period: "weekly" | "all_time";
  entries: LeaderboardEntry[];
  own_rank: number | null;
  own_xp: number;
}

export function fetchGamificationSummary(): Promise<GamificationSummary> {
  return apiRequest<GamificationSummary>("/gamification/summary");
}

export function fetchLeaderboard(period: "weekly" | "all_time"): Promise<Leaderboard> {
  return apiRequest<Leaderboard>(`/gamification/leaderboard?period=${period}`);
}
