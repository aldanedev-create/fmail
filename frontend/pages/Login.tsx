import { router, useForm } from '@inertiajs/react'
import { Mail } from 'lucide-react'
import type { ChangeEvent } from 'react'
import type { SharedProps } from '@/types/inertia'

type Props = Pick<SharedProps, 'errors'>

export default function Login({ errors }: Props) {
  const form = useForm<{ email: string; password: string }>({ email: '', password: '' })
  const field = (key: 'email' | 'password') => ({
    value: form.data[key],
    onChange: (e: ChangeEvent<HTMLInputElement>) => form.setData(key, e.target.value),
  })
  return (
    <div className="gm-login">
      <div className="gm-login-card">
        <div className="gm-login-logo">
          <Mail size={32} /> <span>fmail</span>
        </div>
        <h1 className="gm-login-title">Sign in</h1>
        <form onSubmit={e => { e.preventDefault(); form.post('/login') }}>
          {errors.email && <div role="alert" className="gm-login-error">{errors.email}</div>}
          <input
            type="email" aria-label="Email" className="gm-login-input"
            placeholder="Email" autoComplete="username" {...field('email')}
          />
          <input
            type="password" aria-label="Password" className="gm-login-input"
            placeholder="Password" autoComplete="current-password" {...field('password')}
          />
          <div className="gm-login-actions">
            <button
              type="button" className="gm-btn gm-btn-ghost"
              onClick={() => form.post('/register')}
            >
              Create account
            </button>
            <button className="gm-btn gm-btn-primary" disabled={form.processing}>
              Sign in
            </button>
          </div>
        </form>
        <div className="gm-login-demo">
          <span>Just looking?</span>
          <button
            type="button"
            className="gm-btn gm-btn-primary gm-btn-wide"
            onClick={() => router.post('/demo-login')}
          >
            Try the demo
          </button>
        </div>
      </div>
    </div>
  )
}
