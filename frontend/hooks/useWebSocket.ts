import { useEffect } from 'react'
import { router } from '@inertiajs/react'

interface WsEvent {
  type: string
  count?: number
}

/**
 * Opens /ws/mail with the short-lived token from page props.
 * On new_mail, asks Inertia to refetch only messages + counts.
 * Also runs a 60-second polling fallback so a dropped socket doesn't
 * leave the inbox stale.
 */
export function useWebSocket(token: string | undefined) {
  useEffect(() => {
    if (!token) return

    const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const url = `${proto}//${window.location.host}/ws/mail?token=${encodeURIComponent(token)}`
    const ws = new WebSocket(url)

    ws.onmessage = (ev: MessageEvent) => {
      try {
        const data = JSON.parse(String(ev.data)) as WsEvent
        if (data.type === 'new_mail') {
          router.reload({ only: ['messages', 'counts'] })
        }
      } catch {
        // ignore malformed frames
      }
    }

    const poll = window.setInterval(() => {
      router.reload({ only: ['messages', 'counts'] })
    }, 60_000)

    return () => {
      window.clearInterval(poll)
      ws.close()
    }
  }, [token])
}
