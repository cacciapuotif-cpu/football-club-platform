import { ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native'
import { router, Stack } from 'expo-router'
import { useEffect, useState } from 'react'

import { getMobileTeams } from '../../src/lib/api'
import { teamsMock, type MobileTeamItem } from '../../src/lib/contracts'
import { colors, radius, spacing } from '../../src/theme/tokens'

export default function TeamsScreen() {
  const [data, setData] = useState(teamsMock)

  useEffect(() => {
    getMobileTeams().then(setData).catch(() => undefined)
  }, [])

  return (
    <>
      <Stack.Screen options={{ headerShown: false }} />
      <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
        <View style={styles.header}>
          <TouchableOpacity onPress={() => router.back()} style={styles.backBtn}>
            <Text style={styles.backText}>← Indietro</Text>
          </TouchableOpacity>
          <Text style={styles.title}>Squadre</Text>
          <Text style={styles.subtitle}>
            {data.total} squadr{data.total === 1 ? 'a' : 'e'} nell'organizzazione
          </Text>
        </View>

        {data.items.map((team: MobileTeamItem) => (
          <TouchableOpacity
            key={team.id}
            style={styles.card}
            onPress={() => router.push(`/teams/${team.id}`)}
          >
            <View style={[styles.accent, { backgroundColor: colors.amber[400] }]} />
            <View style={styles.cardBody}>
              <View style={styles.cardTop}>
                <Text style={styles.teamName}>{team.name}</Text>
                {team.category ? (
                  <View style={styles.categoryBadge}>
                    <Text style={styles.categoryText}>{team.category}</Text>
                  </View>
                ) : null}
              </View>
              <Text style={styles.meta}>
                {team.season_name ?? 'Stagione non assegnata'}
              </Text>
              <Text style={styles.playerCount}>
                {team.player_count} giocator{team.player_count === 1 ? 'e' : 'i'} attiv{team.player_count === 1 ? 'o' : 'i'}
              </Text>
            </View>
            <Text style={styles.arrow}>›</Text>
          </TouchableOpacity>
        ))}

        {data.items.length === 0 && (
          <View style={styles.empty}>
            <Text style={styles.emptyTitle}>Nessuna squadra trovata</Text>
            <Text style={styles.emptyText}>Non ci sono squadre configurate per questa organizzazione.</Text>
          </View>
        )}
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
  header: {
    gap: spacing.xs,
    marginBottom: spacing.sm,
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
  title: {
    color: colors.gray[900],
    fontSize: 28,
    fontWeight: '700',
  },
  subtitle: {
    color: colors.gray[600],
    fontSize: 13,
  },
  card: {
    backgroundColor: '#ffffff',
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.gray[200],
    flexDirection: 'row',
    alignItems: 'center',
    overflow: 'hidden',
  },
  accent: {
    width: 4,
    alignSelf: 'stretch',
  },
  cardBody: {
    flex: 1,
    padding: spacing.lg,
    gap: 4,
  },
  cardTop: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
  },
  teamName: {
    color: colors.gray[900],
    fontSize: 16,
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
  meta: {
    color: colors.gray[400],
    fontSize: 12,
  },
  playerCount: {
    color: colors.gray[600],
    fontSize: 13,
    fontWeight: '600',
  },
  arrow: {
    color: colors.gray[400],
    fontSize: 22,
    paddingRight: spacing.lg,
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
