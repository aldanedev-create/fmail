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
    <li data-testid={`message-${message.id}`}>
      <button aria-label={message.starred ? 'Unstar' : 'Star'} onClick={() => act('star')}>
        {message.starred ? '★' : '☆'}
      </button>
      <a href={href}>
        {message.read ? message.subject : <strong>{message.subject}</strong>}
      </a>
      <span> ({message.sender})</span>
      {message.attachments.length > 0 && <span title="Has attachments"> 📎</span>}
      <button onClick={() => act('trash')}>Delete</button>
    </li>
  )
}
