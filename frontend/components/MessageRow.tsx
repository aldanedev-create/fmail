import { router } from '@inertiajs/react'
import type { Message } from '@/types/domain'

interface Props {
  message: Message
  folder: string
}

export function MessageRow({ message, folder }: Props) {
  const act = (action: string) => router.post(`/messages/${message.id}/${action}?folder=${folder}`)
  const href = folder === 'draft'
    ? `/compose?draft=${message.id}`
    : `/threads/${message.thread_id ?? message.id}`
  return (
    <li data-testid={`message-${message.id}`} className="list-group-item d-flex align-items-center gap-2">
      <button
        aria-label={message.starred ? 'Unstar' : 'Star'}
        className="btn btn-sm btn-link p-0 text-decoration-none"
        onClick={() => act('star')}
      >
        {message.starred ? '★' : '☆'}
      </button>
      <a
        href={href}
        className={`text-decoration-none flex-grow-1 text-truncate ${message.read ? '' : 'fw-bold'}`}
      >
        {message.subject}
      </a>
      <span className="text-muted small text-nowrap">({message.sender})</span>
      {message.labels.map(l => (
        <span key={l.id} className="badge" style={{ backgroundColor: l.color }}>{l.name}</span>
      ))}
      {message.attachments.length > 0 && <span title="Has attachments">📎</span>}
      {message.status === 'failed' && <span className="badge bg-danger">failed</span>}
      {message.status === 'failed' && <span className="badge bg-danger">failed</span>}
      <button className="btn btn-sm btn-link text-danger p-0" onClick={() => act('trash')}>Delete</button>
    </li>
  )
}
