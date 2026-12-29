import 'bootstrap/dist/css/bootstrap.min.css'
import { createRoot } from 'react-dom/client'
import { createInertiaApp } from '@inertiajs/react'
import type { ComponentType } from 'react'

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type PageComponent = ComponentType<any>
type Loader = () => Promise<{ default: PageComponent }>

// Compose is lazy so Tiptap (~350 KB) only loads when a user opens Compose.
const pages: Record<string, Loader> = {
  Login: () => import('./pages/Login'),
  Mailbox: () => import('./pages/Mailbox'),
  Thread: () => import('./pages/Thread'),
  Compose: () => import('./pages/Compose'),
}

createInertiaApp({
  resolve: async (name) => (await pages[name]!()).default,
  setup({ el, App, props }) {
    createRoot(el).render(<App {...props} />)
  },
})
