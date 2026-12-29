export interface User { id: number; email: string }

export type Folder = 'inbox' | 'sent' | 'trash' | 'starred' | 'draft'

export interface Label {
  id: number
  name: string
  color: string
}

export interface Attachment {
  id: number
  filename: string
  content_type: string
  size: number
}

export interface AttachmentMeta {
  id: number
  filename: string
  content_type: string
  size: number
}

export interface Message {
  id: number
  thread_id: number | null
  sender: string
  recipient: string
  subject: string
  body: string
  body_html: string | null
  read: boolean
  starred: boolean
  status: 'pending' | 'sent' | 'failed'
  created_at: string
  attachments: Attachment[]
  labels: Label[]
}

export interface ThreadSummary { id: number; subject: string }

export interface Counts {
  inbox: number
  starred: number
  sent: number
  trash: number
  draft: number
}
