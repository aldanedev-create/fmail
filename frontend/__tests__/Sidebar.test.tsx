import { describe, it, expect } from 'vitest'
import { screen } from '@testing-library/react'
import { renderWithInertia } from './test-utils'
import { countsFixture } from './fixtures'
import { Sidebar } from '@/components/Sidebar'

describe('Sidebar', () => {
  it('renders folder links with counts', () => {
    renderWithInertia(<Sidebar folder="inbox" counts={countsFixture} />)
    expect(screen.getByRole('link', { name: /inbox/i })).toBeInTheDocument()
    expect(screen.getByTestId('count-inbox')).toHaveTextContent('3')
    expect(screen.getByTestId('count-starred')).toHaveTextContent('1')
    expect(screen.getByTestId('count-sent')).toHaveTextContent('2')
    expect(screen.getByTestId('count-trash')).toHaveTextContent('0')
  })

  it('renders Important, All Mail, and Spam links', () => {
    renderWithInertia(<Sidebar folder="inbox" counts={countsFixture} />)
    expect(screen.getByRole('link', { name: /^Important/ })).toHaveAttribute('href', '/?folder=important')
    expect(screen.getByRole('link', { name: /All Mail/ })).toHaveAttribute('href', '/?folder=all')
    expect(screen.getByRole('link', { name: /^Spam/ })).toHaveAttribute('href', '/?folder=spam')
  })

  it('renders Important, All Mail, and Spam links', () => {
    renderWithInertia(<Sidebar folder="inbox" counts={countsFixture} />)
    expect(screen.getByRole('link', { name: /^Important/i })).toHaveAttribute('href', '/?folder=important')
    expect(screen.getByRole('link', { name: /All Mail/i })).toHaveAttribute('href', '/?folder=all')
    expect(screen.getByRole('link', { name: /^Spam/i })).toHaveAttribute('href', '/?folder=spam')
  })

  it('marks active folder', () => {
    renderWithInertia(<Sidebar folder="sent" counts={countsFixture} />)
    const link = screen.getByRole('link', { name: /sent/i })
    expect(link).toHaveAttribute('aria-current', 'page')
  })

  it('renders a Compose link', () => {
    renderWithInertia(<Sidebar folder="inbox" counts={countsFixture} />)
    const compose = screen.getByRole('link', { name: /compose/i })
    expect(compose).toHaveAttribute('href', '/compose')
  })

  it('renders a Settings link', () => {
    renderWithInertia(<Sidebar folder="inbox" counts={countsFixture} />)
    const settings = screen.getByRole('link', { name: /settings/i })
    expect(settings).toHaveAttribute('href', '/settings')
  })

  it('renders a Manage labels link', () => {
    renderWithInertia(<Sidebar folder="inbox" counts={countsFixture} />)
    const manage = screen.getByRole('link', { name: /manage labels/i })
    expect(manage).toHaveAttribute('href', '/labels')
  })

  it('renders team inboxes when provided', () => {
    renderWithInertia(
      <Sidebar
        folder="inbox"
        counts={countsFixture}
        teams={[{ id: 1, slug: 'support', name: 'Support', role: 'owner' }]}
      />,
    )
    const link = screen.getByRole('link', { name: /^Support/ })
    expect(link).toHaveAttribute('href', '/?team=support')
  })

  it('highlights the active team', () => {
    renderWithInertia(
      <Sidebar
        folder="team"
        counts={countsFixture}
        teams={[{ id: 1, slug: 'support', name: 'Support', role: 'owner' }]}
        activeTeamSlug="support"
      />,
    )
    const link = screen.getByRole('link', { name: /^Support/ })
    expect(link).toHaveAttribute('aria-current', 'page')
  })

  it('renders labels as links', () => {
    renderWithInertia(
      <Sidebar
        folder="inbox"
        counts={countsFixture}
        labels={[{ id: 1, name: 'Work', color: '#f00' }]}
      />,
    )
    const link = screen.getByRole('link', { name: /Work/i })
    expect(link).toHaveAttribute('href', '/?label=1')
  })

  it('marks active label', () => {
    renderWithInertia(
      <Sidebar
        folder="inbox"
        counts={countsFixture}
        labels={[{ id: 1, name: 'Work', color: '#00f' }]}
        activeLabelId={1}
      />,
    )
    const link = screen.getByRole('link', { name: /Work/i })
    expect(link).toHaveAttribute('aria-current', 'page')
  })

  it('shows new-label form when + is clicked', async () => {
    const user = (await import('@testing-library/user-event')).default
    renderWithInertia(<Sidebar folder="inbox" counts={countsFixture} />)
    await user.click(screen.getByLabelText('New label'))
    expect(screen.getByLabelText('Label name')).toBeInTheDocument()
  })
})
