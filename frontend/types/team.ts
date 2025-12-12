/**
 * Team and Season types
 * Used across the application for team and season data
 */

/**
 * Team interface
 */
export interface Team {
  id: string
  name: string
  category?: string | null
  season_id?: string | null
  organization_id: string
  created_at: string
  updated_at: string
  players_count?: number
}

/**
 * Season interface
 */
export interface Season {
  id: string
  name: string
  start_date: string
  end_date: string
  is_active: boolean
  organization_id: string
  created_at: string
  teams_count?: number
}

/**
 * Team statistics interface
 */
export interface TeamStats {
  team_id: string
  team_name: string
  players_count: number
  avg_age?: number | null
  total_training_sessions: number
  total_matches: number
  active_injuries: number
}

/**
 * Helper function to get team display name with category
 */
export function getTeamDisplayName(team: Team): string {
  if (team.category) {
    return `${team.name} - ${team.category}`
  }
  return team.name
}

