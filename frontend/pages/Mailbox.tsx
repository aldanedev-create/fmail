import { router, useForm } from '@inertiajs/react'
import type { ChangeEvent, FormEvent } from 'react'
import type { Counts, Label, Message } from '@/types/domain'
import type { SharedProps } from '@/types/inertia'
import { Sidebar } from '@/components/Sidebar'
import { MessageList } from '@/components/MessageList'
import { useWebSocket } from '@/hooks/useWebSocket'

interface MailboxProps extends SharedProps {
  me: string
  folder: string
  messages: Message[]
  page: number
  total: number
  per_page: number
  search: string
  counts: Counts
  labels: Label[]
  ws_token?: string
}

export default function Mailbox({
  me, folder, messages, page, total, per_page, search, counts, labels, ws_token, flash, errors,
}: MailboxProps) {
  useWebSocket(ws_token)
  const compose = useForm<{ to: string; subject: string; body: string }>({ to: '', subject: '', body: '' })

  const field = (key: 'to' | 'subject' | 'body') => ({
    'aria-label': key,
    placeholder: key,
    value: compose.data[key],
    onChange: (e: ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) =>
      compose.setData(key, e.target.value),
  })

  const onSearch = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    const input = (e.currentTarget.elements.namedItem('q') as HTMLInputElement | null)
    const q = input?.value ?? ''
    router.visit(`/?folder=${folder}${q ? `&q=${encodeURIComponent(q)}` : ''}`)
  }

  return (
    <div>
      <p>{me} <button onClick={() => router.post('/logout')}>Sign out</button></p>
      <Sidebar folder={folder} counts={counts} labels={labels} />

      <form onSubmit={onSearch}>
        <input name="q" aria-label="Search" defaultValue={search} />
        <button>Search</button>
      </form>

      {flash.success && <p role="status" data-testid="flash">{flash.success}</p>}

      <form
        onSubmit={e => {
          e.preventDefault()
          compose.post('/messages', {
            onSuccess: p => { if (!p.props.errors.to) compose.reset() },
          })
        }}
      >
        <input {...field('to')} />
        {errors.to && <p role="alert">{errors.to}</p>}
        <input {...field('subject')} />
        <textarea {...field('body')} />
        <button disabled={compose.processing}>Send</button>
      </form>

      <MessageList
        messages={messages}
        folder={folder}
        search={search}
        page={page}
        total={total}
        perPage={per_page}
      />
    </div>
  )
}
