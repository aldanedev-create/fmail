export interface SharedProps {
  flash: { success?: string; error?: string }
  errors: Record<string, string>
}
