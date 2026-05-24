import { ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native'
import { router } from 'expo-router'
import { useEffect, useState } from 'react'

import { contractRoutes, meMock, type MobileMeResponse } from '../../src/lib/contracts'
import { platformModules } from '../../src/lib/platform'
import { getMobileMe } from '../../src/lib/api'
import { useSession } from '../../src/lib/session'
import { colors, radius, spacing } from '../../src/theme/tokens'

export default function ProfileScreen() {
  const { session, signOut } = useSession()
  const [me, setMe] = useState<MobileMeResponse | null>(null)

  useEffect(() => {
    let cancelled = false

    getMobileMe()
      .then((payload) => {
        if (!cancelled) {
          setMe(payload)
        }
      })
      .catch(() => {
        if (!cancelled) {
          setMe(null)
        }
      })

    return () => {
      cancelled = true
    }
  }, [])

  const profile = me ?? {
    user: {
      id: session?.user.id ?? meMock.user.id,
      full_name: session?.user.full_name ?? meMock.user.full_name,
      role: session?.user.role ?? meMock.user.role,
      email: session?.user.email ?? meMock.user.email,
    },
    organization: {
      id: session?.organization.id ?? meMock.organization.id,
      name: session?.organization.name ?? meMock.organization.name,
      slug: session?.organization.slug ?? meMock.organization.slug,
    },
    permissions: me?.permissions ?? meMock.permissions,
  }

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      <View style={styles.hero}>
        <View style={styles.avatar}>
          <Text style={styles.avatarText}>MR</Text>
        </View>
        <View style={styles.heroBody}>
          <Text style={styles.name}>{profile.user.full_name}</Text>
          <Text style={styles.role}>{profile.user.role}</Text>
          <Text style={styles.org}>{profile.organization.name}</Text>
        </View>
      </View>

      <View style={styles.card}>
        <Text style={styles.sectionTitle}>Profilo sessione</Text>
        <Text style={styles.line}>{contractRoutes.me}</Text>
        <Text style={styles.sectionTitle}>Permessi</Text>
        {profile.permissions.map((permission) => (
          <Text key={permission} style={styles.line}>
            {permission}
          </Text>
        ))}
      </View>

      <View style={styles.card}>
        <Text style={styles.sectionTitle}>Moduli piattaforma</Text>
        {platformModules.map((module) => (
          <TouchableOpacity
            key={module.slug}
            style={styles.moduleRow}
            onPress={() => router.push(module.mobileRoute ?? `/modules/${module.slug}`)}
          >
            <View style={styles.moduleBody}>
              <Text style={styles.moduleTitle}>{module.title}</Text>
              <Text style={styles.moduleSubtitle}>{module.subtitle}</Text>
            </View>
            <Text style={styles.moduleState}>{module.status === 'native' ? 'mobile' : 'slot'}</Text>
          </TouchableOpacity>
        ))}
      </View>

      <View style={styles.card}>
        <Text style={styles.sectionTitle}>Sessione</Text>
        <Text style={styles.line}>{profile.user.email ?? 'No email returned by /me'}</Text>
        <Text style={styles.line}>Persistenza token attiva sul device.</Text>
        <TouchableOpacity accessibilityRole="button" style={styles.logoutButton} onPress={() => signOut()}>
          <Text style={styles.logoutButtonText}>Esci</Text>
        </TouchableOpacity>
      </View>

      <View style={styles.card}>
        <Text style={styles.sectionTitle}>Stato mobile</Text>
        <Text style={styles.line}>Home, giocatori, wellness e alert sono gia dentro il perimetro mobile reale.</Text>
        <Text style={styles.line}>I moduli mancanti restano navigabili come slot interni all'app fino al porting funzionale.</Text>
        <Text style={styles.line}>Il mobile non deve chiamare route legacy analytics fuori dal contratto dedicato.</Text>
      </View>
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
    borderColor: colors.gray[200],
    padding: spacing.xl,
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.lg,
  },
  avatar: {
    width: 64,
    height: 64,
    borderRadius: radius.full,
    backgroundColor: colors.green[50],
    alignItems: 'center',
    justifyContent: 'center',
  },
  avatarText: {
    color: colors.green[700],
    fontSize: 20,
    fontWeight: '700',
  },
  heroBody: {
    gap: 4,
  },
  name: {
    color: colors.gray[900],
    fontSize: 20,
    fontWeight: '700',
  },
  role: {
    color: colors.gray[600],
    fontSize: 13,
    textTransform: 'capitalize',
  },
  org: {
    color: colors.gray[600],
    fontSize: 12,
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
    marginTop: spacing.sm,
  },
  line: {
    color: colors.gray[700],
    fontSize: 13,
    lineHeight: 19,
  },
  moduleRow: {
    paddingVertical: spacing.sm,
    borderBottomWidth: 1,
    borderBottomColor: colors.gray[100],
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: spacing.md,
  },
  moduleBody: {
    flex: 1,
    gap: 2,
  },
  moduleTitle: {
    color: colors.gray[900],
    fontSize: 14,
    fontWeight: '700',
  },
  moduleSubtitle: {
    color: colors.gray[600],
    fontSize: 12,
    lineHeight: 17,
  },
  moduleState: {
    color: colors.green[700],
    fontSize: 11,
    fontWeight: '700',
    textTransform: 'uppercase',
  },
  logoutButton: {
    marginTop: spacing.md,
    alignSelf: 'flex-start',
    paddingHorizontal: spacing.lg,
    paddingVertical: spacing.sm,
    borderRadius: radius.lg,
    backgroundColor: colors.gray[900],
  },
  logoutButtonText: {
    color: '#ffffff',
    fontSize: 13,
    fontWeight: '700',
  },
})
