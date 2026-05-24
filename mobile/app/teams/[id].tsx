import { ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native'
import { router, Stack, useLocalSearchParams } from 'expo-router'
import { useEffect, useState } from 'react'

import { getMobileTeamDetail } from '../../src/lib/api'
import { playerListMock } from '../../src/data/mock'
import { colors, radius, spacing, status } from '../../src/theme/tokens'

type TeamDetailState = {
  id: string
  name: string
  category: string | null
  season_name: string | null
  players: typeof playerListMock.items
  player_count: number
}

const defaultDetail: TeamDetailState = {
  id: '',
  name: '...',
  category: null,
  season_name: null,
  players: [],
  player_count: 0,
}

export default function TeamDetailScreen() {
  const params = useLocalSearchParams<{ id: string }>()
  const [team, setTeam] = useState<TeamDetailState>(defaultDetail)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!params.id) return
    getMobileTeamDetail(params.id)
      .then((data) => {
        if (data) setTeam(data as TeamDetailState)
      })
      .catch(() => undefined)
      .finally(() => setLoading(false))
  }, [params.id])

  return (
    <>
      <Stack.Screen options={{ headerShown: false }} />
      <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
        <TouchableOpacity onPress={() => router.back()} style={styles.backBtn}>
          <Text style={styles.backText}>← Squadre</Text>
        </TouchableOpacity>

        <View style={styles.heroCard}>
          <View style={styles.heroTop}>
            <Text style={styles.heroTitle}>{team.name}</Text>
            {team.category ? (
              <View style={styles.categoryBadge}>
                <Text style={styles.categoryText}>{team.category}</Text>
              </View>
            ) : null}
          </View>
          <Text style={styles.heroMeta}>
            {team.season_name ?? 'Stagione non assegnata'}
          </Text>
          <Text style={styles.playerCountLabel}>
            {team.player_count} giocator{team.player_count === 1 ? 'e' : 'i'} attiv{team.player_count === 1 ? 'o' : 'i'}
          </Text>
        </View>

        <View style={styles.sectionHeader}>
          <Text style={styles.sectionTitle}>Rosa</Text>
          <Text style={styles.sectionMeta}>Readiness e stato atleta</Text>
        </View>

        {loading && team.players.length === 0 ? (
          <Text style={styles.loadingText}>Caricamento giocatori...</Text>
        ) : null}

        {team.players.map((player) => {
          const tone = player.wellness_status === 'attention' ? status.caution : status.optimal
          return (
            <TouchableOpacity
              key={player.id}
              style={styles.playerRow}
              onPress={() => router.push(`/players/${player.id}`)}
            >
              <View style={styles.avatar}>
                <Text style={styles.avatarText}>
                  {player.full_name
                    .split(' ')
                    .map((p) => p[0])
                    .join('')
                    .slice(0, 2)}
                </Text>
              </View>
              <View style={styles.playerBody}>
                <Text style={styles.playerName}>{player.full_name}</Text>
                <Text style={styles.playerMeta}>
                  {player.jersey_number ? `#${player.jersey_number} · ` : ''}{player.role}
                </Text>
              </View>
              <View style={[styles.badge, { backgroundColor: tone.bg, borderColor: tone.border }]}>
                <Text style={[styles.badgeScore, { color: tone.text }]}>
                  {player.readiness_score ?? '—'}
                </Text>
                <Text style={styles.badgeMeta}>{player.active_alerts} alert</Text>
              </View>
            </TouchableOpacity>
          )
        })}

        {!loading && team.players.length === 0 ? (
          <View style={styles.empty}>
            <Text style={styles.emptyTitle}>Nessun giocatore</Text>
            <Text style={styles.emptyText}>Non ci sono giocatori attivi in questa squadra.</Text>
          </View>
        ) : null}
      </ScrollView>
    </>
  )
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: colors.gray[50],
  },
  content: {
    padding: spacing.xxl,
    gap: spacing.md,
  },
  backBtn: {
    alignSelf: 'flex-start',
    marginBottom: spacing.sm,
  },
  backText: {
    color: colors.green[600],
    fontSize: 14,
    fontWeight: '600',
  },
  heroCard: {
    backgroundColor: '#ffffff',
    borderRadius: radius.xl,
    borderWidth: 1,
    borderTopWidth: 3,
    borderColor: colors.gray[200],
    borderTopColor: colors.amber[400],
    padding: spacing.xl,
    gap: spacing.sm,
  },
  heroTop: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
  },
  heroTitle: {
    color: colors.gray[900],
    fontSize: 26,
    fontWeight: '700',
    flex: 1,
  },
  categoryBadge: {
    backgroundColor: colors.amber[50],
    borderRadius: radius.pill,
    paddingHorizontal: spacing.sm,
    paddingVertical: 3,
  },
  categoryText: {
    color: colors.amber[800],
    fontSize: 11,
    fontWeight: '700',
  },
  heroMeta: {
    color: colors.gray[400],
    fontSize: 13,
  },
  playerCountLabel: {
    color: colors.gray[600],
    fontSize: 14,
    fontWeight: '600',
  },
  sectionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  sectionTitle: {
    color: colors.gray[900],
    fontSize: 18,
    fontWeight: '700',
  },
  sectionMeta: {
    color: colors.gray[400],
    fontSize: 11,
  },
  loadingText: {
    color: colors.gray[400],
    fontSize: 13,
    textAlign: 'center',
    paddingVertical: spacing.xl,
  },
  playerRow: {
    backgroundColor: '#ffffff',
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.gray[200],
    padding: spacing.lg,
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
  },
  avatar: {
    width: 46,
    height: 46,
    borderRadius: radius.full,
    backgroundColor: colors.amber[50],
    alignItems: 'center',
    justifyContent: 'center',
  },
  avatarText: {
    color: colors.amber[600],
    fontSize: 14,
    fontWeight: '700',
  },
  playerBody: {
    flex: 1,
    gap: 4,
  },
  playerName: {
    color: colors.gray[900],
    fontSize: 15,
    fontWeight: '700',
  },
  playerMeta: {
    color: colors.gray[600],
    fontSize: 12,
  },
  badge: {
    borderWidth: 1,
    borderRadius: radius.lg,
    paddingVertical: spacing.sm,
    paddingHorizontal: spacing.md,
    alignItems: 'center',
    minWidth: 68,
  },
  badgeScore: {
    fontSize: 20,
    fontWeight: '700',
  },
  badgeMeta: {
    color: colors.gray[600],
    fontSize: 10,
    textTransform: 'uppercase',
  },
  empty: {
    alignItems: 'center',
    padding: spacing.xxl,
    gap: spacing.sm,
  },
  emptyTitle: {
    color: colors.gray[900],
    fontSize: 18,
    fontWeight: '700',
  },
  emptyText: {
    color: colors.gray[600],
    fontSize: 13,
    textAlign: 'center',
  },
})
