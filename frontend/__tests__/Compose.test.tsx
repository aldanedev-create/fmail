import { describe, it, expect } from 'vitest'
import { screen } from '@testing-library/react'
import { renderWithInertia } from './test-utils'
import { countsFixture } from './fixtures'
import Compose from '@/pages/Compose'

const baseProps = {
  me: 'me@example.com',
  mode: 'reply' as const,
  prefill: { to: 'a@example.com', subject: 'Re: Hi', body_html: '<p>hi</p>', draft_id: null },
  counts: countsFixture,
  labels: [],
  folder: 'compose',
  flash: {},
  errors: {},
}

describe('Compose', () => {
  it('renders the mode heading', () => {
    renderWithInertia(<Compose {...baseProps} />)
    expect(screen.getByRole('heading', { name: /compose \(reply\)/i })).toBeInTheDocument()
  })

  it('prefills To and Subject', () => {
    renderWithInertia(<Compose {...baseProps} />)
    expect(screen.getByLabelText('To')).toHaveValue('a@example.com')
    expect(screen.getByLabelText('Subject')).toHaveValue('Re: Hi')
  })

  it('renders the editor and dropzone', () => {
    renderWithInertia(<Compose {...baseProps} />)
    expect(screen.getByTestId('tiptap-editor')).toBeInTheDocument()
    expect(screen.getByTestId('dropzone')).toBeInTheDocument()
  })

  it('has Send and Save draft buttons', () => {
    renderWithInertia(<Compose {...baseProps} />)
    expect(screen.getByRole('button', { name: /send/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /save draft/i })).toBeInTheDocument()
  })

  it('displays errors.to when present', () => {
    renderWithInertia(
      <Compose
        {...baseProps}
        errors={{ to: 'No user with that address' }}
      />,
    )
    expect(screen.getByRole('alert')).toHaveTextContent('No user with that address')
  })

  it('renders draft mode with draft_id prefill', () => {
    renderWithInertia(
      <Compose
        {...baseProps}
        mode="draft"
        prefill={{ to: '', subject: 'D', body_html: '<p>d</p>', draft_id: 42 }}
      />,
    )
    expect(screen.getByRole('heading', { name: /compose \(draft\)/i })).toBeInTheDocument()
  })
})
