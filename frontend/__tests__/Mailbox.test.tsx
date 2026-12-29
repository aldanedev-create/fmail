import { describe, it, expect } from 'vitest'
import { screen } from '@testing-library/react'
import { router } from '@inertiajs/react'
import { renderWithInertia } from './test-utils'
import { messageFixture, mailboxProps } from './fixtures'
import Mailbox from '@/pages/Mailbox'

describe('Mailbox', () => {
  it('renders sidebar folders', () => {
    renderWithInertia(<Mailbox {...mailboxProps} />)
    expect(screen.getByRole('link', { name: /inbox/i })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /sent/i })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /trash/i })).toBeInTheDocument()
  })

  it('renders message list', () => {
    renderWithInertia(
      <Mailbox {...mailboxProps} messages={[messageFixture]} total={1} />,
    )
    expect(screen.getByText(/Hello/)).toBeInTheDocument()
    expect(screen.getByText(/a@example.com/)).toBeInTheDocument()
  })

  it('reloads messages on new_mail websocket event', () => {
    const instances: Array<{ url: string; onmessage: ((ev: { data: string }) => void) | null }> = []
    // @ts-expect-error test shim for jsdom
    global.WebSocket = class {
      url: string
      onmessage: ((ev: { data: string }) => void) | null = null
      constructor(url: string) {
        this.url = url
        instances.push(this)
      }
      close() {}
    }
    renderWithInertia(<Mailbox {...mailboxProps} ws_token="tok" />)
    expect(instances.length).toBe(1)
    const first = instances[0]
    if (!first) throw new Error('WebSocket was not constructed')
    expect(first.url).toContain('/ws/mail?token=tok')
    first.onmessage?.({ data: JSON.stringify({ type: 'new_mail', count: 1 }) })
    expect(router.reload).toHaveBeenCalledWith({ only: ['messages', 'counts'] })
  })

  it('shows flash success message', () => {
    renderWithInertia(<Mailbox {...mailboxProps} flash={{ success: 'Message sent' }} />)
    expect(screen.getByTestId('flash')).toHaveTextContent('Message sent')
  })
})
