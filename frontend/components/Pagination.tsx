import { Link } from '@inertiajs/react'

interface Props {
  folder: string
  search: string
  page: number
  total: number
  perPage: number
}

export function Pagination({ folder, search, page, total, perPage }: Props) {
  const pages = Math.max(1, Math.ceil(total / perPage))
  if (pages <= 1) return null
  const qs = (p: number) => {
    const params = new URLSearchParams()
    params.set('folder', folder)
    if (search) params.set('q', search)
    params.set('page', String(p))
    return `/?${params}`
  }
  return (
    <nav aria-label="Pagination" className="mt-3">
      <ul className="pagination">
        {page > 1 && (
          <li className="page-item">
            <Link className="page-link" href={qs(page - 1)}>Prev</Link>
          </li>
        )}
        <li className="page-item disabled">
          <span className="page-link" data-testid="page-info">{page} / {pages}</span>
        </li>
        {page < pages && (
          <li className="page-item">
            <Link className="page-link" href={qs(page + 1)}>Next</Link>
          </li>
        )}
      </ul>
    </nav>
  )
}
