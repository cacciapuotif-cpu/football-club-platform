import { router, useLocalSearchParams } from 'expo-router'
import { ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native'

import { platformModuleMap } from '../../src/lib/platform'
import { colors, radius, spacing } from '../../src/theme/tokens'

export default function PlatformModuleScreen() {
  const params = useLocalSearchParams<{ slug?: string }>()
  const module = params.slug ? platformModuleMap[params.slug] : undefined

  if (!module) {
    return (
      <View style={styles.emptyScreen}>
        <Text style={styles.emptyTitle}>Modulo non trovato</Text>
        <TouchableOpacity style={styles.backButton} onPress={() => router.back()}>
          <Text style={styles.backButtonText}>Torna indietro</Text>
        </TouchableOpacity>
      </View>
    )
  }

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      <View style={[styles.hero, { borderTopColor: module.accent }]}>
        <Text style={styles.kicker}>Slot piattaforma</Text>
        <Text style={styles.title}>{module.title}</Text>
        <Text style={styles.subtitle}>{module.subtitle}</Text>
      </View>

      <View style={styles.card}>
        <Text style={styles.sectionTitle}>Stato nel mobile</Text>
        <Text style={styles.line}>
          Questo modulo e visibile dentro l'app ma non e ancora portato come flusso mobile completo.
        </Text>
        <Text style={styles.line}>Route web sorgente: {module.webRoute}</Text>
        <Text style={styles.line}>Perimetro previsto: {module.summary}</Text>
      </View>

      <View style={styles.card}>
        <Text style={styles.sectionTitle}>Decisione prodotto</Text>
        <Text style={styles.line}>
          Lo slot resta navigabile per mantenere coerenza con la piattaforma web ed evitare aree invisibili.
        </Text>
        <Text style={styles.line}>
          Il prossimo step e trasformare questo slot in schermata mobile nativa collegata al contratto dedicato.
        </Text>
      </View>

      <TouchableOpacity style={styles.backButton} onPress={() => router.back()}>
        <Text style={styles.backButtonText}>Torna alla home</Text>
      </TouchableOpacity>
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
    backgroundColor: '#ffffff',
    borderRadius: radius.xl,
    borderWidth: 1,
    borderTopWidth: 3,
    borderColor: colors.gray[200],
    padding: spacing.xl,
    gap: spacing.sm,
  },
  kicker: {
    color: colors.gray[600],
    fontSize: 11,
    fontWeight: '700',
    textTransform: 'uppercase',
    letterSpacing: 1,
  },
  title: {
    color: colors.gray[900],
    fontSize: 26,
    fontWeight: '700',
  },
  subtitle: {
    color: colors.gray[600],
    fontSize: 13,
    lineHeight: 19,
  },
  card: {
    backgroundColor: '#ffffff',
    borderRadius: radius.xl,
    borderWidth: 1,
    borderColor: colors.gray[200],
    padding: spacing.xl,
    gap: spacing.sm,
  },
  sectionTitle: {
    color: colors.gray[900],
    fontSize: 15,
    fontWeight: '700',
  },
  line: {
    color: colors.gray[700],
    fontSize: 13,
    lineHeight: 19,
  },
  backButton: {
    alignSelf: 'flex-start',
    backgroundColor: colors.green[700],
    borderRadius: radius.lg,
    paddingHorizontal: spacing.lg,
    paddingVertical: spacing.md,
  },
  backButtonText: {
    color: '#ffffff',
    fontSize: 13,
    fontWeight: '700',
  },
  emptyScreen: {
    flex: 1,
    backgroundColor: colors.gray[50],
    alignItems: 'center',
    justifyContent: 'center',
    padding: spacing.xxl,
    gap: spacing.lg,
  },
  emptyTitle: {
    color: colors.gray[900],
    fontSize: 20,
    fontWeight: '700',
  },
})
