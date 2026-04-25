import { useState } from 'react'
import { SafeAreaView, StatusBar, StyleSheet, Text, TouchableOpacity, View } from 'react-native'
import CheckInScreen from './src/screens/CheckInScreen'
import MLScreen from './src/screens/MLScreen'
import WhatsAppScreen from './src/screens/WhatsAppScreen'
import { colors, fonts, radius, spacing } from './src/theme/tokens'

type TabKey = 'checkin' | 'score' | 'alerts' | 'profile'

function TabIcon({ tab, active }: { tab: TabKey; active: boolean }) {
  const tint = active ? colors.green[800] : colors.gray[400]

  if (tab === 'checkin') {
    return (
      <View style={styles.iconHeartWrap}>
        <Text style={[styles.iconHeart, { color: tint }]}>♥</Text>
      </View>
    )
  }

  if (tab === 'score') {
    return (
      <View style={styles.iconBars}>
        {[8, 14, 11].map((height, index) => (
          <View key={index} style={[styles.iconBar, { height, backgroundColor: tint }]} />
        ))}
      </View>
    )
  }

  if (tab === 'alerts') {
    return (
      <View style={styles.iconBellWrap}>
        <View style={[styles.iconBell, { borderColor: tint }]} />
        <View style={[styles.iconBellClapper, { backgroundColor: tint }]} />
      </View>
    )
  }

  return (
    <View style={[styles.iconProfile, { borderColor: tint }]}>
      <View style={[styles.iconProfileHead, { backgroundColor: tint }]} />
      <View style={[styles.iconProfileBody, { backgroundColor: tint }]} />
    </View>
  )
}

function ProfileScreen() {
  return (
    <View style={styles.profileScreen}>
      <View style={styles.profileCard}>
        <View style={styles.profileAvatar}>
          <Text style={styles.profileAvatarText}>LB</Text>
        </View>
        <Text style={styles.profileName}>Luca Bianchi</Text>
        <Text style={styles.profileRole}>Centrocampista · Prima Squadra</Text>
      </View>
      <View style={styles.profilePanel}>
        <Text style={styles.profileSectionTitle}>Stato account</Text>
        <Text style={styles.profileMetric}>Check-in streak: 12 giorni</Text>
        <Text style={styles.profileMetric}>Notifiche WhatsApp: attive</Text>
        <Text style={styles.profileMetric}>Ultimo report ML: oggi 08:12</Text>
      </View>
    </View>
  )
}

export default function App() {
  const [tab, setTab] = useState<TabKey>('checkin')

  return (
    <SafeAreaView style={styles.safeArea}>
      <StatusBar barStyle="light-content" backgroundColor={colors.green[600]} />
      <View style={styles.container}>
        <View style={styles.content}>
          {tab === 'checkin' ? <CheckInScreen onOpenML={() => setTab('score')} /> : null}
          {tab === 'score' ? <MLScreen /> : null}
          {tab === 'alerts' ? <WhatsAppScreen /> : null}
          {tab === 'profile' ? <ProfileScreen /> : null}
        </View>
        <View style={styles.bottomNav}>
          {[
            ['checkin', 'Check-in'],
            ['score', 'Il mio score'],
            ['alerts', 'Alert'],
            ['profile', 'Profilo'],
          ].map(([key, label, icon]) => {
            const active = tab === key
            return (
              <TouchableOpacity key={key} style={styles.bottomItem} onPress={() => setTab(key as TabKey)}>
                <TabIcon tab={key as TabKey} active={active} />
                <Text style={[styles.bottomLabel, active && styles.bottomActive]}>{label}</Text>
              </TouchableOpacity>
            )
          })}
        </View>
      </View>
    </SafeAreaView>
  )
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: colors.green[600],
  },
  container: {
    flex: 1,
    backgroundColor: colors.gray[50],
  },
  content: {
    flex: 1,
  },
  bottomNav: {
    flexDirection: 'row',
    justifyContent: 'space-around',
    borderTopWidth: 1,
    borderTopColor: colors.gray[200],
    backgroundColor: '#fff',
    paddingVertical: spacing.sm,
  },
  bottomItem: {
    alignItems: 'center',
    gap: 4,
    minWidth: 66,
  },
  bottomLabel: {
    color: colors.gray[400],
    fontFamily: fonts.display,
    fontSize: 11,
  },
  bottomActive: {
    color: colors.green[800],
  },
  iconHeartWrap: {
    height: 18,
    justifyContent: 'center',
  },
  iconHeart: {
    fontSize: 13,
  },
  iconBars: {
    height: 18,
    width: 18,
    flexDirection: 'row',
    alignItems: 'flex-end',
    justifyContent: 'space-between',
  },
  iconBar: {
    width: 4,
    borderRadius: radius.sm,
  },
  iconBellWrap: {
    width: 18,
    height: 18,
    alignItems: 'center',
    justifyContent: 'flex-end',
  },
  iconBell: {
    width: 12,
    height: 11,
    borderWidth: 1.6,
    borderTopLeftRadius: 7,
    borderTopRightRadius: 7,
    borderBottomLeftRadius: 4,
    borderBottomRightRadius: 4,
    borderBottomWidth: 0,
  },
  iconBellClapper: {
    width: 4,
    height: 4,
    borderRadius: radius.full,
    marginTop: 1,
  },
  iconProfile: {
    width: 18,
    height: 18,
    alignItems: 'center',
    justifyContent: 'center',
  },
  iconProfileHead: {
    width: 6,
    height: 6,
    borderRadius: radius.full,
  },
  iconProfileBody: {
    width: 12,
    height: 5,
    borderRadius: radius.pill,
    marginTop: 2,
  },
  profileScreen: {
    flex: 1,
    padding: spacing.xxl,
    gap: spacing.lg,
    backgroundColor: colors.gray[50],
  },
  profileCard: {
    backgroundColor: '#fff',
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.gray[200],
    padding: spacing.xl,
    alignItems: 'center',
  },
  profileAvatar: {
    width: 68,
    height: 68,
    borderRadius: radius.full,
    backgroundColor: colors.green[50],
    alignItems: 'center',
    justifyContent: 'center',
  },
  profileAvatarText: {
    color: colors.green[600],
    fontFamily: fonts.display,
    fontSize: 20,
    fontWeight: '700',
  },
  profileName: {
    marginTop: spacing.md,
    color: colors.gray[900],
    fontFamily: fonts.display,
    fontSize: 20,
    fontWeight: '600',
  },
  profileRole: {
    marginTop: 4,
    color: colors.gray[400],
    fontFamily: fonts.display,
    fontSize: 12,
  },
  profilePanel: {
    backgroundColor: '#fff',
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.gray[200],
    padding: spacing.lg,
    gap: spacing.sm,
  },
  profileSectionTitle: {
    color: colors.gray[900],
    fontFamily: fonts.display,
    fontSize: 14,
    fontWeight: '600',
  },
  profileMetric: {
    color: colors.gray[600],
    fontFamily: fonts.display,
    fontSize: 13,
  },
})
