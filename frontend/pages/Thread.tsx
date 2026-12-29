import DOMPurify from 'dompurify'
import { Link, router } from '@inertiajs/react'
import type { Counts, Label, Message, ThreadSummary } from '@/types/domain'
import type { SharedProps } from '@/types/inertia'
import { Layout } from '@/components/Layout'

interface ThreadProps extends SharedProps {
  me: string
  thread: ThreadSummary
  messages: Message[]
  counts: Counts
  labels: Label[]
  folder: string
}

export default function Thread({ me, thread, messages, counts, labels, flash, folder }: ThreadProps) {
  const lastMsg = messages[messages.length - 1]

  const toggleLabel = (messageId: number, labelId: number, has: boolean) => {
    router.post(`/messages/${messageId}/labels`, {
      label_id: labelId,
      op: has ? 'remove' : 'add',
    })
  }

  return (
    <Layout me={me} folder={folder} counts={counts} labels={labels} flash={flash}>
      <div className="d-flex justify-content-between align-items-center mb-3">
        <h1 className="h4 mb-0">{thread.subject}</h1>
        {lastMsg && (
          <div className="btn-group">
            <Link href={`/compose?reply=${lastMsg.id}`} className="btn btn-outline-secondary btn-sm">Reply</Link>
            <Link href={`/compose?forward=${lastMsg.id}`} className="btn btn-outline-secondary btn-sm">Forward</Link>
          </div>
        )}
      </div>
      <ol aria-label="Thread messages" className="list-unstyled">
        {messages.map(m => (
          <li key={m.id} data-testid={`thread-message-${m.id}`} className="card mb-3">
            <div className="card-body">
              <p className="mb-2 text-muted small"><strong>{m.sender}</strong> → {m.recipient}</p>
              {m.body_html
                ? <div dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(m.body_html) }} />
                : <p>{m.body}</p>}
              {m.attachments.length > 0 && (
                <ul aria-label="Attachments" className="list-inline mt-2 mb-0">
                  {m.attachments.map(a => (
                    <li key={a.id} className="list-inline-item">
                      <a href={`/attachments/${a.id}`} className="btn btn-sm btn-outline-secondary">📎 {a.filename}</a>
                    </li>
                  ))}
                </ul>
              )}
              {labels.length > 0 && (
                <div className="mt-2">
                  <span className="text-muted small me-2">Labels:</span>
                  {labels.map(l => {
                    const has = m.labels.some(ml => ml.id === l.id)
                    return (
                      <button
                        key={l.id}
                        type="button"
                        className={`btn btn-sm me-1 ${has ? 'btn-primary' : 'btn-outline-secondary'}`}
                        onClick={() => toggleLabel(m.id, l.id, has)}
                        aria-pressed={has}
                      >
                        {l.name}
                      </button>
                    )
                  })}
                </div>
              )}
            </div>
          </li>
        ))}
      </ol>
    </Layout>
  )
}
