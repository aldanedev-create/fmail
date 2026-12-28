import { router, useForm } from '@inertiajs/react'
import { useEditor, EditorContent } from '@tiptap/react'
import StarterKit from '@tiptap/starter-kit'
import DOMPurify from 'dompurify'
import { useState, type ChangeEvent, type FormEvent } from 'react'
import type { AttachmentMeta, Counts, Label } from '@/types/domain'
import type { SharedProps } from '@/types/inertia'
import { Sidebar } from '@/components/Sidebar'
import { AttachmentDropzone } from '@/components/AttachmentDropzone'

interface ComposeProps extends SharedProps {
  me: string
  mode: 'new' | 'reply' | 'forward' | 'draft'
  prefill: {
    to: string
    subject: string
    body_html: string
    draft_id: number | null
  }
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

export default function Compose({ me, mode, prefill, counts, labels }: ComposeProps) {
  const form = useForm<{ to: string; subject: string }>({
    to: prefill.to,
    subject: prefill.subject,
  })
  const [draftId] = useState<number | null>(prefill.draft_id)
  const [attachments, setAttachments] = useState<AttachmentMeta[]>([])
  const [uploadError, setUploadError] = useState<string | null>(null)

  const editor = useEditor({
    extensions: [StarterKit],
    content: prefill.body_html,
  })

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

  const removeAttachment = (key: string) =>
    setAttachments(prev => prev.filter(a => a.storage_key !== key))

  const buildPayload = () => {
    const html = editor?.getHTML() ?? ''
    return {
      ...form.data,
      body: htmlToText(html),
      body_html: html,
      draft_id: draftId,
      attachments,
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
    <div>
      <p>{me}</p>
      <Sidebar folder="inbox" counts={counts} labels={labels} />
      <h1>Compose ({mode})</h1>
      <form onSubmit={submit}>
        <input
          aria-label="To"
          value={form.data.to}
          onChange={(e: ChangeEvent<HTMLInputElement>) => form.setData('to', e.target.value)}
        />
        <input
          aria-label="Subject"
          value={form.data.subject}
          onChange={(e: ChangeEvent<HTMLInputElement>) => form.setData('subject', e.target.value)}
        />
        <EditorContent editor={editor} />
        <AttachmentDropzone onFiles={handleFiles} />
        {uploadError && <p role="alert">{uploadError}</p>}
        {attachments.length > 0 && (
          <ul aria-label="Pending attachments">
            {attachments.map(a => (
              <li key={a.storage_key}>
                {a.filename} ({a.size} bytes)
                <button type="button" onClick={() => removeAttachment(a.storage_key)}>
                  Remove
                </button>
              </li>
            ))}
          </ul>
        )}
        <button disabled={form.processing}>Send</button>
        <button type="button" onClick={saveDraft}>Save draft</button>
      </form>
    </div>
  )
}
