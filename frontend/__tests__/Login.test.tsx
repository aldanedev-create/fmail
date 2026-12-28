import { describe, it, expect } from 'vitest'
import { screen } from '@testing-library/react'
import { renderWithInertia } from './test-utils'
import Login from '@/pages/Login'

describe('Login', () => {
  it('renders the sign in heading', () => {
    renderWithInertia(<Login errors={{}} />)
    expect(screen.getByRole('heading', { name: /sign in/i })).toBeInTheDocument()
  })
})
