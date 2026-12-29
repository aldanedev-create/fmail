import { test, expect } from '@playwright/test'
import fs from 'node:fs'
import path from 'node:path'

test('register, compose, attach, send, open thread, reply', async ({ page }) => {
  const email = `e2e-${Date.now()}@example.com`

  await page.goto('/login')
  await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible()

  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Password').fill('password123')
  await page.getByRole('button', { name: 'Create account' }).click()
  await expect(page).toHaveURL('/')

  await page.getByRole('link', { name: 'Compose' }).click()
  await expect(page.getByRole('heading', { name: /Compose/ })).toBeVisible()

  await page.getByLabel('To').fill(email)
  await page.getByLabel('Subject').fill('E2E subject')

  await page.locator('.ProseMirror').click()
  await page.keyboard.type('Hello from Playwright')

  const attachmentPath = path.join(process.cwd(), 'data', 'e2e-attachment.txt')
  fs.mkdirSync(path.dirname(attachmentPath), { recursive: true })
  fs.writeFileSync(attachmentPath, 'attachment body')

  await page.setInputFiles('input[aria-label="Attach files"]', attachmentPath)
  await expect(page.getByText('e2e-attachment.txt')).toBeVisible()

  await page.getByRole('button', { name: 'Send' }).click()
  await expect(page.getByTestId('flash')).toContainText('Message sent')

  await page.getByRole('link', { name: 'E2E subject' }).first().click()
  await expect(page.getByRole('heading', { name: 'E2E subject' })).toBeVisible()

  await page.getByRole('link', { name: 'Reply' }).click()
  await expect(page.getByLabel('Subject')).toHaveValue('Re: E2E subject')
})
