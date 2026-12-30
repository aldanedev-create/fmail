import { router, useForm } from '@inertiajs/react'
import { useEditor, EditorContent } from '@tiptap/react'
import StarterKit from '@tiptap/starter-kit'
import { Save, LogOut, Link2, Bold, Italic, RefreshCw, Unlink, Users, Plus, Trash2 } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import type { Counts, GmailAccountSummary, Label, TeamSummary, TeamMemberSummary } from '@/types/domain'
import type { SharedProps, UserSettingsPayload } from '@/types/inertia'
import { Layout } from '@/components/Layout'

interface SettingsProps extends SharedProps {
  me: string
  folder: string
  counts: Counts
  labels: Label[]
  user_settings: UserSettingsPayload
  gmail_accounts: GmailAccountSummary[]
  gmail_configured: boolean
  teams?: TeamSummary[]
  team_members?: Record<string, TeamMemberSummary[]>
}

function formatLastSync(iso: string | null): string {
  if (!iso) return 'Never synced'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return 'Unknown'
  const diffMs = Date.now() - d.getTime()
  const mins = Math.floor(diffMs / 60000)
  if (mins < 1) return 'Just now'
  if (mins < 60) return `${mins} min ago`
  const hours = Math.floor(mins / 60)
  if (hours < 24) return `${hours}h ago`
  const days = Math.floor(hours / 24)
  return `${days}d ago`
}

export default function Settings({
  me, folder, counts, labels, user_settings, gmail_accounts, gmail_configured, teams = [], team_members = {}, flash,
}: SettingsProps) {
  const [signatureEnabled, setSignatureEnabled] = useState(user_settings.signature_enabled)
  const [teamName, setTeamName] = useState('')
  const [memberEmail, setMemberEmail] = useState<Record<string, string>>({})

  const createTeam = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    if (!teamName.trim()) return
    router.post('/teams', { name: teamName.trim() }, {
      onSuccess: () => setTeamName(''),
    })
  }

  const addMember = (slug: string) => {
    const email = (memberEmail[slug] ?? '').trim()
    if (!email) return
    router.post(`/teams/${slug}/members`, { email }, {
      onSuccess: () => setMemberEmail(prev => ({ ...prev, [slug]: '' })),
    })
  }

  const removeMember = (slug: string, userId: number) => {
    router.post(`/teams/${slug}/members/${userId}/remove`)
  }
  const editor = useEditor({
    extensions: [StarterKit],
    content: user_settings.signature_html || '<p></p>',
  })

  const form = useForm<{ signature_html: string; signature_enabled: boolean }>({
    signature_html: user_settings.signature_html,
    signature_enabled: user_settings.signature_enabled,
  })

  const saveSignature = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    const html = editor?.getHTML() ?? ''
    form.transform(() => ({ signature_html: html, signature_enabled: signatureEnabled }))
    form.post('/settings')
  }

  const connectGmail = () => {
    window.location.href = '/auth/google'
  }

  const disconnectGmail = (accountId: number) => {
    router.post(`/settings/gmail/${accountId}/disconnect`)
  }

  const syncGmail = (accountId: number) => {
    router.post(`/settings/gmail/${accountId}/sync`)
  }

  return (
    <Layout me={me} folder={folder} counts={counts} labels={labels} flash={flash}>
      <div className="gm-settings">
        <h1 className="gm-settings-title">Settings</h1>

        <section className="gm-settings-card" data-testid="settings-account">
          <h2 className="gm-settings-section-title">Account</h2>
          <div className="gm-settings-row">
            <div>
              <div className="gm-settings-label">Email</div>
              <div className="gm-settings-value">{me}</div>
            </div>
            <button
              type="button"
              className="gm-btn"
              onClick={() => router.post('/logout')}
            >
              <LogOut size={14} /> Sign out
            </button>
          </div>
        </section>

        <section className="gm-settings-card">
          <h2 className="gm-settings-section-title">Signature</h2>
          <p className="gm-settings-help">
            Appended to every new message, reply, and forward. Uses the same formatting as the compose editor.
          </p>

          <form onSubmit={saveSignature}>
            <label className="gm-settings-checkbox">
              <input
                type="checkbox"
                checked={signatureEnabled}
                onChange={e => setSignatureEnabled(e.target.checked)}
              />
              <span>Append signature to outgoing messages</span>
            </label>

            {editor && (
              <div className="gm-settings-toolbar" role="toolbar" aria-label="Signature formatting">
                <button type="button" aria-label="Bold"
                        onClick={() => editor.chain().focus().toggleBold().run()}>
                  <Bold size={14} />
                </button>
                <button type="button" aria-label="Italic"
                        onClick={() => editor.chain().focus().toggleItalic().run()}>
                  <Italic size={14} />
                </button>
              </div>
            )}

            <div className="gm-settings-editor">
              <EditorContent editor={editor} />
            </div>

            <button className="gm-btn gm-btn-primary" disabled={form.processing}>
              <Save size={14} /> Save signature
            </button>
          </form>
        </section>

        <section className="gm-settings-card" data-testid="settings-teams">
          <h2 className="gm-settings-section-title">Teams</h2>
          <p className="gm-settings-help">
            Team inboxes let several people share a folder — perfect for a small help desk.
            Assign a message to a team from its thread view, and any member can read and reply.
          </p>

          <form onSubmit={createTeam} className="gm-team-create-form">
            <input
              type="text"
              className="gm-compose-field"
              placeholder="New team name (e.g. Support)"
              aria-label="New team name"
              value={teamName}
              onChange={e => setTeamName(e.target.value)}
            />
            <button className="gm-btn gm-btn-primary" disabled={!teamName.trim()}>
              <Plus size={14} /> Create team
            </button>
          </form>

          {teams.length === 0 ? (
            <p className="gm-settings-help gm-settings-help--small">
              No teams yet. Create one above to get started.
            </p>
          ) : (
            <ul className="gm-team-list">
              {teams.map(t => (
                <li key={t.id} className="gm-team-row" data-testid={`team-row-${t.slug}`}>
                  <div className="gm-team-row-header">
                    <div className="d-flex align-items-center gap-2">
                      <Users size={16} />
                      <strong>{t.name}</strong>
                      <span className="gm-team-slug">/{t.slug}</span>
                    </div>
                    <div className="d-flex align-items-center gap-2">
                      <a href={`/?team=${t.slug}`} className="gm-btn gm-btn-ghost">
                        Open inbox
                      </a>
                    </div>
                  </div>

                  {t.role === 'owner' && (
                    <>
                      <div className="gm-team-members">
                        <span className="text-muted small">Members:</span>
                        {(team_members[t.slug] ?? []).map(m => (
                          <span key={m.id} className="gm-team-member-chip">
                            {m.email}
                            {m.role !== 'owner' && (
                              <button
                                type="button"
                                aria-label={`Remove ${m.email}`}
                                onClick={() => removeMember(t.slug, m.id)}
                              >
                                <Trash2 size={12} />
                              </button>
                            )}
                          </span>
                        ))}
                      </div>
                      <div className="gm-team-add-member">
                        <input
                          type="email"
                          className="gm-compose-field"
                          placeholder="Add member by email"
                          aria-label={`Add member to ${t.name}`}
                          value={memberEmail[t.slug] ?? ''}
                          onChange={e => setMemberEmail(prev => ({ ...prev, [t.slug]: e.target.value }))}
                        />
                        <button
                          type="button"
                          className="gm-btn"
                          onClick={() => addMember(t.slug)}
                          disabled={!(memberEmail[t.slug] ?? '').trim()}
                        >
                          Add
                        </button>
                      </div>
                    </>
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="gm-settings-card" data-testid="settings-gmail">
          <h2 className="gm-settings-section-title">Connected Gmail accounts</h2>
          <p className="gm-settings-help">
            Connect a Gmail account to sync real messages and send outbound email through Gmail.
          </p>

          {!gmail_configured && (
            <div role="alert" className="gm-settings-warning">
              Gmail OAuth is not configured. Set <code>GOOGLE_CLIENT_ID</code> and{' '}
              <code>GOOGLE_CLIENT_SECRET</code> in your environment.
            </div>
          )}

          {gmail_accounts.length === 0 ? (
            <div className="gm-settings-row">
              <div className="d-flex align-items-center gap-2 text-muted">
                <Link2 size={16} /> No Gmail account connected
              </div>
              <button
                type="button"
                className="gm-btn gm-btn-primary"
                onClick={connectGmail}
                disabled={!gmail_configured}
              >
                Connect Gmail
              </button>
            </div>
          ) : (
            <ul className="gm-gmail-list">
              {gmail_accounts.map(acc => (
                <li key={acc.id} className="gm-gmail-row" data-testid={`gmail-row-${acc.id}`}>
                  <div>
                    <div className="gm-gmail-email">{acc.email}</div>
                    <div className="gm-gmail-meta">
                      <RefreshCw size={12} /> Last synced: {formatLastSync(acc.last_sync_at)}
                    </div>
                  </div>
                  <div className="d-flex gap-2">
                    <button
                      type="button"
                      className="gm-btn"
                      onClick={() => syncGmail(acc.id)}
                    >
                      <RefreshCw size={14} /> Sync now
                    </button>
                    <button
                      type="button"
                      className="gm-btn gm-btn-danger"
                      onClick={() => disconnectGmail(acc.id)}
                    >
                      <Unlink size={14} /> Disconnect
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}

          {gmail_accounts.length === 0 && gmail_configured && (
            <p className="gm-settings-help gm-settings-help--small">
              After connecting, Google will ask you to grant access to your Gmail. In "Testing"
              mode, your own email must be added as a test user in the Google Cloud Console.
            </p>
          )}
        </section>
      </div>
    </Layout>
  )
}
