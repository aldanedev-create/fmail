import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach, vi } from 'vitest'
import type { ReactNode } from 'react'

afterEach(() => cleanup())

vi.mock('@inertiajs/react', () => ({
  useForm: (initial: Record<string, unknown>) => {
    const form = {
      data: initial,
      setData: vi.fn(),
      post: vi.fn(),
      processing: false,
      reset: vi.fn(),
      transform: vi.fn().mockReturnThis(),
    }
    return form
  },
  Link: ({ href, children, ...rest }: { href: string; children?: ReactNode } & Record<string, unknown>) => (
    <a href={href} {...rest}>{children}</a>
  ),
  router: { visit: vi.fn(), reload: vi.fn(), post: vi.fn() },
  usePage: () => ({ props: { flash: {}, errors: {} } }),
}))

vi.mock('@tiptap/react', () => ({
  useEditor: () => ({
    getHTML: () => '<p>hello</p>',
    commands: { setContent: vi.fn() },
  }),
  EditorContent: () => <div data-testid="tiptap-editor" />,
}))

vi.mock('@tiptap/starter-kit', () => ({ default: {} }))
