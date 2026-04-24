import { useState } from 'react'
import { SafeAreaView, StatusBar, StyleSheet, Text, TouchableOpacity, View } from 'react-native'
import CheckInScreen from './src/screens/CheckInScreen'
import MLScreen from './src/screens/MLScreen'
import WhatsAppScreen from './src/screens/WhatsAppScreen'
import { colors, fonts, spacing } from './src/theme/tokens'

type TabKey = 'checkin' | 'score' | 'alerts' | 'profile'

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
          {tab === 'profile' ? <MLScreen /> : null}
        </View>
        <View style={styles.bottomNav}>
          {[
            ['checkin', 'Check-in', '♥'],
            ['score', 'Il mio score', '▦'],
            ['alerts', 'Alert', '◔'],
            ['profile', 'Profilo', '◉'],
          ].map(([key, label, icon]) => {
            const active = tab === key
            return (
              <TouchableOpacity key={key} style={styles.bottomItem} onPress={() => setTab(key as TabKey)}>
                <Text style={[styles.bottomIcon, active && styles.bottomActive]}>{icon}</Text>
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
  },
  bottomIcon: {
    color: colors.gray[400],
    fontSize: 14,
  },
  bottomLabel: {
    color: colors.gray[400],
    fontFamily: fonts.display,
    fontSize: 11,
  },
  bottomActive: {
    color: colors.green[800],
  },
})
