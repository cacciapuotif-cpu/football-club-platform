export type Team = {
  id: string
  name: string
  category?: string | null
  season_id?: string | null
}

export type TeamListResponse = {
  teams: Team[]
  total: number
  page: number
  page_size: number
  pages: number
}

