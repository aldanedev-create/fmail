import { router, useForm } from '@inertiajs/react'
import { Plus, Pencil, Trash2, Save, X } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import type { Counts, Label, TeamSummary } from '@/types/domain'
import type { SharedProps } from '@/types/inertia'
import { Layout } from '@/components/Layout'

interface LabelsProps extends SharedProps {
  me: string
  folder: string
  counts: Counts
  labels: Array<Label & { message_count?: number }>
  teams?: TeamSummary[]
}

interface RowProps {
  label: Label & { message_count?: number }
}

function LabelRow({ label }: RowProps) {
  const [editing, setEditing] = useState(false)
  const [name, setName] = useState(label.name)
  const [color, setColor] = useState(label.color)

  const save = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    router.post(`/labels/${label.id}`, { name, color })
  }

  const remove = () => {
    if (window.confirm(`Delete label "${label.name}"? This removes it from all messages.`)) {
      router.post(`/labels/${label.id}/delete`)
    }
  }

  return (
    <li className="gm-label-row" data-testid={`label-row-${label.id}`}>
      {editing ? (
        <form onSubmit={save} className="gm-label-row-edit">
          <input
            type="color"
            aria-label="Label color"
            value={color}
            onChange={e => setColor(e.target.value)}
            className="gm-label-row-color"
          />
          <input
            type="text"
            aria-label="Label name"
            value={name}
            onChange={e => setName(e.target.value)}
            className="gm-label-row-name"
            autoFocus
          />
          <span className="gm-label-row-count">({label.message_count ?? 0} messages)</span>
          <button type="submit" className="gm-icon-btn" aria-label="Save">
            <Save size={16} />
          </button>
          <button
            type="button"
            className="gm-icon-btn"
            aria-label="Cancel"
            onClick={() => {
              setEditing(false)
              setName(label.name)
              setColor(label.color)
            }}
          >
            <X size={16} />
          </button>
        </form>
      ) : (
        <>
          <span className="gm-label-dot" style={{ backgroundColor: label.color }} aria-hidden="true" />
          <span className="gm-label-row-name">{label.name}</span>
          <span className="gm-label-row-count">({label.message_count ?? 0} messages)</span>
          <button
            type="button"
            className="gm-icon-btn"
            aria-label={`Edit ${label.name}`}
            onClick={() => setEditing(true)}
          >
            <Pencil size={16} />
          </button>
          <button
            type="button"
            className="gm-icon-btn gm-icon-btn--danger"
            aria-label={`Delete ${label.name}`}
            onClick={remove}
          >
            <Trash2 size={16} />
          </button>
        </>
      )}
    </li>
  )
}

export default function Labels({ me, folder, counts, labels, flash, teams }: LabelsProps) {
  const [showNew, setShowNew] = useState(false)
  const form = useForm<{ name: string; color: string }>({ name: '', color: '#1a73e8' })

  const submit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    form.post('/labels', {
      onSuccess: () => {
        form.reset()
        setShowNew(false)
      },
    })
  }

  return (
    <Layout me={me} folder={folder} counts={counts} labels={labels} flash={flash} teams={teams}>
      <div className="gm-labels-page" data-testid="labels-page">
        <div className="gm-labels-page-head">
          <h1 className="gm-settings-title">Labels</h1>
          <button
            type="button"
            className="gm-btn gm-btn-primary"
            onClick={() => setShowNew(v => !v)}
          >
            <Plus size={14} /> New label
          </button>
        </div>

        {showNew && (
          <form onSubmit={submit} className="gm-labels-new-form">
            <input
              type="color"
              aria-label="New label color"
              value={form.data.color}
              onChange={e => form.setData('color', e.target.value)}
              className="gm-label-row-color"
            />
            <input
              type="text"
              aria-label="New label name"
              placeholder="Label name"
              value={form.data.name}
              onChange={e => form.setData('name', e.target.value)}
              className="gm-label-row-name"
              autoFocus
            />
            <button className="gm-btn gm-btn-primary" disabled={form.processing}>
              Create
            </button>
            <button
              type="button"
              className="gm-btn"
              onClick={() => {
                setShowNew(false)
                form.reset()
              }}
            >
              Cancel
            </button>
          </form>
        )}

        {labels.length === 0 ? (
          <p role="status" className="gm-empty">No labels yet. Create one to organize your mail.</p>
        ) : (
          <ul aria-label="Labels list" className="gm-labels-list">
            {labels.map(l => (
              <LabelRow key={l.id} label={l} />
            ))}
          </ul>
        )}
      </div>
    </Layout>
  )
}
