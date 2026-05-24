import { Redirect } from 'expo-router'
import { ActivityIndicator, StyleSheet, View } from 'react-native'

import { useSession } from '../src/lib/session'
import { colors } from '../src/theme/tokens'

export default function IndexScreen() {
  const { status, isAuthenticated } = useSession()

  if (status === 'loading') {
    return (
      <View style={styles.loadingScreen}>
        <ActivityIndicator size="large" color={colors.green[700]} />
      </View>
    )
  }

  return <Redirect href={isAuthenticated ? '/(tabs)/dashboard' : '/login'} />
}

const styles = StyleSheet.create({
  loadingScreen: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.gray[50],
  },
})
