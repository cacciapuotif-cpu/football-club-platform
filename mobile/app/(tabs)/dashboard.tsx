import { ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native'
import { router } from 'expo-router'
import { useEffect, useState } from 'react'

import { dashboardMock } from '../../src/lib/contracts'
import { getMobileDashboard } from '../../src/lib/api'
import { platformModules } from '../../src/lib/platform'
import { colors, radius, spacing, status } from '../../src/theme/tokens'

function getTone(severity: string) {
  if (severity === 'high') return status.danger
  if (severity === 'medium') return status.caution
  return status.optimal
}

export default function DashboardScreen() {
  const [dashboard, setDashboard] = useState(dashboardMock)

  useEffect(() => {
    getMobileDashboard().then(setDashboard).catch(() => undefined)
  }, [])

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      <View style={styles.hero}>
        <Text style={styles.kicker}>NextGoal Piattaforma</Text>
        <Text style={styles.title}>Centro operativo mobile</Text>
        <Text style={styles.subtitle}>
          Panoramica operativa quotidiana. Stato atleti, alert attivi e moduli rapidi.
        </Text>
      </View>

      <View style={styles.cardGrid}>
        {[
          ['Giocatori monitorati', dashboard.cards.players_monitored],
          ['Check-in oggi', `${dashboard.cards.checkins_completed_pct}%`],
          ['Rischio alto', dashboard.cards.high_risk_players],
          ['Questionari pendenti', dashboard.cards.questionnaires_pending],
        ].map(([label, value], index) => (
          <View key={`${String(label)}-${index}`} style={styles.metricCard}>
            <Text style={styles.metricLabel}>{label}</Text>
            <Text style={styles.metricValue}>{value}</Text>
          </View>
        ))}
      </View>

      <View style={styles.sectionHeader}>
        <Text style={styles.sectionTitle}>Azioni rapide</Text>
        <Text style={styles.sectionMeta}>Operativita staff</Text>
      </View>

      <View style={styles.quickRow}>
        <TouchableOpacity style={styles.quickAction} onPress={() => router.push('/players')}>
          <Text style={styles.quickActionTitle}>Giocatori</Text>
          <Text style={styles.quickActionText}>Roster e profili</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.quickAction} onPress={() => router.push('/check-in')}>
          <Text style={styles.quickActionTitle}>Wellness</Text>
          <Text style={styles.quickActionText}>Check-in rapido</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.quickAction} onPress={() => router.push('/alerts')}>
          <Text style={styles.quickActionTitle}>Alert</Text>
          <Text style={styles.quickActionText}>Inbox criticita</Text>
        </TouchableOpacity>
      </View>

      <View style={styles.sectionHeader}>
        <Text style={styles.sectionTitle}>Moduli piattaforma</Text>
        <Text style={styles.sectionMeta}>Web to Mobile</Text>
      </View>

      <View style={styles.modulesGrid}>
        {platformModules.map((module) => (
          <TouchableOpacity
            key={module.slug}
            style={styles.moduleCard}
            onPress={() => router.push(module.mobileRoute ?? `/modules/${module.slug}`)}
          >
            <View style={[styles.moduleIcon, { backgroundColor: module.tint }]}>
              <Text style={[styles.moduleIconText, { color: module.accent }]}>{module.title.slice(0, 2).toUpperCase()}</Text>
            </View>
            <View style={styles.moduleBody}>
              <Text style={styles.moduleTitle}>{module.title}</Text>
              <Text style={styles.moduleSubtitle}>{module.subtitle}</Text>
            </View>
          </TouchableOpacity>
        ))}
      </View>

      <View style={styles.sectionHeader}>
        <Text style={styles.sectionTitle}>Punti di attenzione</Text>
        <Text style={styles.sectionMeta}>{String(dashboard.generated_at)}</Text>
      </View>

      {dashboard.highlights.map((item, index) => {
        const tone = getTone(item.severity)
        return (
          <View
            key={`${item.title}-${item.severity}-${index}`}
            style={[styles.highlightCard, { backgroundColor: tone.bg, borderColor: tone.border }]}
          >
            <Text style={[styles.highlightTitle, { color: tone.text }]}>{item.title}</Text>
            <Text style={styles.highlightSubtitle}>{item.subtitle}</Text>
          </View>
        )
      })}

      <View style={styles.sectionHeader}>
        <Text style={styles.sectionTitle}>Giocatori focus</Text>
        <Text style={styles.sectionMeta}>Snapshot operativo</Text>
      </View>

      {dashboard.focus_players.map((player, index) => {
        const tone = player.status === 'attention' ? status.caution : status.optimal
        return (
          <TouchableOpacity
            key={`${player.player_id}-${index}`}
            style={styles.playerRow}
            onPress={() => router.push(`/players/${player.player_id}`)}
          >
            <View style={styles.playerIdentity}>
              <Text style={styles.playerName}>{player.full_name}</Text>
              <Text style={styles.playerMeta}>
                {player.role} · {player.team_name}
              </Text>
            </View>
            <View style={[styles.scoreBadge, { backgroundColor: tone.bg, borderColor: tone.border }]}>
              <Text style={[styles.scoreValue, { color: tone.text }]}>{player.readiness_score}</Text>
              <Text style={styles.scoreMeta}>readiness</Text>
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
    gap: spacing.lg,
  },
  hero: {
    backgroundColor: colors.green[700],
    borderRadius: radius.xl,
    padding: spacing.xxl,
    gap: spacing.sm,
  },
  kicker: {
    color: colors.green[50],
    fontSize: 11,
    fontWeight: '700',
    letterSpacing: 1.2,
    textTransform: 'uppercase',
  },
  title: {
    color: '#ffffff',
    fontSize: 28,
    lineHeight: 34,
    fontWeight: '700',
  },
  subtitle: {
    color: colors.green[50],
    fontSize: 13,
    lineHeight: 19,
  },
  cardGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing.md,
  },
  metricCard: {
    width: '47%',
    backgroundColor: '#ffffff',
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.gray[200],
    padding: spacing.lg,
    gap: spacing.xs,
  },
  metricLabel: {
    color: colors.gray[600],
    fontSize: 12,
  },
  metricValue: {
    color: colors.gray[900],
    fontSize: 26,
    fontWeight: '700',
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
  quickRow: {
    gap: spacing.md,
  },
  quickAction: {
    backgroundColor: '#ffffff',
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.gray[200],
    padding: spacing.lg,
    gap: spacing.xs,
  },
  quickActionTitle: {
    color: colors.gray[900],
    fontSize: 15,
    fontWeight: '700',
  },
  quickActionText: {
    color: colors.gray[600],
    fontSize: 12,
  },
  modulesGrid: {
    gap: spacing.md,
  },
  moduleCard: {
    backgroundColor: '#ffffff',
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.gray[200],
    padding: spacing.lg,
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: spacing.md,
  },
  moduleIcon: {
    width: 42,
    height: 42,
    borderRadius: radius.md,
    alignItems: 'center',
    justifyContent: 'center',
  },
  moduleIconText: {
    fontSize: 12,
    fontWeight: '700',
  },
  moduleBody: {
    flex: 1,
    gap: spacing.xs,
  },
  moduleTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: spacing.sm,
  },
  moduleTitle: {
    color: colors.gray[900],
    fontSize: 15,
    fontWeight: '700',
  },
  moduleSubtitle: {
    color: colors.gray[600],
    fontSize: 12,
    lineHeight: 17,
  },
  sectionMeta: {
    color: colors.gray[400],
    fontSize: 11,
  },
  highlightCard: {
    borderWidth: 1,
    borderRadius: radius.lg,
    padding: spacing.lg,
    gap: spacing.xs,
  },
  highlightTitle: {
    fontSize: 15,
    fontWeight: '700',
  },
  highlightSubtitle: {
    color: colors.gray[700],
    fontSize: 13,
  },
  playerRow: {
    backgroundColor: '#ffffff',
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.gray[200],
    padding: spacing.lg,
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: spacing.md,
  },
  playerIdentity: {
    flex: 1,
    gap: spacing.xs,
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
  scoreBadge: {
    minWidth: 76,
    borderWidth: 1,
    borderRadius: radius.lg,
    alignItems: 'center',
    paddingVertical: spacing.sm,
    paddingHorizontal: spacing.md,
  },
  scoreValue: {
    fontSize: 24,
    fontWeight: '700',
  },
  scoreMeta: {
    color: colors.gray[600],
    fontSize: 10,
    textTransform: 'uppercase',
    letterSpacing: 0.8,
  },
})
