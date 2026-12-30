export interface SharedProps {
  flash: { success?: string; error?: string }
  errors: Record<string, string>
}

export interface UserSettingsPayload {
  signature_html: string
  signature_enabled: boolean
}