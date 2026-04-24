import { Animated, StyleSheet, Text, TouchableOpacity, View } from 'react-native'
import { useEffect, useRef } from 'react'
import { colors, fonts, radius, spacing, status } from '../theme/tokens'

export default function ResultScreen({
  onOpenWhatsApp,
  compact,
}: {
  onOpenWhatsApp: () => void
  compact?: boolean
}) {
  const scale = useRef(new Animated.Value(0)).current
  const readiness = compact ? 72 : 84
  const risk = readiness >= 80 ? status.optimal : readiness >= 65 ? status.caution : status.danger

  useEffect(() => {
    Animated.spring(scale, { toValue: 1, useNativeDriver: true }).start()
  }, [scale])

  return (
    <View style={styles.screen}>
      <Animated.View style={[styles.checkCircle, { transform: [{ scale }] }]}>
        <Text style={styles.checkText}>✓</Text>
      </Animated.View>
      <Text style={styles.title}>Check-in completato</Text>
      <Text style={[styles.score, { color: risk.accent }]}>{readiness}</Text>
      <View style={styles.pillRow}>
        {['wellness 8.4', 'sonno 7.8h', 'dolori 2/10'].map((item) => (
          <View key={item} style={styles.pill}>
            <Text style={styles.pillText}>{item}</Text>
          </View>
        ))}
      </View>
      <View style={[styles.mlCard, { backgroundColor: risk.bg, borderColor: risk.border }]}>
        <Text style={[styles.mlTitle, { color: risk.text }]}>Insight ML</Text>
        <Text style={styles.mlBody}>
          {readiness >= 80
            ? 'Profilo stabile. Mantenere il piano previsto e monitorare il carico nelle prossime 24 ore.'
            : 'Rischio moderato. Valutare recovery attivo e modulare il volume della prossima seduta.'}
        </Text>
      </View>
      <TouchableOpacity style={styles.primaryButton} onPress={onOpenWhatsApp}>
        <Text style={styles.primaryButtonText}>Vedi analisi completa</Text>
      </TouchableOpacity>
    </View>
  )
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    padding: spacing.xxl,
    alignItems: 'center',
    justifyContent: 'center',
    gap: spacing.lg,
  },
  checkCircle: {
    width: 84,
    height: 84,
    borderRadius: 999,
    backgroundColor: colors.green[50],
    alignItems: 'center',
    justifyContent: 'center',
  },
  checkText: {
    fontSize: 36,
    color: colors.green[600],
    fontWeight: '700',
  },
  title: {
    fontFamily: fonts.display,
    fontSize: 22,
    fontWeight: '600',
    color: colors.gray[900],
  },
  score: {
    fontFamily: fonts.mono,
    fontSize: 48,
    fontWeight: '600',
  },
  pillRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'center',
    gap: spacing.sm,
  },
  pill: {
    borderRadius: radius.pill,
    backgroundColor: '#fff',
    borderWidth: 1,
    borderColor: colors.gray[200],
    paddingHorizontal: spacing.md,
    paddingVertical: 6,
  },
  pillText: {
    fontFamily: fonts.display,
    fontSize: 12,
    color: colors.gray[600],
  },
  mlCard: {
    width: '100%',
    borderWidth: 1,
    borderRadius: radius.lg,
    padding: spacing.lg,
  },
  mlTitle: {
    fontFamily: fonts.display,
    fontSize: 14,
    fontWeight: '600',
  },
  mlBody: {
    marginTop: 8,
    fontFamily: fonts.display,
    fontSize: 13,
    lineHeight: 20,
    color: colors.gray[600],
  },
  primaryButton: {
    width: '100%',
    height: 48,
    borderRadius: radius.md,
    backgroundColor: colors.green[600],
    alignItems: 'center',
    justifyContent: 'center',
  },
  primaryButtonText: {
    color: colors.green[50],
    fontFamily: fonts.display,
    fontSize: 14,
    fontWeight: '600',
  },
})
