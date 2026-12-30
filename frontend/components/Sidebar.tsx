import { Link, useForm } from '@inertiajs/react'
import { Inbox, Star, Send, FileText, Trash2, Pencil, Plus, Flag, AlertTriangle, Mail, Settings as SettingsIcon, Users } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import type { Counts, Label, TeamSummary } from '@/types/domain'

interface Props {
  folder: string
  counts: Counts
  labels?: Label[]
  activeLabelId?: number | null
  teams?: TeamSummary[]
  activeTeamSlug?: string | null
}

const FOLDERS = ['inbox', 'starred', 'important', 'sent', 'draft', 'spam', 'trash'] as const
type Folder = (typeof FOLDERS)[number]

const FOLDER_META: Record<Folder, { label: string; Icon: typeof Inbox }> = {
  inbox: { label: 'Inbox', Icon: Inbox },
  starred: { label: 'Starred', Icon: Star },
  important: { label: 'Important', Icon: Flag },
  sent: { label: 'Sent', Icon: Send },
  draft: { label: 'Drafts', Icon: FileText },
  spam: { label: 'Spam', Icon: AlertTriangle },
  trash: { label: 'Trash', Icon: Trash2 },
}

export function Sidebar({
  folder, counts, labels = [], activeLabelId = null, teams = [], activeTeamSlug = null,
}: Props) {
  const [showNew, setShowNew] = useState(false)
  const form = useForm<{ name: string; color: string }>({ name: '', color: '#1a73e8' })

  const submitLabel = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    form.post('/labels', {
      onSuccess: () => { form.reset(); setShowNew(false) },
    })
  }

  return (
    <aside aria-label="Mailbox folders">
      <Link href="/compose" className="gm-compose-btn">
        <Pencil size={18} /> <span>Compose</span>
      </Link>

      <nav className="gm-nav">
        <ul>
          {FOLDERS.map((f, i) => {
            const { label, Icon } = FOLDER_META[f]
            const isActive = folder === f && activeLabelId === null && activeTeamSlug === null
            return (
              <li key={f}>
                <Link
                  href={`/?folder=${f}`}
                  className={`gm-nav-item ${isActive ? 'gm-nav-item--active' : ''}`}
                  aria-current={isActive ? 'page' : undefined}
                >
                  <Icon size={18} />
                  <span className="gm-nav-label">{label}</span>
                  <span data-testid={`count-${f}`} className="gm-nav-count">{counts[f] || ''}</span>
                </Link>
                {i === 4 && (
                  <Link
                    href="/?folder=all"
                    className={`gm-nav-item ${folder === 'all' ? 'gm-nav-item--active' : ''}`}
                    aria-current={folder === 'all' ? 'page' : undefined}
                  >
                    <Mail size={18} />
                    <span className="gm-nav-label">All Mail</span>
                  </Link>
                )}
              </li>
            )
          })}
        </ul>
      </nav>

      {teams.length > 0 && (
        <div className="gm-teams">
          <div className="gm-labels-header">
            <span>Team inboxes</span>
          </div>
          <ul className="gm-nav">
            {teams.map(t => (
              <li key={t.id}>
                <Link
                  href={`/?team=${t.slug}`}
                  className={`gm-nav-item ${activeTeamSlug === t.slug ? 'gm-nav-item--active' : ''}`}
                  aria-current={activeTeamSlug === t.slug ? 'page' : undefined}
                >
                  <Users size={18} />
                  <span className="gm-nav-label">{t.name}</span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="gm-labels">
        <div className="gm-labels-header">
          <span>Labels</span>
          <button type="button" aria-label="New label" onClick={() => setShowNew(v => !v)}>
            <Plus size={16} />
          </button>
        </div>

        {showNew && (
          <form onSubmit={submitLabel} className="gm-label-form">
            <input
              type="text" placeholder="Label name" aria-label="Label name"
              value={form.data.name}
              onChange={e => form.setData('name', e.target.value)}
            />
            <div className="gm-label-form-row">
              <input
                type="color" aria-label="Label color"
                value={form.data.color}
                onChange={e => form.setData('color', e.target.value)}
              />
              <button disabled={form.processing}>Add</button>
            </div>
          </form>
        )}

        {labels.length > 0 ? (
          <ul className="gm-nav">
            {labels.map(l => (
              <li key={l.id}>
                <Link
                  href={`/?label=${l.id}`}
                  className={`gm-nav-item ${activeLabelId === l.id ? 'gm-nav-item--active' : ''}`}
                  aria-current={activeLabelId === l.id ? 'page' : undefined}
                >
                  <span className="gm-label-dot" style={{ backgroundColor: l.color }} aria-hidden="true" />
                  <span className="gm-nav-label">{l.name}</span>
                </Link>
              </li>
            ))}
          </ul>
        ) : (
          <p className="gm-nav-item" style={{ color: 'var(--gm-text-muted)', padding: '8px 26px', fontSize: 13 }}>
            No labels yet.
          </p>
        )}

        <Link href="/labels" className="gm-nav-item" style={{ fontSize: 13 }}>
          <span className="gm-nav-label">Manage labels</span>
        </Link>
      </div>

      <div className="gm-sidebar-footer">
        <Link
          href="/settings"
          className={`gm-nav-item ${folder === 'settings' ? 'gm-nav-item--active' : ''}`}
          aria-current={folder === 'settings' ? 'page' : undefined}
        >
          <SettingsIcon size={18} />
          <span className="gm-nav-label">Settings</span>
        </Link>
      </div>
    </aside>
  )
}
