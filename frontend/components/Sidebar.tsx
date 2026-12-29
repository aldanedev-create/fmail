import { Link, router, useForm } from '@inertiajs/react'
import { useState } from 'react'
import type { Counts, Label } from '@/types/domain'

interface Props {
  folder: string
  counts: Counts
  labels?: Label[]
  activeLabelId?: number | null
}

const FOLDERS = ['inbox', 'starred', 'sent', 'draft', 'trash'] as const

export function Sidebar({ folder, counts, labels = [], activeLabelId = null }: Props) {
  const [showNew, setShowNew] = useState(false)
  const form = useForm<{ name: string; color: string }>({ name: '', color: '#6b7280' })

  const submitLabel = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    form.post('/labels', {
      onSuccess: () => {
        form.reset()
        setShowNew(false)
      },
    })
  }

  return (
    <aside aria-label="Mailbox folders">
      <p className="mb-3">
        <Link href="/compose" className="btn btn-primary w-100">Compose</Link>
      </p>
      <nav>
        <ul className="nav nav-pills flex-column">
          {FOLDERS.map(f => (
            <li key={f} className="nav-item">
              <Link
                href={`/?folder=${f}`}
                className={`nav-link d-flex justify-content-between align-items-center ${folder === f && activeLabelId === null ? 'active' : ''}`}
                aria-current={folder === f && activeLabelId === null ? 'page' : undefined}
              >
                <span className="text-capitalize">{f}</span>
                <span data-testid={`count-${f}`} className="badge bg-secondary rounded-pill">{counts[f]}</span>
              </Link>
            </li>
          ))}
        </ul>
      </nav>

      <div className="mt-4">
        <div className="d-flex justify-content-between align-items-center mb-2">
          <h6 className="text-muted text-uppercase small mb-0">Labels</h6>
          <button
            type="button"
            className="btn btn-sm btn-outline-secondary py-0 px-1"
            onClick={() => setShowNew(v => !v)}
            aria-label="New label"
          >
            +
          </button>
        </div>

        {showNew && (
          <form onSubmit={submitLabel} className="mb-2">
            <input
              className="form-control form-control-sm mb-1"
              placeholder="Label name"
              aria-label="Label name"
              value={form.data.name}
              onChange={e => form.setData('name', e.target.value)}
            />
            <div className="d-flex gap-1">
              <input
                type="color"
                className="form-control form-control-color form-control-sm"
                aria-label="Label color"
                value={form.data.color}
                onChange={e => form.setData('color', e.target.value)}
                style={{ width: 40 }}
              />
              <button className="btn btn-sm btn-primary flex-grow-1" disabled={form.processing}>Add</button>
            </div>
          </form>
        )}

        {labels.length > 0 ? (
          <ul className="nav nav-pills flex-column">
            {labels.map(l => (
              <li key={l.id} className="nav-item">
                <Link
                  href={`/?label=${l.id}`}
                  className={`nav-link py-1 ${activeLabelId === l.id ? 'active' : ''}`}
                  aria-current={activeLabelId === l.id ? 'page' : undefined}
                >
                  <span
                    className="badge me-2"
                    style={{ backgroundColor: l.color }}
                    aria-hidden="true"
                  >
                    &nbsp;
                  </span>
                  {l.name}
                </Link>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-muted small mb-0">No labels yet.</p>
        )}
      </div>
    </aside>
  )
}
