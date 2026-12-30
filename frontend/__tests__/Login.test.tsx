import { describe, it, expect } from 'vitest'
import { screen } from '@testing-library/react'
import { renderWithInertia } from './test-utils'
import Login from '@/pages/Login'

import { router } from '@inertiajs/react'
import userEvent from '@testing-library/user-event'

describe('Login', () => {
  it('renders the sign in heading', () => {
    renderWithInertia(<Login errors={{}} />)
    expect(screen.getByRole('heading', { name: /sign in/i })).toBeInTheDocument()
  })

  it('renders a Try the demo button that posts to /demo-login', async () => {
    renderWithInertia(<Login errors={{}} />)
    const btn = screen.getByRole('button', { name: /try the demo/i })
    await userEvent.click(btn)
    expect(router.post).toHaveBeenCalledWith('/demo-login')
  })
})
