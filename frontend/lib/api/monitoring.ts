/**
 * API client for heuristic risk monitoring and athlete recommendations.
 */

import { http } from '@/lib/http';

export interface RiskRule {
  rule: string;
  description: string;
  value: number | null;
  threshold: string;
  triggered: boolean;
  weight: number;
  detail: string;
}

export interface PlayerRisk {
  player_id: string;
  player_name: string;
  score: number;
  level: 'ok' | 'caution' | 'high';
  rules: RiskRule[];
  data_sessions: number;
  last_data_date: string | null;
}

export interface TeamRiskOverview {
  type: string;
  disclaimer: string;
  players_assessed: number;
  high: number;
  caution: number;
  players: PlayerRisk[];
}

export interface TeamComparison {
  [metric: string]: {
    player: number;
    team_median: number;
    ratio: number | null;
  };
}

export interface Recommendation {
  area: string;
  priority: 'high' | 'medium' | 'low' | 'info';
  audience: string;
  message: string;
  coach_note: string;
  evidence: string;
}

export interface PlayerRecommendations {
  type: string;
  disclaimer: string;
  player_id: string;
  player_name: string;
  risk_score: number;
  risk_level: string;
  team_comparison: TeamComparison;
  recommendations: Recommendation[];
}

export async function getTeamRisk(teamId?: string): Promise<TeamRiskOverview> {
  const qs = teamId ? `?team_id=${teamId}` : '';
  const response = await http.get<TeamRiskOverview>(`/monitoring/risk${qs}`);
  return response.data;
}

export async function getPlayerRecommendations(playerId: string): Promise<PlayerRecommendations> {
  const response = await http.get<PlayerRecommendations>(`/monitoring/recommendations/${playerId}`);
  return response.data;
}
