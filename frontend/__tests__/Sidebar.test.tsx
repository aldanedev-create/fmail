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

  it('marks active folder', () => {
    renderWithInertia(<Sidebar folder="sent" counts={countsFixture} />)
    const link = screen.getByRole('link', { name: /sent/i })
    expect(link).toHaveAttribute('aria-current', 'page')
  })

  it('renders labels when provided', () => {
    renderWithInertia(
      <Sidebar
        folder="inbox"
        counts={countsFixture}
        labels={[{ id: 1, name: 'Important', color: '#f00' }]}
      />,
    )
    expect(screen.getByText('Important')).toBeInTheDocument()
  })
})
