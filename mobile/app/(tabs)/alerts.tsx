import { ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native'
import { router } from 'expo-router'
import { useEffect, useState } from 'react'

import { alertsMock } from '../../src/lib/contracts'
import { getMobileAlerts } from '../../src/lib/api'
import { colors, radius, spacing, status } from '../../src/theme/tokens'

function getTone(severity: string) {
  if (severity === 'high') return status.danger
  if (severity === 'medium') return status.caution
  return status.optimal
}

const SEVERITY_LABEL: Record<string, string> = {
  high: 'ALTA',
  medium: 'MEDIA',
  low: 'BASSA',
}

export default function AlertsScreen() {
  const [alerts, setAlerts] = useState(alertsMock)
  const [resolvedIds, setResolvedIds] = useState<Set<string>>(new Set())

  useEffect(() => {
    getMobileAlerts().then(setAlerts).catch(() => undefined)
  }, [])

  function handleResolve(alertId: string) {
    setResolvedIds((prev) => new Set([...prev, alertId]))
  }

  const openAlerts = alerts.items.filter((a) => !a.resolved && !resolvedIds.has(a.id))
  const closedAlerts = alerts.items.filter((a) => a.resolved || resolvedIds.has(a.id))

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      <View style={styles.header}>
        <Text style={styles.title}>Alert</Text>
        <Text style={styles.subtitle}>Criticità operative attive. Monitora e gestisci gli alert del giorno.</Text>
      </View>

      {openAlerts.length === 0 ? (
        <View style={styles.emptyState}>
          <Text style={styles.emptyText}>Nessun alert aperto</Text>
        </View>
      ) : null}

      {openAlerts.map((alert) => {
        const tone = getTone(alert.severity)
        return (
          <View key={alert.id} style={[styles.alertCard, { backgroundColor: tone.bg, borderColor: tone.border }]}>
            <View style={styles.alertTop}>
              <Text style={[styles.alertSeverity, { color: tone.text }]}>
                {SEVERITY_LABEL[alert.severity] ?? alert.severity.toUpperCase()}
              </Text>
              <Text style={styles.alertDate}>{alert.created_at}</Text>
            </View>
            <TouchableOpacity onPress={() => router.push(`/players/${alert.player_id}`)}>
              <Text style={styles.alertPlayer}>{alert.player_name} →</Text>
            </TouchableOpacity>
            <Text style={styles.alertMessage}>{alert.message}</Text>
            <TouchableOpacity
              style={styles.resolveButton}
              onPress={() => handleResolve(alert.id)}
            >
              <Text style={styles.resolveButtonText}>Segna come risolto</Text>
            </TouchableOpacity>
          </View>
        )
      })}

      {closedAlerts.length > 0 ? (
        <>
          <Text style={styles.sectionLabel}>Risolti</Text>
          {closedAlerts.map((alert) => (
            <View key={alert.id} style={styles.resolvedCard}>
              <Text style={styles.resolvedPlayer}>{alert.player_name}</Text>
              <Text style={styles.resolvedMessage}>{alert.message}</Text>
            </View>
          ))}
        </>
      ) : null}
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
  },
  emptyState: {
    backgroundColor: '#ffffff',
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.gray[200],
    padding: spacing.xl,
    alignItems: 'center',
  },
  emptyText: {
    color: colors.gray[500],
    fontSize: 14,
  },
  alertCard: {
    borderWidth: 1,
    borderRadius: radius.lg,
    padding: spacing.lg,
    gap: spacing.sm,
  },
  alertTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  alertSeverity: {
    fontSize: 12,
    fontWeight: '700',
    letterSpacing: 1,
  },
  alertDate: {
    color: colors.gray[600],
    fontSize: 11,
  },
  alertPlayer: {
    color: colors.gray[900],
    fontSize: 15,
    fontWeight: '700',
  },
  alertMessage: {
    color: colors.gray[700],
    fontSize: 13,
    lineHeight: 18,
  },
  resolveButton: {
    marginTop: spacing.xs,
    paddingVertical: spacing.sm,
    paddingHorizontal: spacing.md,
    backgroundColor: 'rgba(0,0,0,0.08)',
    borderRadius: radius.md,
    alignSelf: 'flex-start',
  },
  resolveButtonText: {
    fontSize: 12,
    fontWeight: '700',
    color: colors.gray[800],
  },
  sectionLabel: {
    color: colors.gray[500],
    fontSize: 12,
    fontWeight: '700',
    textTransform: 'uppercase',
    letterSpacing: 1,
    marginTop: spacing.sm,
  },
  resolvedCard: {
    backgroundColor: '#ffffff',
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.gray[200],
    padding: spacing.lg,
    gap: spacing.xs,
    opacity: 0.6,
  },
  resolvedPlayer: {
    color: colors.gray[700],
    fontSize: 14,
    fontWeight: '600',
  },
  resolvedMessage: {
    color: colors.gray[500],
    fontSize: 12,
  },
})
