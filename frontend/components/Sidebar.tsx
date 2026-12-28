import { Link } from '@inertiajs/react'
import type { Counts, Label } from '@/types/domain'

interface Props {
  folder: string
  counts: Counts
  labels?: Label[]
}

const FOLDERS = ['inbox', 'starred', 'sent', 'draft', 'trash'] as const

export function Sidebar({ folder, counts, labels = [] }: Props) {
  return (
    <aside aria-label="Mailbox folders">
      <nav>
        <ul>
          {FOLDERS.map(f => (
            <li key={f}>
              <Link
                href={`/?folder=${f}`}
                aria-current={folder === f ? 'page' : undefined}
              >
                {f} <span data-testid={`count-${f}`}>{counts[f]}</span>
              </Link>
            </li>
          ))}
        </ul>
      </nav>
      {labels.length > 0 && (
        <div>
          <h2>Labels</h2>
          <ul>
            {labels.map(l => (
              <li key={l.id} style={{ color: l.color }}>
                {l.name}
              </li>
            ))}
          </ul>
        </div>
      )}
    </aside>
  )
}
