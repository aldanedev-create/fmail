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
    return (
      <div className="gm-empty">
        <p role="status">No messages.</p>
        <p className="small">{search ? 'Try a different search.' : 'Nothing here yet.'}</p>
      </div>
    )
  }
  return (
    <>
      <ul aria-label="Messages" className="gm-msg-list">
        {messages.map(m => (
          <MessageRow key={m.id} message={m} folder={folder} />
        ))}
      </ul>
      <Pagination folder={folder} search={search} page={page} total={total} perPage={perPage} />
    </>
  )
}
