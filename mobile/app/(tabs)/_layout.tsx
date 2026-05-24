import { Tabs } from 'expo-router'
import { Text } from 'react-native'

import { colors } from '../../src/theme/tokens'

function TabGlyph({ label, color }: { label: string; color: string }) {
  return <Text style={{ color, fontSize: 10, fontWeight: '700' }}>{label}</Text>
}

export default function TabsLayout() {
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: colors.green[700],
        tabBarInactiveTintColor: colors.gray[400],
        tabBarStyle: {
          borderTopColor: colors.gray[200],
          height: 72,
          paddingTop: 8,
          paddingBottom: 8,
        },
        tabBarLabelStyle: {
          fontSize: 11,
          fontWeight: '600',
        },
      }}
    >
      <Tabs.Screen
        name="dashboard"
        options={{
          title: 'Home',
          tabBarIcon: ({ color }) => <TabGlyph label="HM" color={color} />,
        }}
      />
      <Tabs.Screen
        name="players"
        options={{
          title: 'Giocatori',
          tabBarIcon: ({ color }) => <TabGlyph label="PL" color={color} />,
        }}
      />
      <Tabs.Screen
        name="check-in"
        options={{
          title: 'Wellness',
          tabBarIcon: ({ color }) => <TabGlyph label="IN" color={color} />,
        }}
      />
      <Tabs.Screen
        name="alerts"
        options={{
          title: 'Alert',
          tabBarIcon: ({ color }) => <TabGlyph label="AL" color={color} />,
        }}
      />
      <Tabs.Screen
        name="profile"
        options={{
          title: 'Piattaforma',
          tabBarIcon: ({ color }) => <TabGlyph label="ME" color={color} />,
        }}
      />
    </Tabs>
  )
}
