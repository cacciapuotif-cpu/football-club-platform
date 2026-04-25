import { useMemo, useRef, useState } from 'react'
import { Animated, Pressable, ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native'
import Slider from '@react-native-community/slider'
import { colors, fonts, radius, spacing, status } from '../theme/tokens'

const moodOptions = ['😫', '😐', '🙂', '😊', '🤩']

function getRiskToken(readiness: number) {
  if (readiness >= 80) return status.optimal
  if (readiness >= 65) return status.caution
  return status.danger
}

export default function CheckInScreen({ onOpenML }: { onOpenML: () => void }) {
  const [step, setStep] = useState(0)
  const [sleepHours, setSleepHours] = useState(7)
  const [dolori, setDolori] = useState(4)
  const [sleepQuality, setSleepQuality] = useState(7)
  const [stress, setStress] = useState(5)
  const [fatigue, setFatigue] = useState(4)
  const [mood, setMood] = useState('🙂')
  const scale = useRef(new Animated.Value(0)).current

  const readiness = useMemo(() => Math.max(48, Math.min(96, Math.round(92 - dolori * 2 - stress * 1.5 - fatigue * 1.4 + sleepQuality * 1.6))), [dolori, fatigue, sleepQuality, stress])
  const risk = getRiskToken(readiness)

  const goNext = () => {
    if (step === 2) {
      scale.setValue(0)
      Animated.spring(scale, { toValue: 1, useNativeDriver: true }).start()
      setStep(3)
      return
    }
    setStep((current) => current + 1)
  }

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      <View style={styles.header}>
        <View>
          <Text style={styles.greeting}>Ciao Luca</Text>
          <Text style={styles.date}>Sabato 25 Aprile 2026</Text>
        </View>
        <View style={styles.avatar}>
          <Text style={styles.avatarText}>LB</Text>
        </View>
      </View>

      <View style={styles.progressRow}>
        {[0, 1, 2].map((index) => {
          const done = index < step
          const active = index === step && step < 3
          return <View key={index} style={[styles.progressDot, active && styles.progressActive, done && styles.progressDone]} />
        })}
      </View>

      {step === 0 ? (
        <View style={styles.card}>
          <Text style={styles.stepTitle}>Come ti senti</Text>
          <Text style={styles.cardLead}>Aggiorna rapidamente il tuo stato prima della seduta.</Text>
          <View style={styles.emojiRow}>
            {moodOptions.map((emoji) => (
              <Pressable key={emoji} onPress={() => setMood(emoji)} style={[styles.emoji, mood === emoji && styles.emojiSelected]}>
                <Text style={styles.emojiText}>{emoji}</Text>
              </Pressable>
            ))}
          </View>
          <View style={styles.metricHeader}>
            <Text style={styles.metricLabel}>Dolori muscolari</Text>
            <Text style={styles.metricValue}>{dolori}/10</Text>
          </View>
          <Slider minimumValue={1} maximumValue={10} step={1} value={dolori} onValueChange={setDolori} minimumTrackTintColor={colors.green[600]} maximumTrackTintColor={colors.gray[200]} thumbTintColor={colors.green[600]} />
        </View>
      ) : null}

      {step === 1 ? (
        <View style={styles.card}>
          <Text style={styles.stepTitle}>Sonno</Text>
          <Text style={styles.cardLead}>Durata e qualita aiutano il motore ML a stimare la readiness.</Text>
          <View style={styles.sleepCounter}>
            <TouchableOpacity style={styles.circleButton} onPress={() => setSleepHours((value) => Math.max(3, value - 0.5))}>
              <Text style={styles.circleButtonText}>-</Text>
            </TouchableOpacity>
            <Text style={styles.sleepValue}>{sleepHours.toFixed(1)}h</Text>
            <TouchableOpacity style={styles.circleButton} onPress={() => setSleepHours((value) => Math.min(11, value + 0.5))}>
              <Text style={styles.circleButtonText}>+</Text>
            </TouchableOpacity>
          </View>
          <View style={styles.metricHeader}>
            <Text style={styles.metricLabel}>Qualita sonno</Text>
            <Text style={styles.metricValue}>{sleepQuality}/10</Text>
          </View>
          <Slider minimumValue={1} maximumValue={10} step={1} value={sleepQuality} onValueChange={setSleepQuality} minimumTrackTintColor={colors.green[600]} maximumTrackTintColor={colors.gray[200]} thumbTintColor={colors.green[600]} />
        </View>
      ) : null}

      {step === 2 ? (
        <View style={styles.card}>
          <Text style={styles.stepTitle}>Stress e fatica</Text>
          <Text style={styles.cardLead}>Completa gli ultimi indicatori soggettivi del check-in.</Text>
          <View style={styles.metricHeader}>
            <Text style={styles.metricLabel}>Stress</Text>
            <Text style={styles.metricValue}>{stress}/10</Text>
          </View>
          <Slider minimumValue={1} maximumValue={10} step={1} value={stress} onValueChange={setStress} minimumTrackTintColor={colors.green[600]} maximumTrackTintColor={colors.gray[200]} thumbTintColor={colors.green[600]} />
          <View style={styles.metricHeader}>
            <Text style={styles.metricLabel}>Fatica</Text>
            <Text style={styles.metricValue}>{fatigue}/10</Text>
          </View>
          <Slider minimumValue={1} maximumValue={10} step={1} value={fatigue} onValueChange={setFatigue} minimumTrackTintColor={colors.green[600]} maximumTrackTintColor={colors.gray[200]} thumbTintColor={colors.green[600]} />
        </View>
      ) : null}

      {step === 3 ? (
        <View style={styles.card}>
          <Animated.View style={[styles.checkCircle, { transform: [{ scale }] }]}>
            <Text style={styles.checkText}>✓</Text>
          </Animated.View>
          <Text style={styles.stepTitle}>Risultato</Text>
          <Text style={[styles.readinessValue, { color: risk.accent }]}>{readiness}</Text>
          <Text style={styles.resultCaption}>Readiness score aggiornato in tempo reale.</Text>
          <View style={styles.summaryRow}>
            {[
              `Wellness ${((sleepQuality + (10 - stress)) / 2).toFixed(1)}`,
              `Sonno ${sleepHours.toFixed(1)}h`,
              `Dolori ${dolori}/10`,
            ].map((item) => (
              <View key={item} style={styles.summaryPill}>
                <Text style={styles.summaryPillText}>{item}</Text>
              </View>
            ))}
          </View>
          <View style={[styles.mlCard, { backgroundColor: risk.bg, borderColor: risk.border }]}>
            <Text style={[styles.mlTitle, { color: risk.text }]}>Insight ML</Text>
            <Text style={styles.mlBody}>
              {readiness >= 80
                ? 'Profilo stabile. Mantieni il piano previsto con monitoraggio ordinario.'
                : readiness >= 65
                  ? 'Rischio moderato. Valuta un recovery attivo e limita il picco di carico.'
                  : 'Rischio elevato. Priorita a recupero, sonno e scarico nella prossima seduta.'}
            </Text>
          </View>
          <TouchableOpacity style={styles.primaryButton} onPress={onOpenML}>
            <Text style={styles.primaryButtonText}>Vedi analisi completa</Text>
          </TouchableOpacity>
        </View>
      ) : null}

      {step < 3 ? (
        <View style={styles.footer}>
          {step > 0 ? (
            <TouchableOpacity onPress={() => setStep((current) => current - 1)}>
              <Text style={styles.backLink}>Indietro</Text>
            </TouchableOpacity>
          ) : (
            <View />
          )}
          <TouchableOpacity style={styles.primaryButton} onPress={goNext}>
            <Text style={styles.primaryButtonText}>Avanti</Text>
          </TouchableOpacity>
        </View>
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
    gap: spacing.lg,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  greeting: {
    fontFamily: fonts.display,
    fontSize: 24,
    fontWeight: '600',
    color: colors.gray[900],
  },
  date: {
    marginTop: 4,
    fontFamily: fonts.display,
    fontSize: 12,
    color: colors.gray[400],
  },
  avatar: {
    width: 44,
    height: 44,
    borderRadius: radius.full,
    backgroundColor: colors.green[50],
    alignItems: 'center',
    justifyContent: 'center',
  },
  avatarText: {
    fontFamily: fonts.display,
    fontSize: 14,
    fontWeight: '700',
    color: colors.green[600],
  },
  progressRow: {
    flexDirection: 'row',
    gap: spacing.sm,
  },
  progressDot: {
    width: 12,
    height: 12,
    borderRadius: radius.full,
    backgroundColor: colors.gray[200],
  },
  progressActive: {
    width: 20,
    borderRadius: radius.pill,
    backgroundColor: colors.green[600],
  },
  progressDone: {
    backgroundColor: colors.green[600],
  },
  card: {
    backgroundColor: '#fff',
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.gray[200],
    padding: spacing.xl,
    gap: spacing.md,
  },
  stepTitle: {
    fontFamily: fonts.display,
    fontSize: 18,
    fontWeight: '600',
    color: colors.gray[900],
  },
  cardLead: {
    fontFamily: fonts.display,
    fontSize: 12,
    color: colors.gray[400],
    lineHeight: 18,
  },
  emojiRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    gap: spacing.sm,
  },
  emoji: {
    width: 52,
    height: 52,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: colors.gray[200],
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#fff',
  },
  emojiSelected: {
    backgroundColor: colors.green[50],
    borderColor: colors.green[600],
    borderWidth: 1.5,
  },
  emojiText: {
    fontSize: 24,
  },
  metricLabel: {
    fontFamily: fonts.display,
    fontSize: 13,
    color: colors.gray[600],
  },
  metricHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginTop: spacing.sm,
  },
  metricValue: {
    fontFamily: fonts.mono,
    fontSize: 13,
    color: colors.gray[900],
  },
  sleepCounter: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  circleButton: {
    width: 40,
    height: 40,
    borderRadius: radius.full,
    backgroundColor: colors.green[50],
    alignItems: 'center',
    justifyContent: 'center',
  },
  circleButtonText: {
    fontFamily: fonts.display,
    fontSize: 18,
    color: colors.green[800],
  },
  sleepValue: {
    fontFamily: fonts.mono,
    fontSize: 32,
    fontWeight: '600',
    color: colors.gray[900],
  },
  footer: {
    marginTop: 'auto',
    gap: spacing.md,
  },
  backLink: {
    textAlign: 'center',
    color: colors.gray[400],
    fontFamily: fonts.display,
    fontSize: 13,
  },
  primaryButton: {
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
  checkCircle: {
    width: 84,
    height: 84,
    borderRadius: radius.full,
    backgroundColor: colors.green[50],
    alignItems: 'center',
    justifyContent: 'center',
    alignSelf: 'center',
  },
  checkText: {
    fontSize: 36,
    fontWeight: '700',
    color: colors.green[600],
  },
  readinessValue: {
    fontFamily: fonts.mono,
    fontSize: 48,
    fontWeight: '600',
    textAlign: 'center',
  },
  resultCaption: {
    marginTop: -4,
    textAlign: 'center',
    fontFamily: fonts.display,
    fontSize: 12,
    color: colors.gray[400],
  },
  summaryRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'center',
    gap: spacing.sm,
  },
  summaryPill: {
    borderRadius: radius.pill,
    backgroundColor: '#fff',
    borderWidth: 1,
    borderColor: colors.gray[200],
    paddingHorizontal: spacing.md,
    paddingVertical: 6,
  },
  summaryPillText: {
    fontFamily: fonts.display,
    fontSize: 12,
    color: colors.gray[600],
  },
  mlCard: {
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
})
