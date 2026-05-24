import { playerListMock } from '../data/mock'

export type MobileSession = {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
  user: {
    id: string
    full_name: string
    email: string
    role: string
  }
  organization: {
    id: string
    name: string
    slug: string
  }
}

export type MobileMeResponse = {
  user: {
    id: string
    full_name: string
    role: string
    email?: string
  }
  organization: {
    id: string
    name: string
    slug?: string
  }
  permissions: string[]
}

export const contractRoutes = {
  login: '/api/v1/mobile/auth/login',
  refresh: '/api/v1/mobile/auth/refresh',
  me: '/api/v1/mobile/me',
  dashboard: '/api/v1/mobile/dashboard',
  players: '/api/v1/mobile/players',
  playerDetail: '/api/v1/mobile/players/{player_id}',
  playerTrend: '/api/v1/mobile/players/{player_id}/trend',
  playerMlInsight: '/api/v1/mobile/players/{player_id}/ml-insight',
  checkIn: '/api/v1/mobile/checkins/wellness',
  alerts: '/api/v1/mobile/alerts',
  questionnaires: '/api/v1/mobile/questionnaires/assigned',
  teams: '/api/v1/mobile/teams',
  teamDetail: '/api/v1/mobile/teams/{team_id}',
} as const

export type MobileTeamItem = {
  id: string
  name: string
  category: string | null
  season_name: string | null
  player_count: number
}

export type MobileTeamsResponse = {
  items: MobileTeamItem[]
  total: number
}

export type MobileTeamDetailResponse = {
  id: string
  name: string
  category: string | null
  season_name: string | null
  players: typeof playerListMock.items
  player_count: number
}

export const teamsMock: MobileTeamsResponse = {
  items: [
    { id: 'team-1', name: 'Primo Team', category: 'Serie D', season_name: '2025-2026', player_count: 22 },
    { id: 'team-2', name: 'U19', category: 'Under 19', season_name: '2025-2026', player_count: 18 },
    { id: 'team-3', name: 'U17', category: 'Under 17', season_name: '2025-2026', player_count: 16 },
  ],
  total: 3,
}

export const meMock: MobileMeResponse = {
  user: {
    id: 'user-1',
    full_name: 'Mario Rossi',
    role: 'coach',
    email: 'mario.rossi@example.com',
  },
  organization: {
    id: 'org-1',
    name: 'NextGoal Demo',
    slug: 'nextgoal-demo',
  },
  permissions: ['players:read', 'wellness:write', 'alerts:read'],
}

export const dashboardMock = {
  generated_at: '2026-05-14 09:10 UTC',
  role: 'coach',
  cards: {
    players_monitored: 28,
    checkins_completed_pct: 71,
    high_risk_players: 3,
    questionnaires_pending: 8,
  },
  highlights: [
    {
      type: 'alert',
      severity: 'high',
      title: '3 players need load review',
      subtitle: 'Latest update 08:45',
    },
    {
      type: 'sync',
      severity: 'medium',
      title: 'Questionnaire completion is below target',
      subtitle: 'Only 71% of morning check-ins submitted',
    },
  ],
  focus_players: playerListMock.items.map((player) => ({
    player_id: player.id,
    full_name: player.full_name,
    role: player.role,
    team_name: player.team_name,
    readiness_score: player.readiness_score,
    status: player.wellness_status,
    last_checkin_at: player.last_checkin_at,
    top_alert: player.active_alerts > 0 ? 'Requires review' : 'Stable',
  })),
}

export const alertsMock = {
  items: [
    {
      id: 'alert-1',
      severity: 'high',
      player_id: 'player-1',
      player_name: 'Luca Bianchi',
      message: 'High soreness and fatigue trend',
      created_at: '06:50',
      resolved: false,
    },
    {
      id: 'alert-2',
      severity: 'medium',
      player_id: 'player-3',
      player_name: 'Davide Serra',
      message: 'Drop in sleep consistency over last 3 days',
      created_at: '07:05',
      resolved: false,
    },
  ],
}

export const checkInDraftMock = {
  player_id: 'player-1',
  fatigue: 3,
  mood: 4,
  stress: 2,
  sleep_hours: 7.5,
  notes: 'Leg stiffness after match',
}
