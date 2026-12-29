import { describe, it, expect } from 'vitest'
import { screen, within } from '@testing-library/react'
import { renderWithInertia } from './test-utils'
import { messageFixture, mailboxProps } from './fixtures'
import Thread from '@/pages/Thread'

const baseProps = {
  me: 'me@example.com',
  thread: { id: 1, subject: 'Hello' },
  messages: [messageFixture],
  counts: mailboxProps.counts,
  labels: [],
  folder: 'thread',
  flash: {},
  errors: {},
}

describe('Thread', () => {
  it('renders the thread subject as heading', () => {
    renderWithInertia(<Thread {...baseProps} />)
    expect(screen.getByRole('heading', { name: 'Hello' })).toBeInTheDocument()
  })

  it('renders each message with sender/recipient', () => {
    renderWithInertia(<Thread {...baseProps} />)
    const card = screen.getByTestId('thread-message-1')
    expect(card).toBeInTheDocument()
    expect(within(card).getByText(/a@example.com/)).toBeInTheDocument()
    expect(within(card).getByText(/me@example.com/)).toBeInTheDocument()
  })

  it('sanitizes body_html', () => {
    const dirty = { ...messageFixture, body_html: '<p>ok</p><script>alert(1)</script>' }
    renderWithInertia(<Thread {...baseProps} messages={[dirty]} />)
    expect(screen.queryByText(/alert/)).not.toBeInTheDocument()
  })

  it('renders Reply and Forward links', () => {
    renderWithInertia(<Thread {...baseProps} />)
    expect(screen.getByRole('link', { name: /^reply$/i })).toHaveAttribute('href', '/compose?reply=1')
    expect(screen.getByRole('link', { name: /^forward$/i })).toHaveAttribute('href', '/compose?forward=1')
  })

  it('renders attachments with download links', () => {
    const withAtt = {
      ...messageFixture,
      attachments: [{ id: 7, filename: 'invoice.pdf', content_type: 'application/pdf', size: 1024 }],
    }
    renderWithInertia(<Thread {...baseProps} messages={[withAtt]} />)
    const link = screen.getByRole('link', { name: /invoice\.pdf/ })
    expect(link).toHaveAttribute('href', '/attachments/7')
  })
})
