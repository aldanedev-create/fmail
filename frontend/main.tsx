import { createRoot } from 'react-dom/client'
import { createInertiaApp } from '@inertiajs/react'
import type { ComponentType } from 'react'
import Login from './pages/Login'
import Mailbox from './pages/Mailbox'
import Thread from './pages/Thread'
import Compose from './pages/Compose'

// Page components receive arbitrary server props from Inertia, so `any` is
// the honest type at this boundary. Each page narrows with its own Props type.
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type PageComponent = ComponentType<any>

const pages: Record<string, PageComponent> = { Login, Mailbox, Thread, Compose }

createInertiaApp({
  resolve: (name) => pages[name]!,
  setup({ el, App, props }) {
    createRoot(el).render(<App {...props} />)
  },
})
