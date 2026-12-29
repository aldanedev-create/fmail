# Production acceptance checklist

## Security
- [ ] FLAXON_DEBUG=0
- [ ] FLAXON_SECRET_KEY is >= 32 bytes and unique per environment
- [ ] ALLOWED_HOSTS contains only the public host
- [ ] HTTPS only; secure cookies enabled
- [ ] Attachment from another user returns 404
- [ ] Path-like attachment reference is rejected
- [ ] Webhook without signature returns 401
- [ ] Webhook with bad signature returns 403
- [ ] Webhook with no configured secret returns 503
- [ ] Login rate limit triggers after repeated failures
- [ ] Register rate limit triggers per IP

## Mail
- [ ] Local send creates inbox + sent copies
- [ ] External send delivers via SMTP
- [ ] Failed external send leaves status='failed'
- [ ] Retry script moves failed -> sent
- [ ] Inbound webhook creates an inbox message
- [ ] Inbound <script> and <img> stripped

## App
- [ ] Open thread marks messages read
- [ ] Reply prefills subject with Re:
- [ ] Forward prefills subject with Fwd:
- [ ] Compose error preserves text
- [ ] Attachment upload + owner download works
- [ ] Oversize upload returns 413
- [ ] Label create, apply, filter works
- [ ] Search subject, sender, body works
- [ ] WebSocket live inbox update works

## Ops
- [ ] Migrations run on release
- [ ] /health/live and /health/ready pass
- [ ] Backup created and restore tested
- [ ] CI passes typecheck, build, unit, backend, e2e
