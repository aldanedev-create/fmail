import { router, useForm } from '@inertiajs/react'
import { useEditor, EditorContent } from '@tiptap/react'
import StarterKit from '@tiptap/starter-kit'
import DOMPurify from 'dompurify'
import { useState, type ChangeEvent, type FormEvent } from 'react'
import type { AttachmentMeta, Counts, Label } from '@/types/domain'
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

export default function Compose({ me, mode, prefill, counts, labels, errors, flash, folder }: ComposeProps) {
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
    <Layout me={me} folder={folder} counts={counts} labels={labels} flash={flash}>
      <h1 className="h4 mb-3">Compose ({mode})</h1>
      <form onSubmit={submit}>
        <div className="mb-2">
          <input
            aria-label="To"
            className="form-control"
            placeholder="To"
            value={form.data.to}
            onChange={(e: ChangeEvent<HTMLInputElement>) => form.setData('to', e.target.value)}
          />
          {errors.to && <div role="alert" className="alert alert-danger mt-1 mb-0 py-1 px-2 small">{errors.to}</div>}
        </div>
        <div className="mb-2">
          <input
            aria-label="Subject"
            className="form-control"
            placeholder="Subject"
            value={form.data.subject}
            onChange={(e: ChangeEvent<HTMLInputElement>) => form.setData('subject', e.target.value)}
          />
        </div>
        {editor && (
          <div className="btn-group mb-2" role="toolbar" aria-label="Formatting">
            <button type="button" className="btn btn-outline-secondary btn-sm"
                    onClick={() => editor.chain().focus().toggleBold().run()}>B</button>
            <button type="button" className="btn btn-outline-secondary btn-sm"
                    onClick={() => editor.chain().focus().toggleItalic().run()}>I</button>
            <button type="button" className="btn btn-outline-secondary btn-sm"
                    onClick={() => editor.chain().focus().toggleBulletList().run()}>•</button>
          </div>
        )}
        <div className="border rounded p-2 mb-2">
          <EditorContent editor={editor} />
        </div>
        <AttachmentDropzone onFiles={handleFiles} />
        {uploadError && <div role="alert" className="alert alert-danger">{uploadError}</div>}
        {errors.attachments && <div role="alert" className="alert alert-danger">{errors.attachments}</div>}
        {attachments.length > 0 && (
          <ul aria-label="Pending attachments" className="list-group mb-2">
            {attachments.map(a => (
              <li key={a.id} className="list-group-item d-flex justify-content-between align-items-center">
                {a.filename} <span className="text-muted small">({a.size} bytes)</span>
                <button type="button" className="btn btn-sm btn-outline-danger" onClick={() => removeAttachment(a.id)}>
                  Remove
                </button>
              </li>
            ))}
          </ul>
        )}
        <div className="btn-group">
          <button className="btn btn-primary" disabled={form.processing}>Send</button>
          <button type="button" className="btn btn-outline-secondary" onClick={saveDraft}>Save draft</button>
        </div>
      </form>
    </Layout>
  )
}
