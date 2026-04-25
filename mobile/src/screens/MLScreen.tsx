import { useEffect, useRef } from 'react'
import { Animated, StyleSheet, Text, View } from 'react-native'
import { colors, fonts, radius, spacing, status } from '../theme/tokens'

export default function MLScreen() {
  const width = useRef(new Animated.Value(0)).current
  const riskScore = 62
  const risk = riskScore < 30 ? status.optimal : riskScore < 55 ? status.caution : status.danger

  useEffect(() => {
    Animated.timing(width, { toValue: riskScore, duration: 500, useNativeDriver: false }).start()
  }, [riskScore, width])

  const features = [
    ['ACWR', 0.82, colors.red[400]],
    ['Sleep Debt', 0.56, colors.amber[400]],
    ['DOMS', 0.48, colors.red[400]],
    ['Session Load', -0.35, colors.green[600]],
    ['Stress', 0.44, colors.amber[400]],
  ]

  return (
    <View style={styles.screen}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>ML Predittivo</Text>
        <Text style={styles.headerSubtitle}>Trend di rischio e explainability per le prossime 72h.</Text>
        <View style={styles.scoreGrid}>
          {[
            ['30d', '74'],
            ['60d', '77'],
            ['90d', '81'],
          ].map(([label, value]) => (
            <View key={label} style={styles.scoreCell}>
              <Text style={styles.scoreLabel}>{label}</Text>
              <Text style={styles.scoreValue}>{value}</Text>
            </View>
          ))}
        </View>
      </View>

      <View style={styles.card}>
        <Text style={styles.sectionTitle}>Risk level</Text>
        <View style={styles.riskBarTrack}>
          <Animated.View style={[styles.riskBarFill, { width: width.interpolate({ inputRange: [0, 100], outputRange: ['0%', '100%'] }), backgroundColor: risk.accent }]} />
        </View>
        <Text style={[styles.riskLabel, { color: risk.text }]}>Rischio {riskScore}%</Text>
      </View>

      <View style={styles.card}>
        <Text style={styles.sectionTitle}>Feature importance</Text>
        <Text style={styles.sectionLead}>Le feature in cima influenzano maggiormente lo score attuale.</Text>
        <View style={styles.featureList}>
          {features.map(([label, value, color]) => (
            <View key={label} style={styles.featureRow}>
              <Text style={styles.featureLabel}>{label}</Text>
              <View style={styles.featureTrack}>
                <View style={[styles.featureFill, { width: `${Math.abs(Number(value)) * 100}%`, backgroundColor: color as string }]} />
              </View>
              <Text style={styles.featureValue}>{Number(value).toFixed(2)}</Text>
            </View>
          ))}
        </View>
      </View>

      <View style={[styles.recommendationBox, { backgroundColor: risk.bg, borderLeftColor: risk.accent }]}>
        <Text style={[styles.recommendationTitle, { color: risk.text }]}>Raccomandazione</Text>
        <Text style={styles.recommendationBody}>
          Ridurre il volume ad alta intensita nelle prossime 48 ore e monitorare sonno, DOMS e compliance wellness.
        </Text>
      </View>
    </View>
  )
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: colors.gray[50],
    padding: spacing.xxl,
    gap: spacing.lg,
  },
  header: {
    backgroundColor: colors.green[600],
    borderRadius: radius.lg,
    padding: spacing.lg,
  },
  headerTitle: {
    fontFamily: fonts.display,
    fontSize: 20,
    fontWeight: '600',
    color: colors.green[50],
  },
  headerSubtitle: {
    marginTop: 6,
    fontFamily: fonts.display,
    fontSize: 12,
    color: colors.green[50],
    opacity: 0.92,
  },
  scoreGrid: {
    flexDirection: 'row',
    gap: spacing.sm,
    marginTop: spacing.md,
  },
  scoreCell: {
    flex: 1,
    backgroundColor: 'rgba(255,255,255,0.12)',
    borderRadius: radius.md,
    padding: spacing.sm,
  },
  scoreLabel: {
    fontFamily: fonts.display,
    fontSize: 11,
    color: colors.green[50],
  },
  scoreValue: {
    marginTop: 4,
    fontFamily: fonts.mono,
    fontSize: 22,
    fontWeight: '600',
    color: colors.green[50],
  },
  card: {
    backgroundColor: '#fff',
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.gray[200],
    padding: spacing.lg,
  },
  sectionTitle: {
    fontFamily: fonts.display,
    fontSize: 14,
    fontWeight: '600',
    color: colors.gray[900],
  },
  sectionLead: {
    marginTop: 6,
    fontFamily: fonts.display,
    fontSize: 12,
    color: colors.gray[400],
  },
  riskBarTrack: {
    height: 6,
    borderRadius: radius.full,
    backgroundColor: colors.gray[200],
    overflow: 'hidden',
    marginTop: spacing.md,
  },
  riskBarFill: {
    height: '100%',
  },
  riskLabel: {
    marginTop: spacing.sm,
    fontFamily: fonts.display,
    fontSize: 13,
    fontWeight: '600',
  },
  featureList: {
    marginTop: spacing.md,
    gap: spacing.md,
  },
  featureRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
  },
  featureLabel: {
    width: 88,
    fontFamily: fonts.display,
    fontSize: 12,
    color: colors.gray[600],
  },
  featureTrack: {
    flex: 1,
    height: 8,
    borderRadius: radius.full,
    backgroundColor: colors.gray[100],
    overflow: 'hidden',
  },
  featureFill: {
    height: '100%',
    borderRadius: radius.full,
  },
  featureValue: {
    width: 44,
    textAlign: 'right',
    fontFamily: fonts.mono,
    fontSize: 12,
    color: colors.gray[900],
  },
  recommendationBox: {
    borderLeftWidth: 3,
    borderRadius: 0,
    padding: spacing.lg,
  },
  recommendationTitle: {
    fontFamily: fonts.display,
    fontSize: 14,
    fontWeight: '600',
  },
  recommendationBody: {
    marginTop: spacing.sm,
    fontFamily: fonts.display,
    fontSize: 13,
    lineHeight: 20,
    color: colors.gray[600],
  },
})
