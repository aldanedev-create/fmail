import { describe, it, expect, vi } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { router } from '@inertiajs/react'
import { renderWithInertia } from './test-utils'
import { messageFixture } from './fixtures'
import { MessageRow } from '@/components/MessageRow'

describe('MessageRow', () => {
  it('renders sender and subject', () => {
    renderWithInertia(<MessageRow message={messageFixture} folder="inbox" />)
    expect(screen.getByText(/a@example.com/)).toBeInTheDocument()
    expect(screen.getByText(/Hello/)).toBeInTheDocument()
  })

  it('star button posts to /messages/:id/star', async () => {
    renderWithInertia(<MessageRow message={messageFixture} folder="inbox" />)
    await userEvent.click(screen.getByRole('button', { name: /star/i }))
    expect(router.post).toHaveBeenCalledWith('/messages/1/star?folder=inbox')
  })

  it('trash button posts to /messages/:id/trash', async () => {
    renderWithInertia(<MessageRow message={messageFixture} folder="inbox" />)
    await userEvent.click(screen.getByRole('button', { name: /delete/i }))
    expect(router.post).toHaveBeenCalledWith('/messages/1/trash?folder=inbox')
  })

  it('draft folder links to compose', () => {
    renderWithInertia(<MessageRow message={messageFixture} folder="draft" />)
    const link = screen.getByRole('link', { name: /Hello/ })
    expect(link).toHaveAttribute('href', '/compose?draft=1')
  })

  it('renders label chips', () => {
    const labeled = {
      ...messageFixture,
      labels: [{ id: 9, name: 'Important', color: '#f00' }],
    }
    renderWithInertia(<MessageRow message={labeled} folder="inbox" />)
    expect(screen.getByText('Important')).toBeInTheDocument()
  })

  it('shows attachment indicator when attachments exist', () => {
    const withAtt = { ...messageFixture, attachments: [{ id: 1, filename: 'a.txt', content_type: 'text/plain', size: 10 }] }
    renderWithInertia(<MessageRow message={withAtt} folder="inbox" />)
    expect(screen.getByLabelText('Has attachments')).toBeInTheDocument()
  })
})
