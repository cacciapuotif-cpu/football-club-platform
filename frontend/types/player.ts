/**
 * Player types - Centralized player interface
 * Used across the application for player data
 */

/**
 * Complete player interface with all possible fields
 * Fields are marked optional where they may not always be present
 */
export interface Player {
  // Core identification
  id: string
  first_name: string
  last_name: string

  // Personal information
  date_of_birth?: string
  place_of_birth?: string | null
  nationality?: string
  tax_code?: string | null

  // Contact information
  email?: string | null
  phone?: string | null
  address?: string | null

  // Player role and position
  role_primary: string
  role_secondary?: string | null
  dominant_foot?: string
  dominant_arm?: string
  jersey_number?: number | null

  // Physical attributes
  height_cm?: number | null
  weight_kg?: number | null

  // Status flags
  is_active?: boolean
  is_injured?: boolean
  is_minor?: boolean

  // Guardian information (for minors)
  guardian_name?: string | null
  guardian_email?: string | null
  guardian_phone?: string | null

  // Consent and legal
  consent_given?: boolean
  consent_date?: string | null

  // Additional notes
  notes?: string | null
}

/**
 * Minimal player interface for list views and basic displays
 * Contains only essential fields
 */
export interface PlayerBasic {
  id: string
  first_name: string
  last_name: string
  role_primary?: string
  jersey_number?: number | null
}

/**
 * Player interface for summary views
 * Contains core fields plus status information
 */
export interface PlayerSummary {
  id: string
  first_name: string
  last_name: string
  role_primary: string
  jersey_number: number | null
  is_active: boolean
  is_injured?: boolean
}

/**
 * Helper function to get full player name
 */
export function getPlayerFullName(player: Player | PlayerBasic | PlayerSummary): string {
  return `${player.first_name} ${player.last_name}`
}

/**
 * Helper function to get player display name with jersey number
 */
export function getPlayerDisplayName(player: Player | PlayerBasic | PlayerSummary): string {
  const name = getPlayerFullName(player)
  if (player.jersey_number) {
    return `#${player.jersey_number} ${name}`
  }
  return name
}
