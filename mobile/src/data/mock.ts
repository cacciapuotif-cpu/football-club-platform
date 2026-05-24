export const playerListMock = {
  items: [
    {
      id: 'player-1',
      full_name: 'Luca Bianchi',
      role: 'MF',
      jersey_number: 8,
      team_name: 'Prima Squadra',
      readiness_score: 63,
      wellness_status: 'attention',
      last_checkin_at: '07:55',
      active_alerts: 2,
    },
    {
      id: 'player-2',
      full_name: 'Marco Rinaldi',
      role: 'FW',
      jersey_number: 9,
      team_name: 'Prima Squadra',
      readiness_score: 81,
      wellness_status: 'ok',
      last_checkin_at: '08:02',
      active_alerts: 0,
    },
    {
      id: 'player-3',
      full_name: 'Davide Serra',
      role: 'DF',
      jersey_number: 4,
      team_name: 'U19',
      readiness_score: 69,
      wellness_status: 'attention',
      last_checkin_at: '07:48',
      active_alerts: 1,
    },
  ],
  page: 1,
  page_size: 20,
  total: 3,
  has_next: false,
}

export const playerDetailById: Record<string, any> = {
  'player-1': {
    profile: {
      id: 'player-1',
      full_name: 'Luca Bianchi',
      role: 'MF',
      date_of_birth: '2001-10-12',
      team_name: 'Prima Squadra',
    },
    snapshot: {
      readiness_score: 63,
      readiness_source: 'analytics',
      wellness_status: 'attention',
      last_checkin_at: '2026-05-14T07:55:00Z',
      ml_overload_probability: 0.58,
      ml_model_version: 'wellness-pytorch-1.0.0',
    },
    alerts: [
      {
        id: 'alert-1',
        severity: 'high',
        message: 'High soreness and fatigue trend',
      },
    ],
    latest_trend: [
      { date: '2026-05-10', readiness_score: 72, sleep_hours: 7.1, fatigue: 3 },
      { date: '2026-05-11', readiness_score: 70, sleep_hours: 6.8, fatigue: 3 },
      { date: '2026-05-12', readiness_score: 68, sleep_hours: 6.4, fatigue: 4 },
      { date: '2026-05-13', readiness_score: 64, sleep_hours: 6.0, fatigue: 4 },
      { date: '2026-05-14', readiness_score: 63, sleep_hours: 6.2, fatigue: 4 },
    ],
  },
  'player-2': {
    profile: {
      id: 'player-2',
      full_name: 'Marco Rinaldi',
      role: 'FW',
      date_of_birth: '1999-04-02',
      team_name: 'Prima Squadra',
    },
    snapshot: {
      readiness_score: 81,
      readiness_source: 'analytics',
      wellness_status: 'ok',
      last_checkin_at: '2026-05-14T08:02:00Z',
      ml_overload_probability: 0.21,
      ml_model_version: 'wellness-pytorch-1.0.0',
    },
    alerts: [],
    latest_trend: [
      { date: '2026-05-10', readiness_score: 79, sleep_hours: 7.5, fatigue: 2 },
      { date: '2026-05-11', readiness_score: 80, sleep_hours: 7.7, fatigue: 2 },
      { date: '2026-05-12', readiness_score: 82, sleep_hours: 7.6, fatigue: 2 },
      { date: '2026-05-13', readiness_score: 83, sleep_hours: 7.8, fatigue: 2 },
      { date: '2026-05-14', readiness_score: 81, sleep_hours: 7.4, fatigue: 2 },
    ],
  },
}

export const playerMlInsightById: Record<string, any> = {
  'player-1': {
    player_id: 'player-1',
    risk_level: 'high',
    overload_probability: 0.58,
    confidence: {
      lower: 0.5,
      upper: 0.67,
    },
    factors: [
      { key: 'sleep_hours', label: 'Sleep Hours', impact: -0.31, direction: 'negative' },
      { key: 'fatigue_rating', label: 'Fatigue Rating', impact: -0.24, direction: 'negative' },
      { key: 'mood_rating', label: 'Mood Rating', impact: 0.12, direction: 'positive' },
    ],
    recommended_actions: [
      'Reduce high-intensity load for the next session and review recovery status before training.',
      'Review sleep quantity and routine before the next field session.',
      'Scale volume or intensity and reassess fatigue after recovery work.',
    ],
    summary: 'Sleep debt and rising fatigue are the main overload drivers today.',
    model_version: 'wellness-pytorch-1.0.0',
    generated_at: '2026-05-14T08:00:00Z',
  },
  'player-2': {
    player_id: 'player-2',
    risk_level: 'low',
    overload_probability: 0.21,
    confidence: {
      lower: 0.14,
      upper: 0.29,
    },
    factors: [
      { key: 'sleep_hours', label: 'Sleep Hours', impact: 0.22, direction: 'positive' },
      { key: 'fatigue_rating', label: 'Fatigue Rating', impact: -0.05, direction: 'negative' },
    ],
    recommended_actions: [
      'Maintain the planned workload and continue normal daily monitoring.',
    ],
    summary: 'Recovery markers remain stable and the current load looks sustainable.',
    model_version: 'wellness-pytorch-1.0.0',
    generated_at: '2026-05-14T08:00:00Z',
  },
}
