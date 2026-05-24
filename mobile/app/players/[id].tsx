import { Stack, router, useLocalSearchParams } from 'expo-router'
import { ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native'
import { useEffect, useState } from 'react'

import { playerDetailById, playerMlInsightById } from '../../src/data/mock'
import { getMobilePlayerDetail, getMobilePlayerMlInsight, getMobilePlayerTrend } from '../../src/lib/api'
import { colors, radius, spacing, status } from '../../src/theme/tokens'

export default function PlayerDetailScreen() {
  const params = useLocalSearchParams<{ id: string }>()
  const [player, setPlayer] = useState(playerDetailById[params.id || ''])
  const [trendSeries, setTrendSeries] = useState(playerDetailById[params.id || '']?.latest_trend ?? [])
  const [insight, setInsight] = useState(playerMlInsightById[params.id || ''])

  useEffect(() => {
    if (!params.id) return
    getMobilePlayerDetail(params.id).then((data) => {
      if (data) setPlayer(data)
    }).catch(() => undefined)
    getMobilePlayerTrend(params.id).then((data) => {
      setTrendSeries(data?.series ?? [])
    }).catch(() => undefined)
    getMobilePlayerMlInsight(params.id).then((data) => {
      if (data) setInsight(data)
    }).catch(() => undefined)
  }, [params.id])

  if (!player) {
    return (
      <View style={styles.emptyState}>
        <Text style={styles.emptyTitle}>Player not found</Text>
        <Text style={styles.emptyText}>The current scaffold ships with a limited mock dataset.</Text>
      </View>
    )
  }

  const tone = player.snapshot.wellness_status === 'attention' ? status.caution : status.optimal

  return (
    <>
      <Stack.Screen options={{ headerShown: false }} />
      <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
        <TouchableOpacity style={styles.backButton} onPress={() => router.back()}>
          <Text style={styles.backText}>← Giocatori</Text>
        </TouchableOpacity>
        <View style={styles.headerCard}>
          <Text style={styles.playerName}>{player.profile.full_name}</Text>
          <Text style={styles.playerMeta}>
            {player.profile.role} · {player.profile.team_name}
          </Text>
          <View style={[styles.snapshotCard, { backgroundColor: tone.bg, borderColor: tone.border }]}>
            <Text style={[styles.snapshotLabel, { color: tone.text }]}>Readiness snapshot</Text>
            <Text style={[styles.snapshotValue, { color: tone.text }]}>{player.snapshot.readiness_score}</Text>
            <Text style={styles.snapshotMeta}>
              source {player.snapshot.readiness_source} · ML risk {(player.snapshot.ml_overload_probability * 100).toFixed(0)}%
            </Text>
          </View>
        </View>

        <View style={styles.panel}>
          <Text style={styles.sectionTitle}>Active alerts</Text>
          {player.alerts.map((alert: { id: string; message: string; severity: string }) => (
            <View key={alert.id} style={styles.listRow}>
              <Text style={styles.rowTitle}>{alert.message}</Text>
              <Text style={styles.rowMeta}>{alert.severity}</Text>
            </View>
          ))}
        </View>

        <View style={styles.panel}>
          <Text style={styles.sectionTitle}>Andamento readiness</Text>
          <View style={styles.sparklineContainer}>
            {trendSeries.map((point: any) => {
              const barH = Math.round((point.readiness_score / 100) * 60)
              const barColor =
                point.readiness_score < 65
                  ? '#ef4444'
                  : point.readiness_score < 78
                  ? '#f59e0b'
                  : '#16a34a'
              return (
                <View key={point.date} style={styles.sparklineCol}>
                  <Text style={styles.sparklineValue}>{point.readiness_score}</Text>
                  <View style={styles.sparklineBarBg}>
                    <View style={[styles.sparklineBar, { height: barH, backgroundColor: barColor }]} />
                  </View>
                  <Text style={styles.sparklineDate}>
                    {point.date.slice(8)}
                  </Text>
                </View>
              )
            })}
          </View>
          <View style={styles.trendDetails}>
            {trendSeries.map((point: any) => (
              <View key={`d-${point.date}`} style={styles.trendRow}>
                <Text style={styles.rowTitle}>{point.date.slice(5)}</Text>
                <Text style={styles.rowMeta}>sonno {point.sleep_hours}h</Text>
                <Text style={styles.rowMeta}>stanchezza {point.fatigue}/5</Text>
              </View>
            ))}
          </View>
        </View>

        {insight ? (
          <View style={styles.panel}>
            <View style={styles.insightHeader}>
              <Text style={styles.sectionTitle}>Analisi ML</Text>
              <View style={[
                styles.riskBadge,
                insight.risk_level === 'high'
                  ? styles.riskHigh
                  : insight.risk_level === 'medium'
                  ? styles.riskMedium
                  : styles.riskLow,
              ]}>
                <Text style={styles.riskBadgeText}>
                  {insight.risk_level === 'high' ? 'Rischio alto' : insight.risk_level === 'medium' ? 'Rischio medio' : 'Rischio basso'} · {(insight.overload_probability * 100).toFixed(0)}%
                </Text>
              </View>
            </View>

            {insight.summary ? <Text style={styles.insightSummary}>{insight.summary}</Text> : null}

            <Text style={styles.factorsTitle}>Fattori principali</Text>
            {insight.factors.map((factor: any) => {
              const absImpact = Math.abs(factor.impact)
              const impactLevel = absImpact > 0.25 ? 'alto' : absImpact > 0.1 ? 'medio' : 'basso'
              const sign = factor.direction === 'negative' ? '↓' : '↑'
              return (
                <View key={factor.key} style={styles.factorRow}>
                  <Text style={styles.factorLabel}>{sign} {factor.label}</Text>
                  <Text style={[
                    styles.factorImpact,
                    factor.direction === 'negative' ? styles.factorNeg : styles.factorPos,
                  ]}>
                    impatto {impactLevel}
                  </Text>
                </View>
              )
            })}

            <Text style={styles.factorsTitle}>Azioni raccomandate</Text>
            {insight.recommended_actions.map((action: string) => (
              <Text key={action} style={styles.actionText}>
                · {action}
              </Text>
            ))}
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
    gap: spacing.lg,
  },
  backButton: {
    paddingVertical: spacing.sm,
  },
  backText: {
    color: colors.green[700],
    fontSize: 14,
    fontWeight: '600',
  },
  emptyState: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.gray[50],
    padding: spacing.xxl,
    gap: spacing.sm,
  },
  emptyTitle: {
    color: colors.gray[900],
    fontSize: 20,
    fontWeight: '700',
  },
  emptyText: {
    color: colors.gray[600],
    fontSize: 13,
    textAlign: 'center',
  },
  headerCard: {
    backgroundColor: '#ffffff',
    borderRadius: radius.xl,
    borderWidth: 1,
    borderColor: colors.gray[200],
    padding: spacing.xl,
    gap: spacing.sm,
  },
  playerName: {
    color: colors.gray[900],
    fontSize: 28,
    fontWeight: '700',
  },
  playerMeta: {
    color: colors.gray[600],
    fontSize: 13,
  },
  snapshotCard: {
    borderWidth: 1,
    borderRadius: radius.lg,
    padding: spacing.lg,
    marginTop: spacing.sm,
  },
  snapshotLabel: {
    fontSize: 12,
    fontWeight: '700',
    textTransform: 'uppercase',
    letterSpacing: 1,
  },
  snapshotValue: {
    fontSize: 42,
    fontWeight: '800',
  },
  snapshotMeta: {
    color: colors.gray[700],
    fontSize: 12,
  },
  panel: {
    backgroundColor: '#ffffff',
    borderRadius: radius.xl,
    borderWidth: 1,
    borderColor: colors.gray[200],
    padding: spacing.xl,
    gap: spacing.md,
  },
  sectionTitle: {
    color: colors.gray[900],
    fontSize: 16,
    fontWeight: '700',
  },
  listRow: {
    gap: 4,
    borderTopWidth: 1,
    borderTopColor: colors.gray[100],
    paddingTop: spacing.md,
  },
  sparklineContainer: {
    flexDirection: 'row',
    justifyContent: 'space-around',
    alignItems: 'flex-end',
    gap: spacing.sm,
    paddingVertical: spacing.sm,
  },
  sparklineCol: {
    flex: 1,
    alignItems: 'center',
    gap: 4,
  },
  sparklineBarBg: {
    width: '100%',
    height: 60,
    backgroundColor: colors.gray[100],
    borderRadius: radius.sm,
    justifyContent: 'flex-end',
    overflow: 'hidden',
  },
  sparklineBar: {
    width: '100%',
    borderRadius: radius.sm,
  },
  sparklineValue: {
    color: colors.gray[700],
    fontSize: 11,
    fontWeight: '700',
  },
  sparklineDate: {
    color: colors.gray[500],
    fontSize: 10,
  },
  trendDetails: {
    gap: spacing.xs,
    borderTopWidth: 1,
    borderTopColor: colors.gray[100],
    paddingTop: spacing.md,
  },
  trendRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    gap: spacing.sm,
    flexWrap: 'wrap',
  },
  rowTitle: {
    color: colors.gray[900],
    fontSize: 13,
    fontWeight: '600',
  },
  rowMeta: {
    color: colors.gray[600],
    fontSize: 12,
  },
  insightHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    flexWrap: 'wrap',
    gap: spacing.sm,
  },
  riskBadge: {
    borderRadius: radius.pill,
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.xs,
  },
  riskHigh: {
    backgroundColor: '#fee2e2',
  },
  riskMedium: {
    backgroundColor: '#fef3c7',
  },
  riskLow: {
    backgroundColor: '#dcfce7',
  },
  riskBadgeText: {
    fontSize: 12,
    fontWeight: '700',
    color: colors.gray[800],
  },
  insightSummary: {
    color: colors.gray[700],
    fontSize: 13,
    lineHeight: 19,
  },
  factorsTitle: {
    color: colors.gray[500],
    fontSize: 11,
    fontWeight: '700',
    textTransform: 'uppercase',
    letterSpacing: 0.8,
    marginTop: spacing.xs,
  },
  factorRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: spacing.xs,
    borderTopWidth: 1,
    borderTopColor: colors.gray[100],
  },
  factorLabel: {
    color: colors.gray[800],
    fontSize: 13,
    fontWeight: '600',
    flex: 1,
  },
  factorImpact: {
    fontSize: 12,
    fontWeight: '600',
  },
  factorNeg: {
    color: '#dc2626',
  },
  factorPos: {
    color: '#16a34a',
  },
  actionText: {
    color: colors.gray[700],
    fontSize: 13,
    lineHeight: 20,
  },
})
