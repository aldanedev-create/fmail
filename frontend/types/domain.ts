export interface User { id: number; email: string }

export type Folder = 'inbox' | 'sent' | 'trash' | 'starred' | 'draft' | 'spam' | 'draft' | 'spam' | 'draft'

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
  important: boolean
  folder: Folder
  status: 'pending' | 'sent' | 'failed'
  source?: 'local' | 'gmail'
  team_id?: number | null
  created_at: string
  attachments: Attachment[]
  labels: Label[]
}

export interface ThreadSummary { id: number; subject: string }

export interface Counts {
  inbox: number
  starred: number
  important: number
  sent: number
  trash: number
  draft: number
  spam: number
}

export interface GmailAccountSummary {
  id: number
  email: string
  last_sync_at: string | null
}

export interface TeamSummary {
  id: number
  slug: string
  name: string
  role: 'owner' | 'member'
}

export interface TeamMemberSummary {
  id: number
  email: string
  role: 'owner' | 'member'
}