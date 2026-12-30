import { describe, it, expect } from 'vitest'
import { screen, within } from '@testing-library/react'
import { renderWithInertia } from './test-utils'
import { countsFixture } from './fixtures'
import Labels from '@/pages/Labels'

const baseProps = {
  me: 'me@example.com',
  folder: 'labels',
  counts: countsFixture,
  labels: [
    { id: 1, name: 'Work', color: '#00f', message_count: 5 },
    { id: 2, name: 'Personal', color: '#0f0', message_count: 2 },
  ],
  flash: {},
  errors: {},
}

describe('Labels', () => {
  it('renders the page heading', () => {
    renderWithInertia(<Labels {...baseProps} />)
    expect(screen.getByRole('heading', { name: 'Labels' })).toBeInTheDocument()
  })

  it('renders each label with its message count', () => {
    renderWithInertia(<Labels {...baseProps} />)
    const list = screen.getByRole('list', { name: /labels list/i })
    expect(within(list).getByText('Work')).toBeInTheDocument()
    expect(within(list).getByText('(5 messages)')).toBeInTheDocument()
    expect(within(list).getByText('Personal')).toBeInTheDocument()
    expect(within(list).getByText('(2 messages)')).toBeInTheDocument()
  })

  it('shows empty state when no labels', () => {
    renderWithInertia(<Labels {...baseProps} labels={[]} />)
    expect(screen.getByRole('status')).toHaveTextContent(/no labels/i)
  })

  it('has a New label button', () => {
    renderWithInertia(<Labels {...baseProps} />)
    const page = screen.getByTestId('labels-page')
    expect(within(page).getByRole('button', { name: /new label/i })).toBeInTheDocument()
  })

  it('has edit and delete buttons per label', () => {
    renderWithInertia(<Labels {...baseProps} />)
    const page = screen.getByTestId('labels-page')
    expect(within(page).getByRole('button', { name: /edit work/i })).toBeInTheDocument()
    expect(within(page).getByRole('button', { name: /delete work/i })).toBeInTheDocument()
  })
})
