import type { Counts, Message, User } from '@/types/domain'

export const userFixture: User = { id: 1, email: 'me@example.com' }

export const countsFixture: Counts = {
  inbox: 3, starred: 1, important: 1, sent: 2, trash: 0, draft: 0, spam: 0,
}

export const messageFixture: Message = {
  id: 1,
  thread_id: 1,
  sender: 'a@example.com',
  recipient: 'me@example.com',
  subject: 'Hello',
  body: 'Hi',
  body_html: null,
  read: false,
  starred: false,
  important: false,
  folder: 'inbox',
  status: 'sent',
  created_at: '2025-01-01T00:00:00Z',
  attachments: [],
  labels: [],
}

export const mailboxProps = {
  me: 'me@example.com',
  folder: 'inbox' as const,
  messages: [] as Message[],
  page: 1,
  total: 0,
  per_page: 50,
  search: '',
  counts: countsFixture,
  labels: [],
  flash: {},
  errors: {},
  ws_token: 'test-token',
  active_label_id: null,
}
