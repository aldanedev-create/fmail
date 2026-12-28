import DOMPurify from 'dompurify'
import type { Counts, Label, Message, ThreadSummary } from '@/types/domain'
import type { SharedProps } from '@/types/inertia'
import { Sidebar } from '@/components/Sidebar'

interface ThreadProps extends SharedProps {
  me: string
  thread: ThreadSummary
  messages: Message[]
  counts: Counts
  labels: Label[]
  folder: string
}

export default function Thread({ me, thread, messages, counts, labels }: ThreadProps) {
  return (
    <div>
      <p>{me}</p>
      <Sidebar folder="inbox" counts={counts} labels={labels} />
      <h1>{thread.subject}</h1>
      <ol aria-label="Thread messages">
        {messages.map(m => (
          <li key={m.id} data-testid={`thread-message-${m.id}`}>
            <p><strong>{m.sender}</strong> → {m.recipient}</p>
            {m.body_html
              ? <div dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(m.body_html) }} />
              : <p>{m.body}</p>}
            {m.attachments.length > 0 && (
              <ul aria-label="Attachments">
                {m.attachments.map(a => (
                  <li key={a.id}>
                    <a href={`/attachments/${a.id}`}>{a.filename}</a> ({a.size} bytes)
                  </li>
                ))}
              </ul>
            )}
          </li>
        ))}
      </ol>
    </div>
  )
}
