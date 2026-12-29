import type { Counts, Label, Message } from '@/types/domain'
import type { SharedProps } from '@/types/inertia'
import { Layout } from '@/components/Layout'
import { MessageList } from '@/components/MessageList'
import { useWebSocket } from '@/hooks/useWebSocket'

interface MailboxProps extends SharedProps {
  me: string
  folder: string
  messages: Message[]
  page: number
  total: number
  per_page: number
  search: string
  counts: Counts
  labels: Label[]
  ws_token?: string
  active_label_id?: number | null
}

export default function Mailbox({
  me, folder, messages, page, total, per_page, search, counts, labels, ws_token, active_label_id, flash,
}: MailboxProps) {
  useWebSocket(ws_token)
  return (
    <Layout me={me} folder={folder} counts={counts} labels={labels} search={search} flash={flash} activeLabelId={active_label_id ?? null}>
      <MessageList
        messages={messages}
        folder={folder}
        search={search}
        page={page}
        total={total}
        perPage={per_page}
      />
    </Layout>
  )
}
