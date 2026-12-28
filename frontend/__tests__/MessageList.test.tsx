import { describe, it, expect } from 'vitest'
import { screen } from '@testing-library/react'
import { renderWithInertia } from './test-utils'
import { messageFixture } from './fixtures'
import { MessageList } from '@/components/MessageList'

describe('MessageList', () => {
  it('shows empty state', () => {
    renderWithInertia(
      <MessageList messages={[]} folder="inbox" search="" page={1} total={0} perPage={50} />,
    )
    expect(screen.getByRole('status')).toHaveTextContent(/no messages/i)
  })

  it('renders messages', () => {
    renderWithInertia(
      <MessageList messages={[messageFixture]} folder="inbox" search="" page={1} total={1} perPage={50} />,
    )
    expect(screen.getByTestId('message-1')).toBeInTheDocument()
  })

  it('renders pagination when total > perPage', () => {
    renderWithInertia(
      <MessageList messages={[messageFixture]} folder="inbox" search="" page={1} total={120} perPage={50} />,
    )
    expect(screen.getByTestId('page-info')).toHaveTextContent('1 / 3')
    expect(screen.getByRole('link', { name: /next/i })).toBeInTheDocument()
  })
})
