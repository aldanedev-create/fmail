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
    <form onSubmit={e => { e.preventDefault(); form.post('/login') }}>
      <h1>Sign in</h1>
      {errors.email && <p role="alert">{errors.email}</p>}
      <input type="email" aria-label="Email" {...field('email')} />
      <input type="password" aria-label="Password" {...field('password')} />
      <button disabled={form.processing}>Sign in</button>
      <button type="button" onClick={() => form.post('/register')}>Create account</button>
    </form>
  )
}
