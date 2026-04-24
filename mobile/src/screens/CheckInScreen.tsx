import { useState } from 'react'
import { Pressable, StyleSheet, Text, TouchableOpacity, View } from 'react-native'
import Slider from '@react-native-community/slider'
import { colors, fonts, radius, spacing } from '../theme/tokens'

const moodOptions = ['😫', '😐', '🙂', '😊', '🤩']

export default function CheckInScreen({ onComplete }: { onComplete: () => void }) {
  const [step, setStep] = useState(0)
  const [sleepHours, setSleepHours] = useState(7)
  const [doms, setDoms] = useState(4)
  const [sleepQuality, setSleepQuality] = useState(7)
  const [stress, setStress] = useState(5)
  const [fatigue, setFatigue] = useState(4)
  const [mood, setMood] = useState('🙂')

  return (
    <View style={styles.screen}>
      <View style={styles.header}>
        <View>
          <Text style={styles.title}>Luca Bianchi</Text>
          <Text style={styles.subtitle}>24 Aprile 2026</Text>
        </View>
        <View style={styles.avatar}>
          <Text style={styles.avatarText}>LB</Text>
        </View>
      </View>

      <View style={styles.progressRow}>
        {[0, 1, 2].map((index) => {
          const done = index < step
          const active = index === step
          return <View key={index} style={[styles.progressDot, active && styles.progressActive, done && styles.progressDone]} />
        })}
      </View>

      {step === 0 ? (
        <View style={styles.card}>
          <Text style={styles.stepTitle}>Come ti senti</Text>
          <View style={styles.emojiRow}>
            {moodOptions.map((emoji) => (
              <Pressable key={emoji} onPress={() => setMood(emoji)} style={[styles.emoji, mood === emoji && styles.emojiSelected]}>
                <Text style={styles.emojiText}>{emoji}</Text>
              </Pressable>
            ))}
          </View>
          <Text style={styles.metricLabel}>DOMS</Text>
          <Slider minimumValue={0} maximumValue={10} value={doms} onValueChange={setDoms} minimumTrackTintColor={colors.green[600]} maximumTrackTintColor={colors.gray[200]} thumbTintColor={colors.green[600]} />
        </View>
      ) : null}

      {step === 1 ? (
        <View style={styles.card}>
          <Text style={styles.stepTitle}>Sonno</Text>
          <View style={styles.sleepCounter}>
            <TouchableOpacity style={styles.circleButton} onPress={() => setSleepHours((value) => Math.max(0, value - 1))}>
              <Text style={styles.circleButtonText}>-</Text>
            </TouchableOpacity>
            <Text style={styles.sleepValue}>{sleepHours}h</Text>
            <TouchableOpacity style={styles.circleButton} onPress={() => setSleepHours((value) => value + 1)}>
              <Text style={styles.circleButtonText}>+</Text>
            </TouchableOpacity>
          </View>
          <Text style={styles.metricLabel}>Qualita sonno</Text>
          <Slider minimumValue={0} maximumValue={10} value={sleepQuality} onValueChange={setSleepQuality} minimumTrackTintColor={colors.green[600]} maximumTrackTintColor={colors.gray[200]} thumbTintColor={colors.green[600]} />
        </View>
      ) : null}

      {step === 2 ? (
        <View style={styles.card}>
          <Text style={styles.stepTitle}>Stress e fatica</Text>
          <Text style={styles.metricLabel}>Stress</Text>
          <Slider minimumValue={0} maximumValue={10} value={stress} onValueChange={setStress} minimumTrackTintColor={colors.green[600]} maximumTrackTintColor={colors.gray[200]} thumbTintColor={colors.green[600]} />
          <Text style={styles.metricLabel}>Fatica</Text>
          <Slider minimumValue={0} maximumValue={10} value={fatigue} onValueChange={setFatigue} minimumTrackTintColor={colors.green[600]} maximumTrackTintColor={colors.gray[200]} thumbTintColor={colors.green[600]} />
        </View>
      ) : null}

      <View style={styles.footer}>
        {step > 0 ? (
          <TouchableOpacity onPress={() => setStep((value) => value - 1)}>
            <Text style={styles.backLink}>Indietro</Text>
          </TouchableOpacity>
        ) : (
          <View />
        )}
        <TouchableOpacity style={styles.primaryButton} onPress={() => (step === 2 ? onComplete() : setStep((value) => value + 1))}>
          <Text style={styles.primaryButtonText}>{step === 2 ? 'Completa check-in' : 'Avanti'}</Text>
        </TouchableOpacity>
      </View>
    </View>
  )
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    padding: spacing.xxl,
    gap: spacing.lg,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  title: {
    fontFamily: fonts.display,
    fontSize: 24,
    fontWeight: '600',
    color: colors.gray[900],
  },
  subtitle: {
    marginTop: 4,
    fontFamily: fonts.display,
    fontSize: 12,
    color: colors.gray[400],
  },
  avatar: {
    width: 44,
    height: 44,
    borderRadius: 999,
    backgroundColor: colors.green[50],
    alignItems: 'center',
    justifyContent: 'center',
  },
  avatarText: {
    color: colors.green[600],
    fontFamily: fonts.display,
    fontWeight: '700',
  },
  progressRow: {
    flexDirection: 'row',
    gap: spacing.sm,
  },
  progressDot: {
    width: 12,
    height: 12,
    borderRadius: 999,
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
    padding: spacing.xl,
    borderWidth: 1,
    borderColor: colors.gray[200],
    gap: spacing.md,
  },
  stepTitle: {
    fontFamily: fonts.display,
    fontSize: 18,
    fontWeight: '600',
    color: colors.gray[900],
  },
  emojiRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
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
    borderColor: colors.green[600],
    backgroundColor: colors.green[50],
  },
  emojiText: {
    fontSize: 24,
  },
  metricLabel: {
    fontFamily: fonts.display,
    fontSize: 13,
    color: colors.gray[600],
  },
  sleepCounter: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  sleepValue: {
    fontFamily: fonts.mono,
    fontSize: 32,
    color: colors.gray[900],
    fontWeight: '600',
  },
  circleButton: {
    width: 40,
    height: 40,
    borderRadius: 999,
    backgroundColor: colors.green[50],
    alignItems: 'center',
    justifyContent: 'center',
  },
  circleButtonText: {
    fontFamily: fonts.display,
    fontSize: 18,
    color: colors.green[800],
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
})
