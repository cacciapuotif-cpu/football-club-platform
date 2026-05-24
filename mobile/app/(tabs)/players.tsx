import { ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native'
import { router } from 'expo-router'
import { useEffect, useMemo, useState } from 'react'

import { playerListMock } from '../../src/data/mock'
import { getMobilePlayers } from '../../src/lib/api'
import { colors, radius, spacing, status } from '../../src/theme/tokens'

export default function PlayersScreen() {
  const [playerList, setPlayerList] = useState(playerListMock)
  const [activeTeam, setActiveTeam] = useState<string | null>(null)

  useEffect(() => {
    getMobilePlayers().then(setPlayerList).catch(() => undefined)
  }, [])

  const teams = useMemo(() => {
    const names = playerList.items.map((p) => p.team_name)
    return Array.from(new Set(names))
  }, [playerList.items])

  const filtered = useMemo(() => {
    if (!activeTeam) return playerList.items
    return playerList.items.filter((p) => p.team_name === activeTeam)
  }, [playerList.items, activeTeam])

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      <View style={styles.header}>
        <Text style={styles.title}>Giocatori</Text>
        <Text style={styles.subtitle}>Roster con stato atleta, squadra e readiness.</Text>
      </View>

      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={styles.filterRow}
      >
        <TouchableOpacity
          style={[styles.filterChip, !activeTeam && styles.filterChipActive]}
          onPress={() => setActiveTeam(null)}
        >
          <Text style={[styles.filterChipText, !activeTeam && styles.filterChipTextActive]}>Tutti</Text>
        </TouchableOpacity>
        {teams.map((team) => (
          <TouchableOpacity
            key={team}
            style={[styles.filterChip, activeTeam === team && styles.filterChipActive]}
            onPress={() => setActiveTeam(team)}
          >
            <Text style={[styles.filterChipText, activeTeam === team && styles.filterChipTextActive]}>{team}</Text>
          </TouchableOpacity>
        ))}
      </ScrollView>

      {filtered.map((player) => {
        const tone = player.wellness_status === 'attention' ? status.caution : status.optimal
        return (
          <TouchableOpacity
            key={player.id}
            style={styles.row}
            onPress={() => router.push(`/players/${player.id}`)}
          >
            <View style={styles.avatar}>
              <Text style={styles.avatarText}>
                {player.full_name
                  .split(' ')
                  .map((part) => part[0])
                  .join('')
                  .slice(0, 2)}
              </Text>
            </View>
            <View style={styles.body}>
              <Text style={styles.name}>{player.full_name}</Text>
              <Text style={styles.meta}>
                #{player.jersey_number} · {player.role} · {player.team_name}
              </Text>
              <Text style={styles.meta}>Ultimo check-in {player.last_checkin_at}</Text>
            </View>
            <View style={[styles.badge, { backgroundColor: tone.bg, borderColor: tone.border }]}>
              <Text style={[styles.badgeScore, { color: tone.text }]}>{player.readiness_score}</Text>
              <Text style={styles.badgeText}>{player.active_alerts} alert</Text>
            </View>
          </TouchableOpacity>
        )
      })}
    </ScrollView>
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
  header: {
    gap: spacing.xs,
    marginBottom: spacing.sm,
  },
  title: {
    color: colors.gray[900],
    fontSize: 28,
    fontWeight: '700',
  },
  subtitle: {
    color: colors.gray[600],
    fontSize: 13,
    lineHeight: 19,
  },
  filterRow: {
    flexDirection: 'row',
    gap: spacing.sm,
    paddingBottom: spacing.sm,
  },
  filterChip: {
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: colors.gray[300],
    backgroundColor: '#ffffff',
  },
  filterChipActive: {
    backgroundColor: colors.green[700],
    borderColor: colors.green[700],
  },
  filterChipText: {
    color: colors.gray[700],
    fontSize: 13,
    fontWeight: '600',
  },
  filterChipTextActive: {
    color: '#ffffff',
  },
  row: {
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
    width: 50,
    height: 50,
    borderRadius: radius.full,
    backgroundColor: colors.green[50],
    alignItems: 'center',
    justifyContent: 'center',
  },
  avatarText: {
    color: colors.green[700],
    fontSize: 16,
    fontWeight: '700',
  },
  body: {
    flex: 1,
    gap: 4,
  },
  name: {
    color: colors.gray[900],
    fontSize: 15,
    fontWeight: '700',
  },
  meta: {
    color: colors.gray[600],
    fontSize: 12,
  },
  badge: {
    borderWidth: 1,
    borderRadius: radius.lg,
    paddingVertical: spacing.sm,
    paddingHorizontal: spacing.md,
    alignItems: 'center',
    minWidth: 72,
  },
  badgeScore: {
    fontSize: 22,
    fontWeight: '700',
  },
  badgeText: {
    color: colors.gray[600],
    fontSize: 10,
    textTransform: 'uppercase',
  },
})
