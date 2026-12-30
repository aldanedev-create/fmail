import { describe, it, expect } from 'vitest'
import { screen, within } from '@testing-library/react'
import { renderWithInertia } from './test-utils'
import { countsFixture } from './fixtures'
import Settings from '@/pages/Settings'

const baseProps = {
  me: 'me@example.com',
  folder: 'settings',
  counts: countsFixture,
  labels: [],
  flash: {},
  errors: {},
  user_settings: { signature_html: '', signature_enabled: false },
  gmail_accounts: [],
  gmail_configured: true,
  teams: [],
  team_members: {},
}

describe('Settings', () => {
  it('renders the page heading', () => {
    renderWithInertia(<Settings {...baseProps} />)
    expect(screen.getByRole('heading', { name: 'Settings' })).toBeInTheDocument()
  })

  it('shows the account email', () => {
    renderWithInertia(<Settings {...baseProps} />)
    const account = screen.getByTestId('settings-account')
    expect(within(account).getByText('me@example.com')).toBeInTheDocument()
  })

  it('renders signature checkbox and editor', () => {
    renderWithInertia(<Settings {...baseProps} />)
    expect(screen.getByRole('checkbox', { name: /append signature/i })).toBeInTheDocument()
    expect(screen.getByTestId('tiptap-editor')).toBeInTheDocument()
  })

  it('renders Save signature button', () => {
    renderWithInertia(<Settings {...baseProps} />)
    expect(screen.getByRole('button', { name: /save signature/i })).toBeInTheDocument()
  })

  it('shows signature enabled state from props', () => {
    renderWithInertia(
      <Settings
        {...baseProps}
        user_settings={{ signature_html: '<p>--Sig</p>', signature_enabled: true }}
      />,
    )
    const checkbox = screen.getByRole('checkbox', { name: /append signature/i }) as HTMLInputElement
    expect(checkbox.checked).toBe(true)
  })

  it('shows Connect Gmail button when no account connected and OAuth configured', () => {
    renderWithInertia(<Settings {...baseProps} />)
    const gmail = screen.getByTestId('settings-gmail')
    const btn = within(gmail).getByRole('button', { name: /connect gmail/i })
    expect(btn).toBeEnabled()
  })

  it('Connect Gmail button is disabled when OAuth is not configured', () => {
    renderWithInertia(<Settings {...baseProps} gmail_configured={false} />)
    const gmail = screen.getByTestId('settings-gmail')
    const btn = within(gmail).getByRole('button', { name: /connect gmail/i })
    expect(btn).toBeDisabled()
  })

  it('shows warning when OAuth is not configured', () => {
    renderWithInertia(<Settings {...baseProps} gmail_configured={false} />)
    expect(screen.getByRole('alert')).toHaveTextContent(/not configured/i)
  })

  it('shows connected Gmail account with disconnect button', () => {
    renderWithInertia(
      <Settings
        {...baseProps}
        gmail_accounts={[{ id: 7, email: 'user@gmail.com', last_sync_at: null }]}
      />,
    )
    const gmail = screen.getByTestId('settings-gmail')
    expect(within(gmail).getByText('user@gmail.com')).toBeInTheDocument()
    expect(within(gmail).getByRole('button', { name: /disconnect/i })).toBeInTheDocument()
    expect(within(gmail).getByRole('button', { name: /sync now/i })).toBeEnabled()
    expect(within(gmail).getByText(/never synced/i)).toBeInTheDocument()
  })

  it('renders teams section with create form', () => {
    renderWithInertia(<Settings {...baseProps} />)
    const section = screen.getByTestId('settings-teams')
    expect(within(section).getByLabelText(/new team name/i)).toBeInTheDocument()
    expect(within(section).getByRole('button', { name: /create team/i })).toBeInTheDocument()
  })

  it('shows teams with their slug and members when present', () => {
    renderWithInertia(
      <Settings
        {...baseProps}
        teams={[{ id: 1, slug: 'support', name: 'Support', role: 'owner' }]}
        team_members={{
          support: [
            { id: 1, email: 'me@example.com', role: 'owner' },
            { id: 2, email: 'ally@example.com', role: 'member' },
          ],
        }}
      />,
    )
    const section = screen.getByTestId('settings-teams')
    expect(within(section).getByText('Support')).toBeInTheDocument()
    expect(within(section).getByText('/support')).toBeInTheDocument()
    expect(within(section).getByText('ally@example.com')).toBeInTheDocument()
  })

  it('shows relative last sync time', () => {
    const oneHourAgo = new Date(Date.now() - 3600 * 1000).toISOString()
    renderWithInertia(
      <Settings
        {...baseProps}
        gmail_accounts={[{ id: 7, email: 'user@gmail.com', last_sync_at: oneHourAgo }]}
      />,
    )
    expect(screen.getByText(/1h ago/i)).toBeInTheDocument()
  })
})
