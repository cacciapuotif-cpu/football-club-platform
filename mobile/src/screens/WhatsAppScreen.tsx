import { ScrollView, StyleSheet, Text, TextInput, TouchableOpacity, View } from 'react-native'
import { colors, fonts, radius, spacing } from '../theme/tokens'

export default function WhatsAppScreen() {
  return (
    <View style={styles.screen}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>WhatsApp</Text>
        <Text style={styles.headerSubtitle}>Reminder e alert atleta</Text>
      </View>

      <ScrollView contentContainerStyle={styles.chatArea}>
        <View style={styles.metaRow}>
          <Text style={styles.metaPill}>Canale attivo</Text>
          <Text style={styles.metaMuted}>Ultimo sync 08:12</Text>
        </View>
        <View style={styles.inBubble}>
          <Text style={styles.inText}>Ciao Luca, vuoi ricevere il reminder wellness ogni mattina?</Text>
        </View>
        <View style={styles.outBubble}>
          <Text style={styles.outText}>Si, alle 08:00 va bene.</Text>
        </View>
        <View style={styles.inBubble}>
          <Text style={styles.inText}>Perfetto. Ti invieremo anche alert sul readiness score.</Text>
        </View>
      </ScrollView>

      <View style={styles.setupCard}>
        <Text style={styles.setupTitle}>Setup steps</Text>
        <Text style={styles.setupLine}>1. Conferma numero atleta</Text>
        <Text style={styles.setupLine}>2. Abilita reminder check-in</Text>
        <Text style={styles.setupLine}>3. Attiva alert staff</Text>
      </View>

      <View style={styles.inputRow}>
        <TextInput placeholder="Scrivi un messaggio..." placeholderTextColor={colors.gray[400]} style={styles.input} />
        <TouchableOpacity style={styles.sendButton}>
          <Text style={styles.sendLabel}>Invia</Text>
        </TouchableOpacity>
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
    color: colors.green[50],
    fontFamily: fonts.display,
    fontSize: 20,
    fontWeight: '600',
  },
  headerSubtitle: {
    marginTop: 4,
    color: colors.green[50],
    fontFamily: fonts.display,
    fontSize: 12,
  },
  chatArea: {
    gap: spacing.md,
    paddingBottom: spacing.md,
  },
  metaRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  metaPill: {
    paddingHorizontal: spacing.md,
    paddingVertical: 6,
    borderRadius: radius.pill,
    backgroundColor: colors.green[50],
    color: colors.green[800],
    fontFamily: fonts.display,
    fontSize: 11,
    fontWeight: '600',
  },
  metaMuted: {
    color: colors.gray[400],
    fontFamily: fonts.mono,
    fontSize: 11,
  },
  inBubble: {
    alignSelf: 'flex-start',
    maxWidth: '82%',
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.gray[200],
    backgroundColor: '#fff',
    padding: spacing.md,
  },
  outBubble: {
    alignSelf: 'flex-end',
    maxWidth: '82%',
    borderRadius: radius.lg,
    backgroundColor: colors.green[50],
    padding: spacing.md,
  },
  inText: {
    fontFamily: fonts.display,
    fontSize: 13,
    color: colors.gray[900],
  },
  outText: {
    fontFamily: fonts.display,
    fontSize: 13,
    color: colors.green[800],
  },
  setupCard: {
    backgroundColor: '#fff',
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.gray[200],
    padding: spacing.lg,
    gap: spacing.sm,
  },
  setupTitle: {
    fontFamily: fonts.display,
    fontSize: 14,
    fontWeight: '600',
    color: colors.gray[900],
  },
  setupLine: {
    fontFamily: fonts.display,
    fontSize: 13,
    color: colors.gray[600],
  },
  inputRow: {
    flexDirection: 'row',
    gap: spacing.sm,
  },
  input: {
    flex: 1,
    height: 44,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: colors.gray[200],
    backgroundColor: '#fff',
    paddingHorizontal: spacing.md,
    fontFamily: fonts.display,
    color: colors.gray[900],
  },
  sendButton: {
    paddingHorizontal: spacing.lg,
    borderRadius: radius.md,
    backgroundColor: colors.green[600],
    alignItems: 'center',
    justifyContent: 'center',
  },
  sendLabel: {
    color: colors.green[50],
    fontFamily: fonts.display,
    fontSize: 13,
    fontWeight: '600',
  },
})
