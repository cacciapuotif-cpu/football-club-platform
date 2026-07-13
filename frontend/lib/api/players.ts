/**
 * Players API module
 * Centralized functions for player-related API calls
 */

import { http } from '../http'
import type { Player } from '@/types/player'

export interface PlayersResponse {
  data?: Player[]
  total?: number
  page?: number
  page_size?: number
}

/**
 * Fetch all players
 */
export async function fetchPlayers(): Promise<Player[]> {
  try {
    const response = await http.get<Player[] | PlayersResponse>('/players?limit=1000')

    // Handle both array and paginated response formats
    if (Array.isArray(response.data)) {
      return response.data
    }

    return response.data.data || []
  } catch (error) {
    console.error('Error fetching players:', error)
    throw new Error('Impossibile caricare i giocatori')
  }
}

/**
 * Fetch a single player by ID
 */
export async function fetchPlayer(id: string): Promise<Player> {
  try {
    const response = await http.get<Player>(`/players/${id}`)
    return response.data
  } catch (error) {
    console.error(`Error fetching player ${id}:`, error)
    throw new Error('Impossibile caricare il giocatore')
  }
}

/**
 * Create a new player
 */
export async function createPlayer(player: Partial<Player>): Promise<Player> {
  try {
    const response = await http.post<Player>('/players', player)
    return response.data
  } catch (error) {
    console.error('Error creating player:', error)
    throw error
  }
}

/**
 * Update an existing player
 */
export async function updatePlayer(id: string, player: Partial<Player>): Promise<Player> {
  try {
    const response = await http.put<Player>(`/players/${id}`, player)
    return response.data
  } catch (error) {
    console.error(`Error updating player ${id}:`, error)
    throw error
  }
}

/**
 * Delete a player
 */
export async function deletePlayer(id: string): Promise<void> {
  try {
    await http.delete(`/players/${id}`)
  } catch (error) {
    console.error(`Error deleting player ${id}:`, error)
    throw error
  }
}
