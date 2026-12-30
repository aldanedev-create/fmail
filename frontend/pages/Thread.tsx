import DOMPurify from 'dompurify'
import { Link, router } from '@inertiajs/react'
import { ArrowLeft, Reply, Forward, Paperclip, Flag, AlertTriangle } from 'lucide-react'
import type { Counts, Label, Message, TeamSummary, ThreadSummary } from '@/types/domain'
import type { SharedProps } from '@/types/inertia'
import { Layout } from '@/components/Layout'

interface ThreadProps extends SharedProps {
  me: string
  thread: ThreadSummary
  messages: Message[]
  counts: Counts
  labels: Label[]
  folder: string
  team_context?: { slug: string; name: string } | null
  teams?: TeamSummary[]
}

function formatTime(iso: string): string {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return ''
  return d.toLocaleString(undefined, {
    month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit',
  })
}

export default function Thread({ me, thread, messages, counts, labels, flash, folder, team_context, teams = [] }: ThreadProps) {
  const lastMsg = messages[messages.length - 1]
  const inTeam = team_context !== null && team_context !== undefined

  const assignToTeam = (slug: string) => {
    if (!lastMsg) return
    router.post(`/messages/${lastMsg.id}/assign/${slug}`)
  }

  const unassign = () => {
    if (!lastMsg) return
    router.post(`/messages/${lastMsg.id}/unassign`)
  }

  const toggleLabel = (messageId: number, labelId: number, has: boolean) => {
    router.post(`/messages/${messageId}/labels`, {
      label_id: labelId,
      op: has ? 'remove' : 'add',
    })
  }

  const actOnRef = (action: string) => {
    if (!lastMsg) return
    router.post(`/messages/${lastMsg.id}/${action}?folder=inbox`)
  }


  return (
    <Layout me={me} folder={folder} counts={counts} labels={labels} flash={flash} teams={teams}>
      <div className="gm-thread">
        <div className="gm-thread-toolbar">
          <Link href="/" className="gm-icon-btn" aria-label="Back to inbox">
            <ArrowLeft size={20} />
          </Link>
          <h1 className="gm-thread-subject">{thread.subject}</h1>
          {lastMsg && (
            <div className="gm-thread-actions">
              <Link href={`/compose?reply=${lastMsg.id}${inTeam && team_context ? `&team=${team_context.slug}` : ''}`} className="gm-btn">
                <Reply size={16} /> Reply
              </Link>
              <Link href={`/compose?forward=${lastMsg.id}${inTeam && team_context ? `&team=${team_context.slug}` : ''}`} className="gm-btn">
                <Forward size={16} /> Forward
              </Link>
              <button
                type="button"
                className="gm-btn"
                onClick={() => actOnRef('important')}
                aria-pressed={lastMsg.important}
              >
                <Flag size={16} /> {lastMsg.important ? 'Unmark' : 'Mark important'}
              </button>
              {lastMsg.folder === 'spam' ? (
                <button type="button" className="gm-btn" onClick={() => actOnRef('notspam')}>
                  <AlertTriangle size={16} /> Not spam
                </button>
              ) : (
                <button type="button" className="gm-btn" onClick={() => actOnRef('spam')}>
                  <AlertTriangle size={16} /> Report spam
                </button>
              )}
              {teams.length > 0 && (
                inTeam ? (
                  <button type="button" className="gm-btn" onClick={unassign}>
                    Unassign from {team_context?.name}
                  </button>
                ) : (
                  <div className="gm-assign-dropdown">
                    <select
                      aria-label="Assign to team"
                      className="gm-btn"
                      onChange={e => {
                        const slug = e.target.value
                        if (slug) assignToTeam(slug)
                        e.target.value = ''
                      }}
                    >
                      <option value="">Assign to team…</option>
                      {teams.map(t => (
                        <option key={t.id} value={t.slug}>{t.name}</option>
                      ))}
                    </select>
                  </div>
                )
              )}
            </div>
          )}
        </div>

        <ol aria-label="Thread messages" className="gm-thread-list">
          {messages.map(m => (
            <li key={m.id} data-testid={`thread-message-${m.id}`} className="gm-thread-msg">
              <div className="gm-avatar" aria-hidden="true">
                {(m.sender[0] ?? '?').toUpperCase()}
              </div>
              <div className="gm-thread-msg-body">
                <div className="gm-thread-msg-head">
                  <span className="gm-thread-msg-sender">{m.sender}</span>
                  <span className="gm-thread-msg-to">to {m.recipient}</span>
                  <span className="gm-thread-msg-time">{formatTime(m.created_at)}</span>
                </div>
                <div className="gm-thread-msg-content">
                  {m.body_html
                    ? <div dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(m.body_html) }} />
                    : <p>{m.body}</p>}
                </div>
                {m.attachments.length > 0 && (
                  <ul aria-label="Attachments" className="gm-attachments">
                    {m.attachments.map(a => (
                      <li key={a.id}>
                        <a href={`/attachments/${a.id}`} className="gm-attachment">
                          <Paperclip size={14} /> {a.filename}
                        </a>
                      </li>
                    ))}
                  </ul>
                )}
                {labels.length > 0 && (
                  <div className="gm-labels-row">
                    {labels.map(l => {
                      const has = m.labels.some(ml => ml.id === l.id)
                      return (
                        <button
                          key={l.id}
                          type="button"
                          className={`gm-chip-btn ${has ? 'gm-chip-btn--active' : ''}`}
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
      </div>
    </Layout>
  )
}
