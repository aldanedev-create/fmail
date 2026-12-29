import type { Message } from '@/types/domain'
import { MessageRow } from './MessageRow'
import { Pagination } from './Pagination'

interface Props {
  messages: Message[]
  folder: string
  search: string
  page: number
  total: number
  perPage: number
}

export function MessageList({ messages, folder, search, page, total, perPage }: Props) {
  if (messages.length === 0) {
    return <p role="status" className="text-muted">No messages.</p>
  }
  return (
    <>
      <ul aria-label="Messages" className="list-group">
        {messages.map(m => (
          <MessageRow key={m.id} message={m} folder={folder} />
        ))}
      </ul>
      <Pagination folder={folder} search={search} page={page} total={total} perPage={perPage} />
    </>
  )
}
