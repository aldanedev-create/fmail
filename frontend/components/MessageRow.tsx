import { router } from '@inertiajs/react'
import { Star, Trash2, Paperclip, Flag, AlertTriangle } from 'lucide-react'
import type { Message } from '@/types/domain'

interface Props {
  message: Message
  folder: string
}

function formatTime(iso: string): string {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return ''
  const now = new Date()
  const sameYear = d.getFullYear() === now.getFullYear()
  if (sameYear) return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
  return d.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' })
}

export function MessageRow({ message, folder }: Props) {
  const act = (action: string) => router.post(`/messages/${message.id}/${action}?folder=${folder}`)
  const href = folder === 'draft'
    ? `/compose?draft=${message.id}`
    : `/threads/${message.thread_id ?? message.id}`

  const senderLabel = folder === 'sent' ? `To: ${message.recipient}` : message.sender
  const isSpam = folder === 'spam'

  return (
    <li
      data-testid={`message-${message.id}`}
      className={`gm-row ${message.read ? '' : 'gm-row--unread'}`}
    >
      <button
        type="button"
        aria-label={message.starred ? 'Unstar' : 'Star'}
        className={`gm-row-star ${message.starred ? 'gm-row-star--on' : ''}`}
        onClick={() => act('star')}
      >
        <Star size={18} fill={message.starred ? 'currentColor' : 'none'} />
      </button>

      {message.important && (
        <Flag size={14} className="gm-row-icon gm-row-important" aria-label="Important" />
      )}

      <a href={href} className="gm-row-content">
        <span className="gm-row-sender">{senderLabel}</span>
        <span className="gm-row-inner">
          <span className="gm-row-subject">
            {message.subject}
            {message.labels.map(l => (
              <span key={l.id} className="gm-row-chip" style={{ backgroundColor: l.color }}>
                {l.name}
              </span>
            ))}
          </span>
          <span className="gm-row-snippet"> - {message.body.slice(0, 120)}</span>
        </span>
      </a>

      {message.attachments.length > 0 && (
        <Paperclip size={16} className="gm-row-icon" aria-label="Has attachments" />
      )}
      {message.status === 'failed' && (
        <span className="gm-row-chip gm-row-chip--error">failed</span>
      )}

      <span className="gm-row-time">{formatTime(message.created_at)}</span>

      {isSpam ? (
        <button
          type="button" aria-label="Not spam" className="gm-row-action"
          onClick={() => act('notspam')}
        >
          <AlertTriangle size={16} />
        </button>
      ) : (
        <button
          type="button" aria-label="Delete" className="gm-row-action"
          onClick={() => act('trash')}
        >
          <Trash2 size={16} />
        </button>
      )}
    </li>
  )
}
