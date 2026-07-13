/**
 * Teams API module
 * Centralized functions for team-related API calls
 */

import { http } from '../http'

export interface Team {
  id: string
  name: string
  category: string
  season_id?: string
  organization_id: string
  created_at: string
  updated_at: string
}

export interface TeamsResponse {
  teams: Team[]
  total: number
  page: number
  page_size: number
  pages: number
}

/**
 * Fetch all teams
 */
export async function fetchTeams(): Promise<Team[]> {
  try {
    const response = await http.get<TeamsResponse>('/teams')
    return response.data.teams || []
  } catch (error) {
    console.error('Error fetching teams:', error)
    throw new Error('Impossibile caricare le squadre')
  }
}

/**
 * Fetch a single team by ID
 */
export async function fetchTeam(id: string): Promise<Team> {
  try {
    const response = await http.get<Team>(`/teams/${id}`)
    return response.data
  } catch (error) {
    console.error(`Error fetching team ${id}:`, error)
    throw new Error('Impossibile caricare la squadra')
  }
}

/**
 * Create a new team
 */
export async function createTeam(team: Partial<Team>): Promise<Team> {
  try {
    const response = await http.post<Team>('/teams', team)
    return response.data
  } catch (error) {
    console.error('Error creating team:', error)
    throw error
  }
}

/**
 * Update an existing team
 */
export async function updateTeam(id: string, team: Partial<Team>): Promise<Team> {
  try {
    const response = await http.put<Team>(`/teams/${id}`, team)
    return response.data
  } catch (error) {
    console.error(`Error updating team ${id}:`, error)
    throw error
  }
}

/**
 * Delete a team
 */
export async function deleteTeam(id: string): Promise<void> {
  try {
    await http.delete(`/teams/${id}`)
  } catch (error) {
    console.error(`Error deleting team ${id}:`, error)
    throw error
  }
}
