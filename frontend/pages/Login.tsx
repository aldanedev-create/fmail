import { useForm } from '@inertiajs/react'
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
    <div className="container" style={{ maxWidth: 420, marginTop: '3rem' }}>
      <div className="card shadow-sm">
        <div className="card-body">
          <h1 className="h4 card-title mb-3">Sign in</h1>
          <form onSubmit={e => { e.preventDefault(); form.post('/login') }}>
            {errors.email && <div role="alert" className="alert alert-danger py-2 small">{errors.email}</div>}
            <div className="mb-3">
              <label className="form-label small text-muted">Email</label>
              <input type="email" aria-label="Email" className="form-control" {...field('email')} />
            </div>
            <div className="mb-3">
              <label className="form-label small text-muted">Password</label>
              <input type="password" aria-label="Password" className="form-control" {...field('password')} />
            </div>
            <div className="d-flex justify-content-between align-items-center">
              <button className="btn btn-primary" disabled={form.processing}>Sign in</button>
              <button type="button" className="btn btn-link p-0" onClick={() => form.post('/register')}>
                Create account
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  )
}
