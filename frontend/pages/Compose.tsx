import { Link, router, useForm } from '@inertiajs/react'
import { useEditor, EditorContent } from '@tiptap/react'
import StarterKit from '@tiptap/starter-kit'
import DOMPurify from 'dompurify'
import { Bold, Italic, List, Paperclip, X, Send } from 'lucide-react'
import { useState, type ChangeEvent, type FormEvent } from 'react'
import type { AttachmentMeta, Counts, Label, TeamSummary } from '@/types/domain'
import type { SharedProps } from '@/types/inertia'
import { Layout } from '@/components/Layout'
import { AttachmentDropzone } from '@/components/AttachmentDropzone'

interface ComposeProps extends SharedProps {
  me: string
  mode: 'new' | 'reply' | 'forward' | 'draft'
  prefill: { to: string; subject: string; body_html: string; draft_id: number | null }
  counts: Counts
  labels: Label[]
  folder: string
  teams?: TeamSummary[]
}

function htmlToText(html: string): string {
  return DOMPurify.sanitize(html, { ALLOWED_TAGS: [] }).replace(/\s+/g, ' ').trim()
}

function readCsrf(): string {
  const m = document.cookie.match(/(?:^|;\s*)XSRF-TOKEN=([^;]+)/)
  return m && m[1] ? decodeURIComponent(m[1]) : ''
}

async function uploadFile(file: File): Promise<AttachmentMeta> {
  const fd = new FormData()
  fd.append('file', file)
  const res = await fetch('/attachments', {
    method: 'POST',
    body: fd,
    headers: { 'X-XSRF-TOKEN': readCsrf() },
    credentials: 'include',
  })
  if (!res.ok) throw new Error(`Upload failed: ${res.status}`)
  return await res.json()
}

export default function Compose({ me, mode, prefill, counts, labels, errors, flash, folder, teams }: ComposeProps) {
  const form = useForm<{ to: string; subject: string }>({ to: prefill.to, subject: prefill.subject })
  const [draftId] = useState<number | null>(prefill.draft_id)
  const [attachments, setAttachments] = useState<AttachmentMeta[]>([])
  const [uploadError, setUploadError] = useState<string | null>(null)

  const editor = useEditor({ extensions: [StarterKit], content: prefill.body_html })

  const handleFiles = async (files: File[]) => {
    setUploadError(null)
    for (const file of files) {
      try {
        const meta = await uploadFile(file)
        setAttachments(prev => [...prev, meta])
      } catch (err) {
        setUploadError(err instanceof Error ? err.message : 'Upload failed')
      }
    }
  }

  const removeAttachment = (id: number) => setAttachments(prev => prev.filter(a => a.id !== id))

  const buildPayload = () => {
    const html = editor?.getHTML() ?? ''
    return {
      ...form.data,
      body: htmlToText(html),
      body_html: html,
      draft_id: draftId,
      attachment_ids: attachments.map(a => a.id),
    }
  }

  const submit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    form.transform(() => buildPayload())
    form.post('/messages')
  }

  const saveDraft = () => {
    const p = buildPayload()
    router.post('/drafts', {
      id: draftId ?? undefined,
      to: p.to,
      subject: p.subject,
      body: p.body,
      body_html: p.body_html,
    })
  }

  return (
    <Layout me={me} folder={folder} counts={counts} labels={labels} flash={flash} teams={teams}>
      <div className="gm-compose-modal">
        <div className="gm-compose-header">
          <h1 className="gm-compose-title">
            {{ new: 'New message', reply: 'Reply', forward: 'Forward', draft: 'Draft' }[mode]}
          </h1>
          <Link href="/" className="gm-icon-btn" aria-label="Close">
            <X size={18} />
          </Link>
        </div>

        <form onSubmit={submit} className="gm-compose-form">
          <div className="gm-compose-field-row">
            <input
              aria-label="To"
              className="gm-compose-field"
              placeholder="Recipients"
              value={form.data.to}
              onChange={(e: ChangeEvent<HTMLInputElement>) => form.setData('to', e.target.value)}
            />
          </div>
          {errors.to && <div role="alert" className="gm-compose-error">{errors.to}</div>}

          <div className="gm-compose-field-row">
            <input
              aria-label="Subject"
              className="gm-compose-field"
              placeholder="Subject"
              value={form.data.subject}
              onChange={(e: ChangeEvent<HTMLInputElement>) => form.setData('subject', e.target.value)}
            />
          </div>

          <div className="gm-compose-body">
            <EditorContent editor={editor} />
          </div>

          {editor && (
            <div className="gm-compose-toolbar" role="toolbar" aria-label="Formatting">
              <button type="button" aria-label="Bold"
                      onClick={() => editor.chain().focus().toggleBold().run()}>
                <Bold size={16} />
              </button>
              <button type="button" aria-label="Italic"
                      onClick={() => editor.chain().focus().toggleItalic().run()}>
                <Italic size={16} />
              </button>
              <button type="button" aria-label="Bullet list"
                      onClick={() => editor.chain().focus().toggleBulletList().run()}>
                <List size={16} />
              </button>
            </div>
          )}

          <AttachmentDropzone onFiles={handleFiles} />
          {uploadError && <div role="alert" className="gm-compose-error">{uploadError}</div>}
          {errors.attachments && <div role="alert" className="gm-compose-error">{errors.attachments}</div>}

          {attachments.length > 0 && (
            <ul aria-label="Pending attachments" className="gm-attach-list">
              {attachments.map(a => (
                <li key={a.id} className="gm-attach-item">
                  <span className="d-flex align-items-center gap-2">
                    <Paperclip size={14} /> {a.filename}
                    <span className="text-muted small">({a.size < 1024 ? `${a.size} B` : a.size < 1048576 ? `${Math.round(a.size / 1024)} KB` : `${(a.size / 1048576).toFixed(1)} MB`})</span>
                  </span>
                  <button
                    type="button"
                    className="gm-attach-remove"
                    aria-label="Remove attachment"
                    onClick={() => removeAttachment(a.id)}
                  >
                    <X size={14} />
                  </button>
                </li>
              ))}
            </ul>
          )}

          <div className="gm-compose-footer">
            <div className="d-flex align-items-center gap-2">
              <button className="gm-compose-send" disabled={form.processing}>
                <Send size={14} /> Send
              </button>
              <button type="button" className="gm-btn gm-btn-ghost" onClick={saveDraft}>
                Save draft
              </button>
            </div>
          </div>
        </form>
      </div>
    </Layout>
  )
}
