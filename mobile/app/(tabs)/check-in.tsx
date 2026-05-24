import { useMemo, useState } from 'react'
import { Pressable, ScrollView, StyleSheet, Text, TextInput, TouchableOpacity, View } from 'react-native'

import { checkInDraftMock } from '../../src/lib/contracts'
import { submitMobileCheckIn } from '../../src/lib/api'
import { useSession } from '../../src/lib/session'
import { colors, radius, spacing, status } from '../../src/theme/tokens'

const scoreOptions = [1, 2, 3, 4, 5]

function RatingField({
  label,
  value,
  onChange,
  hint,
}: {
  label: string
  value: number
  onChange: (value: number) => void
  hint?: string
}) {
  return (
    <View style={styles.field}>
      <View style={styles.fieldHeader}>
        <Text style={styles.fieldLabel}>{label}</Text>
        <Text style={styles.fieldValue}>{value}/5</Text>
      </View>
      {hint ? <Text style={styles.fieldHint}>{hint}</Text> : null}
      <View style={styles.optionRow}>
        {scoreOptions.map((option) => (
          <Pressable
            key={option}
            style={[styles.option, option === value && styles.optionActive]}
            onPress={() => onChange(option)}
          >
            <Text style={[styles.optionText, option === value && styles.optionTextActive]}>{option}</Text>
          </Pressable>
        ))}
      </View>
    </View>
  )
}

const BODY_AREAS = ['Nessuno', 'Caviglia', 'Ginocchio', 'Coscia', 'Schiena', 'Spalla', 'Altro']

export default function CheckInScreen() {
  const { session } = useSession()
  const playerId = session?.user.id ?? checkInDraftMock.player_id
  const playerName = session?.user.full_name ?? 'Atleta'

  const [fatigue, setFatigue] = useState(checkInDraftMock.fatigue)
  const [mood, setMood] = useState(checkInDraftMock.mood)
  const [stress, setStress] = useState(checkInDraftMock.stress)
  const [sleepHours, setSleepHours] = useState(String(checkInDraftMock.sleep_hours))
  const [painArea, setPainArea] = useState('Nessuno')
  const [painLevel, setPainLevel] = useState(0)
  const [notes, setNotes] = useState(checkInDraftMock.notes)
  const [submitted, setSubmitted] = useState(false)
  const [submitMessage, setSubmitMessage] = useState('')

  const readiness = useMemo(() => {
    const sleep = Number(sleepHours || '0')
    const value = Math.round(82 - fatigue * 5 - stress * 4 + mood * 3 + sleep * 2)
    return Math.max(42, Math.min(94, value))
  }, [fatigue, mood, sleepHours, stress])

  const tone = readiness < 65 ? status.danger : readiness < 78 ? status.caution : status.optimal

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      <View style={styles.hero}>
        <Text style={styles.kicker}>Wellness</Text>
        <Text style={styles.title}>Check-in giornaliero</Text>
        <Text style={styles.heroPlayer}>{playerName}</Text>
        <Text style={styles.subtitle}>
          Inserisci i tuoi parametri di benessere mattutini. Dati inviati allo staff tecnico.
        </Text>
      </View>

      <View style={styles.card}>
        <RatingField label="Stanchezza" value={fatigue} onChange={setFatigue} hint="1 = Fresco  ·  5 = Esausto" />
        <RatingField label="Umore" value={mood} onChange={setMood} hint="1 = Molto basso  ·  5 = Ottimo" />
        <RatingField label="Stress" value={stress} onChange={setStress} hint="1 = Nessuno  ·  5 = Molto alto" />

        <View style={styles.field}>
          <View style={styles.fieldHeader}>
          <Text style={styles.fieldLabel}>Ore di sonno</Text>
            <Text style={styles.fieldValue}>{sleepHours}h</Text>
          </View>
          <TextInput
            style={styles.input}
            value={sleepHours}
            onChangeText={setSleepHours}
            keyboardType="decimal-pad"
            placeholder="7.5"
            placeholderTextColor={colors.gray[400]}
          />
        </View>

        <View style={styles.field}>
          <Text style={styles.fieldLabel}>Dolore / fastidio</Text>
          <Text style={styles.fieldHint}>Seleziona area e intensità (0 = nessuno)</Text>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.areaRow}>
            {BODY_AREAS.map((area) => (
              <Pressable
                key={area}
                style={[styles.areaChip, painArea === area && styles.areaChipActive]}
                onPress={() => {
                  setPainArea(area)
                  if (area === 'Nessuno') setPainLevel(0)
                }}
              >
                <Text style={[styles.areaChipText, painArea === area && styles.areaChipTextActive]}>{area}</Text>
              </Pressable>
            ))}
          </ScrollView>
          {painArea !== 'Nessuno' ? (
            <View style={styles.optionRow}>
              {[0, 1, 2, 3, 4, 5].map((lvl) => (
                <Pressable
                  key={lvl}
                  style={[styles.option, painLevel === lvl && styles.optionPainActive]}
                  onPress={() => setPainLevel(lvl)}
                >
                  <Text style={[styles.optionText, painLevel === lvl && styles.optionTextActive]}>{lvl}</Text>
                </Pressable>
              ))}
            </View>
          ) : null}
        </View>

        <View style={styles.field}>
          <Text style={styles.fieldLabel}>Note</Text>
          <TextInput
            style={[styles.input, styles.notesInput]}
            value={notes}
            onChangeText={setNotes}
            multiline
            placeholder="Nota opzionale per lo staff"
            placeholderTextColor={colors.gray[400]}
          />
        </View>
      </View>

      <View style={[styles.resultCard, { backgroundColor: tone.bg, borderColor: tone.border }]}>
        <Text style={[styles.resultLabel, { color: tone.text }]}>Readiness stimata</Text>
        <Text style={[styles.resultValue, { color: tone.text }]}>{readiness}</Text>
        <Text style={styles.resultHelp}>
          Stima basata sui dati inseriti. Il valore definitivo viene calcolato dal sistema dopo l'invio.
        </Text>
      </View>

      <TouchableOpacity
        style={styles.primaryButton}
        onPress={async () => {
          const result = await submitMobileCheckIn({
            player_id: playerId,
            fatigue,
            mood,
            stress,
            sleep_hours: Number(sleepHours || '0'),
            pain_area: painArea !== 'Nessuno' ? painArea : undefined,
            pain_level: painArea !== 'Nessuno' ? painLevel : undefined,
            notes,
          })
          setSubmitMessage(result.message)
          setSubmitted(true)
        }}
      >
        <Text style={styles.primaryButtonText}>Invia check-in</Text>
      </TouchableOpacity>

      {submitted ? (
        <View style={styles.toast}>
          <Text style={styles.toastText}>{submitMessage || 'Check-in completato.'}</Text>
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
  hero: {
    backgroundColor: colors.gray[900],
    borderRadius: radius.xl,
    padding: spacing.xxl,
    gap: spacing.sm,
  },
  kicker: {
    color: colors.amber[400],
    fontSize: 11,
    fontWeight: '700',
    letterSpacing: 1.2,
    textTransform: 'uppercase',
  },
  title: {
    color: '#ffffff',
    fontSize: 28,
    fontWeight: '700',
  },
  heroPlayer: {
    color: colors.amber[300],
    fontSize: 15,
    fontWeight: '600',
  },
  subtitle: {
    color: colors.gray[200],
    fontSize: 13,
    lineHeight: 19,
  },
  card: {
    backgroundColor: '#ffffff',
    borderRadius: radius.xl,
    borderWidth: 1,
    borderColor: colors.gray[200],
    padding: spacing.lg,
    gap: spacing.lg,
  },
  field: {
    gap: spacing.sm,
  },
  fieldHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  fieldLabel: {
    color: colors.gray[900],
    fontSize: 14,
    fontWeight: '700',
  },
  fieldValue: {
    color: colors.gray[600],
    fontSize: 12,
  },
  fieldHint: {
    color: colors.gray[500],
    fontSize: 11,
    fontStyle: 'italic',
  },
  optionRow: {
    flexDirection: 'row',
    gap: spacing.sm,
  },
  option: {
    width: 46,
    height: 46,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: colors.gray[200],
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.gray[50],
  },
  optionActive: {
    backgroundColor: colors.green[700],
    borderColor: colors.green[700],
  },
  optionPainActive: {
    backgroundColor: '#dc2626',
    borderColor: '#dc2626',
  },
  areaRow: {
    flexDirection: 'row',
    gap: spacing.sm,
    paddingVertical: spacing.xs,
  },
  areaChip: {
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: colors.gray[300],
    backgroundColor: '#ffffff',
  },
  areaChipActive: {
    backgroundColor: colors.gray[800],
    borderColor: colors.gray[800],
  },
  areaChipText: {
    color: colors.gray[700],
    fontSize: 13,
    fontWeight: '600',
  },
  areaChipTextActive: {
    color: '#ffffff',
  },
  optionText: {
    color: colors.gray[900],
    fontWeight: '700',
  },
  optionTextActive: {
    color: '#ffffff',
  },
  input: {
    borderWidth: 1,
    borderColor: colors.gray[200],
    backgroundColor: '#ffffff',
    borderRadius: radius.md,
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.md,
    color: colors.gray[900],
    fontSize: 14,
  },
  notesInput: {
    minHeight: 96,
    textAlignVertical: 'top',
  },
  resultCard: {
    borderWidth: 1,
    borderRadius: radius.xl,
    padding: spacing.xl,
    gap: spacing.xs,
  },
  resultLabel: {
    fontSize: 13,
    textTransform: 'uppercase',
    letterSpacing: 1,
    fontWeight: '700',
  },
  resultValue: {
    fontSize: 44,
    fontWeight: '800',
  },
  resultHelp: {
    color: colors.gray[700],
    fontSize: 12,
    lineHeight: 18,
  },
  primaryButton: {
    height: 52,
    borderRadius: radius.lg,
    backgroundColor: colors.green[700],
    alignItems: 'center',
    justifyContent: 'center',
  },
  primaryButtonText: {
    color: '#ffffff',
    fontSize: 14,
    fontWeight: '700',
  },
  toast: {
    backgroundColor: '#ffffff',
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.gray[200],
    padding: spacing.lg,
  },
  toastText: {
    color: colors.gray[700],
    fontSize: 12,
    lineHeight: 18,
  },
})
