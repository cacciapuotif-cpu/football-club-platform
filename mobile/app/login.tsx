import { Redirect } from 'expo-router'
import { useState } from 'react'
import {
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native'

import { contractRoutes } from '../src/lib/contracts'
import { useSession } from '../src/lib/session'
import { colors, radius, spacing } from '../src/theme/tokens'

export default function LoginScreen() {
  const { isAuthenticated, signIn } = useSession()
  const [email, setEmail] = useState('admin@demo-fc.it')
  const [password, setPassword] = useState('admin123')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  if (isAuthenticated) {
    return <Redirect href="/(tabs)/dashboard" />
  }

  async function handleLogin() {
    setSubmitting(true)
    setError(null)

    try {
      await signIn(email.trim(), password)
    } catch (loginError) {
      const message = loginError instanceof Error ? loginError.message : 'Login failed'
      setError(message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <KeyboardAvoidingView
      style={styles.keyboardContainer}
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}
    >
      <ScrollView
        style={styles.screen}
        contentContainerStyle={styles.content}
        keyboardShouldPersistTaps="handled"
      >
        <View style={styles.hero}>
          <Text style={styles.kicker}>NextGoal Mobile</Text>
          <Text style={styles.title}>Accesso staff con sessione persistente</Text>
          <Text style={styles.subtitle}>
            Il client usa il contratto mobile `{contractRoutes.login}` con refresh automatico e token storage locale.
          </Text>
        </View>

        <View style={styles.card}>
          <Text style={styles.label}>Email</Text>
          <TextInput
            autoCapitalize="none"
            autoComplete="email"
            keyboardType="email-address"
            placeholder="coach@club.com"
            placeholderTextColor={colors.gray[400]}
            style={styles.input}
            value={email}
            onChangeText={setEmail}
          />

          <Text style={styles.label}>Password</Text>
          <TextInput
            autoCapitalize="none"
            autoComplete="password"
            placeholder="Password"
            placeholderTextColor={colors.gray[400]}
            secureTextEntry
            style={styles.input}
            value={password}
            onChangeText={setPassword}
          />

          {error ? <Text style={styles.errorText}>{error}</Text> : null}

          <TouchableOpacity
            accessibilityRole="button"
            disabled={submitting}
            style={[styles.button, submitting ? styles.buttonDisabled : null]}
            onPress={handleLogin}
          >
            {submitting ? (
              <ActivityIndicator color="#ffffff" />
            ) : (
              <Text style={styles.buttonText}>Sign in</Text>
            )}
          </TouchableOpacity>

          <Text style={styles.footnote}>
            I token vengono persistiti sul device e rinnovati da refresh token al riavvio dell&apos;app.
          </Text>
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  )
}

const styles = StyleSheet.create({
  keyboardContainer: {
    flex: 1,
  },
  screen: {
    flex: 1,
    backgroundColor: colors.gray[50],
  },
  content: {
    flexGrow: 1,
    justifyContent: 'flex-start',
    paddingTop: spacing.xxl,
    padding: spacing.xxl,
    gap: spacing.lg,
  },
  hero: {
    gap: spacing.sm,
  },
  kicker: {
    color: colors.green[700],
    fontSize: 12,
    fontWeight: '700',
    letterSpacing: 1,
    textTransform: 'uppercase',
  },
  title: {
    color: colors.gray[900],
    fontSize: 26,
    lineHeight: 32,
    fontWeight: '700',
  },
  subtitle: {
    color: colors.gray[600],
    fontSize: 14,
    lineHeight: 21,
  },
  card: {
    backgroundColor: '#ffffff',
    borderRadius: radius.xl,
    borderWidth: 1,
    borderColor: colors.gray[200],
    padding: spacing.xl,
    gap: spacing.sm,
  },
  label: {
    color: colors.gray[700],
    fontSize: 13,
    fontWeight: '600',
  },
  input: {
    borderWidth: 1,
    borderColor: colors.gray[200],
    borderRadius: radius.lg,
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.md,
    color: colors.gray[900],
    fontSize: 15,
    backgroundColor: colors.gray[50],
  },
  button: {
    marginTop: spacing.sm,
    backgroundColor: colors.green[700],
    borderRadius: radius.lg,
    alignItems: 'center',
    justifyContent: 'center',
    minHeight: 52,
    borderWidth: 1,
    borderColor: colors.green[700],
  },
  buttonDisabled: {
    opacity: 0.75,
  },
  buttonText: {
    color: '#ffffff',
    fontSize: 15,
    fontWeight: '700',
  },
  errorText: {
    color: colors.red[600],
    fontSize: 13,
  },
  footnote: {
    color: colors.gray[500],
    fontSize: 12,
    lineHeight: 18,
  },
})
